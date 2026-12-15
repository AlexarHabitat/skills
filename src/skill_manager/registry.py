"""Registry: import, immutable store, version lifecycle, rollback, doctor."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from . import parser as skill_parser
from . import profiles as profiles_mod
from .db import DEFAULT_DIRS, connect, init_workspace
from .textsearch import build_index_tokens

VALID_STATUSES = ("discovered", "imported", "reviewed", "tested", "stable", "deprecated", "quarantined")
MAX_FILES = 2000
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 30 * 1024 * 1024
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".mypy_cache", ".pytest_cache"}


def now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def detect_license(root: Path) -> str | None:
    for name in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING", "COPYING.md"):
        p = root / name
        if p.is_file():
            try:
                text = p.read_text(encoding="utf-8", errors="replace")[:4000].upper()
            except OSError:
                continue
            if "MIT LICENSE" in text or "PERMISSION IS HEREBY GRANTED, FREE OF CHARGE" in text:
                return "MIT"
            if "APACHE LICENSE" in text and "VERSION 2.0" in text:
                return "Apache-2.0"
            if "BSD" in text and "REDISTRIBUTION" in text:
                return "BSD"
            if "GNU GENERAL PUBLIC LICENSE" in text:
                return "GPL"
            if "MOZILLA PUBLIC LICENSE" in text:
                return "MPL-2.0"
            if "ISC" in text[:400]:
                return "ISC"
            return "UNKNOWN"
    return None


def git_head(path: Path) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        if out.returncode == 0 and re.fullmatch(r"[0-9a-f]{40}", out.stdout.strip()):
            return out.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_binary(data: bytes) -> bool:
    if b"\x00" in data[:1024]:
        return True
    try:
        data.decode("utf-8")
        return False
    except UnicodeDecodeError:
        return True


def iter_skill_dirs(root: Path) -> list[Path]:
    root = Path(root)
    found: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not (Path(dirpath) / d).is_symlink())
        if "SKILL.md" in filenames:
            found.append(Path(dirpath))
    return found


def scan_path(root: Path) -> list[dict]:
    root = Path(root).resolve()
    results = []
    for d in iter_skill_dirs(root):
        md = d / "SKILL.md"
        if md.is_symlink():
            try:
                md.resolve().relative_to(root)
            except ValueError:
                results.append({"path": str(d.relative_to(root)), "error": "SKILL.md is external symlink"})
                continue
        try:
            parsed = skill_parser.parse_skill_dir(d)
            results.append({
                "path": d.relative_to(root).as_posix(),
                "name": parsed["name"],
                "description": parsed["description"][:160],
                "warnings": parsed["warnings"],
            })
        except Exception as exc:  # noqa: BLE001
            results.append({"path": str(d.relative_to(root)), "error": str(exc)})
    return results


def _collect_files(skill_dir: Path) -> tuple[list[dict], str]:
    skill_dir = skill_dir.resolve()
    files: list[dict] = []
    total = 0
    for dirpath, dirnames, filenames in os.walk(skill_dir, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d != ".git")
        for fname in sorted(filenames):
            p = Path(dirpath) / fname
            rel = p.relative_to(skill_dir).as_posix()
            if p.is_symlink():
                raise ValueError(f"symlink not allowed in skill: {rel}")
            size = p.stat().st_size
            if size > MAX_FILE_BYTES:
                raise ValueError(f"file too large: {rel} ({size} bytes)")
            data = p.read_bytes()
            total += size
            if len(files) >= MAX_FILES or total > MAX_TOTAL_BYTES:
                raise ValueError("skill exceeds file count/size limit")
            files.append({
                "rel_path": rel,
                "sha256": _sha256_bytes(data),
                "size": size,
                "is_binary": 1 if _is_binary(data) else 0,
                "_data": data,
            })
    if not any(f["rel_path"] == "SKILL.md" for f in files):
        raise ValueError("SKILL.md missing")
    h = hashlib.sha256()
    for f in files:
        h.update(f["rel_path"].encode("utf-8"))
        h.update(b"\0")
        h.update(f["sha256"].encode("ascii"))
        h.update(b"\n")
    return files, h.hexdigest()


def _store_path(home: Path, source_id: str, revision: str, skill_path: str) -> Path:
    return Path(home) / "store" / source_id / revision / skill_path


def _copy_files(files: list[dict], dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for f in files:
        target = dest / f["rel_path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if _sha256_bytes(target.read_bytes()) == f["sha256"]:
                continue
            raise ValueError(f"store collision: {target} exists with different content")
        target.write_bytes(f["_data"])


def skill_dir_for_version(conn, home: Path, skill_id: str, version_row) -> Path:
    skill_row = conn.execute("SELECT source_id FROM skills WHERE id=?", (skill_id,)).fetchone()
    if skill_row is None:
        raise ValueError(f"unknown skill {skill_id}")
    return _store_path(home, skill_row["source_id"] or "local", version_row["revision"], version_row["skill_path"])


def _fts_tokens_from_store(home: Path, conn, skill_id: str, version_row) -> str:
    try:
        sdir = skill_dir_for_version(conn, home, skill_id, version_row)
        parsed = skill_parser.parse_skill_dir(sdir)
    except Exception:  # noqa: BLE001
        return ""
    row = conn.execute("SELECT original_name, description, tags_json, aliases_json, triggers_json, phases_json FROM skills WHERE id=?", (skill_id,)).fetchone()
    fields = [
        row["original_name"] if row else skill_id,
        row["description"] if row else "",
        " ".join(json.loads(row["tags_json"])) if row else "",
        " ".join(json.loads(row["aliases_json"])) if row else "",
        " ".join(json.loads(row["triggers_json"])) if row else "",
        " ".join(json.loads(row["phases_json"])) if row else "",
    ]
    return build_index_tokens(fields, parsed["body"])


def rebuild_fts_for_skill(conn, home: Path, skill_id: str) -> None:
    row = conn.execute("SELECT active_version_id FROM skills WHERE id=?", (skill_id,)).fetchone()
    conn.execute("DELETE FROM skill_fts WHERE skill_id=?", (skill_id,))
    if not row or row["active_version_id"] is None:
        return
    ver = conn.execute("SELECT * FROM versions WHERE id=?", (row["active_version_id"],)).fetchone()
    if not ver:
        return
    tokens = _fts_tokens_from_store(home, conn, skill_id, ver)
    if tokens:
        conn.execute("INSERT INTO skill_fts(skill_id, tokens) VALUES (?, ?)", (skill_id, tokens))


def rebuild_all_fts(conn, home: Path) -> int:
    conn.execute("DELETE FROM skill_fts")
    ids = [r["id"] for r in conn.execute("SELECT id FROM skills ORDER BY id")]
    for sid in ids:
        rebuild_fts_for_skill(conn, home, sid)
    return len(ids)


def _sync_active_compat(conn, skill_id: str, version_id: int) -> None:
    ver = conn.execute("SELECT meta_json FROM versions WHERE id=?", (version_id,)).fetchone()
    if not ver:
        return
    meta = json.loads(ver["meta_json"] or "{}")
    compat = meta.get("compat") or {}
    conn.execute(
        """INSERT INTO compat(skill_id, version_id, renderer_json, platform_json, requires_dom,
                              engines_json, tools_json, os_json, verification)
           VALUES (?,?,?,?,?,?,?,?,?)
           ON CONFLICT(skill_id) DO UPDATE SET
             version_id=excluded.version_id, renderer_json=excluded.renderer_json,
             platform_json=excluded.platform_json, requires_dom=excluded.requires_dom,
             engines_json=excluded.engines_json, tools_json=excluded.tools_json,
             os_json=excluded.os_json, verification=excluded.verification""",
        (
            skill_id, version_id,
            json.dumps(compat.get("renderer", [])),
            json.dumps(compat.get("platform", [])),
            None if compat.get("requires_dom") is None else (1 if compat.get("requires_dom") else 0),
            json.dumps(compat.get("engines", [])),
            json.dumps(compat.get("tools", [])),
            json.dumps(compat.get("os", [])),
            compat.get("verification", "unverified"),
        ),
    )


def _resolve_relation_target(conn, namespace: str, target: str) -> str:
    target = target.strip()
    if conn.execute("SELECT 1 FROM skills WHERE id=?", (target,)).fetchone():
        return target
    candidate = f"{namespace}.{skill_parser.slugify(target)}"
    if conn.execute("SELECT 1 FROM skills WHERE id=?", (candidate,)).fetchone():
        return candidate
    rows = conn.execute("SELECT id FROM skills WHERE original_name=? AND id LIKE ?", (target, f"{namespace}.%")).fetchall()
    if len(rows) == 1:
        return rows[0]["id"]
    return candidate


def _upsert_source(conn, source_id: str, src_type: str, url: str, revision: str | None, license_name: str | None) -> None:
    existing = conn.execute("SELECT id FROM sources WHERE id=?", (source_id,)).fetchone()
    if existing:
        conn.execute(
            """UPDATE sources SET type=?, url=?, revision=?, license=COALESCE(?, license), synced_at=? WHERE id=?""",
            (src_type, url, revision, license_name, now_iso(), source_id),
        )
    else:
        conn.execute(
            """INSERT INTO sources(id, type, url, ref, revision, license, trust, synced_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (source_id, src_type, url, None, revision, license_name, "unverified", now_iso()),
        )


