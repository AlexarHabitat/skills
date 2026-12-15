import json
import subprocess
import sys
import unittest

from common import ROOT, cleanup, import_samples, new_home
from skill_manager import adapters, registry
from skill_manager.db import connect


class McpStdioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = new_home()
        conn, _ = import_samples(cls.home)
        registry.apply_annotations(conn, {
            "gamedev.threejs-pbr": {"directions": ["threejs-rendering"], "keywords": ["PBR", "光照"], "score": 92},
            "gamedev.webgl2-shaders": {"directions": ["threejs-rendering"], "keywords": ["GLSL"], "score": 80},
            "gamedev.game-hud": {"directions": ["canvas-dom-ui"], "keywords": ["HUD"], "score": 85},
        })
        conn.close()
        cls.proc = subprocess.Popen(
            [sys.executable, str(ROOT / "skillman.py"), "serve-mcp", "--home", str(cls.home)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", cwd=str(ROOT),
        )
        cls._id = 0

    @classmethod
    def tearDownClass(cls):
        if cls.proc.stdin:
            cls.proc.stdin.close()
        cls.proc.wait(timeout=10)
        cleanup(cls.home)

    @classmethod
    def send(cls, method, params=None, notify=False):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if not notify:
            cls._id += 1
            msg["id"] = cls._id
        cls.proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        cls.proc.stdin.flush()
        if notify:
            return None
        line = cls.proc.stdout.readline()
        if not line:
            raise RuntimeError("MCP server closed: " + (cls.proc.stderr.read() if cls.proc.stderr else ""))
        return json.loads(line)

    @classmethod
    def call_tool(cls, name, arguments):
        resp = cls.send("tools/call", {"name": name, "arguments": arguments})
        payload = resp["result"]
        data = json.loads(payload["content"][0]["text"])
        return payload.get("isError"), data

    def test_01_handshake_and_tools(self):
        init = self.send("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                        "clientInfo": {"name": "unit-test", "version": "0.1"}})
        self.assertEqual(init["result"]["protocolVersion"], "2025-06-18")
        self.send("notifications/initialized", {}, notify=True)
        tools = self.send("tools/list")["result"]["tools"]
        names = [t["name"] for t in tools]
        self.assertEqual(sorted(names), sorted([
            "search_skills", "resolve_skills", "load_skill",
            "list_references", "get_reference", "report_result",
        ]))
        self.assertIn("inputSchema", tools[0])

    def test_02_search_load_references_report(self):
        is_err, res = self.call_tool("search_skills", {"task": "光照 PBR 材质", "profile": "threejs-browser", "limit": 5})
        self.assertFalse(is_err)
        self.assertEqual(res["status"], "ok")
        ids = [c["id"] for c in res["data"]["candidates"]]
        self.assertIn("gamedev.threejs-pbr", ids)

        is_err, loaded = self.call_tool("load_skill", {"id": "gamedev.threejs-pbr", "run_id": "mcp-run-1"})
        self.assertFalse(is_err)
        self.assertIn("# Three.js WebGL2 PBR", loaded["data"]["content"])

        _, refs = self.call_tool("list_references", {"id": "gamedev.threejs-pbr"})
        self.assertTrue(any(r["path"] == "references/checklist.md" for r in refs["data"]["refs"]))

        _, ref = self.call_tool("get_reference", {"id": "gamedev.threejs-pbr", "relative_path": "references/checklist.md"})
        self.assertIn("PBR Checklist", ref["data"]["content"])

        is_err, bad = self.call_tool("get_reference", {"id": "gamedev.threejs-pbr", "relative_path": "../x"})
        self.assertTrue(is_err)
        self.assertEqual(bad["error_code"], "PATH_TRAVERSAL")

        is_err, resolved = self.call_tool("resolve_skills", {"ids": ["gamedev.threejs-postfx"], "profile": "threejs-browser"})
        self.assertFalse(is_err)
        self.assertEqual([s["id"] for s in resolved["data"]["skills"]],
                         ["gamedev.webgl2-shaders", "gamedev.threejs-postfx"])

        is_err, rep = self.call_tool("report_result", {"run_id": "mcp-run-1", "status": "ok",
                                                       "metrics": {"score": 1}, "evidence": {"note": "test"}})
        self.assertFalse(is_err)
        self.assertEqual(rep["data"]["run_id"], "mcp-run-1")

    def test_03_unknown_tool_and_empty_search(self):
        is_err, data = self.call_tool("search_skills", {"task": "量子期货套利"})
        self.assertFalse(is_err)
        self.assertEqual(data["data"]["candidates"], [])
        is_err, data = self.call_tool("no_such_tool", {})
        self.assertTrue(is_err)
        self.assertEqual(data["error_code"], "UNKNOWN_TOOL")

    def test_05_annotation_filters_over_mcp(self):
        is_err, res = self.call_tool("search_skills", {
            "task": "光照 PBR", "direction": "threejs-rendering", "min_score": 90, "sort": "recommend"})
        self.assertFalse(is_err)
        ids = [c["id"] for c in res["data"]["candidates"]]
        self.assertEqual(ids[0], "gamedev.threejs-pbr")
        top = res["data"]["candidates"][0]
        self.assertEqual(top["recommend_score"], 92)
        self.assertEqual(top["directions"], ["threejs-rendering"])

        is_err, res2 = self.call_tool("search_skills", {"task": "光照 PBR", "direction": "canvas-dom-ui"})
        self.assertFalse(is_err)
        self.assertNotIn("gamedev.threejs-pbr", [c["id"] for c in res2["data"]["candidates"]])

    def test_04_logs_and_db_side_effects(self):
        self.send("ping")
        conn = connect(self.home)
        try:
            n_act = conn.execute("SELECT COUNT(*) AS n FROM activations WHERE run_id='mcp-run-1'").fetchone()["n"]
            n_eval = conn.execute("SELECT COUNT(*) AS n FROM evaluations WHERE run_id='mcp-run-1'").fetchone()["n"]
        finally:
            conn.close()
        self.assertEqual(n_act, 1)
        self.assertEqual(n_eval, 1)
        log = (self.home / "logs" / "mcp.log").read_text(encoding="utf-8")
        self.assertIn("tools/call", log)
        self.assertIn("search_skills", log)


class CliAndAdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = new_home()
        conn, _ = import_samples(cls.home)
        conn.close()

    @classmethod
    def tearDownClass(cls):
        cleanup(cls.home)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "skillman.py"), "--home", str(self.home), *args],
            capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT),
        )

    def test_cli_search_show_doctor(self):
        r = self.run_cli("search", "光照", "PBR", "--profile", "threejs-browser", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertIn("gamedev.threejs-pbr", [c["id"] for c in data["data"]["candidates"]])

        r = self.run_cli("show", "gamedev.threejs-pbr", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        detail = json.loads(r.stdout)
        self.assertEqual(detail["original_name"], "threejs-pbr")
        self.assertEqual(detail["compat"]["verification"], "verified")

        r = self.run_cli("doctor")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_cli_conflict_nonzero_and_error_code(self):
        r = self.run_cli("resolve", "gamedev.threejs-pbr", "gamedev.legacy-phong-lighting",
                         "--profile", "threejs-browser", "--json")
        self.assertEqual(r.returncode, 1)
        data = json.loads(r.stdout)
        self.assertEqual(data["error_code"], "CONFLICT")

    def test_adapter_snippets(self):
        codex = adapters.config_snippet("codex", self.home)
        self.assertIn("[mcp_servers.skill_manager]", codex["snippet"])
        self.assertIn("serve-mcp", codex["snippet"])
        oc = adapters.config_snippet("opencode", self.home)
        obj = json.loads(oc["snippet"])
        self.assertEqual(obj["mcp"]["servers"]["skill_manager"]["type"], "local")
        self.assertIn("skill_manager", obj["mcp"]["servers"])
        claude = json.loads(adapters.config_snippet("claude-code", self.home)["snippet"])
        self.assertIn("mcpServers", claude)
        boot = adapters.bootstrap_text("threejs-douyin")
        self.assertIn("search_skills", boot)
        self.assertIn("threejs-douyin", boot)
        det = adapters.detect_installations()
        self.assertEqual(len(det), 4)


if __name__ == "__main__":
    unittest.main()
