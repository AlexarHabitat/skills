"""Shared test helpers."""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from skill_manager import profiles, registry  # noqa: E402
from skill_manager.db import connect, init_workspace  # noqa: E402


def new_home() -> Path:
    tmp = Path(tempfile.mkdtemp(prefix="skillman-test-"))
    home = tmp / "home"
    init_workspace(home)
    conn = connect(home)
    profiles.seed_defaults(conn)
    conn.close()
    return home


def cleanup(home: Path) -> None:
    root = Path(home).parent
    shutil.rmtree(root, ignore_errors=True)


def import_samples(home: Path, namespace: str = "gamedev"):
    conn = connect(home)
    summary = registry.import_path(conn, home, ROOT / "samples" / "skills", namespace=namespace,
                                   source_url="samples", license_override="MIT")
    return conn, summary


def make_skill(root: Path, dirname: str, name: str, description: str, body: str = "# Skill\n\nDo the thing.\n",
               sidecar: dict | None = None, extra_files: dict[str, str] | None = None) -> Path:
    d = root / dirname
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\nlicense: MIT\n---\n\n{body}",
        encoding="utf-8",
    )
    if sidecar is not None:
        (d / "skill-manager.json").write_text(json.dumps(sidecar, ensure_ascii=False), encoding="utf-8")
    for rel, content in (extra_files or {}).items():
        p = d / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    return d
