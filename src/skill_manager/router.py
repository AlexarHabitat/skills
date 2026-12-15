"""Router: search, constraint filtering, explainable ranking, resolve, load."""
from __future__ import annotations

import json
from pathlib import Path, PurePosixPath

from . import parser as skill_parser
from . import profiles as profiles_mod
from .registry import MAX_FILE_BYTES, skill_dir_for_version, _collect_files
from .textsearch import build_index_tokens, expand_tokens, fts_match_expr, raw_tokens, token_set
from .utils import envelope_error, envelope_ok

MAX_REFERENCE_BYTES = 64 * 1024
# Below this weighted match score a hit is treated as noise (keeps "no match" semantics honest).
MIN_RELEVANCE_SCORE = 0.06


def _skill_record(conn, skill_id: str) -> dict | None:
    skill = conn.execute("SELECT * FROM skills WHERE id=?", (skill_id,)).fetchone()
    if not skill:
        return None
    ver = None
    if skill["active_version_id"]:
        ver = conn.execute("SELECT * FROM versions WHERE id=?", (skill["active_version_id"],)).fetchone()
    compat = conn.execute("SELECT * FROM compat WHERE skill_id=?", (skill_id,)).fetchone()
    rels = conn.execute("SELECT kind, target_id, note FROM relations WHERE skill_id=?", (skill_id,)).fetchall()
    return {
        "skill": skill,
        "version": ver,
        "compat": compat,
        "relations": [dict(r) for r in rels],
    }


def _compat_dict(compat_row) -> dict:
    if not compat_row:
        return {"renderer": [], "platform": [], "requires_dom": None, "engines": [], "tools": [], "os": [], "verification": "unverified"}
    return {
        "renderer": json.loads(compat_row["renderer_json"] or "[]"),
        "platform": json.loads(compat_row["platform_json"] or "[]"),
        "requires_dom": None if compat_row["requires_dom"] is None else bool(compat_row["requires_dom"]),
        "engines": json.loads(compat_row["engines_json"] or "[]"),
        "tools": json.loads(compat_row["tools_json"] or "[]"),
        "os": json.loads(compat_row["os_json"] or "[]"),
        "verification": compat_row["verification"] or "unverified",
    }


def _constraint_check(compat: dict, constraints: dict) -> tuple[str, list[str]]:
    """Return (status, reasons). status in ok | incompatible | needs_verification."""
    if not constraints:
        return "ok", []
    reasons: list[str] = []
    unknown = False
    bad = False
    for raw_key, raw_val in constraints.items():
        key = raw_key.lower()
        if raw_val is None:
            continue
        if key in ("engine", "engines"):
            required = raw_val if isinstance(raw_val, list) else [raw_val]
            values = [str(v).lower() for v in compat["engines"]]
            if not values:
                unknown = True
                reasons.append("needs_verification: engine")
            else:
                for req in required:
                    if str(req).lower() not in values:
                        bad = True
                        reasons.append(f"incompatible: engine {values} != {req}")
        elif key in ("renderer", "renderers"):
            required = raw_val if isinstance(raw_val, list) else [raw_val]
            values = [str(v).lower() for v in compat["renderer"]]
            if not values:
                unknown = True
                reasons.append("needs_verification: renderer")
            else:
                for req in required:
                    if str(req).lower() not in values:
                        bad = True
                        reasons.append(f"incompatible: renderer {values} != {req}")
        elif key == "platform":
            required = raw_val if isinstance(raw_val, list) else [raw_val]
            values = [str(v).lower() for v in compat["platform"]]
            if not values:
                unknown = True
                reasons.append("needs_verification: platform")
            else:
                for req in required:
                    if str(req).lower() not in values:
                        bad = True
                        reasons.append(f"incompatible: platform {values} != {req}")
        elif key == "requires_dom":
            required = bool(raw_val)
            actual = compat["requires_dom"]
            if actual is None:
                unknown = True
                reasons.append("needs_verification: requires_dom")
            elif bool(actual) != required:
                bad = True
                reasons.append(f"incompatible: requires_dom={bool(actual)} != required {required}")
        elif key in ("os", "tools"):
            required = raw_val if isinstance(raw_val, list) else [raw_val]
            values = [str(v).lower() for v in compat.get(key, [])]
            if not values:
                unknown = True
                reasons.append(f"needs_verification: {key}")
            else:
                for req in required:
                    if str(req).lower() not in values:
                        bad = True
                        reasons.append(f"incompatible: {key} {values} != {req}")
        else:
            reasons.append(f"ignored_constraint: {raw_key}")
    if bad:
        return "incompatible", reasons
    if unknown:
        return "needs_verification", reasons
    return "ok", reasons


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


