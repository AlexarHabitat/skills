"""Bilingual (English + Chinese) tokenization and FTS helpers.

SQLite FTS5's default unicode61 tokenizer does not segment Chinese well, so
we index space-separated tokens consisting of ASCII words plus CJK bigrams,
and expand both query and index with a built-in Chinese/English synonym table.
"""
from __future__ import annotations

import re

from .zhconv import t2s

ASCII_TOKEN_RE = re.compile(r"[a-z0-9]+")
CJK_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")

SYNONYM_GROUPS: list[list[str]] = [
    ["光照", "灯光", "lighting", "light"],
    ["材质", "material", "materials", "pbr"],
    ["着色器", "shader", "shaders", "glsl", "wgsl"],
    ["渲染", "render", "rendering"],
    ["烘焙", "bake", "baking"],
    ["导出", "export", "exporting"],
    ["模型", "model", "models"],
    ["网格", "mesh", "geometry"],
    ["贴图", "纹理", "texture", "textures", "uv"],
    ["性能", "performance", "optimization", "optimize", "优化"],
    ["优化", "optimization", "optimize", "performance"],
    ["物理", "physics", "collision", "碰撞"],
    ["碰撞", "collision", "physics"],
    ["动画", "animation", "animate"],
    ["音频", "音效", "audio", "sound"],
    ["界面", "ui", "hud", "interface"],
    ["触控", "触摸", "touch", "input"],
    ["阴影", "shadow", "shadows"],
    ["粒子", "particle", "particles", "vfx", "特效"],
    ["特效", "effects", "vfx", "particle"],
    ["相机", "camera", "cinematography"],
    ["小游戏", "minigame", "minigames", "mini-game"],
    ["抖音", "douyin", "tiktok"],
    ["角色", "character", "characters", "avatar"],
    ["捏脸", "脸型", "face"],
    ["体型", "body"],
    ["发型", "头发", "hair"],
    ["手型", "手部", "hands"],
    ["脚型", "足部", "feet"],
    ["换装", "服装", "clothing", "outfit"],
    ["姿势", "姿态", "pose"],
    ["参考", "reference", "references"],
    ["拟合", "fitting"],
    ["布料", "cloth"],
    ["蒙皮", "skinning"],
    ["口型", "唇形", "viseme"],
    ["载具", "车辆", "vehicle", "vehicles", "car"],
    ["地形", "terrain", "environment"],
    ["环境", "environment", "terrain", "scene"],
    ["后期", "后期处理", "postprocessing", "postfx", "post-processing"],
    ["卡通", "toon", "cel"],
    ["骨骼", "绑定", "rig", "rigging", "skeleton"],
    ["测试", "test", "testing", "qa", "playtest"],
    ["发布", "publish", "release", "shipping"],
    ["加载", "loader", "loading", "loaders"],
    ["交互", "interaction", "input"],
    ["场景", "scene", "scenes"],
    ["风格化", "stylized", "npr"],
    ["重拓扑", "retopology", "retopo"],
    ["布局", "layout", "hud"],
    ["调试", "debug", "profiler", "debugging"],
    ["分析", "profile", "profiler", "analysis"],
    ["纹理", "texture", "textures"],
    ["建模", "modeling", "modelling", "sculpting"],
    ["雕刻", "sculpting", "sculpt"],
    ["合成", "compositing", "composite"],
    ["品牌", "brand", "branding"],
    ["幻灯片", "slides", "presentation"],
    ["设计", "design", "design-system"],
    ["顿帧", "卡肉", "hitstop", "hit-stop", "hit pause", "freeze frame"],
    ["打击感", "手感", "game feel", "juice"],
    ["屏幕震动", "震屏", "screen shake", "shake"],
    ["受击", "受击反馈", "hit reaction", "impact"],
    ["转场", "transition", "transitioning"],
    ["微交互", "microinteraction", "microinteractions"],
    ["动效", "motion", "motion design"],
    ["缓动", "easing", "tween"],
    ["游戏", "game"],
    ["范式", "paradigm"],
]

SYNONYM_MAP: dict[str, set[str]] = {}
for _group in SYNONYM_GROUPS:
    for _term in _group:
        SYNONYM_MAP.setdefault(_term.lower(), set()).update(t.lower() for t in _group)


def raw_tokens(text: str) -> list[str]:
    """ASCII words + CJK bigrams (unigram for single-char runs), normalized to Simplified Chinese."""
    if not text:
        return []
    text = t2s(text).lower()
    out: list[str] = []
    for m in ASCII_TOKEN_RE.finditer(text):
        tok = m.group(0)
        if len(tok) >= 2 or tok.isdigit():
            out.append(tok)
    for run in CJK_RUN_RE.findall(text):
        if len(run) == 1:
            out.append(run)
        else:
            out.extend(run[i:i + 2] for i in range(len(run) - 1))
    return out


def expand_tokens(tokens: list[str]) -> list[str]:
    """Add built-in synonyms. Deterministic order (sorted expansion)."""
    out: list[str] = []
    seen: set[str] = set()
    for tok in tokens:
        if tok not in seen:
            seen.add(tok)
            out.append(tok)
        syns = SYNONYM_MAP.get(tok)
        if syns:
            for s in sorted(syns):
                if s not in seen:
                    seen.add(s)
                    out.append(s)
    return out


def token_set(text: str) -> set[str]:
    return set(raw_tokens(text))


def build_index_tokens(fields: list[str], body: str = "", max_body_chars: int = 4000) -> str:
    combined = " ".join(f for f in fields if f)
    tokens = raw_tokens(combined) + raw_tokens(body[:max_body_chars])
    if not tokens:
        return ""
    expanded = expand_tokens(tokens)
    return " ".join(expanded[:6000])


def fts_match_expr(tokens: list[str], max_terms: int = 48) -> str:
    terms: list[str] = []
    for t in tokens:
        if t not in terms:
            terms.append(t)
        if len(terms) >= max_terms:
            break
    quoted = ['"' + t.replace('"', '""') + '"' for t in terms]
    return "tokens : (" + " OR ".join(quoted) + ")"