def _level_for(score: int | None) -> str | None:
    if score is None:
        return None
    if score >= 90:
        return "S"
    if score >= 80:
        return "A"
    if score >= 70:
        return "B"
    return "C"


def _normalize_annotation(ann: dict | None) -> dict | None:
    if not ann:
        return None
    rec = ann.get("recommendation") if isinstance(ann.get("recommendation"), dict) else {}
    score_raw = ann.get("score", ann.get("recommend_score", rec.get("score")))
    try:
        score = int(score_raw) if score_raw is not None and str(score_raw).strip() != "" else None
    except (TypeError, ValueError):
        score = None
    level = ann.get("level", ann.get("recommend_level", rec.get("level"))) or _level_for(score)
    reason = ann.get("reason", ann.get("recommend_reason", rec.get("reason")))
    directions = []
    for d in ann.get("directions") or []:
        d = str(d).strip().lower()
        if d and d not in directions:
            directions.append(d)
    keywords = []
    for k in ann.get("keywords") or []:
        k = str(k).strip()
        if k and k not in keywords:
            keywords.append(k)
    mcp = []
    for m in ann.get("mcp") or []:
        m = str(m).strip().lower()
        if m and m not in mcp:
            mcp.append(m)
    return {
        "directions": directions,
        "keywords": keywords,
        "score": score,
        "level": str(level) if level else None,
        "reason": str(reason) if reason else None,
        "mcp": mcp,
    }