_BODY_CACHE: dict[tuple[str, int], set[str]] = {}


def _body_token_set(conn, home: Path, skill_id: str, version_row) -> set[str]:
    if not version_row:
        return set()
    key = (skill_id, version_row["id"])
    cached = _BODY_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        sdir = skill_dir_for_version(conn, home, skill_id, version_row)
        md = sdir / "SKILL.md"
        text = md.read_text(encoding="utf-8", errors="replace")
        _meta, body, _had = skill_parser.parse_frontmatter(text)
        tokens = token_set(body[:6000])
    except Exception:  # noqa: BLE001
        tokens = set()
    if len(_BODY_CACHE) >= 4000:
        _BODY_CACHE.clear()
    _BODY_CACHE[key] = tokens
    return tokens


def _annotation_filter(skill, direction: str | None, min_score: int | None, keyword: str | None):
    reasons: list[str] = []
    if direction:
        dirs = [str(d).lower() for d in json.loads(skill["directions_json"] or "[]")]
        if direction.strip().lower() not in dirs:
            reasons.append(f"direction_filter: not in {direction}")
    if min_score is not None:
        sc = skill["recommend_score"]
        if sc is None or sc < int(min_score):
            reasons.append(f"min_score_filter: {sc} < {min_score}")
    if keyword:
        kw = keyword.strip().lower()
        blob = " ".join(
            json.loads(skill["keywords_json"] or "[]")
            + json.loads(skill["directions_json"] or "[]")
            + json.loads(skill["tags_json"] or "[]")
        ).lower() + " " + (skill["original_name"] or "").lower() + " " + (skill["description"] or "").lower()
        if kw not in blob:
            reasons.append(f"keyword_filter: {keyword}")
    return (len(reasons) == 0), reasons


