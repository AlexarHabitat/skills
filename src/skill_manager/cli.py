"""Command line interface for Skill Manager."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import adapters, evaluator, profiles as profiles_mod, registry, router
from .db import connect, default_home
from .mcp_server import serve


def _home(args) -> Path:
    h = getattr(args, "home", None)
    return Path(h).expanduser().resolve() if h else default_home()


def _emit(data, as_json: bool, text: str | None = None) -> None:
    if as_json or text is None:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(text)


def _emit_envelope(env: dict, as_json: bool, text_fn=None) -> int:
    if env.get("status") == "error":
        if as_json:
            print(json.dumps(env, ensure_ascii=False, indent=2))
        else:
            print(f"ERROR [{env.get('error_code')}]: {(env.get('data') or {}).get('message')}", file=sys.stderr)
        return 1
    if as_json:
        print(json.dumps(env, ensure_ascii=False, indent=2))
    else:
        text = text_fn(env) if text_fn else json.dumps(env, ensure_ascii=False, indent=2)
        print(text)
        if env.get("warnings"):
            print("warnings: " + "; ".join(env["warnings"]), file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="skillman", description="Skill Manager: cross-harness dynamic skill registry & router")
    parser.add_argument("--home", default=None, help="Skill Manager home (default: $SKILLMAN_HOME or ~/.skillman)")
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name, **kw):
        p = sub.add_parser(name, **kw)
        p.add_argument("--home", default=argparse.SUPPRESS)
        return p

    add("init", help="Create registry/store directories and seed default profiles")

    p = add("import", help="Import skills from a local directory or Git URL")
    p.add_argument("source")
    p.add_argument("--namespace")
    p.add_argument("--ref")
    p.add_argument("--license", dest="license_override")
    p.add_argument("--status", default="imported")
    p.add_argument("--json", action="store_true")

    p = add("scan", help="Scan a directory for SKILL.md files without importing")
    p.add_argument("path")
    p.add_argument("--json", action="store_true")

    p = add("search", help="Search skills by task with constraints and explanations")
    p.add_argument("task", nargs="+")
    p.add_argument("--phase")
    p.add_argument("--profile")
    p.add_argument("--limit", type=int, default=5)
    p.add_argument("--constraints", help="JSON object of hard constraints")
    p.add_argument("--allow-unverified", action="store_true")
    p.add_argument("--direction", help="Filter by curated direction id (e.g. threejs-rendering)")
    p.add_argument("--min-score", type=int, help="Minimum recommendation score (0-100)")
    p.add_argument("--keyword", help="Filter by keyword/direction/tag/name substring")
    p.add_argument("--sort", choices=["relevance", "recommend", "name"], default="relevance")
    p.add_argument("--json", action="store_true")

    p = add("list", help="List skills in the registry")
    p.add_argument("--direction")
    p.add_argument("--min-score", type=int)
    p.add_argument("--json", action="store_true")

    p = add("annotate", help="Apply curation annotations (directions/keywords/score/mcp) from a JSON file")
    p.add_argument("--file", default=str(adapters.REPO_ROOT / "curated" / "annotations.json"))
    p.add_argument("--json", action="store_true")

    p = add("show", help="Show one skill's details")
    p.add_argument("id")
    p.add_argument("--body", action="store_true")
    p.add_argument("--json", action="store_true")

    p = add("resolve", help="Resolve skill ids into a dependency-ordered plan")
    p.add_argument("ids", nargs="+")
    p.add_argument("--profile")
    p.add_argument("--budget", type=int)
    p.add_argument("--allow-unverified", action="store_true")
    p.add_argument("--json", action="store_true")

    p = add("review", help="Mark the active version status (reviewed/tested/stable/deprecated/quarantined)")
    p.add_argument("id")
    p.add_argument("--status", default="reviewed")
    p.add_argument("--json", action="store_true")

    p = add("rollback", help="Roll back a skill to its previous (or specified) version")
    p.add_argument("id")
    p.add_argument("--to-version", type=int)
    p.add_argument("--json", action="store_true")

    p = add("profile", help="Manage project profiles")
    p.add_argument("action", choices=["list", "show", "set", "delete"])
    p.add_argument("name", nargs="?")
    p.add_argument("--description", default="")
    p.add_argument("--constraints")
    p.add_argument("--budget", type=int, default=12000)
    p.add_argument("--json", action="store_true")

    p = add("plan", help="Create/list/show stage plans and lock files")
    p.add_argument("action", choices=["create", "list", "show"])
    p.add_argument("file", nargs="?")
    p.add_argument("--name")
    p.add_argument("--profile")
    p.add_argument("--project")
    p.add_argument("--json", action="store_true")

    p = add("check-updates", help="Check sources for available updates")
    p.add_argument("--source")
    p.add_argument("--json", action="store_true")

    p = add("update", help="Re-import a source, creating new versions")
    p.add_argument("namespace")
    p.add_argument("--ref")
    p.add_argument("--json", action="store_true")

    p = add("doctor", help="Check workspace integrity")
    p.add_argument("--json", action="store_true")

    add("serve-mcp", help="Run the MCP stdio server")

    p = add("eval", help="Run retrieval benchmark / scale benchmark")
    p.add_argument("--tasks", default=str(adapters.REPO_ROOT / "evals" / "benchmark_tasks.jsonl"))
    p.add_argument("--out")
    p.add_argument("--scale", type=int, default=0)
    p.add_argument("--json", action="store_true")

    p = add("adapter", help="Print Harness MCP config snippet or AGENTS.md bootstrap")
    p.add_argument("harness", nargs="?", default="generic")
    p.add_argument("--bootstrap", action="store_true")
    p.add_argument("--profile")
    p.add_argument("--write-agents", help="Explicit path to write the bootstrap text")
    p.add_argument("--json", action="store_true")
    return parser


def cmd_search(args) -> int:
    conn = connect(_home(args))
    constraints = json.loads(args.constraints) if args.constraints else None
    env = router.search(conn, _home(args), task=" ".join(args.task), phase=args.phase,
                        profile_name=args.profile, constraints=constraints, limit=args.limit,
                        allow_unverified=args.allow_unverified, direction=args.direction,
                        min_score=args.min_score, keyword=args.keyword, sort=args.sort)
    def text(e):
        out = []
        if not e["data"]["candidates"]:
            out.append("(no qualified candidates)")
        for i, c in enumerate(e["data"]["candidates"], 1):
            rec = f" rec={c.get('recommend_score')}/{c.get('recommend_level')}" if c.get("recommend_score") is not None else ""
            dirs = f" dirs={','.join(c.get('directions') or [])}" if c.get("directions") else ""
            out.append(f"{i}. {c['id']}  score={c['score']}{rec}{dirs}  status={c['status']}  ~{c['estimated_tokens']}t  [{c['reason']}]")
        if e["data"].get("alternatives"):
            out.append("alternatives: " + ", ".join(a["id"] for a in e["data"]["alternatives"][:8]))
        if e["data"].get("excluded"):
            out.append("excluded: " + "; ".join(f"{x['id']} ({','.join(x['reasons'])})" for x in e["data"]["excluded"][:6]))
        return "\n".join(out)
    return _emit_envelope(env, args.json, text)


def cmd_import(args) -> int:
    home = _home(args)
    conn = connect(home)
    summary = registry.import_source(conn, home, args.source, namespace=args.namespace, ref=args.ref,
                                     license_override=args.license_override, status=args.status)
    def text(s):
        lines = [f"source={s['namespace']} revision={s['revision']} license={s['license']}",
                 f"imported={s['imported']} updated={s['updated']} unchanged={s['unchanged']} quarantined={s['quarantined']} failed={s['failed']}"]
        for it in s["skills"][:30]:
            if it.get("error"):
                lines.append(f"  FAILED {it.get('path')}: {it['error']}")
            else:
                warn = f"  warnings={it.get('warnings')}" if it.get("warnings") else ""
                lines.append(f"  {it.get('result'):9s} {it.get('id')} [{it.get('status')}]{warn}")
        if len(s["skills"]) > 30:
            lines.append(f"  ... {len(s['skills']) - 30} more")
        return "\n".join(lines)
    return _emit_envelope({"status": "ok", "data": summary, "warnings": [], "error_code": None}, args.json, lambda e: text(e["data"]))


def cmd_show(args) -> int:
    home = _home(args)
    conn = connect(home)
    detail = router.show_skill(conn, home, args.id)
    if not detail:
        print(f"ERROR: unknown skill {args.id}", file=sys.stderr)
        return 1
    if not args.body:
        detail = {k: v for k, v in detail.items() if k != "body"}
    if args.json:
        print(json.dumps(detail, ensure_ascii=False, indent=2))
    else:
        ver = detail.get("version") or {}
        print(f"{detail['id']}  [{ver.get('status')}]  revision={ver.get('revision')}")
        print(f"description: {detail['description']}")
        print(f"tags: {', '.join(detail['tags'])}")
        print(f"directions: {', '.join(detail.get('directions') or [])}")
        if detail.get("recommend_score") is not None:
            print(f"recommendation: {detail['recommend_score']} ({detail.get('recommend_level')}) {detail.get('recommend_reason') or ''}")
        if detail.get("mcp"):
            print(f"mcp: {', '.join(detail['mcp'])}")
        print(f"compat: {json.dumps(detail['compat'], ensure_ascii=False)}")
        print(f"versions: {', '.join(str(v['id']) + ':' + str(v['content_hash'])[:8] for v in detail['versions'])}")
        if args.body:
            print("--- body ---\n" + detail.get("body", ""))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cmd = args.command
    try:
        if cmd == "init":
            info = registry.init(_home(args))
            _emit(info, False, f"initialized {info['home']} (profiles seeded: {info['profiles_seeded']})")
            return 0
        if cmd == "import":
            return cmd_import(args)
        if cmd == "scan":
            results = registry.scan_path(Path(args.path))
            if args.json:
                print(json.dumps(results, ensure_ascii=False, indent=2))
            else:
                print(f"{len(results)} skill(s) found under {args.path}")
                for r in results[:40]:
                    if r.get("error"):
                        print(f"  ERROR {r['path']}: {r['error']}")
                    else:
                        print(f"  {r['path']} -> {r['name']}")
            return 0
        if cmd == "search":
            return cmd_search(args)
        if cmd == "list":
            conn = connect(_home(args))
            rows = router.list_skills(conn, direction=args.direction, min_score=args.min_score)
            if args.json:
                print(json.dumps(rows, ensure_ascii=False, indent=2))
            else:
                for r in rows:
                    rec = f"{r['recommend_score']}/{r['recommend_level']}" if r.get("recommend_score") is not None else "-"
                    dirs = ",".join(r.get("directions") or [])
                    print(f"{r['id']:58s} {r['status'] or '-':11s} rec={rec:5s} dirs={dirs}")
                print(f"total: {len(rows)}")
            return 0
        if cmd == "annotate":
            conn = connect(_home(args))
            ann = json.loads(Path(args.file).read_text(encoding="utf-8"))
            if isinstance(ann, dict) and "annotations" in ann:
                ann = ann["annotations"]
            res = registry.apply_annotations(conn, ann)
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                print(f"annotated {res['updated']} skills; missing={len(res['missing'])}")
                if res["missing"][:10]:
                    print("missing sample:", ", ".join(res["missing"][:10]))
            return 0
        if cmd == "show":
            return cmd_show(args)
        if cmd == "resolve":
            conn = connect(_home(args))
            env = router.resolve(conn, _home(args), args.ids, profile_name=args.profile,
                                 budget=args.budget, allow_unverified=args.allow_unverified)
            def text(e):
                d = e["data"]
                lines = [f"profile={d.get('profile')} total_estimated_tokens={d['total_estimated_tokens']}/{d['budget_tokens']}"]
                for i, s in enumerate(d["skills"], 1):
                    deps = f" depends_on={s['depends_on']}" if s["depends_on"] else ""
                    lines.append(f"{i}. {s['id']} rev={s['revision'][:12]} hash={s['content_hash'][:12]} status={s['status']} ~{s['estimated_tokens']}t ({s['reason']}){deps}")
                return "\n".join(lines)
            return _emit_envelope(env, args.json, text)
        if cmd == "review":
            conn = connect(_home(args))
            out = registry.review_skill(conn, args.id, args.status)
            _emit(out, args.json, f"{out['id']} version {out['version_id']} -> {out['status']}")
            return 0
        if cmd == "rollback":
            conn = connect(_home(args))
            out = registry.rollback(conn, _home(args), args.id, args.to_version)
            _emit(out, args.json,
                  f"rolled back {out['id']}: {out['from_version_id']} -> {out['to_version_id']} (revision={out['revision']}, hash={out['content_hash'][:12]})")
            return 0
        if cmd == "profile":
            conn = connect(_home(args))
            if args.action == "list":
                ps = profiles_mod.list_profiles(conn)
                _emit(ps, args.json, "\n".join(f"{p['name']:18s} budget={p['budget_tokens']}  {p['constraints']}" for p in ps))
                return 0
            if args.action == "show":
                if not args.name:
                    print("ERROR: name required", file=sys.stderr)
                    return 1
                p = profiles_mod.get_profile(conn, args.name)
                if not p:
                    print(f"ERROR: unknown profile {args.name}", file=sys.stderr)
                    return 1
                _emit(p, args.json, json.dumps(p, ensure_ascii=False, indent=2))
                return 0
            if args.action == "set":
                if not args.name:
                    print("ERROR: name required", file=sys.stderr)
                    return 1
                existing = profiles_mod.get_profile(conn, args.name) or {}
                constraints = json.loads(args.constraints) if args.constraints else existing.get("constraints", {})
                p = profiles_mod.upsert_profile(conn, args.name, args.description or existing.get("description", ""),
                                                constraints, args.budget, existing.get("weights"))
                _emit(p, args.json, f"profile {p['name']} saved")
                return 0
            if args.action == "delete":
                if not args.name:
                    print("ERROR: name required", file=sys.stderr)
                    return 1
                ok = profiles_mod.delete_profile(conn, args.name)
                _emit({"deleted": ok, "name": args.name}, args.json, f"deleted={ok}")
                return 0
        if cmd == "plan":
            conn = connect(_home(args))
            if args.action == "list":
                ps = profiles_mod.list_plans(conn)
                _emit(ps, args.json, "\n".join(f"{p['name']} profile={p['profile']} project={p['project']}" for p in ps) or "(no plans)")
                return 0
            if args.action == "show":
                if not args.name:
                    print("ERROR: --name required", file=sys.stderr)
                    return 1
                p = profiles_mod.show_plan(conn, args.name)
                if not p:
                    print(f"ERROR: unknown plan {args.name}", file=sys.stderr)
                    return 1
                _emit(p, args.json, json.dumps(p, ensure_ascii=False, indent=2))
                return 0
            if args.action == "create":
                if not args.file or not args.name or not args.profile:
                    print("ERROR: plan create requires file, --name and --profile", file=sys.stderr)
                    return 1
                data = json.loads(Path(args.file).read_text(encoding="utf-8"))
                stages = data.get("stages") if isinstance(data, dict) else data
                env = profiles_mod.create_plan(conn, _home(args), args.name, args.profile, stages, project=args.project)
                def text(e):
                    d = e["data"]
                    lines = [f"plan {d['name']} profile={d['profile']} tokens={d['total_estimated_tokens']}/{d['budget_tokens']}"]
                    for st in d["stages"]:
                        for n in st["needs"]:
                            r = n["resolved"]
                            lines.append(f"  [{st['id']}] {n['need']} -> {r['id']} rev={r['revision'][:12]} hash={r['content_hash'][:12]} score={r['score']}")
                    lines.append(f"manifest: {d.get('manifest_path')}")
                    return "\n".join(lines)
                return _emit_envelope(env, args.json, text)
        if cmd == "check-updates":
            conn = connect(_home(args))
            res = registry.check_updates(conn, _home(args), args.source)
            if args.json:
                print(json.dumps(res, ensure_ascii=False, indent=2))
            else:
                for r in res:
                    state = "UPDATE" if r.get("update_available") else ("up-to-date/unknown" if r.get("update_available") is None else "up-to-date")
                    extra = f" remote={r.get('remote_revision')}" if r.get("remote_revision") else ""
                    err = f" error={r['error']}" if r.get("error") else ""
                    print(f"{r['source']}: {state}{extra}{err}")
            return 0
        if cmd == "update":
            conn = connect(_home(args))
            summary = registry.update_source(conn, _home(args), args.namespace, ref=args.ref)
            _emit(summary, args.json,
                  f"updated source {summary['namespace']}: imported={summary['imported']} updated={summary['updated']} unchanged={summary['unchanged']} failed={summary['failed']}")
            return 0
        if cmd == "doctor":
            conn = connect(_home(args))
            report = registry.doctor(conn, _home(args))
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                for c in report["checks"]:
                    print(f"[{'PASS' if c['ok'] else 'FAIL'}] {c['check']}: {c['detail']}")
                print(f"overall: {'OK' if report['ok'] else 'PROBLEMS'}")
            return 0 if report["ok"] else 1
        if cmd == "serve-mcp":
            return serve(_home(args))
        if cmd == "eval":
            tasks = evaluator.load_tasks(Path(args.tasks))
            conn = connect(_home(args))
            report = evaluator.evaluate_tasks(conn, _home(args), tasks)
            report["tasks_file"] = str(args.tasks)
            if args.scale and args.scale > 0:
                report["scale"] = evaluator.run_scale_benchmark(args.scale)
            if args.out:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                print(f"tasks={report['total']} passed={report['passed']} recall@5={report['recall_at_5']} "
                      f"forbidden_hits={len(report['forbidden_hits'])} deterministic={report['deterministic']}")
                print(f"latency_ms: {report['latency_ms']}")
                if "scale" in report:
                    print(f"scale: {report['scale']}")
                if report["failures"]:
                    print("failures:")
                    for f in report["failures"][:20]:
                        print(f"  {f['id']}: expected={f['expected']} got={f['got']}")
            return 0
        if cmd == "adapter":
            if args.bootstrap or args.write_agents:
                text = adapters.bootstrap_text(args.profile)
                if args.write_agents:
                    p = Path(args.write_agents)
                    p.write_text(text, encoding="utf-8")
                    print(f"wrote bootstrap to {p}")
                else:
                    print(text)
                return 0
            if args.harness == "detect":
                info = adapters.detect_installations()
                print(json.dumps(info, ensure_ascii=False, indent=2))
                return 0
            info = adapters.config_snippet(args.harness, _home(args))
            if args.json:
                print(json.dumps(info, ensure_ascii=False, indent=2))
            else:
                print(f"# {info['harness']} -> {info['target']}")
                print(info["snippet"])
                if info.get("note"):
                    print(f"# note: {info['note']}")
            return 0
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
