#!/usr/bin/env python3
"""Minimal MCP stdio server for the P0 experiment (stdlib only).

Purpose: verify that a real Harness (Codex/OpenCode) can dynamically
search and load a skill over MCP without copying it into the Harness'
native skill directory.

Protocol: MCP stdio transport, newline-delimited JSON-RPC 2.0.
Tools:
  - search_skills(task, limit) -> ranked compact candidates with reason
  - load_skill(id)             -> full SKILL.md content
Logs every request to $SKILLMAN_MCP_LOG (if set) for evidence.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

SERVER_NAME = "skillman-p0"
SERVER_VERSION = "0.1.0"
PROTOCOL_VERSION = "2025-06-18"


def _log(record: dict) -> None:
    log_path = os.environ.get("SKILLMAN_MCP_LOG")
    if not log_path:
        return
    try:
        with open(log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _store_dir() -> Path:
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).resolve()
    return Path(os.environ.get("SKILLMAN_STORE", ".")).resolve()


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    """Tiny YAML-ish frontmatter reader: only `key: value` scalar lines."""
    meta: dict[str, str] = {}
    body = text
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            raw, body = parts[1], parts[2].lstrip("\n")
            for line in raw.splitlines():
                if ":" in line and not line.startswith((" ", "\t", "#")):
                    k, v = line.split(":", 1)
                    meta[k.strip()] = v.strip().strip("\"'")
    return meta, body


def _load_catalog(store: Path) -> list[dict]:
    skills: list[dict] = []
    if not store.is_dir():
        return skills
    for skill_md in sorted(store.glob("*/SKILL.md")):
        text = skill_md.read_text(encoding="utf-8", errors="replace")
        meta, body = _parse_frontmatter(text)
        skill_id = meta.get("name") or skill_md.parent.name
        skills.append(
            {
                "id": skill_id,
                "dir": skill_md.parent.name,
                "name": meta.get("name", skill_md.parent.name),
                "description": meta.get("description", ""),
                "body": body,
                "path": str(skill_md),
            }
        )
    return skills


def _tokens(text: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]+|[\u4e00-\u9fff]+", text.lower()) if t]


def _search(store: Path, task: str, limit: int) -> dict:
    q_tokens = set(_tokens(task))
    hits: list[dict] = []
    for s in _load_catalog(store):
        haystack = f"{s['id']} {s['name']} {s['description']} {s['body']}".lower()
        h_tokens = set(_tokens(haystack))
        matched = sorted(q_tokens & h_tokens)
        if not matched:
            continue
        score = round(len(matched) / max(len(q_tokens), 1), 4)
        hits.append(
            {
                "id": s["id"],
                "name": s["name"],
                "description": s["description"][:160],
                "path": s["path"],
                "score": score,
                "reason": "matched tokens: " + ", ".join(matched[:8]),
            }
        )
    hits.sort(key=lambda h: (-h["score"], h["id"]))
    return {
        "status": "ok",
        "data": {"candidates": hits[:limit], "total": len(hits)},
        "warnings": [],
        "error_code": None,
    }


def _load(store: Path, skill_id: str) -> dict:
    for s in _load_catalog(store):
        if s["id"] == skill_id or s["dir"] == skill_id:
            return {
                "status": "ok",
                "data": {
                    "id": s["id"],
                    "name": s["name"],
                    "description": s["description"],
                    "content": s["body"],
                    "path": s["path"],
                },
                "warnings": [],
                "error_code": None,
            }
    return {
        "status": "error",
        "data": None,
        "warnings": [],
        "error_code": "SKILL_NOT_FOUND",
    }


def _tool_result(payload: dict, is_error: bool = False) -> dict:
    return {
        "content": [{"type": "text", "text": json.dumps(payload, ensure_ascii=False)}],
        "isError": is_error,
    }


def _handle(msg: dict) -> dict | None:
    method = msg.get("method")
    msg_id = msg.get("id")
    params = msg.get("params") or {}
    store = _store_dir()
    _log({"ts": __import__("time").time(), "method": method, "id": msg_id, "params": params})

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": SERVER_NAME, "version": SERVER_VERSION},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "ping":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
    if method == "tools/list":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "tools": [
                    {
                        "name": "search_skills",
                        "description": (
                            "Search the local Skill Manager catalog by task. "
                            "Returns a short ranked candidate list (id, description, reason)."
                        ),
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "task": {"type": "string"},
                                "limit": {"type": "integer", "default": 5},
                            },
                            "required": ["task"],
                        },
                    },
                    {
                        "name": "load_skill",
                        "description": "Load the full SKILL.md body for one selected skill id.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {"id": {"type": "string"}},
                            "required": ["id"],
                        },
                    },
                ]
            },
        }
    if method == "tools/call":
        name = params.get("name")
        args = params.get("arguments") or {}
        try:
            if name == "search_skills":
                payload = _search(store, str(args.get("task", "")), int(args.get("limit", 5)))
                _log({"ts": __import__("time").time(), "tool": name, "result_ids": [c["id"] for c in payload["data"]["candidates"]]})
                return {"jsonrpc": "2.0", "id": msg_id, "result": _tool_result(payload)}
            if name == "load_skill":
                payload = _load(store, str(args.get("id", "")))
                _log({"ts": __import__("time").time(), "tool": name, "id_arg": args.get("id"), "status": payload["status"]})
                return {
                    "jsonrpc": "2.0",
                    "id": msg_id,
                    "result": _tool_result(payload, is_error=payload["status"] != "ok"),
                }
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": _tool_result({"status": "error", "error_code": "UNKNOWN_TOOL"}, True),
            }
        except Exception as exc:  # noqa: BLE001
            _log({"ts": __import__("time").time(), "tool": name, "error": repr(exc)})
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": _tool_result({"status": "error", "error_code": "INTERNAL", "message": str(exc)}, True),
            }
    if msg_id is None:
        return None
    return {
        "jsonrpc": "2.0",
        "id": msg_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> int:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        reply = _handle(msg)
        if reply is not None:
            sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
