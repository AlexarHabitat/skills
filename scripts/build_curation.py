#!/usr/bin/env python3
"""Build the curated skill catalog metadata for the user's focus directions.

Reads local shallow clones (e.g. a research cache dir) to resolve exact skill
paths, commits and frontmatter names, then writes:
  curated/sources.json      selected sources, commit pins, per-skill annotations
  curated/annotations.json  id -> {directions, keywords, score, level, reason, mcp}
  curated/mcp.json          directions + recommended MCP servers
  docs/curated-catalog.md   human-readable catalog (by direction)
  docs/mcp-recommendations.md
It also annotates EXISTING registry skills that match the focus directions.

Usage: python scripts/build_curation.py --clones /path/to/shallow-clones --home data/skillman-home
"""
from __future__ import annotations

import argparse
import json
import re
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from skill_manager.parser import parse_frontmatter, read_text_auto, slugify  # noqa: E402

DIRECTIONS = [
    {"id": "threejs-rendering", "name": "Three.js 高端渲染管线", "description": "PBR 材质、后处理、Shader、WebGPU、粒子与 Three.js 性能/画面表现"},
    {"id": "blender-procedural", "name": "Blender 程序化建模", "description": "Geometry Nodes、程序化/参考驱动建模、重拓扑、雕刻、材质烘焙与资产流水线"},
    {"id": "ai-3d-generation", "name": "公开模型下载 + AI 模型生成 / 图生模型", "description": "Meshy/Tripo/Hunyuan3D 等 AI 3D 生成、图生 3D、Poly Haven/Sketchfab 公开素材"},
    {"id": "rigging-animation", "name": "骨骼绑定与动画", "description": "角色绑定、蒙皮权重、IK、面部 Shape Key、动画与动作制作"},
    {"id": "character-3d", "name": "3D 角色与固定镜头演出", "description": "立绘与服装参考、Humanoit 捏人、布料烘焙与实时解算、动作重定向、VRM 表情口型和多人调度"},
    {"id": "vfx-particles", "name": "动效与粒子特效", "description": "粒子系统、Shader 特效、VFX 制作与评审（Effekseer/WebGL/Niagara 等）"},
    {"id": "cocos-creator", "name": "Cocos Creator 编辑器与调试", "description": "Cocos Creator 3.x/2.x 开发、编辑器与 CLI 调试、UI/分包/热更/DrawCall/构建"},
    {"id": "fairygui", "name": "FairyGUI 编辑器与运行时", "description": "FairyGUI/FGUI 包与组件 XML、编辑器自动化、运行时接入与发布"},
    {"id": "pixi", "name": "Pixi.js", "description": "PixiJS v8 核心、场景/粒子、3D 与音频（官方技能）"},
    {"id": "minigame", "name": "抖音 / 微信小游戏", "description": "抖音/微信小游戏接入、分包、审核、发布、调试与反编译"},
    {"id": "canvas-dom-ui", "name": "单一 Canvas 的 DOM UI 转化", "description": "DOM/CSS 界面 → 单 Canvas/FairyGUI 的组件映射、布局、状态、动效与验收"},
    {"id": "unpack-decompile", "name": "项目解包与反编译", "description": "Three.js/Web、Unity、Cocos Creator、UE、Godot 的资产/脚本解包、IL2CPP 与逆向分析"},
    {"id": "game-paradigm", "name": "游戏开发范式", "description": "游戏设计宪法/体验引擎、玩法与规则设计、原型迭代、平衡与可玩性评审、生产流程"},
    {"id": "game-motion", "name": "游戏动效", "description": "动画原则、Timing/Easing、节奏与编排、动态视觉方向、程序化动效与反馈"},
    {"id": "game-feel", "name": "打击感调校", "description": "顿帧/受击反馈/屏幕震动/挤压拉伸/闪白/镜头与音效反馈/juice 手感调校与审计"},
    {"id": "ui-animation", "name": "UI 动画", "description": "微交互、按钮/列表/弹层/加载态动画、入场退场、反馈指示与 UI 动效验收"},
    {"id": "transition-fx", "name": "转场特效", "description": "页面/场景转场序列、过渡动效、加载与入场/退场切换、转场视觉风格"},
]

DIRECTION_KEYWORDS = {
    "threejs-rendering": ["threejs", "webgl2", "webgpu", "pbr", "postprocessing", "shader", "bloom", "渲染管线", "后期处理", "着色器", "光照", "材质", "高性能"],
    "blender-procedural": ["blender", "procedural", "geometry nodes", "程序化建模", "几何节点", "重拓扑", "雕刻", "UV", "贴图烘焙", "程序化资产"],
    "ai-3d-generation": ["image to 3d", "text to 3d", "图生模型", "文生模型", "AI建模", "meshy", "tripo", "hunyuan3d", "polyhaven", "cc0", "公开模型下载", "sketchfab", "hdri"],
    "rigging-animation": ["rigging", "skinning", "骨骼绑定", "蒙皮", "权重", "animation", "动画", "IK", "面部绑定", "shape key", "动作"],
    "character-3d": ["3D 角色", "角色演出", "3D character"],
    "vfx-particles": ["vfx", "particle", "粒子特效", "粒子系统", "动效", "effects", "effekseer", "niagara", "shader fx", "trail", "motion"],
    "cocos-creator": ["cocos creator", "cocos creator 3.x", "cocos creator 2.x", "编辑器", "调试", "debug", "prefab", "bundle", "分包", "drawcall", "热更新", "ui"],
    "fairygui": ["fairygui", "fgui", "编辑器", "runtime", "运行时", "package.xml", "组件", "controller", "gear", "transition", "发布"],
    "pixi": ["pixi.js", "pixijs", "pixi v8", "2d renderer", "webgl", "canvas", "sprite", "texture atlas", "pixijs-3d", "sound"],
    "minigame": ["抖音小游戏", "douyin minigame", "微信小游戏", "wechat minigame", "tt api", "wx api", "分包", "subpackage", "审核", "发布", "调试", "wxapkg"],
    "canvas-dom-ui": ["DOM转Canvas", "单一Canvas", "单Canvas", "DOM UI 转化", "FairyGUI", "UI迁移", "组件映射", "布局适配", "安全区", "Canvas UI", "无DOM"],
    "unpack-decompile": ["解包", "反编译", "逆向", "decompile", "unpack", "il2cpp", "assetbundle", "wxapkg", "pak", "pck", "ghidra", "frida", "反混淆", "sourcemap", "jsc"],
    "game-paradigm": ["游戏设计", "体验引擎", "游戏范式", "玩法设计", "核心循环", "规则设计", "原型迭代", "平衡性", "可玩性", "playtest", "game design", "experience", "prototype"],
    "game-motion": ["游戏动效", "动画原则", "animation principles", "timing", "easing", "节奏", "编排", "choreography", "动效设计", "motion design", "feedback", "手感动效"],
    "game-feel": ["打击感", "game feel", "juice", "hit stop", "顿帧", "screen shake", "屏幕震动", "受击反馈", "flash", "squash stretch", "挤压拉伸", "combo", "camera follow", "手感调校"],
    "ui-animation": ["UI动画", "UI 动效", "微交互", "micro-interactions", "按钮反馈", "弹层动画", "加载态", "入场动画", "退场动画", "hover", "transition", "ui motion"],
    "transition-fx": ["转场", "转场特效", "transition", "page transition", "场景切换", "过渡动效", "入场", "退场", "loading screen", "wipe", "fade"],
}

