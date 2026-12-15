"""SKILL.md parsing, metadata extraction and static security review."""
from __future__ import annotations

import json
import re
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
WORD_RE = re.compile(r"[A-Za-z0-9]+")

KNOWN_ENGINES = {
    "threejs", "three.js", "three", "blender", "cocos", "cocos-creator",
    "unity", "unreal", "godot", "phaser", "pixi", "pixijs", "bevy", "defold",
}

TEXT_EXTENSIONS = {
    ".md", ".txt", ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg",
    ".py", ".js", ".ts", ".mjs", ".cjs", ".sh", ".bash", ".ps1", ".bat",
    ".cmd", ".html", ".css", ".glsl", ".vert", ".frag", ".wgsl",
}

SECURITY_RULES = [
    ("pipe_to_shell", "high", re.compile(r"(curl|wget)\s+[^\n|]*\|\s*(ba)?sh", re.I)),
    ("rm_rf_root", "high", re.compile(r"rm\s+-rf\s+/(\s|$|\*)")),
    ("base64_pipe_shell", "high", re.compile(r"base64\s+(-d|--decode)[^\n|]*\|\s*(ba)?sh", re.I)),
    ("ssh_key_access", "high", re.compile(r"(cat|type|Get-Content)\s+[^\n]*\.ssh[/\\]id_", re.I)),
    ("credential_harvest", "medium", re.compile(r"(AWS_SECRET|OPENAI_API_KEY|ANTHROPIC_API_KEY)\s*=")),
    ("eval_call", "medium", re.compile(r"\beval\s*\(")),
    ("os_system", "medium", re.compile(r"\bos\.system\s*\(")),
    ("shell_true", "medium", re.compile(r"subprocess\.[A-Za-z_]+\([^\n]*shell\s*=\s*True")),
    ("powershell_encoded", "medium", re.compile(r"powershell[^\n]*-[Ee]nc(odedcommand)?", re.I)),
]


def slugify(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "unnamed"


def estimate_tokens(text: str) -> int:
    """Explicitly approximate token estimate (not a tokenizer).

    ASCII words ~1.3 tokens; CJK chars ~1.0 token each.
    """
    if not text:
        return 0
    words = len(WORD_RE.findall(text))
    cjk = len(CJK_RE.findall(text))
    return max(1, int(round(words * 1.3 + cjk * 1.0)))


def _parse_scalar(value: str):
    v = value.strip()
    if v == "":
        return ""
    if (len(v) >= 2) and ((v[0] == v[-1] == '"') or (v[0] == v[-1] == "'")):
        return v[1:-1]
    low = v.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if low in ("null", "none", "~"):
        return None
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(p) for p in re.split(r",(?![^\[]*\])", inner)]
    return v


def parse_frontmatter(text: str) -> tuple[dict, str, bool]:
    """Parse a YAML subset frontmatter (scalars, inline lists, nested map, block scalars)."""
    if not text.startswith("---"):
        return {}, text, False
    lines = text.splitlines()
    if lines[0].strip() != "---":
        return {}, text, False
    end = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end = idx
            break
    if end is None:
        return {}, text, False
    fm_lines = lines[1:end]
    body = "\n".join(lines[end + 1:]).lstrip("\n")
    meta: dict = {}
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if raw[0] in " \t":
            i += 1
            continue
        key, sep, rest = raw.partition(":")
        key = key.strip()
        rest = rest.strip()
        if not sep or not key:
            i += 1
            continue
        if rest in (">", ">-", "|", "|-", ">+", "|+"):
            folded = rest.startswith(">")
            buf: list[str] = []
            j = i + 1
            while j < len(fm_lines) and (fm_lines[j].startswith(" ") or fm_lines[j].startswith("\t") or not fm_lines[j].strip()):
                buf.append(fm_lines[j].strip())
                j += 1
            text_val = (" " if folded else "\n").join(x for x in buf if x) if folded else "\n".join(buf).strip("\n")
            meta[key] = text_val
            i = j
            continue
        if rest == "":
            # nested mapping or block list
            nested: dict = {}
            items: list = []
            j = i + 1
            while j < len(fm_lines) and (fm_lines[j].startswith(" ") or fm_lines[j].startswith("\t") or not fm_lines[j].strip()):
                sub = fm_lines[j].strip()
                if not sub:
                    j += 1
                    continue
                if sub.startswith("- "):
                    items.append(_parse_scalar(sub[2:]))
                elif ":" in sub:
                    k2, v2 = sub.split(":", 1)
                    nested[k2.strip()] = _parse_scalar(v2.strip())
                j += 1
            if nested:
                meta[key] = nested
            elif items:
                meta[key] = items
            else:
                meta[key] = ""
            i = j
            continue
        meta[key] = _parse_scalar(rest)
        i += 1
    return meta, body, True


