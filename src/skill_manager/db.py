"""SQLite storage layer for Skill Manager (stdlib only)."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

DEFAULT_DIRS = (
    "registry",
    "store",
    "profiles",
    "manifests",
    "overrides",
    "quarantine",
    "benchmarks",
    "runtime",
    "adapters",
    "logs",
)

SCHEMA_VERSION = 2

# Columns added in schema v2 (curation: directions / keywords / recommendation / mcp).
SKILL_ANNOTATION_COLUMNS = {
    "directions_json": "TEXT NOT NULL DEFAULT '[]'",
    "keywords_json": "TEXT NOT NULL DEFAULT '[]'",
    "recommend_score": "INTEGER",
    "recommend_level": "TEXT",
    "recommend_reason": "TEXT",
    "mcp_json": "TEXT NOT NULL DEFAULT '[]'",
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS sources (
  id TEXT PRIMARY KEY,
  type TEXT NOT NULL DEFAULT 'local',
  url TEXT,
  ref TEXT,
  revision TEXT,
  license TEXT,
  trust TEXT NOT NULL DEFAULT 'unverified',
  synced_at TEXT,
  notes TEXT
);

CREATE TABLE IF NOT EXISTS skills (
  id TEXT PRIMARY KEY,
  original_name TEXT NOT NULL,
  namespace TEXT NOT NULL,
  description TEXT NOT NULL DEFAULT '',
  source_id TEXT,
  active_version_id INTEGER,
  tags_json TEXT NOT NULL DEFAULT '[]',
  phases_json TEXT NOT NULL DEFAULT '[]',
  aliases_json TEXT NOT NULL DEFAULT '[]',
  triggers_json TEXT NOT NULL DEFAULT '[]',
  directions_json TEXT NOT NULL DEFAULT '[]',
  keywords_json TEXT NOT NULL DEFAULT '[]',
  recommend_score INTEGER,
  recommend_level TEXT,
  recommend_reason TEXT,
  mcp_json TEXT NOT NULL DEFAULT '[]',
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS versions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  skill_id TEXT NOT NULL,
  revision TEXT NOT NULL,
  content_hash TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'imported',
  license TEXT,
  skill_path TEXT NOT NULL DEFAULT '',
  file_count INTEGER NOT NULL DEFAULT 0,
  total_bytes INTEGER NOT NULL DEFAULT 0,
  body_tokens INTEGER NOT NULL DEFAULT 0,
  security_json TEXT NOT NULL DEFAULT '[]',
  meta_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL,
  UNIQUE(skill_id, content_hash)
);

CREATE TABLE IF NOT EXISTS version_files (
  version_id INTEGER NOT NULL,
  rel_path TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  size INTEGER NOT NULL,
  is_binary INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (version_id, rel_path)
);

CREATE TABLE IF NOT EXISTS compat (
  skill_id TEXT PRIMARY KEY,
  version_id INTEGER,
  renderer_json TEXT NOT NULL DEFAULT '[]',
  platform_json TEXT NOT NULL DEFAULT '[]',
  requires_dom INTEGER,
  engines_json TEXT NOT NULL DEFAULT '[]',
  tools_json TEXT NOT NULL DEFAULT '[]',
  os_json TEXT NOT NULL DEFAULT '[]',
  verification TEXT NOT NULL DEFAULT 'unverified'
);

CREATE TABLE IF NOT EXISTS relations (
  skill_id TEXT NOT NULL,
  target_id TEXT NOT NULL,
  kind TEXT NOT NULL,
  note TEXT,
  PRIMARY KEY (skill_id, target_id, kind)
);

CREATE TABLE IF NOT EXISTS profiles (
  name TEXT PRIMARY KEY,
  description TEXT NOT NULL DEFAULT '',
  constraints_json TEXT NOT NULL DEFAULT '{}',
  budget_tokens INTEGER NOT NULL DEFAULT 12000,
  weights_json TEXT NOT NULL DEFAULT '{}',
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plans (
  name TEXT PRIMARY KEY,
  project TEXT,
  profile TEXT,
  stages_json TEXT NOT NULL,
  lock_json TEXT NOT NULL,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS runs (
  id TEXT PRIMARY KEY,
  project TEXT,
  task TEXT,
  phase TEXT,
  profile TEXT,
  task_kind TEXT,
  candidates_json TEXT,
  created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS activations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT,
  skill_id TEXT NOT NULL,
  version_id INTEGER,
  revision TEXT,
  phase TEXT,
  source TEXT,
  loaded_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evaluations (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT,
  status TEXT,
  metrics_json TEXT,
  evidence_json TEXT,
  created_at TEXT NOT NULL
);

CREATE VIRTUAL TABLE IF NOT EXISTS skill_fts USING fts5(
  skill_id UNINDEXED,
  tokens,
  tokenize='unicode61'
);
"""


def default_home() -> Path:
    env = os.environ.get("SKILLMAN_HOME")
    if env:
        return Path(env).expanduser().resolve()
    return (Path.home() / ".skillman").resolve()


def db_path(home: Path) -> Path:
    return Path(home) / "registry" / "skills.sqlite"


def migrate(conn: sqlite3.Connection) -> int:
    """Apply forward migrations in place. Returns the resulting user_version."""
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version < SCHEMA_VERSION:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(skills)")}
        for name, ddl in SKILL_ANNOTATION_COLUMNS.items():
            if name not in cols:
                conn.execute(f"ALTER TABLE skills ADD COLUMN {name} {ddl}")
        conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.commit()
        version = SCHEMA_VERSION
    return version


def init_workspace(home: Path) -> Path:
    home = Path(home).expanduser().resolve()
    for d in DEFAULT_DIRS:
        (home / d).mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path(home)))
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    migrate(conn)
    conn.commit()
    conn.close()
    return home


def connect(home: Path) -> sqlite3.Connection:
    path = db_path(home)
    if not path.exists():
        raise FileNotFoundError(
            f"No workspace at {home}. Run `skillman init` first (or check --home)."
        )
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    migrate(conn)
    return conn