def search(conn, home: Path, task: str, phase: str | None = None, profile_name: str | None = None,
           constraints: dict | None = None, limit: int = 5, allow_unverified: bool = False,
           direction: str | None = None, min_score: int | None = None, keyword: str | None = None,
           sort: str = "relevance") -> dict:
    home = Path(home)
    limit = max(1, min(int(limit or 5), 20))
    profile = profiles_mod.get_profile(conn, profile_name) if profile_name else None
    if profile_name and not profile:
        return envelope_error("PROFILE_NOT_FOUND", f"unknown profile: {profile_name}")
    weights = profile["weights"] if profile else dict(profiles_mod.DEFAULT_WEIGHTS)
    budget = profile["budget_tokens"] if profile else 12000
    merged_constraints: dict = {}
    if profile:
        merged_constraints.update(profile["constraints"])
    if constraints:
        # explicit constraints override the profile's per-key values
        for k, v in constraints.items():
            if k.lower() in ("engine", "renderer", "platform", "requires_dom", "os", "tools"):
                # remove the profile alias of the same family
                for alias in (k, k + "s") if k.lower() in ("engine", "renderer") else (k,):
                    merged_constraints.pop(alias, None)
            merged_constraints[k] = v

    raw_q = raw_tokens(task or "")
    if not raw_q:
        return envelope_ok({"candidates": [], "alternatives": [], "excluded": [], "total_matched": 0,
                            "query_tokens": [], "constraints": merged_constraints, "profile": profile_name},
                           warnings=["EMPTY_QUERY"] if not (task or "").strip() else ["NO_QUERY_TOKENS"])
    q_expanded = expand_tokens(raw_q)
    qset_index = set(q_expanded)

    try:
        rows = conn.execute(
            "SELECT skill_id FROM skill_fts WHERE tokens MATCH ? ORDER BY bm25(skill_fts) LIMIT 400",
            (fts_match_expr(q_expanded),),
        ).fetchall()
    except Exception as exc:  # noqa: BLE001
        return envelope_error("FTS_ERROR", str(exc))
    matched_ids = [r["skill_id"] for r in rows]
    if not matched_ids:
        return envelope_ok({"candidates": [], "alternatives": [], "excluded": [], "total_matched": 0,
                            "query_tokens": q_expanded[:24], "constraints": merged_constraints, "profile": profile_name},
                           warnings=["NO_QUALIFIED_SKILL"])

    scored: list[dict] = []
    excluded: list[dict] = []
    for sid in matched_ids:
        rec = _skill_record(conn, sid)
        if not rec or rec["version"] is None:
            continue
        skill, ver = rec["skill"], rec["version"]
        if ver["status"] in ("quarantined", "deprecated"):
            excluded.append({"id": sid, "reasons": [f"status: {ver['status']}"]})
            continue
        a_ok, a_reasons = _annotation_filter(skill, direction, min_score, keyword)
        if not a_ok:
            excluded.append({"id": sid, "reasons": a_reasons})
            continue
        compat = _compat_dict(rec["compat"])
        cstatus, creasons = _constraint_check(compat, merged_constraints)
        if cstatus == "incompatible":
            excluded.append({"id": sid, "reasons": creasons})
            continue
        if cstatus == "needs_verification" and not allow_unverified:
            excluded.append({"id": sid, "reasons": creasons})
            continue

        name_set = token_set(skill["original_name"] + " " + skill["id"])
        tags_list = json.loads(skill["tags_json"] or "[]")
        tags_blob = " ".join(tags_list) + " " + " ".join(json.loads(skill["aliases_json"] or "[]")) + \
            " " + " ".join(json.loads(skill["triggers_json"] or "[]")) + " " + " ".join(json.loads(skill["phases_json"] or "[]"))
        tag_set = token_set(tags_blob)
        desc_set = token_set(skill["description"] or "")
        body_set = _body_token_set(conn, home, sid, ver)

        name_hits = qset_index & name_set
        tag_hits = qset_index & tag_set
        desc_hits = qset_index & desc_set
        body_hits = qset_index & body_set
        n = len(qset_index)
        lexical = (0.45 * len(name_hits) + 0.20 * len(tag_hits) + 0.25 * len(desc_hits) + 0.10 * len(body_hits)) / n
        if name_hits and raw_tokens(skill["original_name"]):
            if set(raw_q) <= name_set:
                lexical += 0.08
        reasons: list[str] = []
        hit_desc = []
        if name_hits:
            hit_desc.append("name")
        if tag_hits:
            hit_desc.append("tags")
        if desc_hits:
            hit_desc.append("description")
        if body_hits:
            hit_desc.append("body")
        if hit_desc:
            reasons.append("lexical matched in " + "/".join(hit_desc) + ": " + ", ".join(sorted(qset_index)[:6]))

        phase_score = 0.0
        skill_phases = [str(p).lower() for p in json.loads(skill["phases_json"] or "[]")]
        if phase and str(phase).lower() in skill_phases:
            phase_score = weights["phase"]
            reasons.append(f"phase matched: {phase}")

        context_score = 0.0
        if merged_constraints:
            if cstatus == "ok":
                context_score = weights["context"]
                reasons.append("constraints satisfied" + (" (unverified metadata)" if compat["verification"] != "verified" else " (verified metadata)"))
            elif cstatus == "needs_verification":
                reasons.append("constraints unverified (allowed by flag)")
        quality_score = 0.0
        st = ver["status"]
        if st in ("tested", "stable"):
            quality_score = weights["quality"]
            reasons.append(f"status: {st}")
        elif st == "reviewed":
            quality_score = weights["quality"] * 0.6
            reasons.append("status: reviewed")

        cost_penalty = weights["cost"] * min(1.0, (ver["body_tokens"] or 0) / max(budget, 1))

        score = round(max(0.0, lexical * weights["lexical"] + phase_score + context_score + quality_score - cost_penalty), 4)
        scored.append({
            "id": sid,
            "original_name": skill["original_name"],
            "description": (skill["description"] or "")[:200],
            "version_id": ver["id"],
            "revision": ver["revision"],
            "content_hash": ver["content_hash"],
            "status": st,
            "score": score,
            "reason": "; ".join(reasons),
            "reasons": reasons + creasons,
            "estimated_tokens": ver["body_tokens"],
            "compatibility": compat,
            "tags": tags_list,
            "directions": json.loads(skill["directions_json"] or "[]"),
            "keywords": json.loads(skill["keywords_json"] or "[]"),
            "recommend_score": skill["recommend_score"],
            "recommend_level": skill["recommend_level"],
            "recommend_reason": skill["recommend_reason"],
            "mcp": json.loads(skill["mcp_json"] or "[]"),
            "score_parts": {
                "lexical": round(lexical, 4), "phase": round(phase_score, 4),
                "context": round(context_score, 4), "quality": round(quality_score, 4),
                "cost": round(cost_penalty, 4),
            },
        })

    low_relevance_dropped = sum(1 for x in scored if x["score"] < MIN_RELEVANCE_SCORE)
    scored = [x for x in scored if x["score"] >= MIN_RELEVANCE_SCORE]
    if sort == "recommend":
        scored.sort(key=lambda x: (-(x["recommend_score"] if x["recommend_score"] is not None else -1), -x["score"], x["id"]))
    elif sort == "name":
        scored.sort(key=lambda x: (x["id"],))
    else:
        scored.sort(key=lambda x: (-x["score"], x["id"]))
    candidates: list[dict] = []
    alternatives: list[dict] = []
    for item in scored:
        if len(candidates) >= limit:
            alternatives.append({"id": item["id"], "score": item["score"], "reason": "limit"})
            continue
        sig = set(item["tags"]) | {e.lower() for e in item["compatibility"]["engines"]}
        overlap = None
        for kept in candidates:
            kept_sig = set(kept["tags"]) | {e.lower() for e in kept["compatibility"]["engines"]}
            if _jaccard(sig, kept_sig) >= 0.72:
                overlap = kept["id"]
                break
        if overlap:
            item["reason"] += f"; overlap_with: {overlap}"
            item["reasons"].append(f"overlap_with: {overlap}")
            item["overlap_with"] = overlap
            alternatives.append(item)
        else:
            candidates.append(item)

    # also count alternatives excluded by limit
    overflow = sum(1 for a in alternatives if a.get("reason") == "limit")
    return envelope_ok({
        "candidates": candidates,
        "alternatives": alternatives,
        "excluded": excluded[:30],
        "excluded_total": len(excluded),
        "low_relevance_dropped": low_relevance_dropped,
        "total_matched": len(matched_ids),
        "query_tokens": q_expanded[:24],
        "constraints": merged_constraints,
        "profile": profile_name,
    }, warnings=([] if candidates else ["NO_QUALIFIED_SKILL"]))


