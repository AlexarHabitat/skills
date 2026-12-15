#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Small CLI for the FairyGUI MCPBridge file queue.

Works without an MCP client: the FairyGUI editor's MCPBridge plugin polls
`<UIProject>/plugins/MCPBridge/bridge/commands/*.json` and writes results to
`bridge/results/`.

Examples:
    py fg_editor.py reload
    py fg_editor.py list-components Cards
    py fg_editor.py open Cards CardsRoot
    py fg_editor.py switch page 0
    py fg_editor.py screenshot CardsRoot
    py fg_editor.py save
    py fg_editor.py publish Cards
"""
from __future__ import annotations

import json
import os
import sys
import time
import uuid
from pathlib import Path

DEFAULT_PROJECT = Path(__file__).resolve().parents[4] / "UIProject"


def project_dir() -> Path:
    return Path(os.environ.get("UI_PROJECT_PATH", DEFAULT_PROJECT)).resolve()


def bridge_dir() -> Path:
    return project_dir() / "plugins" / "MCPBridge" / "bridge"


def send(action: str, params: dict | None = None, timeout: float = 10.0):
    cmd_dir = bridge_dir() / "commands"
    res_dir = bridge_dir() / "results"
    cmd_dir.mkdir(parents=True, exist_ok=True)
    res_dir.mkdir(parents=True, exist_ok=True)
    cid = "cmd_" + uuid.uuid4().hex[:8]
    payload = {"id": cid, "action": action,
               "params": params or {}, "timeout": int(timeout * 1000)}
    (cmd_dir / f"{cid}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    rf = res_dir / f"{cid}.json"
    end = time.time() + timeout
    while time.time() < end:
        if rf.exists():
            try:
                data = json.loads(rf.read_text(encoding="utf-8"))
                rf.unlink(missing_ok=True)
                return data
            except Exception:
                pass
        time.sleep(0.1)
    (cmd_dir / f"{cid}.json").unlink(missing_ok=True)
    return {"id": cid, "status": "timeout"}


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[1]
    if cmd == "reload":
        r = send("reload", {}, 10)
    elif cmd == "list-packages":
        r = send("list_packages")
    elif cmd == "list-components":
        r = send("list_components", {"package_name": argv[2]})
    elif cmd == "open":
        r = send("open_component",
                 {"package_name": argv[2], "component_name": argv[3]})
    elif cmd == "preview":
        r = send("preview",
                 {"package_name": argv[2], "component_name": argv[3]})
    elif cmd == "switch":
        params = {"controller_name": argv[2]}
        if len(argv) > 3:
            params["page_index"] = int(argv[3])
        r = send("switch_controller", params)
    elif cmd == "list-controllers":
        r = send("list_controllers")
    elif cmd == "screenshot":
        r = send("screenshot", {"target": "preview",
                                "save_name": argv[2]}, 15)
    elif cmd == "save":
        r = send("save")
    elif cmd == "close":
        r = send("close")
    elif cmd == "publish":
        r = send("publish_package", {"package_name": argv[2]}, 60)
    elif cmd == "start-test":
        r = send("start_test",
                 {"package_name": argv[2], "component_name": argv[3]}, 20)
    elif cmd == "stop-test":
        r = send("stop_test")
    else:
        print(f"unknown command: {cmd}")
        return 2
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r.get("status") == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