MCP_DEFS = {
    "blender-mcp": {
        "name": "Blender MCP (mcp-for-blender)", "repo": "ahujasid/mcp-for-blender",
        "url": "https://github.com/ahujasid/mcp-for-blender", "license": "GPL-3.0", "stars": 39070,
        "directions": ["blender-procedural", "rigging-animation", "vfx-particles", "ai-3d-generation"],
        "summary": "社区最流行的 Blender MCP：让 Agent 直接操作 Blender 场景、建模、材质与渲染（需安装 Blender 插件）。",
        "usage": "配合 blender-mcp-setup / Blender 类技能使用；GPL-3.0 注意分发约束。",
    },
    "humanoit-mcp": {
        "name": "Humanoit MCP", "repo": "azakhary/humanoit",
        "url": "https://github.com/azakhary/humanoit/tree/main/mcp", "license": "MIT", "stars": None,
        "directions": ["character-3d"],
        "summary": "通过本地服务检查已配对的 Humanoit 编辑器，按授权调整体型、脸、发型与服装。",
        "usage": "按编辑器提供的连接配置配对。先用 humanoit_inspect 核对权限和忙碌状态，配对码不入库。模型、发型等素材另查 LICENSES.md。",
    },
    "posewear-mcp": {
        "name": "PoseWear MCP", "repo": "atuizz/posewear",
        "url": "https://github.com/atuizz/posewear/tree/main/mcp", "license": "MIT", "stars": None,
        "directions": ["character-3d"],
        "summary": "查询姿势、服装和场景图库，返回参考图链接及组合提示词。图片许可随图源而异。",
        "usage": "在上游项目中配置 Node.js stdio 服务 mcp/server.mjs。按素材 ID 和角度选图，使用 posewear_compose_brief 整理参考。",
    },
    "sozai-search-mcp": {
        "name": "Sozai Search MCP", "repo": "kanaworksai-hue/sozai-search-mcp",
        "url": "https://github.com/kanaworksai-hue/sozai-search-mcp", "license": "MIT", "stars": 64,
        "directions": ["ai-3d-generation"],
        "summary": "搜索约 36,000 个免费（多为 CC0）3D 模型、材质和 HDRI，并返回真实尺寸，适合“公开模型下载”。",
        "usage": "检索 CC0 素材后让 Blender 脚本/人工下载导入。",
    },
    "sketchfab-mcp": {
        "name": "Sketchfab MCP", "repo": "gregkop/sketchfab-mcp-server",
        "url": "https://github.com/gregkop/sketchfab-mcp-server", "license": "UNKNOWN (no LICENSE file)", "stars": 51,
        "directions": ["ai-3d-generation"],
        "summary": "发现、浏览并下载 Sketchfab 3D 模型（需要 Sketchfab API 凭据）。",
        "usage": "公开模型检索/下载；使用前确认模型许可与仓库许可证。",
    },
    "meshy-mcp": {
        "name": "Meshy MCP Server", "repo": "meshy-dev/meshy-mcp-server",
        "url": "https://github.com/meshy-dev/meshy-mcp-server", "license": "MIT", "stars": 109,
        "directions": ["ai-3d-generation"],
        "summary": "Meshy AI 3D 生成平台 MCP：文生/图生 3D、任务查询与模型下载。",
        "usage": "需要 Meshy API Key；生成资产可交给 Blender 技能后处理。",
    },
    "tripo-mcp": {
        "name": "Tripo Studio MCP", "repo": "tripo-developer/tripo-studio-mcp",
        "url": "https://github.com/tripo-developer/tripo-studio-mcp", "license": "见仓库 LICENSE", "stars": None,
        "directions": ["ai-3d-generation"],
        "summary": "Tripo 3D 生成（文生/图生模型）与资产管理 MCP。",
        "usage": "需要 Tripo 账号/API；与 tripo-3d 技能配套。",
    },
    "playwright-mcp": {
        "name": "Playwright MCP", "repo": "microsoft/playwright-mcp",
        "url": "https://github.com/microsoft/playwright-mcp", "license": "Apache-2.0", "stars": 41043,
        "directions": ["threejs-rendering", "pixi", "canvas-dom-ui", "minigame", "vfx-particles", "unpack-decompile"],
        "summary": "浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。",
        "usage": "Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。",
    },
    "chrome-devtools-mcp": {
        "name": "Chrome DevTools MCP", "repo": "ChromeDevTools/chrome-devtools-mcp",
        "url": "https://github.com/ChromeDevTools/chrome-devtools-mcp", "license": "BSD-3-Clause", "stars": 63672,
        "directions": ["threejs-rendering", "pixi", "canvas-dom-ui", "minigame", "unpack-decompile"],
        "summary": "Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。",
        "usage": "定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。",
    },
    "funplay-cocos-mcp": {
        "name": "Funplay Cocos MCP", "repo": "FunplayAI/funplay-cocos-mcp",
        "url": "https://github.com/FunplayAI/funplay-cocos-mcp", "license": "MIT", "stars": 462,
        "directions": ["cocos-creator"],
        "summary": "Cocos Creator 编辑器 MCP：execute_javascript、资源依赖、截图、prompts/resources。",
        "usage": "Cocos Creator 3.x 编辑器内操作与检查；MIT 可商用评估。",
    },
    "cc-3-8-x-mcp": {
        "name": "Cocos Creator 3.8.x MCP (cc-3-8-x-mcp)", "repo": "HappyLifeOk/cc-3-8-x-mcp",
        "url": "https://github.com/HappyLifeOk/cc-3-8-x-mcp", "license": "Apache-2.0", "stars": 165,
        "directions": ["cocos-creator"],
        "summary": "Cocos Creator 3.8.x 的 MCP 服务 + 离线 CLI：场景/资源/预览/构建/进程控制，含 headless prefab 读写。",
        "usage": "适合自动化构建与 prefab/场景检查。",
    },
    "cocos-mcp-server": {
        "name": "Cocos MCP Server (DaxianLee)", "repo": "DaxianLee/cocos-mcp-server",
        "url": "https://github.com/DaxianLee/cocos-mcp-server", "license": "UNKNOWN (no LICENSE file)", "stars": 1519,
        "directions": ["cocos-creator"],
        "summary": "Cocos Creator 3.8+ 的 MCP 服务插件（社区流行）。",
        "usage": "无 LICENSE 文件，商用/再分发前需评估许可。",
    },
    "cocos-ai-mcp": {
        "name": "Cocos AI MCP (chenShengBiao)", "repo": "chenShengBiao/cocos-ai-mcp",
        "url": "https://github.com/chenShengBiao/cocos-ai-mcp", "license": "MIT", "stars": 35,
        "directions": ["cocos-creator"],
        "summary": "Cocos Creator 3.8 全流程 MCP（42 个工具）+ Skill。",
        "usage": "MIT，工具覆盖广，适合与 Cocos 技能协同。",
    },
    "kaohum-fairygui-mcp": {
        "name": "FairyGUI MCP (kaohum)", "repo": "kaohum/FairyGUI-MCP",
        "url": "https://github.com/kaohum/FairyGUI-MCP", "license": "MIT", "stars": 42,
        "directions": ["fairygui", "canvas-dom-ui"],
        "summary": "FairyGUI 编辑器自动化 MCP 工具集，让 AI 操作编辑器。",
        "usage": "MIT；配合 fairygui-editor / fgui-ui-design 技能。",
    },
    "fgui-agent-bridge-mcp": {
        "name": "FairyGUI Agent Bridge", "repo": "Wilson520403/fgui-agent-bridge",
        "url": "https://github.com/Wilson520403/fgui-agent-bridge", "license": "MIT", "stars": 93,
        "directions": ["fairygui", "canvas-dom-ui"],
        "summary": "通过 MCP、CLI 与本地 JSON 队列安全操作 FairyGUI Editor；另有 957685825/fgui-agent-bridge 持续维护版。",
        "usage": "适合需要可审计操作队列的 FairyGUI 自动化场景。",
    },
    "wechat-devtools-mcp": {
        "name": "WeChat DevTools MCP (WaterTian)", "repo": "WaterTian/wechat-devtools-mcp",
        "url": "https://github.com/WaterTian/wechat-devtools-mcp", "license": "MIT", "stars": 179,
        "directions": ["minigame"],
        "summary": "MCP server + Skill for WeChat DevTools：编译、预览、调试与自动测试小程序/小游戏。",
        "usage": "微信小游戏/小程序开发调试；需要本机微信开发者工具。",
    },
    "wechat-dev-mcp": {
        "name": "WeChat Dev MCP (jiawei686)", "repo": "jiawei686/wechat-dev-mcp",
        "url": "https://github.com/jiawei686/wechat-dev-mcp", "license": "MIT", "stars": 21,
        "directions": ["minigame"],
        "summary": "微信开发者工具调试 MCP：截图、模拟触控、读日志、一键重开。",
        "usage": "配合 wechat-devtools-mcp 或独立使用；配套 wechat-dev-skill。",
    },
    "ghidra-mcp": {
        "name": "GhidraMCP", "repo": "LaurieWired/GhidraMCP",
        "url": "https://github.com/LaurieWired/GhidraMCP", "license": "Apache-2.0", "stars": 12268,
        "directions": ["unpack-decompile"],
        "summary": "Ghidra MCP：暴露反编译/反汇编/函数与交叉引用，让 Agent 辅助二进制逆向。",
        "usage": "Unity IL2CPP/UE/原生库分析；需要 Ghidra 与插件。",
    },
    "ida-pro-mcp": {
        "name": "IDA Pro MCP", "repo": "mrexodia/ida-pro-mcp",
        "url": "https://github.com/mrexodia/ida-pro-mcp", "license": "MIT", "stars": 13758,
        "directions": ["unpack-decompile"],
        "summary": "IDA Pro MCP：AI 助手查询反编译结果、重命名、查看交叉引用等。",
        "usage": "需要 IDA Pro 许可证；与 apex-re / reversemcp 技能配合。",
    },
    "funplay-unity-mcp": {
        "name": "Funplay Unity MCP", "repo": "FunplayAI/funplay-unity-mcp",
        "url": "https://github.com/FunplayAI/funplay-unity-mcp", "license": "MIT", "stars": 339,
        "directions": ["game-feel", "ui-animation"],
        "summary": "Unity Editor MCP：execute_code、输入模拟、截图、Play 模式自动化，适合验证打击感/UI 动效调整效果。",
        "usage": "配合 unity-juice-skills 等 Unity 手感/UI 动画技能做 Play 模式验证。",
    },
}

DIRECTION_MCP = {
    "threejs-rendering": ["playwright-mcp", "chrome-devtools-mcp"],
    "blender-procedural": ["blender-mcp"],
    "ai-3d-generation": ["blender-mcp", "meshy-mcp", "tripo-mcp", "sozai-search-mcp", "sketchfab-mcp"],
    "rigging-animation": ["blender-mcp"],
    "character-3d": ["posewear-mcp", "humanoit-mcp", "blender-mcp", "chrome-devtools-mcp"],
    "vfx-particles": ["blender-mcp", "playwright-mcp", "chrome-devtools-mcp"],
    "cocos-creator": ["funplay-cocos-mcp", "cc-3-8-x-mcp", "cocos-mcp-server", "cocos-ai-mcp"],
    "fairygui": ["kaohum-fairygui-mcp", "fgui-agent-bridge-mcp"],
    "pixi": ["playwright-mcp", "chrome-devtools-mcp"],
    "minigame": ["wechat-devtools-mcp", "wechat-dev-mcp", "playwright-mcp"],
    "canvas-dom-ui": ["kaohum-fairygui-mcp", "fgui-agent-bridge-mcp", "playwright-mcp"],
    "unpack-decompile": ["ghidra-mcp", "ida-pro-mcp", "chrome-devtools-mcp"],
    "game-paradigm": ["playwright-mcp"],
    "game-motion": ["playwright-mcp", "chrome-devtools-mcp"],
    "game-feel": ["funplay-unity-mcp", "playwright-mcp"],
    "ui-animation": ["playwright-mcp", "chrome-devtools-mcp"],
    "transition-fx": ["playwright-mcp", "chrome-devtools-mcp"],
}

AUX_MCP = {
    "godot-mcp": {"name": "Godot MCP (Coding-Solo)", "repo": "Coding-Solo/godot-mcp", "url": "https://github.com/Coding-Solo/godot-mcp",
                  "license": "MIT", "stars": 7078, "summary": "Godot 引擎启动/运行/调试 MCP（Godot 项目验证，不直接解包 PCK）。"},
    "unreal-mcp": {"name": "Unreal MCP (ChiR24)", "repo": "ChiR24/Unreal_mcp", "url": "https://github.com/ChiR24/Unreal_mcp",
                   "license": "MIT", "stars": 1102, "summary": "UE MCP（C++ 自动化桥）：控制/检查 Unreal Engine 编辑器。"},
}

