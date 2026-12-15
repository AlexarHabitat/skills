#!/usr/bin/env python3
"""Import the curated GitHub skill catalog into a Skill Manager home.

Reads curated/sources.json (pinned commits + selected skill paths) and
curated/annotations.json (directions / keywords / score / mcp), then:
  1. clones/fetches each repo at the pinned commit into --cache-dir (or reuses --clones-dir),
  2. stages only the selected skill dirs and imports them (immutable store),
  3. applies annotations (also to existing registry skills such as the original
     blender/threejs/gamedev-awesome imports).

Usage:
  python scripts/curate.py --home data/skillman-home
  python scripts/curate.py --home data/skillman-home --clones-dir /tmp/curated   # reuse existing clones offline
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skill_manager import registry  # noqa: E402
from skill_manager.db import connect, init_workspace  # noqa: E402
from skill_manager.profiles import seed_defaults  # noqa: E402


def ensure_repo(source: dict, cache_dir: Path, clones_dir: Path | None) -> Path:
    repo = source["repo"]
    url = source["url"]
    commit = source["commit"]
    ns = source["namespace"]
    clone_dir = source.get("clone_dir") or ns
    if clones_dir and (clones_dir / clone_dir).is_dir():
        d = clones_dir / clone_dir
        return d
    dest = cache_dir / clone_dir
    if dest.is_dir():
        head = subprocess.run(["git", "-C", str(dest), "rev-parse", "HEAD"], capture_output=True, text=True)
        if head.returncode == 0 and head.stdout.strip() == commit:
            return dest
        # try fetching the pinned commit
        fetch = subprocess.run(["git", "-C", str(dest), "fetch", "--depth", "1", "origin", commit],
                               capture_output=True, text=True, timeout=180)
        if fetch.returncode == 0:
            subprocess.run(["git", "-C", str(dest), "checkout", "-q", "FETCH_HEAD"], check=True)
            return dest
        shutil.rmtree(dest, ignore_errors=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "-C", str(dest), "init", "-q"], check=True)
    subprocess.run(["git", "-C", str(dest), "remote", "add", "origin", url], check=True)
    fetch = subprocess.run(["git", "-C", str(dest), "fetch", "--depth", "1", "origin", commit],
                           capture_output=True, text=True, timeout=300)
    if fetch.returncode == 0:
        subprocess.run(["git", "-C", str(dest), "checkout", "-q", "FETCH_HEAD"], check=True)
        return dest
    # fallback: shallow clone default branch and try checkout
    shutil.rmtree(dest, ignore_errors=True)
    subprocess.run(["git", "clone", "--depth", "1", "-q", url, str(dest)], check=True, timeout=300)
    return dest


def _has_nested_skill(directory: Path) -> bool:
    for _dp, _dn, fs in os.walk(directory):
        if "SKILL.md" in fs:
            return True
    return False


def copy_skill_tree(src_dir: Path, dest: Path) -> None:
    """Copy one skill tree; when the skill lives at a repo root, do not absorb sibling skills."""
    dest.mkdir(parents=True, exist_ok=True)
    for item in src_dir.iterdir():
        if item.name == ".git":
            continue
        if item.is_dir():
            if _has_nested_skill(item):
                continue
            shutil.copytree(item, dest / item.name, symlinks=False)
        elif item.is_file():
            shutil.copy2(item, dest / item.name)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", default=str(ROOT / "data" / "skillman-home"))
    ap.add_argument("--cache-dir", default=str(ROOT / "data" / "curated-src"))
    ap.add_argument("--clones-dir", default="", help="Optional existing clone cache (e.g. /tmp/curated)")
    ap.add_argument("--sources", default=str(ROOT / "curated" / "sources.json"))
    ap.add_argument("--annotations", default=str(ROOT / "curated" / "annotations.json"))
    ap.add_argument("--only", default="", help="Comma-separated namespaces to import (debug)")
    ap.add_argument("--skip-import", action="store_true")
    args = ap.parse_args()

    home = Path(args.home).expanduser().resolve()
    init_workspace(home)
    conn = connect(home)
    seed_defaults(conn)

    sources_doc = json.loads(Path(args.sources).read_text(encoding="utf-8"))
    ann_doc = json.loads(Path(args.annotations).read_text(encoding="utf-8"))
    annotations_all = ann_doc.get("annotations", ann_doc)
    only = {x.strip() for x in args.only.split(",") if x.strip()}
    clones_dir = Path(args.clones_dir).expanduser().resolve() if args.clones_dir else None

    totals = {"sources": 0, "skills_imported": 0, "skills_updated": 0, "skills_unchanged": 0,
              "skills_failed": 0, "skills_quarantined": 0}
    details: list[dict] = []

    if not args.skip_import:
        for src in sources_doc["sources"]:
            ns = src["namespace"]
            if only and ns not in only:
                continue
            totals["sources"] += 1
            local_path = src.get("local_path")
            if local_path:
                res = registry.import_path(
                    conn, home, ROOT / local_path, namespace=ns,
                    source_url=str(ROOT / local_path), source_type="local",
                    license_override=src.get("license"), status="imported",
                    annotations={s["id"]: s for s in src.get("skills", [])},
                )
            else:
                try:
                    repo_dir = ensure_repo(src, Path(args.cache_dir).expanduser().resolve(), clones_dir)
                except Exception as exc:  # noqa: BLE001
                    details.append({"namespace": ns, "error": f"clone failed: {exc}"})
                    print(f"!! clone failed {ns}: {exc}")
                    continue
                staging = Path(tempfile.mkdtemp(prefix=f"skillman-stage-{ns}-"))
                try:
                    for sk in src.get("skills", []):
                        src_dir = repo_dir / sk["path"]
                        if not (src_dir / "SKILL.md").is_file():
                            raise FileNotFoundError(f"{ns}: missing SKILL.md at {sk['path']}")
                        copy_skill_tree(src_dir, staging / sk["dir"])
                    res = registry.import_path(
                        conn, home, staging, namespace=ns,
                        source_url=src["url"], source_type="git", revision_override=src["commit"],
                        license_override=src.get("license"), status="imported",
                        annotations={s["id"]: s for s in src.get("skills", [])},
                    )
                finally:
                    shutil.rmtree(staging, ignore_errors=True)
            totals["skills_imported"] += res["imported"]
            totals["skills_updated"] += res["updated"]
            totals["skills_unchanged"] += res["unchanged"]
            totals["skills_failed"] += res["failed"]
            totals["skills_quarantined"] += res["quarantined"]
            for sid in src.get("reviewed_ids", []):
                try:
                    registry.review_skill(conn, sid, "reviewed")
                except Exception as exc:  # noqa: BLE001
                    print(f"!! review failed for {sid}: {exc}")
            details.append({"namespace": ns, "imported": res["imported"], "updated": res["updated"],
                            "unchanged": res["unchanged"], "failed": res["failed"],
                            "quarantined": res["quarantined"]})
            print(f"{ns:28s} imported={res['imported']:3d} updated={res['updated']:3d} unchanged={res['unchanged']:3d} failed={res['failed']} quarantined={res['quarantined']}")

    applied = registry.apply_annotations(conn, annotations_all)
    print(f"annotations applied: {applied['updated']} (missing {len(applied['missing'])})")
    if applied["missing"]:
        print("missing sample:", ", ".join(applied["missing"][:20]))
    total_skills = conn.execute("SELECT COUNT(*) AS n FROM skills").fetchone()["n"]
    print(f"catalog: {total_skills} skills | import totals: {totals}")
    conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
