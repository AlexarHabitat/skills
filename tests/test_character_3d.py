"""Offline coverage for the character catalog, local workflows and Chinese routing."""
import json
import unittest

from common import ROOT, cleanup, make_skill, new_home
from skill_manager import registry, router
from skill_manager.db import connect


def curated(name):
    return json.loads((ROOT / "curated" / f"{name}.json").read_text(encoding="utf-8"))


class CharacterCatalogTests(unittest.TestCase):
    def test_pinned_sources_and_annotations(self):
        annotations = curated("annotations")["annotations"]
        mcp = curated("mcp")
        self.assertIn("character-3d", {d["id"] for d in mcp["directions"]})
        self.assertTrue({"posewear-mcp", "humanoit-mcp"} <= set(mcp["direction_mcp"]["character-3d"]))
        sources = {s["namespace"]: s for s in curated("sources")["sources"]}
        for ns, count in [("humanoit", 13), ("posewear", 1), ("sleepy-zone", 1)]:
            source = sources[ns]
            self.assertRegex(source["commit"], r"^[a-f0-9]{40}$")
            self.assertEqual(len(source["skills"]), count)
            self.assertTrue(all("character-3d" in sk["directions"] for sk in source["skills"]))
        self.assertEqual(sources["sleepy-zone"]["license"], "PolyForm-Noncommercial-1.0.0")
        ids = set()
        for source in sources.values():
            for skill in source["skills"]:
                if "character-3d" not in skill["directions"]:
                    continue
                sid = skill["id"]
                self.assertNotIn(sid, ids)
                ids.add(sid)
                for key in ("directions", "keywords", "score", "level", "reason", "mcp"):
                    self.assertEqual(skill[key], annotations[sid][key], (sid, key))
                self.assertTrue(set(skill["mcp"]) <= set(mcp["mcps"]))
        self.assertEqual(ids, {k for k, v in annotations.items() if "character-3d" in v["directions"]})

    def test_local_workflows_and_rehearsal_sheet(self):
        home = new_home()
        self.addCleanup(cleanup, home)
        conn = connect(home)
        self.addCleanup(conn.close)
        result = registry.import_path(conn, home, ROOT / ".opencode" / "skills", namespace="local")
        self.assertEqual(result["failed"], 0)
        queries = {
            "2D 立绘转 3D 角色": "character-3d-handoff",
            "服装制版与坐姿穿模": "garment-pattern-fitting",
            "NeDO 布料烘焙": "nedo-cloth-baking",
            "ClothLab 3D": "threejs-runtime-cloth",
            "Mixamo 多人动作重定向": "threejs-character-acting",
            "VRM 说话口型同步": "vrm-dialogue-animation",
            "五人同屏固定镜头对话": "fixed-camera-3d-staging",
        }
        expected = {"local." + name for name in queries.values()}
        self.assertTrue(expected <= {s["id"] for s in router.list_skills(conn, direction="character-3d")})
        self.assertTrue(expected <= set(curated("annotations")["annotations"]))
        for query, name in queries.items():
            with self.subTest(query=query):
                ids = router.search(conn, home, query, direction="character-3d")["data"]["candidates"]
                self.assertEqual(ids[0]["id"], "local." + name)
        sid = "local.fixed-camera-3d-staging"
        ref = "references/five-person.md"
        loaded = router.load_skill(conn, home, sid)["data"]
        self.assertIn(ref, {r["path"] for r in loaded["refs"]})
        self.assertIn("五人排练单", router.get_reference(conn, home, sid, ref)["data"]["content"])

    def test_chinese_queries_for_english_skills(self):
        home = new_home()
        self.addCleanup(cleanup, home)
        conn = connect(home)
        self.addCleanup(conn.close)
        root = home.parent / "english"
        queries = {"捏脸": "face", "换装": "clothing", "发型": "hair", "体型": "body"}
        for name in queries.values():
            make_skill(root, name, "humanoit-" + name, "Adjust " + name)
        registry.import_path(conn, home, root, namespace="demo")
        for query, name in queries.items():
            with self.subTest(query=query):
                top = router.search(conn, home, "Humanoit " + query)["data"]["candidates"][0]
                self.assertEqual(top["id"], "demo.humanoit-" + name)