# ---------------------------------------------------------------------------
# New curated sources.  Each skill: {dirs: [...], kw: [...], score: int, path: rel}
# ---------------------------------------------------------------------------
SOURCES = [
    {
        "namespace": "cesartevisual-threejs", "repo": "cesartevisual/threejs-skills", "dir": "cesartevisual-threejs",
        "license": "MIT", "stars": None, "installs_ref": 1271, "base_score": 83,
        "note": "26 个 Three.js 专项技能（MIT）：后处理、Shader、WebGPU、粒子、物理、调试/部署等，直接补高端渲染管线。",
        "default_dirs": ["threejs-rendering"],
        "skills": {
            "threejs-postprocessing": {"score": 86, "kw": ["EffectComposer", "bloom", "后期处理", "渲染管线"]},
            "threejs-shaders": {"score": 86, "kw": ["GLSL", "ShaderMaterial", "着色器"]},
            "threejs-webgpu": {"score": 85, "kw": ["WebGPU", "WGSL", "TSL"]},
            "threejs-lighting": {"score": 84, "kw": ["lights", "阴影", "光照"]},
            "threejs-particles": {"dirs": ["threejs-rendering", "vfx-particles"], "kw": ["particles", "粒子"]},
        },
    },
    {
        "namespace": "iart-webgl-animation", "repo": "iart-ai/webgl-animation-skills", "dir": "webgl-animation-skills",
        "license": "MIT", "stars": None, "installs_ref": 4505, "base_score": 82,
        "note": "WebGL 动效技能（MIT）：粒子系统、GLSL 着色器与 Three.js 动画，skills.sh 安装量 4.5k。",
        "default_dirs": ["threejs-rendering", "vfx-particles"],
        "skills": {
            "particle-system": {"score": 84, "kw": ["粒子系统", "particle system"]},
            "shader-glsl": {"dirs": ["threejs-rendering", "vfx-particles"], "kw": ["GLSL", "动效"]},
            "threejs-animation": {"dirs": ["threejs-rendering"], "kw": ["动效", "Tween", "WebGL 动画"]},
        },
    },
    {
        "namespace": "claudedesignskills", "repo": "freshtechbro/claudedesignskills", "dir": "claudedesignskills",
        "license": "MIT", "stars": None, "installs_ref": 5699, "base_score": 79,
        "note": "创意前端/3D 技能合集（MIT），threejs-webgl 在 skills.sh 安装量约 5.7k。",
        "default_dirs": ["threejs-rendering"],
        "skills": {"threejs-webgl": {"score": 82, "kw": ["WebGL", "Three.js 场景", "高端视觉"]}},
    },
    {
        "namespace": "cc-blender-skill", "repo": "roble3/cc-blender-skill", "dir": "cc-blender-skill",
        "license": "MIT", "stars": None, "installs_ref": 6982, "base_score": 84,
        "note": "31 个 Blender 生产技能（MIT）：建模/工作流/轮廓转网格/参考图转 3D/线框转 3D/文本转 Blender/动画；核心技能 skills.sh 安装量 6.9k。",
        "default_dirs": ["blender-procedural"],
        "skills": {
            "blender-modeling": {"kw": ["建模", "modeling"]},
            "blender-pro-workflow": {"score": 86, "kw": ["生产工作流", "pro workflow"]},
            "contour-to-mesh": {"kw": ["轮廓转网格", "contour"]},
            "reference-to-3d": {"kw": ["参考图转3D", "reference"]},
            "wireframe-to-3d": {"path": "plugin/skills/wireframe-to-3d", "kw": ["线框转3D", "wireframe"]},
            "text-to-blender": {"kw": ["文本生成 Blender", "text-to-3d"]},
            "blender-animation": {"dirs": ["rigging-animation"], "kw": ["动画", "animation"]},
            "blender-materials": {"kw": ["材质", "materials"]},
        },
    },
    {
        "namespace": "full-aigc-blender", "repo": "full-aigc-skills/blender-skills", "dir": "full-aigc-blender",
        "license": "Apache-2.0", "stars": None, "installs_ref": 18, "base_score": 82,
        "note": "AIGC Blender 技能集（Apache-2.0）：程序化建模、角色绑定/动画、重拓扑、MCP 配置与质量验收。",
        "default_dirs": ["blender-procedural"],
        "skills": {
            "blender-procedural-modeling": {"score": 86, "kw": ["程序化建模", "geometry nodes"]},
            "blender-retopology": {"kw": ["重拓扑", "retopology"]},
            "blender-sculpt-surface": {"kw": ["雕刻", "sculpt"]},
            "blender-character-rigging": {"dirs": ["rigging-animation"], "score": 84, "kw": ["角色绑定", "rigging"]},
            "blender-character-animation": {"dirs": ["rigging-animation"], "score": 84, "kw": ["角色动画", "animation"]},
            "blender-mcp-setup": {"score": 83, "kw": ["Blender MCP", "环境配置"]},
            "blender-quality-validation": {"kw": ["资产验收", "QA"]},
            "blender-scene-assembly": {"kw": ["场景组装", "scene"]},
            "blender-export": {"kw": ["导出", "export"]},
        },
    },
    {
        "namespace": "meshy-3d-agent", "repo": "meshy-dev/meshy-3d-agent", "dir": "meshy-3d-agent",
        "license": "MIT", "stars": None, "installs_ref": 6754, "base_score": 88,
        "note": "Meshy 官方 3D Agent 技能（MIT），meshy-3d-generation 在 skills.sh 安装量 6.7k，覆盖文/图生 3D。",
        "default_dirs": ["ai-3d-generation"],
        "skills": {"meshy-3d-generation": {"kw": ["meshy", "文生3D", "图生3D", "AI模型生成"]}},
    },
    {
        "namespace": "image-to-sculpt", "repo": "gokayfem/image-to-sculpt", "dir": "image-to-sculpt",
        "license": "MIT", "stars": 679, "installs_ref": 427, "base_score": 86,
        "note": "单图生成 3D 雕塑的完整流程（MIT，★679）：视图配准、贴合迭代与 Blender 校验。",
        "default_dirs": ["ai-3d-generation", "blender-procedural"],
        "skills": {"image-to-sculpt": {"kw": ["图生3D", "image to 3d", "3D sculpt"]}},
    },
    {
        "namespace": "blender-ai-character", "repo": "donk569/blender-ai-character-skill", "dir": "blender-ai-character",
        "license": "MIT", "stars": 20, "installs_ref": 20, "base_score": 83,
        "note": "MIT 角色流水线技能：角色图 → 模型 → 骨架 → 动画，支持任意图生 3D 后端与人工确认点。",
        "default_dirs": ["ai-3d-generation", "rigging-animation", "blender-procedural"],
        "skills": {"blender-ai-character": {"kw": ["角色流水线", "图生模型", "自动绑定", "动画"]}},
    },
    {
        "namespace": "generative-media-skills", "repo": "calesthio/generative-media-skills", "dir": "generative-media-skills",
        "license": "MIT", "stars": None, "installs_ref": 240, "base_score": 83,
        "note": "生成式媒体技能合集（MIT，153 技能）：覆盖 Tripo、腾讯混元 3D、3D 资产生产与实景重建等。",
        "default_dirs": ["ai-3d-generation"],
        "skills": {
            "3d-asset-production": {"kw": ["3D资产管线", "AI资产"]},
            "tripo-3d": {"kw": ["Tripo", "文生3D", "图生3D"]},
            "tencent-hunyuan3d": {"kw": ["混元3D", "Hunyuan3D", "图生模型"]},
            "neural-reality-capture": {"kw": ["实景重建", "NeRF", "Gaussian Splatting"]},
        },
    },
    {
        "namespace": "majid-blender-game", "repo": "majidmanzarpour/blender-game-skills", "dir": "majid-blender-game",
        "license": "MIT", "stars": None, "installs_ref": 1709, "base_score": 85,
        "note": "majidmanzarpour 的 Blender 游戏生产技能（MIT），blender-image-to-3d 安装量 1.7k。",
        "default_dirs": ["ai-3d-generation", "blender-procedural"],
        "skills": {"blender-image-to-3d": {"kw": ["图生3D", "image to 3d"]}},
    },
    {
        "namespace": "kevinbadi-blender", "repo": "kevinbadi/blender-skills", "dir": "kevinbadi-blender",
        "license": "UNKNOWN (no LICENSE file)", "stars": None, "installs_ref": 411, "base_score": 78,
        "note": "Blender 图生 3D 与 Poly Haven 公开素材技能（★/许可待确认；skills.sh 安装量约 400）。Poly Haven 系列覆盖 CC0 模型/材质/HDRI 下载与场景搭建。",
        "default_dirs": ["blender-procedural", "ai-3d-generation"],
        "skills": {
            "image-to-3d": {"kw": ["图生3D", "image to 3d"]},
            "multi-image-to-3d": {"kw": ["多图生3D"]},
            "polyhaven-scene-builder": {"kw": ["Poly Haven", "CC0", "公开模型下载", "HDRI"]},
            "polyhaven-material-swap": {"kw": ["Poly Haven", "材质替换"]},
            "polyhaven-hdri-showcase": {"kw": ["Poly Haven", "HDRI 光照"]},
            "polyhaven-texture-apply": {"kw": ["Poly Haven", "贴图"]},
            "threejs-export": {"dirs": ["blender-procedural", "threejs-rendering"], "kw": ["GLB", "Three.js 导出"]},
            "turntable": {"kw": ["转台展示", "turntable"]},
        },
    },
    {
        "namespace": "dream-loop", "repo": "achimala/dream-loop", "dir": "dream-loop",
        "license": "MIT", "stars": 2799, "installs_ref": 1500, "base_score": 88,
        "note": "Blender + 图像生成 + 子代理评审的 3D 视觉迭代技能（MIT，★2799，活跃维护）。",
        "default_dirs": ["blender-procedural", "ai-3d-generation"],
        "skills": {"dream-loop": {"kw": ["3D视觉", "概念设计", "自动评审", "Blender"]}},
    },
    {
        "namespace": "hsiaozzz-cocos", "repo": "hsiaozzz/cocos-creator-skill", "dir": "hsiaozzz-cocos",
        "license": "MIT", "stars": 30, "installs_ref": 126, "base_score": 82,
        "note": "Cocos Creator 3.8.x / COCOS 4 开发技能（MIT，★30），覆盖组件/事件/Tween/物理/UI/资源。",
        "default_dirs": ["cocos-creator"],
        "skills": {"cocos-creator": {"kw": ["Cocos Creator 3.8", "TypeScript", "组件"]}},
    },
    {
        "namespace": "dailiduzhou-cocos", "repo": "Dailiduzhou/cocos-creator-dev-skill", "dir": "dailiduzhou-cocos",
        "license": "MIT", "stars": 46, "installs_ref": 9, "base_score": 84,
        "note": "Cocos Creator 3.x 开发/调试/评审技能（MIT，★46）：Asset Bundle、资源归属、组件与输入事件。",
        "default_dirs": ["cocos-creator"],
        "skills": {"cocos-creator-dev": {"kw": ["Cocos Creator 3.x", "调试", "Asset Bundle"]}},
    },
    {
        "namespace": "zpqq-skills", "repo": "zpqq132555/skills", "dir": "zpqq-skills",
        "license": "UNKNOWN (no LICENSE file)", "stars": None, "installs_ref": 288, "base_score": 79,
        "note": "中文游戏引擎技能集（仓库无 LICENSE，仅本地参考/使用）：Cocos Creator 3.x/2.x 全量中文指南，安装量约 288。",
        "default_dirs": ["cocos-creator"],
        "skills": {
            "cocos-creator-v3": {"kw": ["Cocos Creator 3.8", "中文", "组件系统", "tween", "UI"]},
            "cocos-creator-v2": {"kw": ["Cocos Creator 2.4", "中文", "cc.Class"]},
        },
    },
    {
        "namespace": "wade-awesome-cn", "repo": "wade-devcode/awesome-coding-skills-cn", "dir": "wade-awesome-cn",
        "license": "MIT", "stars": None, "installs_ref": 12, "base_score": 80,
        "note": "中文编码技能集（MIT）：Cocos Creator 适配/Bundle/DrawCall/热更/Tween/UI 列表等专题。",
        "default_dirs": ["cocos-creator"],
        "skills": {
            "cocos-creator": {"kw": ["Cocos Creator", "中文"]},
            "cocos-creator-adaptation": {"kw": ["多分辨率适配", "安全区"]},
            "cocos-creator-bundle": {"kw": ["Bundle", "分包"]},
            "cocos-creator-drawcall": {"kw": ["DrawCall", "合批"]},
            "cocos-creator-hotupdate": {"kw": ["热更新", "hot update"]},
            "cocos-creator-tween-anim": {"kw": ["Tween", "动效"]},
            "cocos-creator-ui-list": {"kw": ["UI 列表", "ListView"]},
        },
    },
    {
        "namespace": "funplay-skill", "repo": "funplayai/funplay-skill", "dir": "funplay-skill",
        "license": "MIT", "stars": None, "installs_ref": 15, "base_score": 80,
        "note": "Funplay 游戏开发技能（MIT）：小游戏分包规则、Cocos UI 节点改造、canvas 弹窗等。",
        "default_dirs": ["minigame"],
        "skills": {
            "minigame-subpackage-rules": {"kw": ["小游戏分包", "subpackage", "包体"]},
            "cocos-ui-node-retrofit": {"dirs": ["cocos-creator", "canvas-dom-ui"], "kw": ["Cocos UI 改造", "canvas 弹窗"]},
        },
    },
    {
        "namespace": "openfairygui", "repo": "OpenFairyGUI/FairyGUI-Skills", "dir": "OpenFairyGUI_FairyGUI-Skills",
        "license": "MIT", "stars": 16, "installs_ref": None, "base_score": 84,
        "note": "OpenFairyGUI 官方参考技能（MIT，★16，仓库已归档；参考价值高，持续工具见 OpenFairyGUI 项目）。",
        "default_dirs": ["fairygui"],
        "skills": {
            "fairygui-editor": {"kw": ["FairyGUI 编辑器", "Controllers/Gears", "Relations", "列表", "Transitions", "发布"]},
            "fairygui-runtime": {"kw": ["FairyGUI 运行时", "Unity C#", "Cocos Creator", "ThreeJS", "Puerts", "包加载"]},
        },
    },
    {
        "namespace": "fgui-agent-bridge", "repo": "957685825/fgui-agent-bridge", "dir": "fgui-agent-bridge",
        "license": "MIT", "stars": 1, "installs_ref": None, "base_score": 84,
        "note": "FairyGUI Agent Bridge（MIT）：带 MCP/CLI/Skill 的 FairyGUI 工程操作方案，含 TypeScript/Python 源码与回归测试。",
        "default_dirs": ["fairygui", "canvas-dom-ui"],
        "skills": {"fgui-agent-bridge": {"kw": ["FairyGUI MCP", "FGUI CLI", "组件包", "验收"]}},
    },
    {
        "namespace": "fairygui-automation", "repo": "1320525339/fairygui-automation", "dir": "fairygui-automation",
        "license": "UNKNOWN (no LICENSE file)", "stars": None, "installs_ref": 5, "base_score": 77,
        "note": "FairyGUI 自动化：把 UI 设计图转换为 FairyGUI 组件（仓库无 LICENSE，仅本地使用参考）。",
        "default_dirs": ["fairygui", "canvas-dom-ui"],
        "skills": {"image-to-fairygui": {"kw": ["设计图转 FairyGUI", "UI 还原", "image to fgui"]}},
    },
    {
        "namespace": "skill-fgui", "repo": "zhushaojun65/skill-fgui", "dir": "skill-fgui",
        "license": "UNKNOWN (no LICENSE file)", "stars": None, "installs_ref": 1, "base_score": 78,
        "note": "FairyGUI/FGUI 组件 XML、资源包与 Unity 接入技能（无 LICENSE；中文，含 references/templates）。",
        "default_dirs": ["fairygui"],
        "skills": {"fgui": {"kw": ["FGUI XML", "组件", "GComponent", "UIPackage", "红点", "动效"]}},
    },
    {
        "namespace": "pixijs", "repo": "pixijs/pixijs-skills", "dir": "pixijs-skills",
        "license": "MIT", "stars": None, "installs_ref": 10933, "base_score": 93,
        "note": "PixiJS 官方技能仓库（MIT）：v8 核心（按主题拆 references）、3D、Sound；skills.sh 安装量 7k–10.9k。",
        "default_dirs": ["pixi"],
        "skills": {
            "pixijs": {"score": 95, "kw": ["PixiJS v8", "Application", "Container", "Sprite", "Assets", "事件", "性能", "WebGL"]},
            "pixijs-3d": {"dirs": ["pixi", "threejs-rendering"], "score": 90, "kw": ["PixiJS 3D", "View3D", "Mesh3D", "glTF"]},
            "pixijs-sound": {"score": 90, "kw": ["PixiJS Sound", "音频", "@pixi/sound"]},
        },
    },
    {
        "namespace": "vajoy-douyin", "repo": "VaJoy/douyin-minigame-helper", "dir": "vajoy-douyin",
        "license": "MIT", "stars": 6, "installs_ref": 11, "base_score": 82,
        "note": "抖音小游戏开发助手技能（MIT，★6）：面向 Cocos Creator + JS，覆盖 tt.* API/广告/支付/分享/排行榜/审核/包体。",
        "default_dirs": ["minigame"],
        "skills": {"douyin-minigame-helper": {"kw": ["抖音小游戏", "tt API", "Cocos", "广告", "支付", "审核", "包体优化"]}},
    },
    {
        "namespace": "pomodiary-wechat", "repo": "pomodiary/wechat-minigame-skill", "dir": "pomodiary-wechat",
        "license": "custom (see LICENSE, NOASSERTION)", "stars": 27, "installs_ref": 14, "base_score": 80,
        "note": "微信小游戏实战经验技能（★27，自定义许可）：备案、审核、流量主、广告收入、排行榜、关卡设计，每条经验带出处。",
        "default_dirs": ["minigame"],
        "skills": {"wechat-minigame": {"kw": ["微信小游戏", "备案", "审核", "流量主", "广告", "排行榜"]}},
    },
    {
        "namespace": "wechat-decompile", "repo": "dasansan/wechat-minigame-decompile", "dir": "wechat-decompile",
        "license": "Unlicense", "stars": 5, "installs_ref": 2, "base_score": 78,
        "note": "微信小游戏 wxapkg 解包为可运行开发者工具工程（Unlicense，★5），覆盖 Cocos/Unity 引擎。",
        "default_dirs": ["minigame", "unpack-decompile"],
        "skills": {"wechat-minigame-decompile": {"kw": ["wxapkg", "微信小游戏解包", "Cocos", "Unity"]}},
    },
    {
        "namespace": "crain99-cocos-re", "repo": "Crain99/cocos-reverse-engineering-skill", "dir": "crain99-cocos-re",
        "license": "MIT", "stars": 56, "installs_ref": 15, "base_score": 86,
        "note": "Cocos Creator 2.3.x/2.4.x/3.x 逆向技能（MIT，★56）：识别版本、XXTEA .jsc 解密、资源图谱与场景/预制体恢复。",
        "approved_quarantine": {"cocos-reverse-engineering": "静态扫描命中的 curl|bash 仅为 references/setup-guide.md 中安装 nvm 的官方命令；已人工复核，不自动执行脚本。"},
        "default_dirs": ["unpack-decompile", "cocos-creator"],
        "skills": {"cocos-reverse-engineering": {"kw": ["Cocos 解包", "jsc 解密", "XXTEA", "反编译", "资源图谱"]}},
    },
    {
        "namespace": "secskills", "repo": "trilwu/secskills", "dir": "secskills",
        "license": "MIT", "stars": None, "installs_ref": 148, "base_score": 84,
        "note": "安全/逆向技能集（MIT）：Unity IL2CPP 逆向与混淆 JavaScript 还原（适合 Three.js/Web 前端解包）。",
        "default_dirs": ["unpack-decompile"],
        "skills": {
            "reversing-unity-il2cpp": {"kw": ["Unity 逆向", "IL2CPP", "global-metadata", "dump"]},
            "reversing-obfuscated-javascript": {"dirs": ["unpack-decompile", "threejs-rendering"], "kw": ["JS 反混淆", "Webpack", "SourceMap", "Three.js 解包"]},
        },
    },
    {
        "namespace": "xyreverse", "repo": "nesaon03/xyreverse", "dir": "xyreverse",
        "license": "MIT", "stars": 18, "installs_ref": 16, "base_score": 82,
        "note": "逆向技能包（MIT，★18）：覆盖 IL2CPP、Unreal 引擎 Dump、IDA/Ghidra 与动态调试。",
        "default_dirs": ["unpack-decompile"],
        "skills": {
            "il2cpp-reverse-engineering": {"kw": ["IL2CPP", "Unity 逆向"]},
            "unreal-engine-dumping": {"kw": ["UE 解包", "Unreal Dump", "SDK"]},
        },
    },
    {
        "namespace": "il2cpp-to-csharp", "repo": "MetaMikuAI/il2cpp-to-csharp-skill", "dir": "il2cpp-to-csharp",
        "license": "MIT", "stars": 46, "installs_ref": 9, "base_score": 80,
        "note": "BepInEx/IL2CPP 转 C# 技能（MIT，★46），辅助 Unity 游戏逆向分析。",
        "default_dirs": ["unpack-decompile"],
        "skills": {"il2cpp-to-csharp": {"kw": ["IL2CPP", "BepInEx", "C# 还原"]}},
    },
    {
        "namespace": "unity-asset-extraction", "repo": "NeoXider/unity-asset-extraction", "dir": "unity-asset-extraction",
        "license": "MIT", "stars": 0, "installs_ref": None, "base_score": 75,
        "note": "Unity AssetBundle/本地 Addressables 离线提取 CLI + Codex 技能（MIT，含 SHA 清单与边界限制）。",
        "default_dirs": ["unpack-decompile"],
        "skills": {"unity-asset-extraction": {"kw": ["AssetBundle", "Addressables", "资源提取", "Unity 解包"]}},
    },
    {
        "namespace": "game-re-skills", "repo": "juzorei/game-re-skills", "dir": "game-re-skills",
        "license": "MIT", "stars": None, "installs_ref": 34, "base_score": 77,
        "note": "游戏逆向技能集（MIT）：IL2CPP/UE Offset、AOB 特征码、指针链、内存读取与补丁恢复。",
        "default_dirs": ["unpack-decompile"],
        "skills": {
            "unity-il2cpp-offsets": {"kw": ["Unity", "IL2CPP", "Offset"]},
            "unreal-sdk-offsets": {"kw": ["Unreal", "SDK Offset", "UE 逆向"]},
        },
    },
    {
        "namespace": "apex-re", "repo": "emrewyt/apex-re", "dir": "apex-re",
        "license": "MIT", "stars": 10, "installs_ref": None, "base_score": 79,
        "note": "逆向总控技能（MIT，★10）：覆盖 Unreal Engine 4–5、Unity IL2CPP、Godot 与 .NET，适合作为解包/反编译入口编排。",
        "default_dirs": ["unpack-decompile"],
        "skills": {"apex-re": {"kw": ["UE4/UE5", "Unity", "Godot", ".NET", "逆向工作流"]}},
    },
    {
        "namespace": "reversemcp", "repo": "stingeer01/reversemcp", "dir": "reversemcp",
        "license": "MIT", "stars": None, "installs_ref": 1, "base_score": 78,
        "note": "面向多引擎的逆向分析技能集（MIT，12 个技能）：Unreal/Unity IL2CPP/Godot/Cocos2d-x/Source/CryEngine 等。",
        "default_dirs": ["unpack-decompile"],
        "skills": {
            "unreal-engine-analysis": {"score": 79, "kw": ["Unreal", "UE 分析"]},
            "unity-il2cpp-analysis": {"score": 79, "kw": ["Unity", "IL2CPP"]},
            "godot-engine-analysis": {"kw": ["Godot", "PCK", "逆向"]},
            "cocos2d-x-analysis": {"kw": ["Cocos2d-x", "Cocos"]},
            "reverse-analysis": {"kw": ["逆向分析"]},
            "native-binary-triage": {"kw": ["原生二进制", "triage"]},
            "runtime-debugging": {"kw": ["运行时调试", "Frida"]},
            "decompiler-guided-analysis": {"kw": ["反编译", "Ghidra", "IDA"]},
            "managed-runtime-analysis": {"kw": [".NET", "Unity", "托管运行时"]},
            "protected-binary-analysis": {"kw": ["加固", "脱壳"]},
            "source-engine-analysis": {"kw": ["Source Engine"]},
            "cryengine-analysis": {"kw": ["CryEngine"]},
        },
    },
    {
        "namespace": "effekseer-vfx", "repo": "kanaworksai-hue/effekseer-vfx-skill", "dir": "effekseer-vfx",
        "license": "MIT", "stars": None, "installs_ref": 101, "base_score": 81,
        "note": "Effekseer 粒子特效技能（MIT）：VFX 制作与评审，安装量 101。",
        "default_dirs": ["vfx-particles"],
        "skills": {
            "effekseer-vfx": {"kw": ["Effekseer", "粒子特效", "VFX"]},
            "vfx-review": {"kw": ["VFX 评审", "特效验收"]},
        },
    },
    {
        "namespace": "experience-engine", "repo": "Justin-sky/experience-engine-skill", "dir": "experience-engine-skill",
        "license": "MIT", "stars": 221, "installs_ref": None, "base_score": 88,
        "note": "《体验引擎 / Designing Games》提炼的游戏设计范式技能（MIT，★221）：面向 Agent 的游戏设计宪法与体验判断。",
        "default_dirs": ["game-paradigm"],
        "skills": {"experience-engine": {"kw": ["游戏设计", "体验引擎", "游戏范式", "玩家体验", "设计宪法"]}},
    },
    {
        "namespace": "gstack-game", "repo": "fagemx/gstack-game", "dir": "gstack-game",
        "license": "MIT", "stars": 96, "installs_ref": None, "base_score": 84,
        "note": "游戏生产全流程技能集（MIT，★96，27 技能）：从概念到发布，覆盖方向、手感、UX、视觉 QA、调试、复盘与平衡评审。",
        "default_dirs": ["game-paradigm"],
        "skills": {
            "gstack-game": {"kw": ["游戏生产全流程", "概念到发布"]},
            "game-ideation": {"kw": ["立项", "游戏创意"]},
            "game-direction": {"kw": ["游戏方向", "导演"]},
            "feel-pass": {"dirs": ["game-feel", "game-motion", "game-paradigm"], "score": 86, "kw": ["手感", "打击感", "game feel"]},
            "playtest": {"dirs": ["game-paradigm", "game-feel"], "kw": ["试玩", "playtest"]},
            "balance-review": {"kw": ["平衡性评审"]},
            "build-playability-review": {"kw": ["可玩性评审"]},
            "game-ux-review": {"dirs": ["game-paradigm", "ui-animation"], "kw": ["UX 评审"]},
            "game-visual-qa": {"dirs": ["game-paradigm", "vfx-particles"], "kw": ["视觉 QA"]},
            "game-qa": {"kw": ["QA", "测试"]},
            "game-debug": {"kw": ["游戏调试"]},
            "game-ship": {"kw": ["发布", "ship"]},
        },
    },
    {
        "namespace": "agentic-gamedev-skills", "repo": "abagames/agentic-gamedev-skills", "dir": "agentic-gamedev-skills",
        "license": "MIT", "stars": None, "installs_ref": 113, "base_score": 84,
        "note": "abagames 的游戏设计与实验技能集（MIT，76 技能）：最大化 game feel、玩法验证、最小规则、可读性/排版、原型迭代等。",
        "default_dirs": ["game-paradigm"],
        "skills": {
            "maximizing-game-feel": {"dirs": ["game-feel", "game-motion", "game-paradigm"], "score": 86, "kw": ["game feel", "打击感", "手感", "juice"]},
            "directing-game-visuals": {"dirs": ["game-motion", "vfx-particles", "game-paradigm"], "kw": ["视觉导演", "画面"]},
            "designing-mini-games": {"kw": ["小游戏设计"]},
            "designing-minimal-game-rules": {"kw": ["最小规则"]},
            "exploring-game-design-space": {"kw": ["设计空间"]},
            "evaluating-gameplay-balance": {"kw": ["平衡性评估"]},
            "refining-game-prototypes": {"kw": ["原型迭代"]},
            "stress-testing-game-concepts": {"kw": ["概念压力测试"]},
            "auditing-game-screen-readability": {"dirs": ["ui-animation", "canvas-dom-ui", "game-paradigm"], "kw": ["可读性", "UI 可读性"]},
            "styling-web-game-typography": {"dirs": ["ui-animation", "canvas-dom-ui"], "kw": ["排版", "字体"]},
            "implementing-gameplay-invariants": {"kw": ["玩法不变量"]},
            "gating-intent-legibility": {"dirs": ["game-paradigm", "ui-animation"], "kw": ["意图可读性"]},
        },
    },
    {
        "namespace": "unity-juice-skills", "repo": "yayapipi/unity-juice-skills", "dir": "unity-juice-skills",
        "license": "MIT", "stars": 0, "installs_ref": 2, "base_score": 82,
        "note": "Unity 游戏手感（juice）技能包（MIT，12 个技能）：顿帧、屏幕震动、受击闪白、挤压拉伸、粒子、音效、镜头跟随、跳跃宽容、UI 手感与审计；附零依赖 C# 工具包。",
        "default_dirs": ["game-feel"],
        "skills": {
            "juice-hit-stop": {"score": 84, "kw": ["hit stop", "顿帧", "hitstop"]},
            "juice-screen-shake": {"score": 84, "kw": ["screen shake", "屏幕震动"]},
            "juice-squash-stretch": {"dirs": ["game-feel", "game-motion"], "kw": ["squash and stretch", "挤压拉伸"]},
            "juice-hit-flash": {"kw": ["受击闪白", "hit flash"]},
            "juice-particles": {"dirs": ["game-feel", "vfx-particles"], "kw": ["受击粒子", "particles"]},
            "juice-sfx": {"kw": ["受击音效", "sfx"]},
            "juice-camera-follow": {"dirs": ["game-feel", "game-motion"], "kw": ["镜头跟随", "camera"]},
            "juice-feedback": {"dirs": ["game-feel", "game-motion"], "kw": ["反馈层次", "feedback"]},
            "juice-audit": {"kw": ["手感审计", "juice audit"]},
            "juice-kit": {"kw": ["juice 工具包"]},
            "juice-jump-forgiveness": {"kw": ["跳跃宽容", "coyote time"]},
            "juice-ui": {"dirs": ["ui-animation", "game-feel", "game-motion"], "score": 84, "kw": ["UI 手感", "UI juice"]},
        },
    },
    {
        "namespace": "ch3aly-juice", "repo": "ch3aly-jpg/juice", "dir": "ch3aly-juice",
        "license": "MIT", "stars": 0, "installs_ref": None, "base_score": 80,
        "note": "Web 游戏手感技能 + 零依赖 juice.js（MIT）：屏幕震动、顿帧、粒子、挤压拉伸等。",
        "default_dirs": ["game-feel"],
        "skills": {"juice": {"dirs": ["game-feel", "game-motion"], "kw": ["juice.js", "game feel", "打击感", "Web 游戏手感"]}},
    },
    {
        "namespace": "iart-motion-skills", "repo": "iart-ai/motion-skills", "dir": "iart-motion-skills",
        "license": "MIT", "stars": 3120, "installs_ref": 1269, "base_score": 86,
        "note": "iart.ai 动效技能集（MIT，★3120）：动画原则、动态视觉方向、JS 动画等，适用于游戏动效/UI 动效/交互反馈。",
        "default_dirs": ["game-motion"],
        "skills": {
            "animation-principles": {"dirs": ["game-motion", "ui-animation", "game-feel"], "score": 88, "kw": ["动画原则", "easing", "timing", "迪士尼原则"]},
            "motion-art-direction": {"dirs": ["game-motion", "transition-fx"], "kw": ["动效美术方向", "动效风格"]},
            "javascript-animation": {"dirs": ["game-motion", "transition-fx", "ui-animation"], "kw": ["JS 动画", "Web 动效"]},
        },
    },
    {
        "namespace": "lottiefiles-motion-design", "repo": "LottieFiles/motion-design-skill", "dir": "lottiefiles-motion-design",
        "license": "MIT", "stars": 4558, "installs_ref": 36504, "base_score": 90,
        "note": "LottieFiles 通用动效设计技能（MIT，★4558，skills.sh 安装量 3.6万）：timing/easing/编排/迪士尼动画原则，适合 UI 动画与游戏动效。",
        "default_dirs": ["game-motion", "ui-animation"],
        "skills": {"motion-design": {"score": 90, "kw": ["motion design", "easing", "timing", "choreography", "Lottie"]}},
    },
    {
        "namespace": "dylantarre-animation-principles", "repo": "dylantarre/animation-principles", "dir": "dylantarre-animation-principles",
        "license": "MIT", "stars": None, "installs_ref": 3002, "base_score": 84,
        "note": "动画原则技能库（MIT，144 技能，安装量 600–3000）：timing/反馈/转场/微交互/无障碍动效等，适合 UI 动画与转场特效。",
        "default_dirs": ["ui-animation"],
        "skills": {
            "universal-reference": {"dirs": ["game-motion", "ui-animation"], "score": 86, "kw": ["动画原则", "universal reference"]},
            "game-development": {"dirs": ["game-motion", "game-feel"], "kw": ["游戏动画"]},
            "timing-mastery": {"dirs": ["game-motion", "ui-animation"], "kw": ["timing", "节奏"]},
            "physics-intuition": {"dirs": ["game-motion", "ui-animation"], "kw": ["物理直觉", "弹簧"]},
            "micro-interactions": {"dirs": ["ui-animation", "game-feel"], "score": 86, "kw": ["微交互", "micro-interactions"]},
            "feedback-indicators": {"dirs": ["ui-animation", "game-feel"], "kw": ["反馈指示", "loading"]},
            "page-transitions": {"dirs": ["transition-fx", "ui-animation"], "score": 85, "kw": ["转场", "页面转场", "page transitions"]},
            "transition-sequences": {"dirs": ["transition-fx", "ui-animation"], "score": 85, "kw": ["转场序列", "transition"]},
            "entrance-animations": {"dirs": ["ui-animation", "transition-fx"], "kw": ["入场动画"]},
            "exit-animations": {"dirs": ["ui-animation", "transition-fx"], "kw": ["退场动画"]},
            "loading-states": {"dirs": ["ui-animation", "transition-fx"], "kw": ["加载态", "loading"]},
        },
    },
    {
        "namespace": "mblode-agent-skills", "repo": "mblode/agent-skills", "dir": "mblode-agent-skills",
        "license": "MIT", "stars": None, "installs_ref": 11774, "base_score": 86,
        "note": "UI 动画/设计/验证技能集（MIT，63 技能，ui-animation 安装量 1.2万）。",
        "default_dirs": ["ui-animation"],
        "skills": {
            "ui-animation": {"dirs": ["ui-animation", "game-motion"], "score": 88, "kw": ["UI 动画", "Web 动效", "交互反馈"]},
            "ui-design": {"dirs": ["ui-animation", "canvas-dom-ui"], "kw": ["UI 设计"]},
            "ui-verification": {"dirs": ["ui-animation", "canvas-dom-ui"], "kw": ["UI 验证", "截图回归"]},
        },
    },
    {
        "namespace": "wondelai-skills", "repo": "wondelai/skills", "dir": "wondelai-skills",
        "license": "MIT", "stars": None, "installs_ref": 8973, "base_score": 84,
        "note": "产品/UX 技能集（MIT，199 技能；microinteractions 安装量 9k）：微交互与交互细节。",
        "default_dirs": ["ui-animation"],
        "skills": {"microinteractions": {"dirs": ["ui-animation", "game-motion", "game-feel"], "score": 85, "kw": ["微交互", "microinteractions"]}},
    },
    {
        "namespace": "iart-motion-design-skills", "repo": "iart-ai/motion-design-skills", "dir": "iart-motion-design-skills",
        "license": "MIT", "stars": None, "installs_ref": 9868, "base_score": 84,
        "note": "iart.ai 动效设计技能（MIT；color-motion 安装量 9.8k）：色彩动效、背景动效、Logo 动画等。",
        "default_dirs": ["game-motion"],
        "skills": {
            "color-motion": {"dirs": ["game-motion", "transition-fx"], "score": 85, "kw": ["色彩动效", "color motion"]},
            "motion-background": {"dirs": ["game-motion", "transition-fx"], "kw": ["背景动效", "motion background"]},
            "logo-animation": {"dirs": ["game-motion", "ui-animation"], "kw": ["Logo 动画"]},
        },
    },
    {
        "namespace": "humanoit", "repo": "azakhary/humanoit", "dir": "humanoit",
        "license": "MIT", "stars": None, "installs_ref": None, "base_score": 85,
        "note": "编辑器技能与文档采用 MIT。模型、发型与其他素材按上游 LICENSES.md 分别核对。",
        "default_dirs": ["character-3d"],
        "skills": {
            "humanoit": {"path": "mcp", "kw": ["编辑器配对", "权限检查", "humanoit_inspect"],
                         "mcp": ["humanoit-mcp"], "reason": "检查编辑器状态和权限，连接本地 Humanoit MCP。"},
            **{
                f"humanoit-{name}": {
                    "path": f"skills/humanoit-{name}", "kw": keywords,
                    "mcp": ["humanoit-mcp"], "reason": reason,
                }
                for name, keywords, reason in [
                    ("wizard", ["New Human", "角色向导", "分步审核"], "用 New Human 组织建角、分项确认、返工与恢复。"),
                    ("fitting", ["相似度", "角色拟合", "多视图"], "对齐视角和姿态，定位参考图与模型的轮廓差异。"),
                    ("body", ["体型", "人体比例", "肩背"], "从量体数据、图像或代理模型拟合可编辑体型。"),
                    ("face", ["捏脸", "五官", "表情测试"], "比对脸型、眼睑与唇部，检查表情和头颈连接。"),
                    ("hands", ["手型", "手指", "手部拟合"], "校准手掌和手指比例，区分姿态与形体问题。"),
                    ("feet", ["脚型", "脚趾", "足部拟合"], "检查足部形状、比例与参考图的一致性。"),
                    ("smoothing", ["下巴", "颈部", "阴影断层"], "排查下颌与颈部的凹陷、光照和阴影伪影。"),
                    ("hair", ["发型", "发色", "头发"], "按参考图调整发型轮廓与颜色。发型资源另查授权。"),
                    ("clothing", ["服装", "换装", "鞋履", "配饰"], "在角色上制作和评估可编辑服装、鞋履及配饰。"),
                    ("stylization", ["风格化", "写实", "Anime"], "区分角色比例、面部风格和预览光照。"),
                    ("anime", ["动漫角色", "立绘拟合", "补光"], "按立绘匹配风格化比例，检查 Anime 面部与补光。"),
                    ("tripo", ["Tripo", "扫描配准", "代理网格", "GLB"], "用授权的 3D 代理辅助拟合，保留可编辑拓扑。"),
                ]
            },
        },
    },
    {
        "namespace": "posewear", "repo": "atuizz/posewear", "dir": "posewear",
        "license": "MIT", "stars": None, "installs_ref": None, "base_score": 84,
        "note": "选择姿势和服装参考图，保留角度、图源链接及组合提示词。图片需另查许可，图库不提供可蒙皮服装。",
        "default_dirs": ["character-3d"],
        "skills": {
            "posewear": {"path": ".agents/skills/posewear", "kw": ["PoseWear", "服装参考", "姿势参考", "选图"],
                         "mcp": ["posewear-mcp"]},
        },
    },
    {
        "namespace": "sleepy-zone", "repo": "sleepy-zone/sleepy-character-lab", "dir": "sleepy-character-lab",
        "license": "PolyForm-Noncommercial-1.0.0", "stars": None, "installs_ref": None, "base_score": 78,
        "note": "整理角色卡、参考图、发型、服装和姿势。仅限许可允许的非商业用途，商用另查 COMMERCIAL-LICENSE.md。",
        "default_dirs": ["character-3d"],
        "skills": {
            "sleepy-character-studio": {"path": "skills/sleepy-character-studio",
                                        "kw": ["SleepyZone", "角色卡", "立绘", "角色一致性", "参考图"], "mcp": []},
        },
    },
    {
        "namespace": "local", "repo": None, "dir": None, "local_path": ".opencode/skills",
        "license": "MIT", "stars": None, "installs_ref": None, "base_score": 88,
        "note": "本仓库自带的 3D 角色与演出、Three.js 小游戏和 FairyGUI 设计技能。",
        "default_dirs": ["fairygui", "canvas-dom-ui", "ui-animation"],
        "skills": {
            "character-3d-handoff": {"use_sidecar": True},
            "garment-pattern-fitting": {"use_sidecar": True},
            "nedo-cloth-baking": {"use_sidecar": True},
            "threejs-runtime-cloth": {"use_sidecar": True},
            "threejs-character-acting": {"use_sidecar": True},
            "vrm-dialogue-animation": {"use_sidecar": True},
            "fixed-camera-3d-staging": {"use_sidecar": True},
            "threejs-douyin-minigame": {"use_sidecar": True},
            "fgui-ui-design": {"score": 88, "reason": "本仓库 .opencode/skills（license=MIT）。本仓库技能（.opencode/skills）：FairyGUI UI Design，从 p_one_more_pack 项目同步（含 references、Window 弹窗/列表推理/设计图定位参考、design_locator 与 XML 生成/校验脚本）。",
                               "kw": ["FairyGUI UI Design", "FGUI 包搭建", "设计图还原", "设计图元素定位", "design_locator", "控制器/Gear", "组件 XML", "GList 列表", "列表推理", "Window 弹窗", "窗口系统", "SVN 素材同步", "发布", "UI 动画"]},
        },
    },
]