def _as_list(value) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, list):
        out = []
        for v in value:
            out.extend(_as_list(v))
        return out
    s = str(value).strip()
    if not s:
        return []
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1]
    parts = [p.strip().strip("\"'") for p in re.split(r"[,;，；\n]", s)]
    return [p for p in parts if p]


def _as_bool(value):
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in ("true", "yes", "on", "1"):
        return True
    if s in ("false", "no", "off", "0"):
        return False
    return None


def _norm_list(values: list[str]) -> list[str]:
    seen: list[str] = []
    for v in values:
        n = str(v).strip().lower()
        if n and n not in seen:
            seen.append(n)
    return seen


def read_text_auto(path: Path) -> str:
    """Read text that may be UTF-8 or legacy GBK/GB18030 (common in Chinese-authored skills)."""
    data = Path(path).read_bytes()
    for enc in ("utf-8", "gb18030"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def scan_security(skill_dir: Path) -> list[dict]:
    """Heuristic static scan of all text files in a skill dir. Not a security guarantee."""
    flags: list[dict] = []
    for path in sorted(skill_dir.rglob("*")):
        if not path.is_file():
            continue
        if path.suffix.lower() not in TEXT_EXTENSIONS:
            continue
        if path.stat().st_size > 200_000:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = path.relative_to(skill_dir).as_posix()
        for line_no, line in enumerate(text.splitlines(), 1):
            for rule, severity, pattern in SECURITY_RULES:
                if pattern.search(line):
                    flags.append(
                        {"rule": rule, "severity": severity, "file": rel, "line": line_no}
                    )
    return flags


def parse_skill_dir(skill_dir: Path) -> dict:
    """Parse one skill directory. Missing/invalid SKILL.md raises ValueError."""
    skill_dir = Path(skill_dir)
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        raise ValueError(f"SKILL.md not found in {skill_dir}")
    text = read_text_auto(skill_md)
    meta, body, had_fm = parse_frontmatter(text)
    warnings: list[str] = []
    if not had_fm:
        warnings.append("missing_frontmatter")
        meta = {}
    md_meta = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}

    name = str(meta.get("name") or skill_dir.name).strip()
    description = str(meta.get("description") or "").strip()
    if not description:
        warnings.append("missing_description")
    if not NAME_RE.match(name) or len(name) > 64:
        warnings.append(f"invalid_skill_name:{name}")
    if name != skill_dir.name:
        warnings.append(f"name_dir_mismatch:{name}!={skill_dir.name}")

    sidecar: dict = {}
    sidecar_path = skill_dir / "skill-manager.json"
    if sidecar_path.is_file():
        try:
            loaded = json.loads(read_text_auto(sidecar_path))
            if isinstance(loaded, dict):
                sidecar = loaded
            else:
                warnings.append("sidecar_not_object")
        except (OSError, json.JSONDecodeError) as exc:
            warnings.append(f"sidecar_invalid:{exc}")

    tags = _as_list(sidecar.get("tags")) + _as_list(md_meta.get("tags")) + _as_list(md_meta.get("keywords"))
    triggers = _as_list(sidecar.get("triggers")) + _as_list(md_meta.get("triggers"))
    phases = _as_list(sidecar.get("phases")) + _as_list(md_meta.get("phases"))
    aliases = _as_list(sidecar.get("aliases")) + _as_list(md_meta.get("aliases"))
    domain = md_meta.get("domain")
    if domain:
        tags.append(str(domain))
        if str(domain).lower() in KNOWN_ENGINES:
            pass  # engine inference handled below
    role = md_meta.get("role")
    if role:
        tags.append(str(role))

    sc = sidecar.get("compatibility") if isinstance(sidecar.get("compatibility"), dict) else {}
    renderer = _norm_list(_as_list(sc.get("renderer")) + _as_list(sc.get("renderers")) + _as_list(md_meta.get("renderer")) + _as_list(md_meta.get("renderers")))
    platform = _norm_list(_as_list(sc.get("platform")) + _as_list(md_meta.get("platform")))
    engines = _norm_list(
        _as_list(sc.get("engine")) + _as_list(sc.get("engines"))
        + _as_list(md_meta.get("engine")) + _as_list(md_meta.get("engines"))
    )
    tools = _norm_list(_as_list(sc.get("tools")) + _as_list(md_meta.get("tools")))
    os_list = _norm_list(_as_list(sc.get("os")) + _as_list(md_meta.get("os")))
    requires_dom = _as_bool(sc.get("requires_dom"))
    if requires_dom is None:
        requires_dom = _as_bool(md_meta.get("requires_dom"))
    inferred = False
    if not engines and domain and str(domain).lower() in KNOWN_ENGINES:
        engines = [str(domain).lower()]
        inferred = True
    if not engines and sidecar.get("engine"):
        engines = _norm_list(_as_list(sidecar.get("engine")))
        inferred = True

    verification = "verified" if sc.get("verification") == "verified" else (
        "inferred" if (inferred or any([renderer, platform, engines, tools, os_list]) or requires_dom is not None) else "unverified"
    )

    relations: list[dict] = []
    rel_raw = sidecar.get("relations") if isinstance(sidecar.get("relations"), dict) else {}
    for kind, key in (("depends_on", "depends_on"), ("conflicts_with", "conflicts_with"), ("alternative_to", "alternatives")):
        targets = _as_list(rel_raw.get(key)) + _as_list(sidecar.get(key)) + _as_list(md_meta.get(key))
        for target in targets:
            relations.append({"kind": kind, "target": str(target).strip()})

    security = scan_security(skill_dir)
    body_tokens = estimate_tokens(body)

    directions = _norm_list(_as_list(sidecar.get("directions")) + _as_list(md_meta.get("directions")))
    keywords = _as_list(sidecar.get("keywords")) + _as_list(md_meta.get("keywords"))
    mcp_list = _norm_list(_as_list(sidecar.get("mcp")))
    rec = sidecar.get("recommendation") if isinstance(sidecar.get("recommendation"), dict) else {}
    rec_score_raw = sidecar.get("recommend_score", rec.get("score"))
    try:
        rec_score = int(rec_score_raw) if rec_score_raw is not None and str(rec_score_raw).strip() != "" else None
    except (TypeError, ValueError):
        rec_score = None
    rec_level = sidecar.get("recommend_level") or rec.get("level")
    rec_reason = sidecar.get("recommend_reason") or rec.get("reason")
    return {
        "name": name,
        "slug": slugify(name),
        "description": description,
        "license": (str(meta.get("license")) if meta.get("license") else None) or sidecar.get("license"),
        "body": body,
        "body_tokens": body_tokens,
        "tags": _norm_list(tags + triggers),
        "triggers": _norm_list(triggers),
        "phases": _norm_list(phases),
        "aliases": _norm_list(aliases),
        "directions": directions,
        "keywords": _as_list(keywords),
        "recommend_score": rec_score,
        "recommend_level": str(rec_level) if rec_level else None,
        "recommend_reason": str(rec_reason) if rec_reason else None,
        "mcp": mcp_list,
        "compat": {
            "renderer": renderer,
            "platform": platform,
            "requires_dom": requires_dom,
            "engines": engines,
            "tools": tools,
            "os": os_list,
            "verification": verification,
        },
        "relations": relations,
        "security": security,
        "warnings": warnings,
        "raw_meta": meta,
    }
