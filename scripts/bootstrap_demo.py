#!/usr/bin/env python3
"""Initialize a Skill Manager home and import the built-in samples plus real skill repos.

Usage:
  python scripts/bootstrap_demo.py --home data/skillman-home [--repos-dir <dir with shallow clones>]

Real repositories are recorded with their upstream URL, commit and license in the
`sources` table. Third-party skill bodies are NOT vendored into this repository.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from skill_manager import registry  # noqa: E402
from skill_manager.db import connect, init_workspace  # noqa: E402
from skill_manager.profiles import seed_defaults  # noqa: E402

REPOS = [
    ("https://github.com/EL4CTEO/blender-skills", "el4cteo-blender", "EL4CTEO_blender-skills"),
    ("https://github.com/arjun988/blender-skills", "arjun988-blender", "arjun988_blender-skills"),
    ("https://github.com/CloudAI-X/threejs-skills", "cloudai-threejs", "CloudAI-X_threejs-skills"),
    ("https://github.com/majidmanzarpour/threejs-game-skills", "majid-threejs-game", "majidmanzarpour_threejs-game-skills"),
    ("https://github.com/gamedev-skills/awesome-gamedev-agent-skills", "gamedev-awesome", "gamedev-skills_awesome-gamedev-agent-skills"),
]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--home", default=str(ROOT / "data" / "skillman-home"))
    ap.add_argument("--repos-dir", default="", help="Directory containing shallow clones of REPOS")
    ap.add_argument("--skip-real", action="store_true")
    args = ap.parse_args()
    home = Path(args.home).expanduser().resolve()
    init_workspace(home)
    conn = connect(home)
    seed_defaults(conn)
    total = 0

    summary = registry.import_path(conn, home, ROOT / "samples" / "skills", namespace="gamedev",
                                   source_url=str(ROOT / "samples" / "skills"), license_override="MIT")
    print("samples:", {k: summary[k] for k in ("imported", "updated", "unchanged", "quarantined", "failed")})
    total += summary["imported"] + summary["updated"] + summary["unchanged"]

    if not args.skip_real:
        repos_dir = Path(args.repos_dir).expanduser().resolve() if args.repos_dir else None
        for url, ns, dirname in REPOS:
            local = repos_dir / dirname if repos_dir else None
            try:
                if local and local.is_dir():
                    s = registry.import_path(conn, home, local, namespace=ns, source_url=url, source_type="git")
                else:
                    s = registry.import_source(conn, home, url, namespace=ns)
                print(f"{ns}: imported={s['imported']} updated={s['updated']} unchanged={s['unchanged']} "
                      f"quarantined={s['quarantined']} failed={s['failed']} revision={(s['revision'] or '')[:12]} license={s['license']}")
                total += s["imported"] + s["updated"] + s["unchanged"]
            except Exception as exc:  # noqa: BLE001
                print(f"FAILED {ns}: {type(exc).__name__}: {exc}")
    count = conn.execute("SELECT COUNT(*) AS n FROM skills").fetchone()["n"]
    versions = conn.execute("SELECT COUNT(*) AS n FROM versions").fetchone()["n"]
    print(f"catalog: {count} skills / {versions} versions in {home}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