def resolve(conn, home: Path, ids: list[str], profile_name: str | None = None, budget: int | None = None,
            allow_unverified: bool = False) -> dict:
    if not ids:
        return envelope_error("EMPTY_IDS", "no skill ids provided")
    profile = profiles_mod.get_profile(conn, profile_name) if profile_name else None
    if profile_name and not profile:
        return envelope_error("PROFILE_NOT_FOUND", f"unknown profile: {profile_name}")
    constraints = profile["constraints"] if profile else {}
    eff_budget = int(budget) if budget is not None else (profile["budget_tokens"] if profile else 12000)

    # closure with dependency resolution
    closure: list[str] = []
    reason_map: dict[str, str] = {}
    missing: list[dict] = []

    def visit(sid: str, stack: list[str], requested_by: str | None) -> dict | None:
        rec = _skill_record(conn, sid)
        if rec is None or rec["version"] is None:
            return envelope_error("SKILL_NOT_FOUND", f"unknown skill: {sid}", {"requested_by": requested_by})
        if sid in stack:
            cycle = stack[stack.index(sid):] + [sid]
            return envelope_error("DEPENDENCY_CYCLE", "dependency cycle detected", {"cycle": cycle})
        if sid in closure:
            return None
        stack.append(sid)
        for rel in rec["relations"]:
            if rel["kind"] != "depends_on":
                continue
            dep = rel["target_id"]
            dep_rec = _skill_record(conn, dep)
            if dep_rec is None:
                missing.append({"skill": sid, "dependency": dep})
                continue
            err = visit(dep, stack, sid)
            if err:
                return err
        stack.pop()
        closure.append(sid)
        reason_map[sid] = "requested" if requested_by is None else f"dependency of {requested_by}"
        return None

    for raw_id in ids:
        err = visit(raw_id, [], None)
        if err:
            return err
    if missing:
        return envelope_error("MISSING_DEPENDENCY", "dependency not found in registry", {"missing": missing})

    # conflict detection across closure
    closure_set = set(closure)
    for sid in closure:
        rec = _skill_record(conn, sid)
        for rel in rec["relations"]:
            if rel["kind"] == "conflicts_with" and rel["target_id"] in closure_set:
                return envelope_error("CONFLICT", "conflicting skills selected", {"pair": [sid, rel["target_id"]]})
    # symmetric conflicts (declared on the other side)
    for sid in closure:
        others = conn.execute(
            "SELECT skill_id FROM relations WHERE kind='conflicts_with' AND target_id=?", (sid,)
        ).fetchall()
        for row in others:
            if row["skill_id"] in closure_set and row["skill_id"] != sid:
                return envelope_error("CONFLICT", "conflicting skills selected", {"pair": [row["skill_id"], sid]})

    skills_out: list[dict] = []
    warnings: list[str] = []
    total_tokens = 0
    for sid in closure:
        rec = _skill_record(conn, sid)
        skill, ver = rec["skill"], rec["version"]
        if ver["status"] in ("quarantined", "deprecated"):
            return envelope_error("SKILL_UNAVAILABLE", f"skill {sid} version status is {ver['status']}")
        compat = _compat_dict(rec["compat"])
        cstatus, creasons = _constraint_check(compat, constraints)
        if cstatus == "incompatible":
            return envelope_error("INCOMPATIBLE", f"skill {sid} is incompatible with constraints", {"reasons": creasons})
        if cstatus == "needs_verification" and not allow_unverified:
            return envelope_error("NEEDS_VERIFICATION", f"skill {sid} has unknown compatibility attributes", {"reasons": creasons})
        if cstatus == "needs_verification":
            warnings.append(f"{sid}: compatibility unverified ({'; '.join(creasons)})")
        deps = [r["target_id"] for r in rec["relations"] if r["kind"] == "depends_on"]
        skills_out.append({
            "id": sid,
            "version_id": ver["id"],
            "revision": ver["revision"],
            "content_hash": ver["content_hash"],
            "status": ver["status"],
            "estimated_tokens": ver["body_tokens"],
            "depends_on": deps,
            "reason": reason_map.get(sid, "requested"),
            "compatibility_verification": compat["verification"],
        })
        total_tokens += ver["body_tokens"] or 0

    if total_tokens > eff_budget:
        return envelope_error("BUDGET_EXCEEDED", "estimated tokens exceed budget",
                              {"total_estimated_tokens": total_tokens, "budget_tokens": eff_budget})
    return envelope_ok({
        "skills": skills_out,
        "total_estimated_tokens": total_tokens,
        "budget_tokens": eff_budget,
        "profile": profile_name,
    }, warnings=warnings)


