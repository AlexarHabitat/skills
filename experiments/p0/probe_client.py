#!/usr/bin/env python3
"""MCP stdio probe client for the P0 experiment (stdlib only).

Spawns minimal_mcp_server.py, performs the MCP handshake and exercises
tools/list + search_skills + load_skill, printing JSON results that the
experiment script captures as evidence.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


class StdioClient:
    def __init__(self, cmd: list[str], env: dict | None = None) -> None:
        self.proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
        )
        self._id = 0

    def _send(self, msg: dict) -> None:
        assert self.proc.stdin is not None
        self.proc.stdin.write(json.dumps(msg) + "\n")
        self.proc.stdin.flush()

    def notify(self, method: str, params: dict | None = None) -> None:
        msg: dict = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self._send(msg)

    def request(self, method: str, params: dict | None = None) -> dict:
        self._id += 1
        rid = self._id
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
        assert self.proc.stdout is not None
        line = self.proc.stdout.readline()
        if not line:
            err = self.proc.stderr.read() if self.proc.stderr else ""
            raise RuntimeError(f"server closed stdout: {err}")
        msg = json.loads(line)
        if msg.get("id") != rid:
            raise RuntimeError(f"unexpected id: {msg}")
        return msg

    def close(self) -> None:
        try:
            if self.proc.stdin:
                self.proc.stdin.close()
            self.proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            self.proc.kill()


def main() -> int:
    store = sys.argv[1] if len(sys.argv) > 1 else str(HERE / "store")
    task = sys.argv[2] if len(sys.argv) > 2 else "threejs webgl2 pbr lighting"
    client = StdioClient([sys.executable, str(HERE / "minimal_mcp_server.py"), store])
    out: dict = {}
    try:
        out["initialize"] = client.request(
            "initialize",
            {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "p0-probe", "version": "0.1"},
            },
        )
        client.notify("notifications/initialized")
        out["tools"] = [t["name"] for t in client.request("tools/list")["result"]["tools"]]
        search = client.request("tools/call", {"name": "search_skills", "arguments": {"task": task, "limit": 3}})
        out["search"] = json.loads(search["result"]["content"][0]["text"])
        top_id = None
        if out["search"]["data"]["candidates"]:
            top_id = out["search"]["data"]["candidates"][0]["id"]
        if top_id:
            load = client.request("tools/call", {"name": "load_skill", "arguments": {"id": top_id}})
            out["load"] = json.loads(load["result"]["content"][0]["text"])
    finally:
        client.close()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
