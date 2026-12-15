#!/usr/bin/env python3
"""Generate the built-in sample skill catalog under samples/skills/."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "samples" / "skills"

# name: (description, tags, phases, triggers, compatibility, relations, body, refs)
S = {
    "threejs-pbr": (
        "Three.js WebGL2 PBR rendering: physically based materials, HDR environment lighting, ACES tone mapping and mobile shadow optimization. 中文：Three.js 的 PBR 材质、光照、环境贴图与阴影优化。",
        ["threejs", "webgl2", "pbr", "lighting", "material", "rendering"],
        ["render", "rendering", "polish"],
        "pbr, lighting, materials, environment map, tone mapping",
        {"renderer": ["webgl2"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {"alternatives": ["legacy-phong-lighting"]},
        "# Three.js WebGL2 PBR\n\n1. Use MeshStandardMaterial or MeshPhysicalMaterial; do not mix legacy Phong materials in a PBR pipeline.\n2. Generate an environment map with PMREMGenerator and assign scene.environment.\n3. Set renderer.toneMapping = ACESFilmicToneMapping and renderer.outputColorSpace = SRGBColorSpace.\n4. Keep shadow map size <= 2048 on mobile and reuse one directional light as key light.\n5. Verify: draw calls stay within budget and no shader compilation warnings appear.\n",
        {"references/checklist.md": "# PBR Checklist\n\n- [ ] scene.environment assigned\n- [ ] tone mapping set\n- [ ] shadow map <= 2048\n"},
    ),
    "webgl2-shaders": (
        "Custom WebGL2 / GLSL shaders for Three.js effects, vertex animation and post effects without relying on external libraries. 中文：WebGL2 着色器与 GLSL 特效编写。",
        ["shader", "glsl", "webgl2", "threejs", "postfx"],
        ["render", "polish"],
        "shader, glsl, vertex, fragment, uniforms",
        {"renderer": ["webgl2"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# WebGL2 Shaders\n\n1. Write GLSL ES 3.0 shaders and load them with ShaderMaterial.\n2. Keep uniforms minimal; reuse one time uniform across materials.\n3. Avoid dynamic branching in fragment shaders on mobile.\n4. Verify with a reference screenshot and frame-time check.\n",
        {"references/glsl-notes.md": "# GLSL ES 3.0 notes\n\nUse `in`/`out`, explicit precision qualifiers.\n"},
    ),
    "threejs-performance": (
        "Three.js performance optimization: draw call reduction, instancing, texture compression, frame-time budgeting and profiler-driven fixes. 中文：Three.js 性能优化、Draw Call 合并与帧率调优。",
        ["performance", "optimization", "threejs", "webgl2", "profiling"],
        ["optimization", "polish", "release"],
        "performance, fps, draw calls, instancing, memory",
        {"renderer": ["webgl2"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# Three.js Performance\n\n1. Measure with renderer.info and a frame-time budget before changing code.\n2. Merge static geometry and use InstancedMesh for repeated props.\n3. Compress textures (KTX2/Basis) and cap max texture size on mobile.\n4. Verify: record before/after FPS, draw calls and memory.\n",
        {"references/metrics.md": "# Metrics\n\nRecord FPS, draw calls, triangles, JS heap and texture memory.\n"},
    ),
    "threejs-postfx": (
        "Three.js post-processing pipeline with EffectComposer, bloom, depth of field and tone mapping for cinematic look. 中文：Three.js 后期特效 Bloom 与电影感调色。",
        ["postfx", "postprocessing", "threejs", "bloom", "rendering"],
        ["polish", "render"],
        "postprocessing, bloom, dof, composer",
        {"renderer": ["webgl2"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {"depends_on": ["webgl2-shaders"]},
        "# Three.js Post-processing\n\n1. Build an EffectComposer with RenderPass and UnrealBloomPass.\n2. Enable MSAA via WebGLRenderTarget samples where supported.\n3. Keep resolution <= devicePixelRatio 2 on mobile.\n4. Verify visual quality and frame time.\n",
        {},
    ),
    "game-hud": (
        "Game HUD and UI layout for web games: health bars, minimap, menus and responsive canvas UI without DOM. 中文：游戏 HUD 界面布局、血条、小地图与菜单。",
        ["hud", "ui", "layout", "canvas", "menu"],
        ["ui", "polish"],
        "hud, health bar, minimap, menu, ui layout",
        {"renderer": ["webgl2"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {"alternatives": ["canvas-ui"]},
        "# Game HUD\n\n1. Design HUD in safe-area coordinates; keep touch targets >= 44px.\n2. Render HUD with sprites or a separate orthographic scene.\n3. Update text only when values change to avoid GC.\n4. Verify on small and large screens.\n",
        {"references/hud-layout.md": "# HUD Layout\n\nAnchor health top-left, score top-center, controls bottom corners.\n"},
    ),
    "touch-input": (
        "Touch input and virtual joystick controls for mobile web games and Douyin mini games. 中文：移动端触控输入、虚拟摇杆与手势控制。",
        ["touch", "input", "mobile", "joystick", "controls"],
        ["gameplay", "ui"],
        "touch, joystick, tap, swipe, gesture",
        {"renderer": ["webgl2"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# Touch Input\n\n1. Bind touchstart/touchmove/touchend on the canvas with passive listeners.\n2. Provide a virtual joystick with dead-zone and pointer capture.\n3. Normalize coordinates by devicePixelRatio and safe area.\n4. Verify multi-touch (move + look) does not conflict.\n",
        {},
    ),
    "canvas-ui": (
        "Canvas-based UI widgets for mini games without DOM: buttons, dialogs, lists and text rendering. 中文：无需 DOM 的 Canvas UI 控件与弹窗。",
        ["ui", "canvas", "widgets", "minigame", "hud"],
        ["ui", "polish"],
        "canvas ui, button, dialog, no dom",
        {"renderer": ["webgl2", "canvas2d"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# Canvas UI\n\n1. Draw UI onto a 2D canvas overlay or offscreen canvas texture.\n2. Implement a hit-test registry for buttons and modal dialogs.\n3. Support focus and pressed states for touch.\n4. Verify no DOM access is used (mini-game environments).\n",
        {},
    ),
    "douyin-minigame-adapter": (
        "Adapt a Three.js project to Douyin mini games (WebGL2, no DOM): canvas creation, asset loading, lifecycle and memory rules. 中文：抖音小游戏适配，WebGL2/无 DOM/包体与生命周期。",
        ["douyin", "minigame", "adapter", "webgl2", "mobile"],
        ["setup", "release"],
        "douyin, mini game, tt API, no dom, package size",
        {"renderer": ["webgl2"], "platform": ["douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# Douyin Mini Game Adapter\n\n1. Create the canvas via dt.createCanvas() instead of document.createElement.\n2. Replace window/document assumptions; polyfill only what is needed.\n3. Keep main package under the platform limit; lazy-load assets.\n4. Verify with the platform simulator and real device.\n",
        {"references/minigame-limits.md": "# Limits\n\nNo DOM, no arbitrary eval, limited memory. WebGL2 context via canvas.\n"},
    ),
    "legacy-phong-lighting": (
        "Legacy Three.js Phong/Blinn-Phong lighting pipeline for simple stylized scenes; conflicts with PBR pipeline. 中文：传统 Phong 光照管线（与 PBR 互斥）。",
        ["legacy", "lighting", "phong", "threejs", "webgl2"],
        ["render"],
        "phong, blinn, legacy lighting",
        {"renderer": ["webgl2"], "platform": ["browser"], "requires_dom": False, "engines": ["threejs"]},
        {"conflicts_with": ["threejs-pbr"]},
        "# Legacy Phong Lighting\n\n1. Use MeshPhongMaterial with a few point and directional lights.\n2. Do not mix with PBR materials in the same pipeline.\n3. Verify styling consistency.\n",
        {},
    ),
    "game-visual-design": (
        "Game visual design and art direction: color scripts, lighting mood, silhouette readability and reference boards. 中文：游戏视觉设计与美术方向、配色与氛围。",
        ["art", "visual", "design", "color", "direction"],
        ["art-direction", "planning"],
        "art direction, color script, mood board, visual style",
        {"renderer": ["webgl2"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# Game Visual Design\n\n1. Write a one-paragraph visual target and 3 reference images.\n2. Choose a 5-color palette and lighting mood.\n3. Check silhouette readability at game camera distance.\n4. Verify with a greybox screenshot before asset production.\n",
        {},
    ),
    "blender-glb-export": (
        "Export game-ready GLB assets from Blender: apply transforms, bake PBR textures, pack ORM maps and validate the glTF. 中文：Blender 导出 GLB、应用变换、烘焙贴图与校验。",
        ["blender", "export", "glb", "gltf", "asset"],
        ["asset-production", "release"],
        "glb export, gltf, apply transform, pack textures",
        {"renderer": [], "platform": ["desktop"], "requires_dom": False, "engines": ["blender"]},
        {"depends_on": ["blender-material-bake"]},
        "# Blender GLB Export\n\n1. Apply all transforms and set unit scale to meters.\n2. Bake BaseColor/Normal/ORM and pack them into the GLB.\n3. Export with bpy.ops.export_scene.gltf(export_format='GLB', export_apply=True).\n4. Validate with the glTF validator and check triangle budget.\n",
        {"references/export-checklist.md": "# Export Checklist\n\n- [ ] transforms applied\n- [ ] textures baked and packed\n- [ ] glTF validator passes\n"},
    ),
    "blender-material-bake": (
        "Bake PBR textures in Blender (BaseColor, Roughness, Metallic, Normal, AO) and pack ORM channels for GLB export. 中文：Blender 材质烘焙与 PBR 贴图打包。",
        ["blender", "bake", "texture", "pbr", "material"],
        ["asset-production"],
        "bake, texture, pbr, ao, normal map",
        {"renderer": [], "platform": ["desktop"], "requires_dom": False, "engines": ["blender"]},
        {},
        "# Blender Material Bake\n\n1. Create a target image per channel at the required resolution.\n2. Select the object, set Cycles bake type and bake.\n3. Pack ORM (AO/Roughness/Metallic) into RGB channels.\n4. Verify the baked maps look correct on the export mesh.\n",
        {},
    ),
    "blender-mesh-optimization": (
        "Blender mesh optimization for games: retopology, decimation, LOD generation and triangle budget checks. 中文：Blender 网格优化、重拓扑、LOD 与面数预算。",
        ["blender", "mesh", "optimization", "lod", "retopology"],
        ["asset-production", "optimization"],
        "mesh, decimate, lod, retopology, triangle budget",
        {"renderer": [], "platform": ["desktop"], "requires_dom": False, "engines": ["blender"]},
        {},
        "# Blender Mesh Optimization\n\n1. Set a triangle budget per asset class.\n2. Retopologize or decimate while preserving silhouette.\n3. Generate LOD1/LOD2 and name them consistently.\n4. Verify triangle and texture budgets.\n",
        {},
    ),
    "character-controller": (
        "Third-person character controller in Three.js: movement, jumping, ground detection and animation state machine. 中文：角色控制器、移动跳跃与动画状态机。",
        ["character", "controller", "physics", "threejs", "gameplay"],
        ["gameplay"],
        "character controller, movement, jump, state machine",
        {"renderer": ["webgl2"], "platform": ["browser"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# Character Controller\n\n1. Build a capsule collider and fixed-step physics update.\n2. Implement movement, jump and grounded checks.\n3. Drive animation states from velocity and input.\n4. Verify on ramps, stairs and moving platforms.\n",
        {},
    ),
    "vehicle-physics": (
        "Arcade vehicle physics in Three.js: raycast suspension, wheel friction, steering and drift tuning. 中文：载具物理、悬挂、轮胎摩擦与漂移调校。",
        ["vehicle", "physics", "car", "threejs", "gameplay"],
        ["gameplay"],
        "vehicle, suspension, steering, drift, wheel",
        {"renderer": ["webgl2"], "platform": ["browser"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# Vehicle Physics\n\n1. Model four wheels with raycast suspension.\n2. Apply engine force and lateral friction per wheel.\n3. Tune steering and drift parameters with telemetry.\n4. Verify at low and high frame rates.\n",
        {},
    ),
    "spatial-audio": (
        "WebAudio spatial audio for web games: positional sound, music transitions and mobile autoplay constraints. 中文：空间音频、音乐切换与移动端音频限制。",
        ["audio", "sound", "webaudio", "music", "threejs"],
        ["gameplay", "polish"],
        "audio, sound, music, positional audio",
        {"renderer": ["webgl2"], "platform": ["browser", "douyin-minigame"], "requires_dom": False, "engines": ["threejs"]},
        {},
        "# Spatial Audio\n\n1. Resume AudioContext after the first user gesture.\n2. Use PannerNode for positional effects and a music bus with crossfade.\n3. Preload short effects; stream long music.\n4. Verify on mobile browsers and mini-game runtimes.\n",
        {},
    ),
    "webgpu-compute": (
        "WebGPU compute shaders and render pipeline for particle systems. Requires WebGPU, not WebGL2. 中文：WebGPU 计算着色器与粒子系统（不兼容 WebGL2）。",
        ["webgpu", "compute", "particle", "shader", "rendering"],
        ["render", "polish"],
        "webgpu, compute shader, particle, wgsl",
        {"renderer": ["webgpu"], "platform": ["browser"], "requires_dom": True, "engines": ["threejs"]},
        {},
        "# WebGPU Compute\n\n1. Initialize a WebGPU adapter and device.\n2. Dispatch compute passes for particle simulation.\n3. Render with WebGPURenderer and WGSL shaders.\n4. Verify fallback is not assumed; WebGPU support is required.\n",
        {},
    ),
    "cocos-ui-builder": (
        "Cocos Creator UI building: prefab hierarchy, widgets, label sizing and safe-area adaptation for mini games. 中文：Cocos Creator UI 预制体、控件与安全区适配。",
        ["cocos-creator", "ui", "prefab", "widget", "minigame"],
        ["ui"],
        "cocos creator, prefab, widget, safe area",
        {"renderer": [], "platform": ["browser"], "requires_dom": True, "engines": ["cocos-creator"]},
        {},
        "# Cocos Creator UI\n\n1. Build prefabs with Widget components for anchoring.\n2. Use Label with cache mode CHAR for static text.\n3. Respect safe-area insets on notch devices.\n4. Verify in the editor preview and on device.\n",
        {},
    ),
}

FRONT_ORDER = ["name", "description", "license"]


def main() -> int:
    for name, spec in S.items():
        desc, tags, phases, triggers, compat, relations, body, refs = spec
        d = ROOT / name
        d.mkdir(parents=True, exist_ok=True)
        lines = ["---", f"name: {name}", f"description: {desc}", "license: MIT", "---", "", body]
        (d / "SKILL.md").write_text("\n".join(lines), encoding="utf-8")
        sidecar = {
            "tags": tags, "phases": phases, "triggers": triggers,
            "compatibility": {**compat, "verification": "verified"},
            "relations": relations,
        }
        (d / "skill-manager.json").write_text(json.dumps(sidecar, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for rel, text in refs.items():
            p = d / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
    print(f"generated {len(S)} sample skills in {ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