def _merge_annotation(parsed: dict, ann: dict | None) -> dict | None:
    base = {
        "directions": [str(d).lower() for d in parsed.get("directions", [])],
        "keywords": list(parsed.get("keywords", [])),
        "score": parsed.get("recommend_score"),
        "level": parsed.get("recommend_level"),
        "reason": parsed.get("recommend_reason"),
        "mcp": [str(m).lower() for m in parsed.get("mcp", [])],
    }
    norm = _normalize_annotation(ann)
    if norm is None:
        return base if any(base.values()) else None
    merged = dict(base)
    for key in ("directions", "keywords", "mcp"):
        if norm.get(key):
            merged[key] = norm[key]
    for key in ("score", "level", "reason"):
        if norm.get(key) is not None:
            merged[key] = norm[key]
    if merged.get("level") is None:
        merged["level"] = _level_for(merged.get("score"))
    return merged


def _write_annotation(conn, skill_id: str, ann: dict) -> None:
    conn.execute(
        """UPDATE skills SET directions_json=?, keywords_json=?, recommend_score=?, recommend_level=?,
               recommend_reason=?, mcp_json=?, updated_at=? WHERE id=?""",
        (
            json.dumps(ann.get("directions", []), ensure_ascii=False),
            json.dumps(ann.get("keywords", []), ensure_ascii=False),
            ann.get("score"),
            ann.get("level"),
            ann.get("reason"),
            json.dumps(ann.get("mcp", []), ensure_ascii=False),
            now_iso(),
            skill_id,
        ),
    )


