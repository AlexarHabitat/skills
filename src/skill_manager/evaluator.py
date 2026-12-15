"""Retrieval evaluation and scale benchmark."""
from __future__ import annotations

import json
import shutil
import tempfile
import time
from pathlib import Path

from . import registry, router


def _pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 2)


def load_tasks(path: Path) -> list[dict]:
    tasks = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        tasks.append(json.loads(line))
    return tasks


def evaluate_tasks(conn, home: Path, tasks: list[dict]) -> dict:
    latencies: list[float] = []
    failures: list[dict] = []
    forbidden_hits: list[dict] = []
    deterministic_all = True
    passed = 0
    for task in tasks:
        t0 = time.perf_counter()
        r1 = router.search(
            conn, home, task=task["task"], phase=task.get("phase"),
            profile_name=task.get("profile"), constraints=task.get("constraints"), limit=5,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(elapsed_ms)
        r2 = router.search(
            conn, home, task=task["task"], phase=task.get("phase"),
            profile_name=task.get("profile"), constraints=task.get("constraints"), limit=5,
        )
        ids1 = [c["id"] for c in r1.get("data", {}).get("candidates", [])]
        ids2 = [c["id"] for c in r2.get("data", {}).get("candidates", [])]
        deterministic = ids1 == ids2
        if not deterministic:
            deterministic_all = False
        expected = task.get("expected_ids") or []
        forbidden = task.get("forbidden_ids") or []
        if task.get("expected_empty"):
            ok = len(ids1) == 0
        else:
            ok = any(e in ids1 for e in expected)
        fhits = [f for f in forbidden if f in ids1]
        if fhits:
            forbidden_hits.append({"id": task["id"], "forbidden_in_top": fhits, "got": ids1})
        if ok:
            passed += 1
        else:
            failures.append({
                "id": task["id"], "task": task["task"], "expected": expected,
                "expected_empty": bool(task.get("expected_empty")), "got": ids1,
                "profile": task.get("profile"),
            })
    total = len(tasks)
    return {
        "total": total,
        "passed": passed,
        "recall_at_5": round(passed / total, 4) if total else 0.0,
        "forbidden_hits": forbidden_hits,
        "deterministic": deterministic_all,
        "latency_ms": {
            "p50": _pct(latencies, 50), "p95": _pct(latencies, 95),
            "mean": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
            "max": round(max(latencies), 2) if latencies else 0.0,
        },
        "failures": failures,
    }


TOPICS = [
    ("threejs", "lighting pbr materials shader webgl2 rendering performance"),
    ("blender", "mesh modeling uv texture bake export glb animation rigging"),
    ("ui", "hud interface touch layout canvas mobile buttons menu"),
    ("physics", "character controller vehicle collision fixed step simulation"),
    ("audio", "sound spatial music effects audio"),
    ("qa", "test playtest release debug profiler optimization"),
]


def run_scale_benchmark(n: int = 1000, queries: int = 40) -> dict:
    from .db import connect, init_workspace

    tmp = Path(tempfile.mkdtemp(prefix="skillman-scale-"))
    home = tmp / "home"
    try:
        init_workspace(home)
        conn = connect(home)
        root = tmp / "catalog"
        for i in range(n):
            topic, words = TOPICS[i % len(TOPICS)]
            name = f"skill-{i:04d}-{topic}"
            d = root / name
            d.mkdir(parents=True, exist_ok=True)
            desc = f"Game development skill for {topic}: {words}. Catalog entry {i:04d}."
            (d / "SKILL.md").write_text(
                f"---\nname: {name}\ndescription: {desc}\nlicense: MIT\n---\n\n# {name}\n\n{words}.\n"
                "Follow the workflow, verify results and record evidence.\n",
                encoding="utf-8",
            )
        registry.import_path(conn, home, root, namespace="scale", status="imported")
        qlist = []
        for i in range(queries):
            topic, words = TOPICS[i % len(TOPICS)]
            wl = words.split()
            qlist.append(f"{wl[i % len(wl)]} {wl[(i + 1) % len(wl)]} 技能")
        latencies = []
        for q in qlist:
            t0 = time.perf_counter()
            router.search(conn, home, task=q, limit=5)
            latencies.append((time.perf_counter() - t0) * 1000.0)
        conn.close()
        return {
            "n": n, "queries": queries,
            "p50_ms": _pct(latencies, 50), "p95_ms": _pct(latencies, 95),
            "mean_ms": round(sum(latencies) / len(latencies), 2) if latencies else 0.0,
            "max_ms": round(max(latencies), 2) if latencies else 0.0,
        }
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
