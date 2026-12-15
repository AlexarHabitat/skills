"""Harness adapters: path facts, MCP config snippets and bootstrap instructions.

Nothing here modifies external Harness configuration; callers print or write
files explicitly (`--write`) after user confirmation.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from . import profiles as profiles_mod

REPO_ROOT = Path(__file__).resolve().parents[2]
LAUNCHER = REPO_ROOT / "skillman.py"

BOOTSTRAP_TEMPLATE = """# Skill Manager Bootstrap（放入项目 AGENTS.md / 规则文件）

本项目使用 Skill Manager 作为跨 Harness 的技能库。不要把整个技能目录放进内置 skill 列表，
按以下规则通过 MCP 动态检索、加载并记录：

- 规划前：调用 `search_skills(task=当前任务或子任务, phase=当前阶段, profile={profile})`，依据返回的候选与原因选择；没有合格候选时不要强行匹配。
- 使用前：只加载选定版本：`load_skill(id, revision)`；需要附属文件先 `list_references`，再按需 `get_reference`。
- 遇到新问题、阶段变化或技能未覆盖的能力：再次 `search_skills`，不要只依赖初始结果。
- 硬约束优先（引擎、渲染器、平台、是否需要 DOM、外部工具）。`unverified` 不等于通过，规划时要标注待验证。
- 不要为了读取技能而执行不受信任的脚本或安装命令；脚本执行需用户明确批准。
- 完成后调用 `report_result(run_id, status, metrics, evidence)` 记录实际使用结果与问题。
"""


def _which_many(candidates: list[str]) -> str | None:
    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def detect_installations() -> list[dict]:
    home = Path.home()
    windows_entries = list((Path("C:/Program Files/WindowsApps")).glob("OpenAI.Codex_*/app/resources/codex.exe")) if Path("C:/Program Files/WindowsApps").exists() else []
    codex_bin = shutil.which("codex") or _which_many([str(p) for p in windows_entries])
    opencode_bin = shutil.which("opencode") or _which_many([
        str(home / "AppData/Local/Programs/ai.opencode.desktop/resources/opencode-cli.exe"),
        str(home / ".opencode/bin/opencode"),
    ])
    claude_bin = shutil.which("claude")
    return [
        {
            "harness": "codex",
            "binary": codex_bin,
            "config": str(home / ".codex/config.toml"),
            "config_exists": (home / ".codex/config.toml").exists(),
            "native_skill_dirs": [str(home / ".agents/skills"), ".agents/skills (project)"],
        },
        {
            "harness": "opencode",
            "binary": opencode_bin,
            "config": str(home / ".config/opencode/opencode.json"),
            "config_exists": (home / ".config/opencode/opencode.json").exists(),
            "native_skill_dirs": [
                str(home / ".config/opencode/skills"),
                str(home / ".claude/skills"),
                str(home / ".agents/skills"),
                ".opencode/skills (project)",
            ],
        },
        {
            "harness": "claude-code",
            "binary": claude_bin,
            "config": str(home / ".claude.json") + " / .mcp.json",
            "config_exists": (home / ".claude").exists(),
            "native_skill_dirs": [str(home / ".claude/skills"), ".claude/skills (project)"],
        },
        {
            "harness": "agents-generic",
            "binary": None,
            "config": "-",
            "config_exists": (home / ".agents").exists(),
            "native_skill_dirs": [str(home / ".agents/skills"), ".agents/skills (project)"],
        },
    ]


def _command(home: Path) -> list[str]:
    return [sys.executable, str(LAUNCHER), "serve-mcp", "--home", str(Path(home).resolve())]


def config_snippet(harness: str, home: Path) -> dict:
    cmd = _command(home)
    if harness == "codex":
        toml = (
            "[mcp_servers.skill_manager]\n"
            f"command = {json.dumps(cmd[0])}\n"
            f"args = [{', '.join(json.dumps(a) for a in cmd[1:])}]\n"
        )
        return {"harness": "codex", "format": "toml", "target": "~/.codex/config.toml",
                "snippet": toml, "note": "codex mcp add skill_manager -- <command...> 也可；exec 非交互需 --approve-for-me"}
    if harness == "opencode":
        obj = {"mcp": {"servers": {"skill_manager": {"type": "local", "command": cmd}}}}
        return {"harness": "opencode", "format": "json", "target": "opencode.json (project) 或 ~/.config/opencode/opencode.json",
                "snippet": json.dumps(obj, ensure_ascii=False, indent=2),
                "note": "opencode mcp add skill_manager -- <command...> 会自动写入该项目配置"}
    if harness in ("claude-code", "claude"):
        obj = {"mcpServers": {"skill_manager": {"command": cmd[0], "args": cmd[1:]}}}
        return {"harness": "claude-code", "format": "json", "target": ".mcp.json (project) 或 ~/.claude.json",
                "snippet": json.dumps(obj, ensure_ascii=False, indent=2), "note": "claude mcp add 亦可"}
    obj = {"command": cmd}
    return {"harness": harness or "generic", "format": "json", "target": "任意支持 MCP stdio 的客户端",
            "snippet": json.dumps(obj, ensure_ascii=False, indent=2), "note": ""}


def bootstrap_text(profile: str | None = None) -> str:
    lines = [f"- `{name}`：{preset['description']}" for name, preset in profiles_mod.PRESETS.items()]
    return BOOTSTRAP_TEMPLATE.format(profile=profile or "默认") + "\n可用 profile：\n" + "\n".join(lines) + "\n"