def apply_annotations(conn, annotations: dict) -> dict:
    """Apply curation annotations (directions/keywords/score/reason/mcp) to existing skills."""
    updated: list[str] = []
    missing: list[str] = []
    for skill_id, raw in (annotations or {}).items():
        if not conn.execute("SELECT 1 FROM skills WHERE id=?", (skill_id,)).fetchone():
            missing.append(skill_id)
            continue
        ann = _normalize_annotation(raw)
        if not ann:
            continue
        if ann.get("level") is None:
            ann["level"] = _level_for(ann.get("score"))
        _write_annotation(conn, skill_id, ann)
        updated.append(skill_id)
    conn.commit()
    return {"updated": len(updated), "updated_ids": updated, "missing": missing}


def import_path(
    conn,
    home: Path,
    src_dir: Path,
    namespace: str | None = None,
    source_url: str | None = None,
    source_type: str | None = None,
    license_override: str | None = None,
    status: str = "imported",
    annotations: dict | None = None,
    revision_override: str | None = None,
) -> dict:
    home = Path(home).expanduser().resolve()
    src_dir = Path(src_dir).expanduser().resolve()
    if not src_dir.is_dir():
        raise FileNotFoundError(f"not a directory: {src_dir}")
    if status not in VALID_STATUSES:
        raise ValueError(f"invalid status: {status}")
    namespace = skill_parser.slugify(namespace or src_dir.name)
    source_id = namespace
    if revision_override:
        revision = revision_override
        src_type = source_type or "git"
    else:
        if source_type == "git" or (src_dir / ".git").exists():
            revision = git_head(src_dir)
        else:
            revision = None
        src_type = source_type or ("git" if revision else "local")
    detected_license = license_override or detect_license(src_dir)
    if revision is None:
        revision = "local"
    _upsert_source(conn, source_id, src_type, source_url or str(src_dir), revision, detected_license)

    summary = {"namespace": namespace, "source": source_url or str(src_dir), "revision": revision,
               "license": detected_license, "imported": 0, "updated": 0, "unchanged": 0,
               "quarantined": 0, "failed": 0, "skills": []}

    for skill_dir in iter_skill_dirs(src_dir):
        rel_path = skill_dir.relative_to(src_dir).as_posix()
        try:
            parsed = skill_parser.parse_skill_dir(skill_dir)
            files, content_hash = _collect_files(skill_dir)
        except Exception as exc:  # noqa: BLE001
            summary["failed"] += 1
            summary["skills"].append({"path": rel_path, "result": "failed", "error": str(exc)})
            continue

        seq_no = len([v for v in summary["skills"] if v.get("result") in ("imported", "updated", "unchanged")])
        skill_id = f"{namespace}.{parsed['slug']}"
        existing = conn.execute("SELECT * FROM skills WHERE id=?", (skill_id,)).fetchone()
        result = "imported"
        if existing:
            same_hash = conn.execute(
                "SELECT id, status, revision FROM versions WHERE skill_id=? AND content_hash=?",
                (skill_id, content_hash),
            ).fetchone()
            if same_hash:
                result = "unchanged"
            else:
                active = conn.execute("SELECT * FROM versions WHERE id=?", (existing["active_version_id"],)).fetchone() if existing["active_version_id"] else None
                if active and active["skill_path"] == rel_path:
                    result = "updated"
                else:
                    # same namespace+name, different path/content -> disambiguate
                    new_id = f"{skill_id}-{content_hash[:4]}"
                    summary["skills"].append({"id": skill_id, "path": rel_path, "warning": f"name collision, imported as {new_id}"})
                    skill_id = new_id
                    existing = conn.execute("SELECT * FROM skills WHERE id=?", (skill_id,)).fetchone()
                    if existing:
                        same2 = conn.execute("SELECT id FROM versions WHERE skill_id=? AND content_hash=?", (skill_id, content_hash)).fetchone()
                        if same2:
                            result = "unchanged"
        ann = _merge_annotation(parsed, (annotations or {}).get(skill_id))
        if result == "unchanged":
            if ann:
                _write_annotation(conn, skill_id, ann)
            summary["unchanged"] += 1
            summary["skills"].append({"id": skill_id, "path": rel_path, "result": "unchanged", "content_hash": content_hash})
            continue

        version_status = status
        sec = parsed["security"]
        if any(f["severity"] == "high" for f in sec):
            version_status = "quarantined"
            summary["quarantined"] += 1
        elif status == "imported" and version_status == "imported":
            pass

        version_revision = revision if src_type == "git" else f"local-{content_hash[:12]}"
        dest = _store_path(home, source_id, version_revision, rel_path)
        try:
            _copy_files(files, dest)
        except Exception as exc:  # noqa: BLE001
            summary["failed"] += 1
            summary["skills"].append({"id": skill_id, "path": rel_path, "result": "failed", "error": str(exc)})
            continue

        created = now_iso()
        meta = {
            "compat": parsed["compat"],
            "raw_metadata": parsed["raw_meta"],
            "warnings": parsed["warnings"],
            "relations": parsed["relations"],
            "name_dir_mismatch": parsed["name"] != skill_dir.name,
        }
        cur = conn.execute(
            """INSERT INTO versions(skill_id, revision, content_hash, status, license, skill_path,
                                    file_count, total_bytes, body_tokens, security_json, meta_json, created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                skill_id, version_revision, content_hash, version_status,
                parsed["license"] or detected_license, rel_path,
                len(files), sum(f["size"] for f in files), parsed["body_tokens"],
                json.dumps(sec), json.dumps(meta, ensure_ascii=False), created,
            ),
        )
        version_id = cur.lastrowid
        for f in files:
            conn.execute(
                "INSERT OR REPLACE INTO version_files(version_id, rel_path, sha256, size, is_binary) VALUES (?,?,?,?,?)",
                (version_id, f["rel_path"], f["sha256"], f["size"], f["is_binary"]),
            )
        if existing:
            conn.execute(
                """UPDATE skills SET description=?, active_version_id=?, tags_json=?, phases_json=?,
                       aliases_json=?, triggers_json=?, updated_at=? WHERE id=?""",
                (
                    parsed["description"], version_id, json.dumps(parsed["tags"]),
                    json.dumps(parsed["phases"]), json.dumps(parsed["aliases"]),
                    json.dumps(parsed["triggers"]), created, skill_id,
                ),
            )
        else:
            conn.execute(
                """INSERT INTO skills(id, original_name, namespace, description, source_id, active_version_id,
                                      tags_json, phases_json, aliases_json, triggers_json, created_at, updated_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    skill_id, parsed["name"], namespace, parsed["description"], source_id, version_id,
                    json.dumps(parsed["tags"]), json.dumps(parsed["phases"]),
                    json.dumps(parsed["aliases"]), json.dumps(parsed["triggers"]), created, created,
                ),
            )
        if ann:
            _write_annotation(conn, skill_id, ann)
        for rel in parsed["relations"]:
            target = _resolve_relation_target(conn, namespace, rel["target"])
            conn.execute(
                "INSERT OR REPLACE INTO relations(skill_id, target_id, kind, note) VALUES (?,?,?,?)",
                (skill_id, target, rel["kind"], None),
            )
        _sync_active_compat(conn, skill_id, version_id)
        rebuild_fts_for_skill(conn, home, skill_id)

        if result == "updated":
            summary["updated"] += 1
        else:
            summary["imported"] += 1
        if version_status == "quarantined" and result != "updated":
            pass
        summary["skills"].append({
            "id": skill_id, "path": rel_path, "result": result, "version_id": version_id,
            "revision": version_revision, "content_hash": content_hash, "status": version_status,
            "warnings": parsed["warnings"] + ([f"security:{f['rule']}" for f in sec if f["severity"] == "high"]),
        })
    conn.commit()
    return summary


