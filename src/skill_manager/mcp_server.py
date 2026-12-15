"""Skill Manager MCP stdio server (newline-delimited JSON-RPC 2.0, stdlib only)."""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from . import router
from .db import connect, default_home
from .utils import envelope_error, envelope_ok

SERVER_NAME = "skill-manager"
SERVER_VERSION = "0.1.0"
SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")

TOOLS = [
    {
        "name": "search_skills",
        "description": "Search the local cross-harness skill catalog by task/phase. Returns a short ranked list with reasons, compatibility and estimated token cost. Never returns the whole catalog.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "task": {"type": "string", "description": "Task or capability description"},
                "phase": {"type": "string", "description": "Current project stage/phase (optional)"},
                "profile": {"type": "string", "description": "Project profile name (optional)"},
                "constraints": {"type": "object", "description": "Hard constraints, e.g. {renderer:'webgl2', platform:'douyin-minigame', requires_dom:false}"},
                "limit": {"type": "integer", "default": 5, "minimum": 1, "maximum": 20},
                "allow_unverified": {"type": "boolean", "default": False},
                "direction": {"type": "string", "description": "Filter by focus direction id, e.g. threejs-rendering, blender-procedural, unpack-decompile"},
                "min_score": {"type": "integer", "description": "Only return skills whose curated recommendation score >= min_score (0-100)"},
                "keyword": {"type": "string", "description": "Filter by keyword/direction/tag/name/description substring"},
                "sort": {"type": "string", "enum": ["relevance", "recommend", "name"], "default": "relevance"},
            },
            "required": ["task"],
        },
    },
    {
        "name": "resolve_skills",
        "description": "Resolve selected skill ids into a reproducible plan: dependency topological order, conflict/cycle/budget checks and profile hard constraints.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "ids": {"type": "array", "items": {"type": "string"}},
                "profile": {"type": "string"},
                "budget": {"type": "integer"},
                "allow_unverified": {"type": "boolean", "default": False},
            },
            "required": ["ids"],
        },
    },
    {
        "name": "load_skill",
        "description": "Load the full SKILL.md for one selected skill id (optionally a pinned revision/content hash). Records an activation when run_id is provided.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "revision": {"type": "string", "description": "Optional revision, content hash or version id to pin"},
                "run_id": {"type": "string"},
            },
            "required": ["id"],
        },
    },
    {
        "name": "list_references",
        "description": "List reference/asset files of one skill version (relative paths under the skill root).",
        "inputSchema": {
            "type": "object",
            "properties": {"id": {"type": "string"}, "revision": {"type": "string"}},
            "required": ["id"],
        },
    },
    {
        "name": "get_reference",
        "description": "Read one reference file of a skill version. Path must be relative and stay inside the skill root.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "id": {"type": "string"},
                "relative_path": {"type": "string"},
                "revision": {"type": "string"},
            },
            "required": ["id", "relative_path"],
        },
    },
    {
        "name": "report_result",
        "description": "Record the outcome of using skills for a run_id (status, metrics, evidence).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "run_id": {"type": "string"},
                "status": {"type": "string"},
                "metrics": {"type": "object"},
                "evidence": {"type": "object"},
            },
            "required": ["run_id", "status"],
        },
    },
]


