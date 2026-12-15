#!/usr/bin/env python3
"""Generate N synthetic skills for the P0 footprint experiment.

Writes to:
  <out_native>/.agents/skills/skill-XXX/SKILL.md   (for Codex native discovery)
  <out_store>/skill-XXX/SKILL.md                   (for the MCP skill store)
"""
from __future__ import annotations

import sys
from pathlib import Path

TOPICS = [
    ("threejs", "WebGL2 rendering, PBR materials, lighting and shader optimization for Three.js browser games"),
    ("blender", "Blender modeling, UVs, texture baking, GLB export and mesh optimization for game assets"),
    ("game-ui", "HUD layout, Canvas/Pixi UI widgets, touch input and responsive game menus"),
    ("physics", "Character controllers, vehicle physics, collision layers and fixed-step simulation"),
    ("audio", "Spatial audio, background music transitions and minimal WebAudio integration"),
    ("performance", "Draw call reduction, instancing, texture compression and frame-time budgeting"),
]


def make_skill(i: int) -> tuple[str, str, str]:
    topic, desc = TOPICS[i % len(TOPICS)]
    name = f"skill-{i:03d}-{topic}"
    body = (
        f"# {name}\n\n"
        f"This skill covers {desc}.\n\n"
        "1. Inspect the current project constraints first.\n"
        "2. Apply the recommended workflow for this topic.\n"
        "3. Verify with automated checks and record evidence.\n"
    )
    return name, desc + f" (catalog entry {i:03d})", body


def write(out: Path, i: int, native: bool) -> None:
    name, desc, body = make_skill(i)
    if native:
        d = out / ".agents" / "skills" / name
    else:
        d = out / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {desc}\nlicense: MIT\n---\n\n{body}",
        encoding="utf-8",
    )


def main() -> int:
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    native_out = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("/tmp/skillman-exp/native-200")
    store_out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path("/tmp/skillman-exp/store-200")
    for i in range(n):
        write(native_out, i, native=True)
        write(store_out, i, native=False)
    print(f"generated {n} skills -> {native_out} and {store_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