def import_source(conn, home: Path, source: str, namespace: str | None = None, ref: str | None = None,
                  license_override: str | None = None, status: str = "imported",
                  annotations: dict | None = None) -> dict:
    """Import from a local path or a Git URL (shallow clone into a temp dir)."""
    from .utils import is_git_url  # local import to avoid cycles
    if not is_git_url(source):
        return import_path(conn, home, Path(source), namespace=namespace, source_url=str(Path(source).resolve()),
                           license_override=license_override, status=status, annotations=annotations)
    tmp = Path(tempfile.mkdtemp(prefix="skillman-git-"))
    try:
        cmd = ["git", "clone", "--depth", "1", "-q"]
        if ref:
            cmd += ["--branch", ref]
        cmd += [source, str(tmp / "repo")]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180, check=False)
        if proc.returncode != 0:
            raise RuntimeError(f"git clone failed: {proc.stderr.strip() or proc.stdout.strip()}")
        ns = namespace or skill_parser.slugify(re.sub(r"\.git$", "", source.rstrip("/").split("/")[-1]))
        return import_path(conn, home, tmp / "repo", namespace=ns, source_url=source, source_type="git",
                           license_override=license_override, status=status, annotations=annotations)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def review_skill(conn, skill_id: str, status: str) -> dict:
    if status not in VALID_STATUSES:
        raise ValueError(f"invalid status: {status}")
    row = conn.execute("SELECT active_version_id FROM skills WHERE id=?", (skill_id,)).fetchone()
    if not row:
        raise KeyError(f"unknown skill: {skill_id}")
    conn.execute("UPDATE versions SET status=? WHERE id=?", (status, row["active_version_id"]))
    conn.execute("UPDATE skills SET updated_at=? WHERE id=?", (now_iso(), skill_id))
    conn.commit()
    return {"id": skill_id, "version_id": row["active_version_id"], "status": status}


