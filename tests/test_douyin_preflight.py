"""Regression checks for the bundled Douyin release preflights."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parents[1] / ".opencode/skills/threejs-douyin-minigame/scripts"
MIB = 1024 * 1024


class DouyinPreflightTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_check(self, script, expected, *args):
        result = subprocess.run([sys.executable, SCRIPTS / script, *args], capture_output=True)
        self.assertEqual(result.returncode, expected, (result.stdout, result.stderr))
        return result.stdout

    def test_main_and_total_are_independent(self):
        game = self.root / "game.json"
        game.write_text(json.dumps({"subPackages": [{"root": "a/"}, {"root": "b.js"}]}))
        (self.root / "a").mkdir()
        main = self.root / "game.js"
        for name, size in [("game.js", 4*MIB - game.stat().st_size),
                           ("a/game.js", 8*MIB), ("b.js", 8*MIB)]:
            with (self.root / name).open("wb") as f:
                f.truncate(size)
        self.run_check("check_package.py", 0, self.root)
        (self.root / "a/extra").write_bytes(b"x")
        self.run_check("check_package.py", 1, self.root)
        (self.root / "a/game.js").write_bytes(b"")
        with main.open("ab") as f:
            f.write(b"x")
        self.run_check("check_package.py", 1, self.root)
        game.write_text("{}")
        self.assertIn(b"entry=unmeasured", self.run_check("check_package.py", 0, self.root))

    def test_directory_is_not_entry_package(self):
        (self.root / "game.json").write_bytes(b"{}")
        with (self.root / "game.js").open("wb") as f:
            f.truncate(10549564)
        with (self.root / "assets.bin").open("wb") as f:
            f.truncate(19887635 - 10549564 - 2)
        result = self.run_check("check_package.py", 0, self.root)
        self.assertIn(b"local_total=19887635/", result)
        self.assertIn(b"entry=unmeasured", result)
        with (self.root / "extra").open("wb") as f:
            f.truncate(20*MIB - 19887635 + 1)
        self.run_check("check_package.py", 1, self.root)

    def test_report_takes_precedence(self):
        (self.root / "game.json").write_text("{}")
        (self.root / "game.js").touch()
        for entry, total, code in [(4*MIB, 20*MIB, 0), (4*MIB+1, 20*MIB, 1),
                                   (4*MIB, 20*MIB+1, 1), (5, 4, 2)]:
            result = self.run_check("check_package.py", code, self.root,
                                    "--entry-bytes", str(entry), "--local-bytes", str(total))
            if code == 0:
                self.assertIn(b"other_local=16777216", result)

    def test_reject_ambiguous_or_missing_roots(self):
        (self.root / "game.js").touch()
        (self.root / "extra.js").touch()
        for roots in (["extra.js", "extra.js"], ["../"], ["missing/"]):
            (self.root / "game.json").write_text(json.dumps({"subPackages": [{"root": p} for p in roots]}))
            self.run_check("check_package.py", 2, self.root)

    def test_reject_remote_code_before_export(self):
        manifest = self.root / "manifest.json"
        stage = self.root / "stage"
        stage.mkdir()
        export = self.root / "export"
        for name, content in [("worker.abc.js", b"postMessage(1)"), ("decoder.wasm.br", b"bytes"),
                              ("module.bin", b"\x00asm"), ("intro.html", b" " * 8192 + b"<script>boot()</script>"),
                              ("test.svg", b'<svg onload="init()">'), ("mesh.glb", b"glTF")]:
            with self.subTest(name=name):
                (stage / name).write_bytes(content)
                manifest.write_text(json.dumps({
                    "platform": "douyin", "strategy": "remote", "version": "v1",
                    "baseUrl": "https://example.org/game/douyin/v1/",
                    "files": {name: {"sha256": hashlib.sha256(content).hexdigest(), "size": len(content)}}
                }))
                allowed = name == "mesh.glb"
                self.run_check("check_remote.py", 0 if allowed else 1, manifest, stage, "--export", export)
                self.assertEqual(export.exists(), allowed)
        self.assertEqual([p.name for p in export.iterdir()], ["mesh.glb"])
