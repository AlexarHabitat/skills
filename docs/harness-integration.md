# Harness 集成说明（基于真实安装与实测）

日期：2026-12-15。实测环境：Windows（Administrator）；Python 3.13.14；SQLite 3.53.1（FTS5）。

## 1. 已核实接口

| 项目 | Codex CLI | OpenCode CLI | Claude Code |
|---|---|---|---|
| 本机版本/状态 | `codex-cli 0.178.0-alpha.5`（WindowsApps 安装，ChatGPT 登录，PATH 无别名需绝对路径） | `opencode v2.4.5`（桌面版内置 `resources/opencode-cli.exe`） | 仅 VS Code 扩展 `anthropic.claude-code 2.1.341/346`，无 `claude` CLI → **未 CLI 实测** |
| 全局配置 | `~/.codex/config.toml`；MCP `[mcp_servers.<name>] command/args/env`；`codex mcp list/add/remove` | `~/.config/opencode/opencode.json` + 项目 `opencode.json`；MCP `mcp.servers.<name>.{type:"local",command:[...],environment:{}}`（`opencode mcp add` 自动生成） | `~/.claude.json` / 项目 `.mcp.json`（`mcpServers`）；技能 `~/.claude/skills`、`.claude/skills`、插件 |
| 原生技能路径 | 项目 `.agents/skills`（CWD 向上到仓库根）、`~/.agents/skills`、`/etc/codex/skills`（Linux/受管）、`~/.codex/skills/.system` | 项目 `.opencode/skills`、`.claude/skills`、`.agents/skills`（向上到 git 根）；全局 `~/.config/opencode/skills`、`~/.claude/skills`、`~/.agents/skills`；另有 `skills` 配置数组 | `~/.claude/skills`、`.claude/skills`、插件、`--add-dir` |
| 初始技能元数据上限 | 约上下文窗口 2% 或 8000 字符；超出缩短描述/剔除并告警 | 文档未给出固定上限；`maxActiveSkills` 由扩展实现自行控制 | 描述截断到 1536 字符 |
| 会话中新增技能 | **实测**：`codex exec resume` 同一 thread 后新增的 `native-beta` 立即可见（无需新 thread）；文档称自动检测、未显示时重启 | 官方文档未明确；原生 `skill` 工具按需加载 | 官方文档：监视 `~/.claude/skills`、项目 `.claude/skills` 热更新，可 `/reload-skills`；Bare mode 不监视 |
| 动态 MCP 检索 | 实测 `search_skills → load_skill` 成功 | 实测 `tools.skillman.search_skills / load_skill` 成功 | 文档：v2.1.331+ 支持 MCP 提供技能（MCP resources），多数前端字段不可用 |

## 2. 实测记录

1. **Codex × 正式 `serve-mcp`**（`docs/evidence/codex_mvp_smoke.jsonl`）：
   - 命令：`codex exec --skip-git-repo-check --ignore-user-config --json --approve-for-me -c 'mcp_servers.skillman.command="python"' -c 'mcp_servers.skillman.args=["D:/skills/skillman.py","serve-mcp","--home","D:/skills/data/skillman-home"]' "<prompt>"`
   - 事件：`mcp_tool_call search_skills {"task":"抖音小游戏 WebGL2 无 DOM 适配","profile":"threejs-douyin"} status=completed` → `mcp_tool_call load_skill {"id":"gamedev.douyin-minigame-adapter"} status=completed` → 回答 `# Douyin Mini Game Adapter`。
   - 服务端日志 `data/skillman-home/logs/mcp.log` 记录相同调用与返回 ids。
2. **OpenCode × 正式 `serve-mcp`**（`docs/evidence/opencode_mvp_search.jsonl`、`opencode_mvp_load.jsonl`）：
   - 项目 `opencode.json` 挂载本地 MCP；`opencode run --standalone --auto --format json`。
   - OpenCode 使用 Code Mode `tools.skillman.*` 调用检索，返回 `gamedev.douyin-minigame-adapter`；`load_skill` 返回标题 `# Douyin Mini Game Adapter`。
   - 备注：一次运行遇到本地模型 provider `ECONNRESET`（`docs/evidence` 未收录该失败输出；重试成功），与 MCP 服务无关。
3. **P0 最小服务对照实验**（`experiments/p0/logs/`）：
   - 原生 200 技能常驻输入 +4,566 tokens；MCP 200 技能仅 +71 tokens（空项目 12,706 tokens）。
   - 原生与 MCP 都能在同一会话恢复后看到新增技能；MCP 无需把技能写入任何 Harness 技能目录，也无需改 Harness 配置。

## 3. 集成注意事项（踩坑记录）

- **Codex 审批**：`codex exec` 非交互模式下 MCP 工具调用默认被拒（`interactive approval is unavailable in exec mode`）；`approval_policy="never"` 也被拒（`requires approval, but approval policy is never`）；使用 `--approve-for-me` 成功（或 `--dangerously-bypass-approvals-and-sandbox`，仅限隔离环境）。GUI/TUI 中按正常审批流即可。
- **Codex `-c` 数组**：`mcp_servers.<name>.args` 值按 TOML 解析，Windows 路径用正斜杠；反斜杠需双转义，否则解析为字符串导致配置加载失败。
- **Windows stdio UTF-8**：MCP 子进程默认按本地代码页读取管道，中文参数会解码失败导致 `Transport closed`。本项目 `mcp_server.py` 直接读写 `sys.stdin.buffer`/`sys.stdout.buffer` 并按 UTF-8 编解码，已修复（修复后 Codex 中文任务实测通过）。
- **OpenCode MCP 配置格式**：v2.4.5 使用 `mcp.servers.<name>`（不是旧版顶层 `mcp.<name>`）；`command` 是数组；环境变量写在 `environment`；`opencode mcp list` 在非交互下可能显示未配置，以实际 `opencode run` 连线日志为准。
- **Codex 认证与配置隔离**：`--ignore-user-config` 不读取 `config.toml`，但认证仍用 `CODEX_HOME` 下的 `auth.json`；可借此不修改用户全局配置做实验。

## 4. 接入步骤（推荐）

1. `python skillman.py --home <home> init && python scripts/bootstrap_demo.py --home <home> ...`
2. `python skillman.py --home <home> adapter codex`（或 `opencode` / `claude-code`）生成配置片段，人工确认后粘贴到对应配置文件。
3. `python skillman.py --home <home> adapter generic --bootstrap --write-agents <项目>/AGENTS.md`（显式写入项目规则）。
4. 用目标的 `search_skills` + `load_skill` 做 smoke test；确认 MCP 日志 `logs/mcp.log` 有调用记录。
5. 回退：删除对应 MCP 配置条目即可，Skill Manager 数据独立于 Harness。