def _select_version(conn, skill_id: str, revision: str | None):
    if revision is None:
        row = conn.execute(
            "SELECT v.* FROM skills s JOIN versions v ON v.id = s.active_version_id WHERE s.id=?", (skill_id,)
        ).fetchone()
        return row
    row = conn.execute(
        "SELECT * FROM versions WHERE skill_id=? AND (revision=? OR content_hash=? OR content_hash LIKE ? OR CAST(id AS TEXT)=?)",
        (skill_id, revision, revision, revision + "%", revision),
    ).fetchone()
    return row


def load_skill(conn, home: Path, skill_id: str, revision: str | None = None, run_id: str | None = None,
               source: str = "mcp") -> dict:
    skill = conn.execute("SELECT * FROM skills WHERE id=?", (skill_id,)).fetchone()
    if not skill:
        return envelope_error("SKILL_NOT_FOUND", f"unknown skill: {skill_id}")
    ver = _select_version(conn, skill_id, revision)
    if not ver:
        return envelope_error("VERSION_NOT_FOUND", f"version not found for {skill_id}: {revision}")
    sdir = skill_dir_for_version(conn, home, skill_id, ver)
    md = sdir / "SKILL.md"
    if not md.is_file():
        return envelope_error("STORE_MISSING", f"store file missing for {skill_id}")
    content = md.read_text(encoding="utf-8", errors="replace")
    refs = []
    for row in conn.execute(
        "SELECT rel_path, size, is_binary FROM version_files WHERE version_id=? AND rel_path != 'SKILL.md' ORDER BY rel_path",
        (ver["id"],),
    ):
        refs.append({"path": row["rel_path"], "size": row["size"], "is_binary": bool(row["is_binary"])})
    if run_id and not conn.execute("SELECT 1 FROM runs WHERE id=?", (run_id,)).fetchone():
        conn.execute(
            "INSERT INTO runs(id, project, task, phase, profile, task_kind, candidates_json, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (run_id, None, None, None, None, "load", None, __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()),
        )
    conn.execute(
        "INSERT INTO activations(run_id, skill_id, version_id, revision, phase, source, loaded_at) VALUES (?,?,?,?,?,?,?)",
        (run_id, skill_id, ver["id"], ver["revision"], None, source, __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()),
    )
    conn.commit()
    return envelope_ok({
        "id": skill_id,
        "name": skill["original_name"],
        "description": skill["description"],
        "version_id": ver["id"],
        "revision": ver["revision"],
        "content_hash": ver["content_hash"],
        "status": ver["status"],
        "license": ver["license"],
        "content": content,
        "refs": refs,
        "estimated_tokens": ver["body_tokens"],
    })