# Existing registry namespaces: auto-annotate skills that fit the focus directions.
EXISTING = [
    {
        "namespace": "gamedev", "repo": "本仓库 samples/skills", "license": "MIT", "stars": None, "installs_ref": None,
        "base_score": 78, "note": "本项目内置样本技能（sidecar 元数据完整，覆盖 WebGL2/WebGPU/无 DOM/Blender/Cocos/小游戏）。",
        "mapping": {
            "threejs-pbr": ["threejs-rendering"], "webgl2-shaders": ["threejs-rendering"],
            "threejs-performance": ["threejs-rendering"], "threejs-postfx": ["threejs-rendering"],
            "webgpu-compute": ["threejs-rendering"], "legacy-phong-lighting": ["threejs-rendering"],
            "game-hud": ["canvas-dom-ui"], "canvas-ui": ["canvas-dom-ui"],
            "blender-glb-export": ["blender-procedural"], "blender-material-bake": ["blender-procedural"],
            "blender-mesh-optimization": ["blender-procedural"],
            "cocos-ui-builder": ["cocos-creator"], "douyin-minigame-adapter": ["minigame"],
            "touch-input": ["minigame", "canvas-dom-ui"],
            "game-visual-design": ["game-paradigm", "game-motion"],
        },
    },
    {
        "namespace": "cloudai-threejs", "repo": "CloudAI-X/threejs-skills", "license": "MIT", "stars": None,
        "installs_ref": 45000, "base_score": 90,
        "note": "社区高安装量 Three.js 技能集（13 个技能，skills.sh 安装量 3.6万–4.5万）：光照/材质/着色器/后处理/性能/加载等。",
        "all": ["threejs-rendering"],
    },
    {
        "namespace": "majid-threejs-game", "repo": "majidmanzarpour/threejs-game-skills", "license": "MIT", "stars": None,
        "installs_ref": 6000, "base_score": 86,
        "note": "Three.js 游戏生产技能集（10 个，安装量 5k–6k）：AAA 画面/VFX/3D 生成/UI/调试/QA。",
        "mapping": {
            "threejs-3d-generator": ["threejs-rendering", "ai-3d-generation"],
            "threejs-aaa-graphics-builder": ["threejs-rendering"],
            "threejs-aaa-vfx-builder": ["vfx-particles", "threejs-rendering"],
            "threejs-audio-generator": [],
            "threejs-debug-profiler": ["threejs-rendering"],
            "threejs-game-director": ["threejs-rendering", "game-paradigm"],
            "threejs-game-ui-designer": ["canvas-dom-ui", "ui-animation"],
            "threejs-gameplay-systems": ["threejs-rendering"],
            "threejs-image-generator": ["ai-3d-generation", "threejs-rendering"],
            "threejs-qa-release": ["threejs-rendering"],
        },
    },
    {
        "namespace": "arjun988-blender", "repo": "arjun988/blender-skills", "license": "MIT", "stars": 7883,
        "installs_ref": 1700, "base_score": 92,
        "note": "94 个 Blender 专家技能（MIT，★7883，活跃维护）：程序化建模、绑定、动画、VFX、Meshy 3D 等。",
        "mapping": {
            "procedural-modeling": ["blender-procedural"],
            "geometry-nodes": ["blender-procedural"],
            "rigging": ["rigging-animation"],
            "animation": ["rigging-animation"],
            "vfx-fx": ["vfx-particles"],
            "meshy-3d": ["ai-3d-generation"],
        },
    },
    {
        "namespace": "el4cteo-blender", "repo": "EL4CTEO/blender-skills", "license": "MIT", "stars": 6061,
        "installs_ref": 2885, "base_score": 90,
        "note": "Blender 5.3 专业工作流技能（MIT，★6061）：建模/UV/烘焙/材质/动画/绑定/模拟/天气特效等 32 个技能。",
        "mapping": {
            "blender-geometry-nodes": ["blender-procedural"],
            "blender-retopology-uv": ["blender-procedural"],
            "blender-texture-baking": ["blender-procedural"],
            "blender-pbr-materials": ["blender-procedural"],
            "blender-sculpting": ["blender-procedural"],
            "blender-export-pipelines": ["blender-procedural"],
            "blender-hardsurface-modeling": ["blender-procedural"],
            "blender-hair-grooming": ["blender-procedural"],
            "blender-environment-kits": ["blender-procedural"],
            "blender-character-rigging": ["rigging-animation"],
            "blender-animation": ["rigging-animation"],
            "blender-facial-shapekeys": ["rigging-animation"],
            "blender-weather-fx": ["vfx-particles"],
            "blender-simulation": ["vfx-particles"],
        },
    },
    {
        "namespace": "gamedev-awesome", "repo": "gamedev-skills/awesome-gamedev-agent-skills", "license": "Apache-2.0",
        "stars": None, "installs_ref": 24000, "base_score": 87,
        "note": "游戏开发技能合集（Apache-2.0，83 个技能，安装量 2万–3.2万）：跨引擎/玩法/发布/美术/音频。",
        "mapping": {
            "threejs-gltf-loading": ["threejs-rendering"],
            "threejs-materials-lighting": ["threejs-rendering"],
            "threejs-scene-setup": ["threejs-rendering"],
            "shader-programming": ["threejs-rendering"],
            "unreal-niagara": ["vfx-particles"],
            "pixijs-rendering": ["pixi"],
            "game-feel": ["game-feel", "game-motion", "game-paradigm"],
            "game-ui-ux": ["canvas-dom-ui", "ui-animation", "game-paradigm"],
            "game-visuals": ["game-motion", "vfx-particles", "game-paradigm"],
            "game-loop": ["game-paradigm"],
            "game-jam": ["game-paradigm"],
            "prototype-fast": ["game-paradigm"],
            "level-design": ["game-paradigm"],
            "game-docs": ["game-paradigm"],
        },
    },
]


