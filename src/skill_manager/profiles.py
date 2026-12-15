"""Project profiles and stage plans (lock files)."""
from __future__ import annotations

import json
from pathlib import Path

from .utils import now_iso

DEFAULT_WEIGHTS = {
    "lexical": 1.0,
    "phase": 0.15,
    "context": 0.15,
    "quality": 0.05,
    "cost": 0.03,
}

PRESETS = {
    "threejs-browser": {
        "description": "Three.js 浏览器 WebGL2 游戏开发",
        "constraints": {"engine": "threejs", "renderer": "webgl2", "platform": "browser"},
        "budget_tokens": 12000,
    },
    "threejs-douyin": {
        "description": "Three.js 抖音小游戏（WebGL2、无 DOM）",
        "constraints": {"engine": "threejs", "renderer": "webgl2", "platform": "douyin-minigame", "requires_dom": False},
        "budget_tokens": 8000,
    },
    "cocos-creator": {
        "description": "Cocos Creator 游戏/小游戏开发",
        "constraints": {"engine": "cocos-creator"},
        "budget_tokens": 10000,
    },
    "blender-assets": {
        "description": "Blender 资产制作与 GLB 导出",
        "constraints": {"engine": "blender"},
        "budget_tokens": 12000,
    },
}


def seed_defaults(conn) -> int:
    seeded = 0
    for name, preset in PRESETS.items():
        if conn.execute("SELECT 1 FROM profiles WHERE name=?", (name,)).fetchone():
            continue
        conn.execute(
            "INSERT INTO profiles(name, description, constraints_json, budget_tokens, weights_json, created_at) VALUES (?,?,?,?,?,?)",
            (name, preset["description"], json.dumps(preset["constraints"]), preset["budget_tokens"],
             json.dumps(DEFAULT_WEIGHTS), now_iso()),
        )
        seeded += 1
    conn.commit()
    return seeded


def get_profile(conn, name: str) -> dict | None:
    row = conn.execute("SELECT * FROM profiles WHERE name=?", (name,)).fetchone()
    if not row:
        return None
    return {
        "name": row["name"],
        "description": row["description"],
        "constraints": json.loads(row["constraints_json"]),
        "budget_tokens": row["budget_tokens"],
        "weights": {**DEFAULT_WEIGHTS, **json.loads(row["weights_json"] or "{}")},
        "created_at": row["created_at"],
    }


def list_profiles(conn) -> list[dict]:
    return [get_profile(conn, r["name"]) for r in conn.execute("SELECT name FROM profiles ORDER BY name")]


def upsert_profile(conn, name: str, description: str = "", constraints: dict | None = None,
                   budget_tokens: int = 12000, weights: dict | None = None) -> dict:
    conn.execute(
        """INSERT INTO profiles(name, description, constraints_json, budget_tokens, weights_json, created_at)
           VALUES (?,?,?,?,?,?)
           ON CONFLICT(name) DO UPDATE SET description=excluded.description,
             constraints_json=excluded.constraints_json, budget_tokens=excluded.budget_tokens,
             weights_json=excluded.weights_json""",
        (name, description, json.dumps(constraints or {}), int(budget_tokens),
         json.dumps({**DEFAULT_WEIGHTS, **(weights or {})}), now_iso()),
    )
    conn.commit()
    return get_profile(conn, name)


def delete_profile(conn, name: str) -> bool:
    cur = conn.execute("DELETE FROM profiles WHERE name=?", (name,))
    conn.commit()
    return cur.rowcount > 0


def create_plan(conn, home: Path, name: str, profile_name: str, stages: list[dict], project: str | None = None) -> dict:
    """Build a stage plan: search per need, then resolve/lock versions. Fails on unresolved needs."""
    from . import router  # local import to avoid circular dependency
    from .utils import envelope_error

    profile = get_profile(conn, profile_name)
    if not profile:
        return envelope_error("PROFILE_NOT_FOUND", f"unknown profile: {profile_name}")
    if not stages:
        return envelope_error("PLAN_EMPTY", "stages must not be empty")

    out_stages: list[dict] = []
    all_ids: list[str] = []
    unresolved: list[dict] = []
    for stage in stages:
        stage_id = str(stage.get("id") or f"stage-{len(out_stages) + 1}")
        needs_out: list[dict] = []
        for need in stage.get("needs") or []:
            result = router.search(conn, home, task=str(need), phase=stage_id, profile_name=profile_name, limit=3)
            cands = ((result.get("data") or {}).get("candidates") or []) if result.get("status") == "ok" else []
            if not cands:
                unresolved.append({"stage": stage_id, "need": need, "reason": "no_matching_skill"})
                needs_out.append({"need": need, "resolved": None})
                continue
            top = cands[0]
            all_ids.append(top["id"])
            needs_out.append({
                "need": need,
                "resolved": {
                    "id": top["id"],
                    "version_id": top["version_id"],
                    "revision": top["revision"],
                    "content_hash": top["content_hash"],
                    "status": top["status"],
                    "score": top["score"],
                    "reason": top["reason"],
                },
            })
        out_stages.append({"id": stage_id, "needs": needs_out})

    if unresolved:
        return envelope_error("PLAN_UNRESOLVED", "some needs have no qualified skill", {"unresolved": unresolved})

    resolved = router.resolve(conn, home, all_ids, profile_name=profile_name)
    if resolved.get("status") == "error":
        return resolved

    lock = {
        "name": name,
        "project": project,
        "profile": profile_name,
        "constraints": profile["constraints"],
        "budget_tokens": profile["budget_tokens"],
        "created_at": now_iso(),
        "stages": out_stages,
        "resolved": resolved["data"]["skills"],
        "total_estimated_tokens": resolved["data"]["total_estimated_tokens"],
    }
    manifest_dir = Path(home) / "manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = manifest_dir / f"{name}.json"
    tmp = manifest_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(lock, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(manifest_path)
    conn.execute(
        """INSERT INTO plans(name, project, profile, stages_json, lock_json, created_at)
           VALUES (?,?,?,?,?,?)
           ON CONFLICT(name) DO UPDATE SET project=excluded.project, profile=excluded.profile,
             stages_json=excluded.stages_json, lock_json=excluded.lock_json, created_at=excluded.created_at""",
        (name, project, profile_name, json.dumps(stages, ensure_ascii=False),
         json.dumps(lock, ensure_ascii=False), lock["created_at"]),
    )
    conn.commit()
    lock["manifest_path"] = str(manifest_path)
    return {"status": "ok", "data": lock, "warnings": [], "error_code": None}


def list_plans(conn) -> list[dict]:
    rows = conn.execute("SELECT name, project, profile, created_at FROM plans ORDER BY name").fetchall()
    return [dict(r) for r in rows]


def show_plan(conn, name: str) -> dict | None:
    row = conn.execute("SELECT * FROM plans WHERE name=?", (name,)).fetchone()
    if not row:
        return None
    return {
        "name": row["name"], "project": row["project"], "profile": row["profile"],
        "stages": json.loads(row["stages_json"]), "lock": json.loads(row["lock_json"]),
        "created_at": row["created_at"],
    }