def list_references(conn, home: Path, skill_id: str, revision: str | None = None) -> dict:
    if not conn.execute("SELECT 1 FROM skills WHERE id=?", (skill_id,)).fetchone():
        return envelope_error("SKILL_NOT_FOUND", f"unknown skill: {skill_id}")
    ver = _select_version(conn, skill_id, revision)
    if not ver:
        return envelope_error("VERSION_NOT_FOUND", f"version not found for {skill_id}: {revision}")
    refs = []
    for row in conn.execute(
        "SELECT rel_path, size, is_binary FROM version_files WHERE version_id=? AND rel_path != 'SKILL.md' ORDER BY rel_path",
        (ver["id"],),
    ):
        refs.append({"path": row["rel_path"], "size": row["size"], "is_binary": bool(row["is_binary"])})
    return envelope_ok({"id": skill_id, "version_id": ver["id"], "revision": ver["revision"], "refs": refs})


def get_reference(conn, home: Path, skill_id: str, relative_path: str, revision: str | None = None) -> dict:
    if not conn.execute("SELECT 1 FROM skills WHERE id=?", (skill_id,)).fetchone():
        return envelope_error("SKILL_NOT_FOUND", f"unknown skill: {skill_id}")
    ver = _select_version(conn, skill_id, revision)
    if not ver:
        return envelope_error("VERSION_NOT_FOUND", f"version not found for {skill_id}: {revision}")
    rel = (relative_path or "").strip()
    if not rel:
        return envelope_error("INVALID_PATH", "relative_path required")
    if "\\" in rel or rel.startswith("/") or (len(rel) > 1 and rel[1] == ":"):
        return envelope_error("PATH_TRAVERSAL", "absolute or non-POSIX path rejected")
    parts = PurePosixPath(rel).parts
    if any(p == ".." for p in parts) or rel.startswith("/"):
        return envelope_error("PATH_TRAVERSAL", "path traversal rejected")
    sdir = skill_dir_for_version(conn, home, skill_id, ver).resolve()
    target = (sdir / rel).resolve()
    try:
        target.relative_to(sdir)
    except ValueError:
        return envelope_error("PATH_TRAVERSAL", "resolved path escapes skill root")
    if not target.is_file():
        return envelope_error("REFERENCE_NOT_FOUND", f"reference not found: {rel}")
    size = target.stat().st_size
    if size > MAX_REFERENCE_BYTES:
        return envelope_error("FILE_TOO_LARGE", f"reference exceeds {MAX_REFERENCE_BYTES} bytes", {"size": size})
    data = target.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return envelope_ok({"path": rel, "size": size, "is_binary": True, "content": None,
                            "note": "binary reference not returned as text"})
    return envelope_ok({"path": rel, "size": size, "is_binary": False, "content": text, "truncated": False})