def level_for(score: int | None) -> str | None:
    if score is None:
        return None
    if score >= 90:
        return "S"
    if score >= 80:
        return "A"
    if score >= 70:
        return "B"
    return "C"


def split_name_tokens(name: str) -> list[str]:
    return [t for t in re.split(r"[-_\s]+", name.lower()) if t]


def uniq(seq: list[str]) -> list[str]:
    out = []
    for s in seq:
        s = str(s).strip()
        if s and s.lower() not in [x.lower() for x in out]:
            out.append(s)
    return out


def mcp_for_dirs(dirs: list[str]) -> list[str]:
    out: list[str] = []
    for d in dirs:
        for m in DIRECTION_MCP.get(d, []):
            if m not in out:
                out.append(m)
    return out[:6]


def find_skill_dir(repo_dir: Path, skill_name: str, explicit_path: str | None = None) -> tuple[str, str]:
    """Return (relative_path, frontmatter_name) for a skill in a cloned repo."""
    if explicit_path:
        d = repo_dir / explicit_path
        if not (d / "SKILL.md").is_file():
            raise FileNotFoundError(f"{repo_dir.name}: explicit path missing SKILL.md: {explicit_path}")
        meta, _body, _had = parse_frontmatter(read_text_auto(d / "SKILL.md"))
        return explicit_path, str(meta.get("name") or d.name)
    candidates: list[tuple[str, str]] = []
    for dp, dn, fs in os_walk(repo_dir):
        if "SKILL.md" in fs:
            p = Path(dp) / "SKILL.md"
            rel = Path(dp).relative_to(repo_dir).as_posix()
            meta, _b, _h = parse_frontmatter(read_text_auto(p))
            fname = str(meta.get("name") or Path(dp).name)
            dirname = Path(dp).name
            if fname == skill_name or dirname == skill_name or slugify(fname) == slugify(skill_name):
                candidates.append((rel, fname))
    if not candidates:
        raise LookupError(f"{repo_dir.name}: skill not found: {skill_name}")
    pref = [".claude/skills/", "plugin/skills/", "skill/", "skills/", ".agents/skills/", ".opencode/skills/"]
    if len(candidates) > 1:
        for p in pref:
            sub = [c for c in candidates if c[0].startswith(p)]
            if sub:
                sub.sort(key=lambda c: (c[0].count("/"), c[0]))
                return sub[0]
    candidates.sort(key=lambda c: (c[0].count("/"), c[0]))
    return candidates[0]