def rollback(conn, home: Path, skill_id: str, to_version_id: int | None = None) -> dict:
    skill = conn.execute("SELECT * FROM skills WHERE id=?", (skill_id,)).fetchone()
    if not skill:
        raise KeyError(f"unknown skill: {skill_id}")
    versions = conn.execute("SELECT * FROM versions WHERE skill_id=? ORDER BY id", (skill_id,)).fetchall()
    if len(versions) < 2:
        raise ValueError("ROLLBACK_NO_PREVIOUS: skill has only one version")
    active_id = skill["active_version_id"]
    if to_version_id is None:
        candidates = [v for v in versions if v["id"] < active_id]
        if not candidates:
            raise ValueError("ROLLBACK_NO_PREVIOUS: active version is the oldest")
        target = candidates[-1]
    else:
        target = next((v for v in versions if v["id"] == to_version_id), None)
        if target is None:
            raise ValueError(f"unknown version id {to_version_id} for {skill_id}")
    conn.execute("UPDATE skills SET active_version_id=?, updated_at=? WHERE id=?", (target["id"], now_iso(), skill_id))
    _sync_active_compat(conn, skill_id, target["id"])
    rebuild_fts_for_skill(conn, home, skill_id)
    conn.commit()
    return {"id": skill_id, "from_version_id": active_id, "to_version_id": target["id"],
            "revision": target["revision"], "content_hash": target["content_hash"], "status": target["status"]}