def report_result(conn, run_id: str | None, status: str, metrics: dict | None = None,
                  evidence: dict | None = None) -> dict:
    if not run_id:
        return envelope_error("INVALID_RUN", "run_id required")
    if not conn.execute("SELECT 1 FROM runs WHERE id=?", (run_id,)).fetchone():
        conn.execute(
            "INSERT INTO runs(id, project, task, phase, profile, task_kind, candidates_json, created_at) VALUES (?,?,?,?,?,?,?,?)",
            (run_id, None, None, None, None, "reported", None, __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()),
        )
    cur = conn.execute(
        "INSERT INTO evaluations(run_id, status, metrics_json, evidence_json, created_at) VALUES (?,?,?,?,?)",
        (run_id, status, json.dumps(metrics or {}, ensure_ascii=False), json.dumps(evidence or {}, ensure_ascii=False),
         __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat()),
    )
    conn.commit()
    return envelope_ok({"evaluation_id": cur.lastrowid, "run_id": run_id, "status": status})


def show_skill(conn, home: Path, skill_id: str) -> dict | None:
    rec = _skill_record(conn, skill_id)
    if not rec:
        return None
    skill, ver = rec["skill"], rec["version"]
    versions = [dict(r) for r in conn.execute(
        "SELECT id, revision, content_hash, status, created_at, body_tokens FROM versions WHERE skill_id=? ORDER BY id",
        (skill_id,))]
    body = ""
    if ver:
        try:
            sdir = skill_dir_for_version(conn, home, skill_id, ver)
            md = sdir / "SKILL.md"
            if md.is_file():
                text = skill_parser.read_text_auto(md)
                _m, body, _h = skill_parser.parse_frontmatter(text)
        except Exception:  # noqa: BLE001
            body = ""
    return {
        "id": skill["id"],
        "original_name": skill["original_name"],
        "namespace": skill["namespace"],
        "description": skill["description"],
        "source_id": skill["source_id"],
        "active_version_id": skill["active_version_id"],
        "tags": json.loads(skill["tags_json"] or "[]"),
        "phases": json.loads(skill["phases_json"] or "[]"),
        "aliases": json.loads(skill["aliases_json"] or "[]"),
        "triggers": json.loads(skill["triggers_json"] or "[]"),
        "directions": json.loads(skill["directions_json"] or "[]"),
        "keywords": json.loads(skill["keywords_json"] or "[]"),
        "recommend_score": skill["recommend_score"],
        "recommend_level": skill["recommend_level"],
        "recommend_reason": skill["recommend_reason"],
        "mcp": json.loads(skill["mcp_json"] or "[]"),
        "version": dict(ver) if ver else None,
        "compat": _compat_dict(rec["compat"]),
        "relations": rec["relations"],
        "versions": versions,
        "body": body,
    }


def list_skills(conn, direction: str | None = None, min_score: int | None = None) -> list[dict]:
    rows = conn.execute(
        """SELECT s.id, s.original_name, s.namespace, s.description, s.source_id, v.status, v.body_tokens,
                  v.revision, s.directions_json, s.keywords_json, s.recommend_score, s.recommend_level, s.mcp_json
           FROM skills s LEFT JOIN versions v ON v.id = s.active_version_id ORDER BY s.id"""
    ).fetchall()
    out: list[dict] = []
    for r in rows:
        item = dict(r)
        item["directions"] = json.loads(item.pop("directions_json") or "[]")
        item["keywords"] = json.loads(item.pop("keywords_json") or "[]")
        item["mcp"] = json.loads(item.pop("mcp_json") or "[]")
        if direction and direction.strip().lower() not in [str(d).lower() for d in item["directions"]]:
            continue
        if min_score is not None and (item["recommend_score"] is None or item["recommend_score"] < int(min_score)):
            continue
        out.append(item)
    return out