def os_walk(root: Path):
    import os
    for dp, dn, fs in os.walk(root):
        dn[:] = [d for d in dn if d not in (".git", "node_modules", "__pycache__")]
        yield dp, dn, fs


def git_head(repo_dir: Path) -> str:
    out = subprocess.run(["git", "-C", str(repo_dir), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=15)
    if out.returncode != 0:
        raise RuntimeError(f"not a git clone: {repo_dir}: {out.stderr}")
    return out.stdout.strip()


def build(clones_dir: Path, home: Path) -> dict:
    annotations: dict[str, dict] = {}
    sources_out: list[dict] = []

    for src in SOURCES:
        namespace = src["namespace"]
        local_rel = src.get("local_path")
        repo_dir = None if local_rel else Path(clones_dir) / src["dir"]
        commit = None
        if repo_dir is not None:
            if not repo_dir.is_dir():
                raise FileNotFoundError(f"clone not found for {src['repo']}: {repo_dir}")
            commit = git_head(repo_dir)
        skill_entries: list[dict] = []
        for skill_name, spec in src["skills"].items():
            spec = spec or {}
            if local_rel:
                rel_path = skill_name
                md = ROOT / local_rel / skill_name / "SKILL.md"
                meta, _b, _h = parse_frontmatter(read_text_auto(md))
                fname = str(meta.get("name") or skill_name)
                if spec.get("use_sidecar"):
                    sidecar = json.loads(read_text_auto(md.with_name("skill-manager.json")))
                    spec = {"dirs": sidecar["directions"], "kw": sidecar["keywords"],
                            "mcp": sidecar["mcp"], **sidecar["recommendation"]}
            else:
                rel_path, fname = find_skill_dir(repo_dir, skill_name, spec.get("path"))
            slug = slugify(fname)
            skill_id = f"{namespace}.{slug}"
            dirs = spec.get("dirs", src.get("default_dirs", []))
            score = int(spec.get("score", src.get("base_score", 75)))
            kw = uniq(spec.get("kw", []) + split_name_tokens(fname))
            keywords = uniq(kw + [k for d in dirs for k in DIRECTION_KEYWORDS.get(d, [])])
            mcp = spec.get("mcp", mcp_for_dirs(dirs))
            sig = []
            if src.get("stars") is not None:
                sig.append(f"★{src['stars']}")
            if src.get("installs_ref") is not None:
                sig.append(f"skills.sh 安装量参考 {src['installs_ref']}")
            sig.append(f"license={src['license']}")
            if commit:
                sig.append(f"commit {commit[:10]}")
            repo_label = src["repo"] or f"本仓库 {local_rel}"
            reason = spec.get("reason") or f"{repo_label}（{'，'.join(sig)}）。{src['note']}"
            ann = {
                "directions": dirs, "keywords": keywords, "score": score, "level": level_for(score),
                "reason": reason, "mcp": mcp,
            }
            annotations[skill_id] = ann
            entry = {"id": skill_id, "name": fname, "path": rel_path, "dir": slug, **ann}
            skill_entries.append(entry)
        source_entry = {
            "namespace": namespace, "repo": src["repo"], "clone_dir": src.get("dir"),
            "url": f"https://github.com/{src['repo']}" if src["repo"] else None,
            "local_path": local_rel, "commit": commit, "license": src["license"], "stars": src.get("stars"),
            "installs_ref": src.get("installs_ref"), "base_score": src.get("base_score"),
            "note": src["note"], "skills": skill_entries,
            "reviewed_ids": [f"{namespace}.{slugify(k)}" for k in (src.get("approved_quarantine") or {})],
            "review_notes": src.get("approved_quarantine") or {},
        }
        sources_out.append(source_entry)

    # Existing skills from DB (annotate direction-relevant subset).
    existing_annotated = 0
    if home and (home / "registry" / "skills.sqlite").exists():
        conn = sqlite3.connect(str(home / "registry" / "skills.sqlite"))
        conn.row_factory = sqlite3.Row
        try:
            for ex in EXISTING:
                ns = ex["namespace"]
                rows = conn.execute("SELECT id, original_name FROM skills WHERE namespace=? ORDER BY id", (ns,)).fetchall()
                for row in rows:
                    name = row["original_name"]
                    if "all" in ex:
                        dirs = list(ex["all"])
                    else:
                        if name not in ex["mapping"]:
                            continue
                        dirs = list(ex["mapping"][name])
                    if not dirs:
                        continue
                    score = ex["base_score"]
                    kw = uniq(split_name_tokens(name) + [k for d in dirs for k in DIRECTION_KEYWORDS.get(d, [])])
                    sig = []
                    if ex.get("stars") is not None:
                        sig.append(f"★{ex['stars']}")
                    if ex.get("installs_ref") is not None:
                        sig.append(f"skills.sh 安装量参考 {ex['installs_ref']}")
                    sig.append(f"license={ex['license']}")
                    reason = f"{ex['repo']}（{'，'.join(sig)}）。{ex['note']}"
                    annotations[row["id"]] = {
                        "directions": dirs, "keywords": kw, "score": score, "level": level_for(score),
                        "reason": reason, "mcp": mcp_for_dirs(dirs),
                    }
                    existing_annotated += 1
        finally:
            conn.close()

    mcp_out = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "directions": DIRECTIONS,
        "direction_mcp": DIRECTION_MCP,
        "mcps": MCP_DEFS,
        "auxiliary_mcps": AUX_MCP,
    }
    return {
        "sources": sources_out,
        "annotations": annotations,
        "mcp": mcp_out,
        "existing_annotated": existing_annotated,
    }