def list_versions(conn, skill_id: str) -> list[dict]:
    rows = conn.execute(
        "SELECT id, revision, content_hash, status, created_at, body_tokens, file_count FROM versions WHERE skill_id=? ORDER BY id",
        (skill_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def check_updates(conn, home: Path, namespace: str | None = None) -> list[dict]:
    rows = conn.execute("SELECT * FROM sources ORDER BY id").fetchall()
    results: list[dict] = []
    for src in rows:
        if namespace and src["id"] != namespace:
            continue
        item = {"source": src["id"], "type": src["type"], "url": src["url"], "current_revision": src["revision"]}
        if src["type"] == "git" and src["url"] and re.match(r"^(https?://|git@|ssh://|file://)", src["url"]):
            try:
                out = subprocess.run(["git", "ls-remote", src["url"], "HEAD"], capture_output=True, text=True, timeout=15, check=False)
                remote = out.stdout.split()[0] if out.returncode == 0 and out.stdout.strip() else None
                item["remote_revision"] = remote
                item["update_available"] = bool(remote and src["revision"] and remote != src["revision"])
                if out.returncode != 0:
                    item["error"] = out.stderr.strip()[:200]
            except (OSError, subprocess.SubprocessError) as exc:
                item["error"] = str(exc)
                item["update_available"] = None
        elif src["type"] == "local" and src["url"] and Path(src["url"]).is_dir():
            root = Path(src["url"])
            changed: list[str] = []
            for d in iter_skill_dirs(root):
                try:
                    parsed = skill_parser.parse_skill_dir(d)
                    _files, h = _collect_files(d)
                except Exception:  # noqa: BLE001
                    continue
                sid = f"{src['id']}.{parsed['slug']}"
                ver = conn.execute("SELECT content_hash FROM versions WHERE skill_id=? AND content_hash=?", (sid, h)).fetchone()
                if not ver:
                    changed.append(sid)
            item["pending_skills"] = changed
            item["update_available"] = bool(changed)
        else:
            item["update_available"] = None
            item["note"] = "source not inspectable offline"
        results.append(item)
    return results


def update_source(conn, home: Path, namespace: str, ref: str | None = None) -> dict:
    src = conn.execute("SELECT * FROM sources WHERE id=?", (namespace,)).fetchone()
    if not src:
        raise KeyError(f"unknown source: {namespace}")
    if not src["url"]:
        raise ValueError(f"source {namespace} has no url")
    return import_source(conn, home, src["url"], namespace=namespace, ref=ref)


def doctor(conn, home: Path) -> dict:
    home = Path(home)
    checks: list[dict] = []
    for d in DEFAULT_DIRS:
        checks.append({"check": f"dir:{d}", "ok": (home / d).is_dir(), "detail": str(home / d)})
    skills = conn.execute("SELECT COUNT(*) AS n FROM skills").fetchone()["n"]
    versions = conn.execute("SELECT COUNT(*) AS n FROM versions").fetchone()["n"]
    fts = conn.execute("SELECT COUNT(*) AS n FROM skill_fts").fetchone()["n"]
    checks.append({"check": "skills>0", "ok": skills > 0, "detail": f"{skills} skills / {versions} versions"})
    checks.append({"check": "fts_count==skills", "ok": fts == skills, "detail": f"fts={fts}, skills={skills}"})
    profiles = conn.execute("SELECT COUNT(*) AS n FROM profiles").fetchone()["n"]
    checks.append({"check": "profiles_seeded", "ok": profiles >= 4, "detail": f"{profiles} profiles"})
    from .db import SCHEMA_VERSION
    uv = conn.execute("PRAGMA user_version").fetchone()[0]
    checks.append({"check": "schema_version", "ok": 0 < uv <= SCHEMA_VERSION, "detail": f"user_version={uv} (expected {SCHEMA_VERSION})"})
    missing_store = 0
    bad_hash = 0
    for row in conn.execute(
        """SELECT v.id, v.skill_path, v.revision, s.source_id, s.id AS skill_id, s.active_version_id
           FROM versions v JOIN skills s ON s.id = v.skill_id"""
    ):
        sdir = _store_path(home, row["source_id"] or "local", row["revision"], row["skill_path"])
        if not (sdir / "SKILL.md").is_file():
            missing_store += 1
    checks.append({"check": "store_files_present", "ok": missing_store == 0, "detail": f"missing={missing_store}"})
    for s in conn.execute("SELECT id, active_version_id FROM skills WHERE active_version_id IS NOT NULL"):
        ver = conn.execute("SELECT * FROM versions WHERE id=?", (s["active_version_id"],)).fetchone()
        if not ver:
            bad_hash += 1
            continue
        sdir = skill_dir_for_version(conn, home, s["id"], ver)
        try:
            files, h = _collect_files(sdir)
            if h != ver["content_hash"]:
                bad_hash += 1
        except Exception:  # noqa: BLE001
            bad_hash += 1
    checks.append({"check": "active_hashes_match", "ok": bad_hash == 0, "detail": f"mismatch={bad_hash}"})
    return {"home": str(home), "ok": all(c["ok"] for c in checks), "checks": checks}


def init(home: Path) -> dict:
    home = init_workspace(home)
    conn = connect(home)
    try:
        seeded = profiles_mod.seed_defaults(conn)
    finally:
        conn.close()
    return {"home": str(home), "profiles_seeded": seeded}