class Server:
    def __init__(self, home: Path) -> None:
        self.home = Path(home)
        self.conn = connect(self.home)
        self.log_path = self.home / "logs" / "mcp.log"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, record: dict) -> None:
        try:
            record = {"ts": time.time(), **record}
            with self.log_path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def call_tool(self, name: str, args: dict) -> dict:
        if name == "search_skills":
            return router.search(
                self.conn, self.home, task=str(args.get("task", "")), phase=args.get("phase"),
                profile_name=args.get("profile"), constraints=args.get("constraints"),
                limit=int(args.get("limit", 5)), allow_unverified=bool(args.get("allow_unverified", False)),
                direction=args.get("direction"), min_score=args.get("min_score"), keyword=args.get("keyword"),
                sort=str(args.get("sort", "relevance")),
            )
        if name == "resolve_skills":
            ids = args.get("ids") or []
            if not isinstance(ids, list):
                return envelope_error("INVALID_ARGS", "ids must be an array")
            return router.resolve(
                self.conn, self.home, [str(i) for i in ids], profile_name=args.get("profile"),
                budget=args.get("budget"), allow_unverified=bool(args.get("allow_unverified", False)),
            )
        if name == "load_skill":
            return router.load_skill(self.conn, self.home, str(args.get("id", "")),
                                     revision=args.get("revision"), run_id=args.get("run_id"), source="mcp")
        if name == "list_references":
            return router.list_references(self.conn, self.home, str(args.get("id", "")), revision=args.get("revision"))
        if name == "get_reference":
            return router.get_reference(self.conn, self.home, str(args.get("id", "")),
                                        str(args.get("relative_path", "")), revision=args.get("revision"))
        if name == "report_result":
            return router.report_result(self.conn, args.get("run_id"), str(args.get("status", "")),
                                        metrics=args.get("metrics"), evidence=args.get("evidence"))
        return envelope_error("UNKNOWN_TOOL", f"unknown tool: {name}")

    def handle(self, msg: dict) -> dict | None:
        method = msg.get("method")
        msg_id = msg.get("id")
        params = msg.get("params") or {}
        if method == "initialize":
            requested = params.get("protocolVersion")
            version = requested if requested in SUPPORTED_PROTOCOLS else "2025-06-18"
            return {"jsonrpc": "2.0", "id": msg_id, "result": {
                "protocolVersion": version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            }}
        if method == "notifications/initialized":
            return None
        if method == "ping":
            return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": TOOLS}}
        if method == "tools/call":
            tool = params.get("name")
            args = params.get("arguments") or {}
            try:
                result = self.call_tool(tool, args)
            except Exception as exc:  # noqa: BLE001
                result = envelope_error("INTERNAL", f"{type(exc).__name__}: {exc}")
            failed = result.get("status") == "error"
            self.log({
                "method": "tools/call", "tool": tool,
                "args_summary": {k: (v if k != "evidence" else "<omitted>") for k, v in args.items() if k not in ("task",)},
                "task": (str(args.get("task"))[:120] if args.get("task") else None),
                "status": result.get("status"), "error_code": result.get("error_code"),
                "result_ids": [c.get("id") for c in (result.get("data") or {}).get("candidates", [])] if isinstance(result.get("data"), dict) else None,
            })
            payload = {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": failed}
            return {"jsonrpc": "2.0", "id": msg_id, "result": payload}
        if method == "resources/list":
            return {"jsonrpc": "2.0", "id": msg_id, "result": {"resources": []}}
        if msg_id is None:
            return None
        return {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


def serve(home: Path | None = None) -> int:
    home = Path(home) if home else default_home()
    try:
        server = Server(home)
    except Exception as exc:  # noqa: BLE001
        sys.stderr.write(f"skill-manager MCP server failed to start: {exc}\n")
        return 1
    server.log({"event": "server_started", "pid": __import__("os").getpid()})
    # Force UTF-8 on stdio. On Windows the default pipe encoding is the locale
    # code page, which breaks UTF-8 JSON containing Chinese arguments.
    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    for raw in stdin:
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        try:
            reply = server.handle(msg)
        except Exception as exc:  # noqa: BLE001
            server.log({"event": "handle_error", "error": repr(exc)})
            msg_id = msg.get("id") if isinstance(msg, dict) else None
            if msg_id is None:
                continue
            reply = {"jsonrpc": "2.0", "id": msg_id,
                     "error": {"code": -32603, "message": f"Internal error: {type(exc).__name__}"}}
        if reply is not None:
            stdout.write((json.dumps(reply, ensure_ascii=False) + "\n").encode("utf-8"))
            stdout.flush()
    return 0