def write_docs(catalog: dict) -> None:
    docs = ROOT / "docs"
    docs.mkdir(exist_ok=True)
    mcps = catalog["mcp"]["mcps"]
    dir_names = {d["id"]: d["name"] for d in catalog["mcp"]["directions"]}
    all_skills = []
    for src in catalog["sources"]:
        for sk in src["skills"]:
            all_skills.append((src, sk))
    ann = catalog["annotations"]
    existing_ids = sorted(set(ann) - {sk["id"] for _s, sk in all_skills})
    lines = [
        "# 精选技能目录（按方向标注 / 打分）",
        "",
        "生成时间：" + catalog["mcp"]["generated_at"],
        "",
        "> 评分（0–100，S≥90 / A≥80 / B≥70 / C<70）是**面向本用户关注方向的策展推荐分**，综合来源热度（stars / skills.sh 安装量）、维护活跃度、许可证清晰度、与方向的贴合度与技能内容完整度；不是效果实测分。",
        "> 许可证以仓库实际 LICENSE 为准；标为 `UNKNOWN`/`custom` 的仅建议本地个人使用，再分发/商用前请自行确认。",
        "",
        "## 方向与推荐 MCP",
        "",
        "| 方向 id | 方向 | 说明 | 推荐 MCP |",
        "|---|---|---|---|",
    ]
    for d in catalog["mcp"]["directions"]:
        m = ", ".join("`" + x + "`" for x in catalog["mcp"]["direction_mcp"].get(d["id"], []))
        lines.append(f"| `{d['id']}` | {d['name']} | {d['description']} | {m} |")
    lines.append("")
    for d in catalog["mcp"]["directions"]:
        did = d["id"]
        rows = [(src, sk) for src, sk in all_skills if did in sk["directions"]]
        existing = [(sid, a) for sid, a in ann.items() if sid in existing_ids and did in a.get("directions", [])]
        if not rows and not existing:
            continue
        lines += [f"## {d['name']}（`{did}`）", ""]
        lines.append("| 技能 ID | 推荐分 | 来源 / 许可 | 关键词 | 推荐理由 | MCP |")
        lines.append("|---|---|---|---|---|---|")
        for src, sk in sorted(rows, key=lambda x: (-x[1]["score"], x[1]["id"])):
            kw = "、".join(sk["keywords"][:8])
            reason = sk["reason"].replace("|", "/")
            m = ", ".join(sk["mcp"])
            lines.append(f"| `{sk['id']}` | {sk['score']} ({sk['level']}) | {src['repo'] or src['local_path']} / {src['license']} | {kw} | {reason} | {m} |")
        for sid, a in sorted(existing, key=lambda x: (-(x[1].get("score") or 0), x[0])):
            kw = "、".join(a.get("keywords", [])[:8])
            reason = (a.get("reason") or "").replace("|", "/")
            m = ", ".join(a.get("mcp", []))
            lines.append(f"| `{sid}` | {a.get('score')} ({a.get('level')}) | 既有目录 | {kw} | {reason} | {m} |")
        lines.append("")

    # MCP catalog
    lines += ["## MCP 服务器清单", "", "| MCP id | 名称 | 仓库 | 许可 | ★ | 适用方向 | 说明 |", "|---|---|---|---|---|---|---|"]
    for mid, m in mcps.items():
        dirs = ", ".join(m.get("directions", []))
        lines.append(f"| `{mid}` | {m['name']} | [{m['repo']}]({m['url']}) | {m['license']} | {m.get('stars') or 'N/A'} | {dirs} | {m['summary']} |")
    lines += ["", "### 其他可搭配 MCP（未绑定到方向）", ""]
    for mid, m in catalog["mcp"].get("auxiliary_mcps", {}).items():
        lines.append(f"- `{mid}`：{m['summary']} [{m['repo']}]({m['url']})（{m['license']}，★{m['stars']}）")
    lines.append("")
    (docs / "curated-catalog.md").write_text("\n".join(lines), encoding="utf-8")

    mlines = [
        "# MCP 推荐清单（按方向）", "",
        "面向本仓库关注方向的 MCP 服务器调研结果。连接方式均为 MCP stdio/本地服务或 HTTP，**使用前请核对各仓库 README、许可证与凭据要求**；本仓库不自动安装 MCP。", "",
    ]
    for d in catalog["mcp"]["directions"]:
        did = d["id"]
        mids = catalog["mcp"]["direction_mcp"].get(did, [])
        mlines += [f"## {d['name']}（`{did}`）", ""]
        if not mids:
            mlines += ["- （暂无专用 MCP，建议使用 Playwright/Chrome DevTools MCP 做运行验证）", ""]
            continue
        for mid in mids:
            m = mcps.get(mid)
            if not m:
                continue
            mlines.append(f"- **{m['name']}**（`{mid}`）：{m['summary']}  ")
            mlines.append(f"  仓库：{m['url']} ｜ 许可证：{m['license']} ｜ ★{m.get('stars') or 'N/A'}  ")
            mlines.append(f"  用法：{m.get('usage', '')}")
        mlines.append("")
    mlines += ["## 辅助 MCP（引擎侧验证/调试，不直接解包）", ""]
    for mid, m in catalog["mcp"].get("auxiliary_mcps", {}).items():
        mlines.append(f"- **{m['name']}**（`{mid}`）：{m['summary']} 仓库：{m['url']}（{m['license']}，★{m['stars']}）")
    mlines += ["", "## 接入 Skill Manager", "",
               "把 MCP 配到 Harness（Codex/OpenCode/Claude Code）后，技能返回的 `mcp` 字段给出建议搭配；Skill Manager 自身通过 `skillman serve-mcp` 以 MCP 暴露检索/加载工具，二者互补。",
               "示例（Codex `~/.codex/config.toml` 片段，按仓库文档补全命令/环境变量）：", "",
               "```toml",
               "[mcp_servers.skill_manager]",
               "command = \"python\"",
               "args = [\"D:/skills/skillman.py\", \"serve-mcp\", \"--home\", \"D:/skills/data/skillman-home\"]",
               "```", ""]
    (docs / "mcp-recommendations.md").write_text("\n".join(mlines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--clones", default="/tmp/curated", help="Directory containing shallow clones (by source dir name)")
    ap.add_argument("--home", default=str(ROOT / "data" / "skillman-home"), help="Existing registry home for annotating existing skills")
    ap.add_argument("--out", default=str(ROOT / "curated"))
    args = ap.parse_args()
    clones = Path(args.clones).expanduser()
    home = Path(args.home).expanduser()
    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)

    catalog = build(clones, home)
    (out_dir / "sources.json").write_text(json.dumps({
        "generated_at": catalog["mcp"]["generated_at"],
        "sources": catalog["sources"],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "annotations.json").write_text(json.dumps({
        "version": 1,
        "annotations": catalog["annotations"],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "mcp.json").write_text(json.dumps(catalog["mcp"], ensure_ascii=False, indent=2), encoding="utf-8")
    write_docs(catalog)
    skills_total = sum(len(s["skills"]) for s in catalog["sources"])
    print(f"sources={len(catalog['sources'])} new_skills={skills_total} annotations_total={len(catalog['annotations'])} existing_annotated={catalog['existing_annotated']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
