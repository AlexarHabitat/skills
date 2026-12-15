# P0 技术调研与实验报告

日期：2026-12-15
状态：已完成（证据均为本机真实运行产出，见 `experiments/p0/logs/`）

## 1. 调研方法

- 候选仓库全部 `git clone --depth 1` 到临时目录并核对 commit、许可证、源码结构、测试数量（不只读 README）。
- 本机 Harness 通过真实安装目录、配置文件、`--help` 与官方文档交叉验证。
- 动态检索/加载机制用最小 MCP stdio 服务（纯 stdlib）+ 真实 Codex CLI / OpenCode CLI 运行验证。
- 未安装或无法运行的项如实记录，不声称通过。

## 2. 候选开源项目核实（2026-12-15）

| 项目 | commit / 版本 | 许可证 | 语言/运行条件 | 核心能力（已核实） | 实测状态 | 缺口/结论 |
|---|---|---|---|---|---|---|
| [vercel-labs/skills](https://github.com/vercel-labs/skills) | `589a555` / npm `skills@1.11.0` | MIT | TS，Node >= 22.20 | 78+ Agent 的技能安装路径、`skills-lock.json`、`add/use/find/list/update/remove` | 本机 `npx skills@1.11.0 --help` 实跑成功（需 `--registry=https://registry.npmjs.org`，内网镜像缺件） | 把技能复制进各 Harness 目录、按副本维护；无统一索引/版本库/路由。**复用结论：** 参考其 Agent 路径表与锁文件模式，不直接依赖其 CLI 作为核心 |
| [Mane087/skill-router](https://github.com/Mane087/skill-router) | `83d1a01` / `0.2.4` | MIT | TS；source 需 Node >= 24（本机 22.23 不满足） | MCP `skills_search` / `skills_get` / `skills_get_reference`；确定性排序（无模型/网络/embedding）；扫描 ~/.claude、~/.codex、~/.config/opencode、~/.agents 及项目目录；带命中理由；有 evals | 仅源码与元数据核实，未运行（Node 版本不满足）；npm 有发布包但内网镜像旧/缺件 | 只读、无不可变版本库/SQLite/中英文同义词/依赖解析/项目锁。**结论：** 排序与解释设计可借鉴（MIT），不整体引入 |
| [mhingston/skillrouter](https://github.com/mhingston/skillrouter) | `a90423b` | MIT | Go（本机无 Go） | MCP `search_skills` / `read_skill` / `read_resource`；加权词法 + 可选 OpenAI 兼容 embedding；内置评测语料；harness-agnostic | 源码/README 核实，未运行（无 Go 工具链） | 无 registry/持久化/版本/UI。**结论：** 词法+可选混合检索思路可借鉴 |
| [skills-mcp/skills-mcp](https://github.com/skills-mcp/skills-mcp) | `74a0292` / `0.0.5` | **无 LICENSE** | TS/npm | 把本地 skills 目录暴露为 MCP 服务 | 源码/README 核实 | 许可证不明、2025-10 后无更新、无自动化测试。**结论：** 不采用、不复制代码（合规风险） |
| [zouyingcao/agentskills-mcp](https://github.com/zouyingcao/agentskills-mcp) | `3258938` | Apache-2.0 | Python；依赖 `flowllm>=0.2`、`pipreqs`（较重） | 通过 MCP 做渐进式披露 | 源码/依赖核实，未安装运行 | 依赖重、约一年未更新。**结论：** 仅作接口参考 |
| [justQrius/skills_runtime_registry](https://github.com/justQrius/skills_runtime_registry) | `cea1fbd` / `1.3.0` | **无 LICENSE** | Python stdlib | 很全：discover/search/resolve/load/get_file/execute（需授权）、manifest schema、MCP 服务 | 源码/README 核实 | 许可证不明不可复制；设计可参考（manifest/审批/受限执行） |
| [YiyuZh/dsh-skillflux](https://github.com/YiyuZh/dsh-skillflux) | `29f5854` / `0.5.1-dsh.3` | MIT | TS | 规则路由 + 中英文词法、自适应 boost、catalog 预算、token 遥测、远程发现、缓存治理、MCP Skills 扩展 | 源码/README 核实，未运行 | 强绑定 DSH 宿主生命周期/host hooks，独立复用成本高。**结论：** 借鉴 catalog 预算/解释/缓存治理思想 |
| [agentskills.io](https://agentskills.io/) 规范 | 实时页面 | 开放规范 | — | 技能=目录含 `SKILL.md`；YAML frontmatter（`name`/`description` 必需，可选 `license`/`compatibility`/`metadata`/`allowed-tools`）；渐进式披露 | WebFetch 实读 | 作为导入/解析规范基线；扩展元数据必须放 sidecar/DB，不改原文 |

**复用决策**：没有项目同时满足"独立于 Harness + 不可变版本库 + 本地 SQLite/FTS5 + 中英文检索 + 项目 profile/阶段计划 + 锁文件/回滚 + 管理 CLI"。因此 MVP 采用 **Python 3.13 标准库 + SQLite FTS5 自研核心**（零第三方依赖，离线可复现），复用/遵循：Agent Skills 规范、Vercel 的 Agent 路径表、skill-router/skillflux 的排序解释与预算思想。不引入 Node/Go 运行时依赖。

## 3. Harness 实际接口（本机实测 + 官方文档）

| Harness | 本机存在 | 配置位置/格式 | 原生技能发现路径 | 会话中新增技能 | MCP 接入 |
|---|---|---|---|---|---|
| **Codex CLI** `0.178.0-alpha.5`（WindowsApps 安装，已登录 ChatGPT） | ✅ 可运行 | `~/.codex/config.toml`；MCP 为 `[mcp_servers.<name>]`：`command`、`args`、`env`；`codex mcp add/list/remove` 可管理 | 项目：从 CWD 向上到仓库根的 `.agents/skills`；用户：`~/.agents/skills`；系统：`~/.codex/skills/.system`（本机 7 个）；另有插件/账户技能 | 文档："自动检测变化，更新不显示则重启"；**实测**：同一 thread `exec resume` 后新增的 `native-beta` 立即可见（无需新会话） | 实测 stdio MCP：`server/discover` + `initialize` + `tools/list` + `tools/call` 全通；非交互执行 MCP 工具需 `--approve-for-me`（或 bypass），`approval_policy=never` 会被拒 |
| **OpenCode** CLI `v2.4.5`（桌面版内置 `opencode-cli.exe`） | ✅ 可运行（`opencode run` 基线成功） | 全局 `~/.config/opencode/opencode.json`；项目 `opencode.json`；新版 MCP：`mcp.servers.<name>.type=local`、`command:[...]`、`environment:{...}`（由 `opencode mcp add` 实测生成） | 项目 `.opencode/skills`、`.claude/skills`、`.agents/skills`（向上到 git 根）；全局 `~/.config/opencode/skills`、`~/.claude/skills`、`~/.agents/skills`；另有 `skills` 配置数组 | 官方文档：技能通过原生 `skill` 工具按需加载；权限可用 `skill` action 控制 | 实测项目级 `opencode.json` 挂载 stdio MCP 成功（协议 `2025-11-25`），工具名 `tools.<server>_<tool>` / 原生 `<server>_<tool>` |
| **Claude Code**（VS Code 扩展 `anthropic.claude-code` 2.1.341/2.1.346） | ⚠️ 无 `claude` CLI 在 PATH | `~/.claude/skills`、项目 `.claude/skills`、插件；MCP 配置 `.mcp.json` / `claude mcp add` | 全局/项目/插件/嵌套目录；启动只加载名称+描述（描述截断 1536 字符） | 官方文档：监视 `~/.claude/skills`、项目 `.claude/skills` 实时热更新，异常可 `/reload-skills`；Bare mode 不监视 | 文档：v2.1.331+ 支持 MCP 提供技能（经 MCP resources），但多数前端字段不可用 |
| **WorkBuddy/其他 MCP 客户端** | ✅ 本机运行环境 | 各自 MCP 配置 | — | — | 只要支持 MCP stdio tools 即可共用同一 Skill Manager |

## 4. 最小可运行实验与证据

代码：`experiments/p0/minimal_mcp_server.py`（纯 stdlib，MCP stdio，工具 `search_skills`/`load_skill`）、`probe_client.py`、`gen_skills.py`。
日志：`experiments/p0/logs/`（所有 JSONL 为真实命令输出，MCP 服务端逐请求落盘）。

### 4.1 协议与客户端自测
- `probe_client.py` 走完 `initialize → notifications/initialized → tools/list → search_skills → load_skill`，返回 `threejs-pbr` 并带匹配理由。
- 证据：`logs/probe_server.log`。

### 4.2 Codex CLI × MCP（真实 Agent）
- 挂载方式：`codex exec --ignore-user-config -c 'mcp_servers.skillman.command="python"' -c 'mcp_servers.skillman.args=[...]' --approve-for-me`（不改用户全局配置）。
- 结果：Codex 真实发起 `search_skills {"task":"threejs webgl2 pbr lighting"}` → `load_skill {"id":"threejs-pbr"}` → 最终回答 `# Three.js WebGL2 PBR`。
- 证据：`logs/codex_mcp3.jsonl`、`logs/codex_mcp.log`。
- 踩坑记录（集成要点）：
  1. `codex exec` 默认会以"需要人工审批"拒绝 MCP 工具调用（`interactive approval is unavailable in exec mode`）；
  2. `approval_policy="never"` 也不行（`requires approval, but approval policy is never`）；
  3. `--approve-for-me` 自动审批后成功；
  4. `--ignore-user-config` 不影响 `auth.json` 认证；
  5. MCP `args` 在 `-c` 中是 TOML 数组，Windows 路径必须用正斜杠（反斜杠会解析失败）。

### 4.3 OpenCode CLI × MCP（第二 Harness 复用同一服务）
- 项目内 `opencode mcp add skillman -- python ...` 生成 `opencode.json`（`mcp.servers` 结构）。
- 运行 `opencode run --standalone --auto --format json "<prompt>"`。
- 结果：MCP 日志记录 OpenCode 客户端（协议 `2025-11-25`）调用 `search_skills`、`load_skill`；最终文本 `# Three.js WebGL2 PBR`。
- 证据：`logs/opencode_mcp.jsonl`、`logs/opencode_mcp.log`。

### 4.4 原生发现 vs MCP 动态检索
| 实验 | 操作 | 结果 | 证据 |
|---|---|---|---|
| 原生：会话中新增技能 | thread `01a27806-...` 第 1 轮 `.agents/skills` 只有 `native-alpha`；随后加入 `native-beta`，`exec resume` 同一 thread 再问 | 两轮模型列出的技能中均出现新技能（第 1 轮有 `native-alpha`，第 2 轮出现 `native-beta`）→ **该版本 Codex 在恢复会话时会刷新原生列表，不必然需要新开会话** | `logs/native_turn1.jsonl`、`logs/native_turn2.jsonl` |
| MCP：会话中新增技能 | thread `01a27808-...` 第 1 轮 store 只有 `mcp-alpha`；随后向 store 目录写入 `mcp-beta`，同一 thread resume，让模型检索 `beta` 并加载 | 立即 `search_skills("beta") → ["mcp-beta"]`，`load_skill("mcp-beta") → "# MCP Beta"`，未重启 Harness、未改任何 Harness 技能目录 | `logs/dyn_turn1b.jsonl`、`logs/dyn_turn2.jsonl`、`logs/dynamic_mcp.log` |
| 常驻开销对照（同一 prompt `Reply READY`，Codex 自报 usage） | 空项目 / 原生目录 200 技能 / 干净项目+MCP 目录 200 技能 | 输入 tokens：**12,706** / **17,272（+4,566，约 22.8 tokens/技能）** / **12,777（+71）** | `logs/footprint_empty.jsonl`、`logs/footprint_native200.jsonl`、`logs/footprint_mcp200_clean.jsonl` |

结论：
1. 原生发现的开销随技能数量线性增长（200 个约 +4.5k tokens/次会话，1000 个约 +22k），MCP 方案目录规模对常驻开销几乎无影响（固定工具描述 ~70 tokens）。
2. 动态目录更新（新增/变更）在 MCP 下无需改动 Harness 技能目录、无需重开会话；原生方案虽在本次 Codex 版本能热刷新，但仍需要把技能物理放进 `.agents/skills` 并让目录元数据进入上下文。
3. 两者可共存；Skill Manager 采用 MCP 作为主通道，不修改 Harness 原生机制。

## 5. 风险与未解决项

- **未实测**：Claude Code CLI（本机只有 VS Code 扩展，无 CLI）；交互式 TUI 内的技能热更新细节；Codex/OpenCode 的 GUI 客户端；macOS/Linux 路径。
- **行为差异**：不同 Codex 版本对 MCP 审批策略、原生技能刷新时机可能不同，需在适配器文档中保留"版本 + 实测结论"。
- **第三方技能安全**：导入的外部 SKILL.md 可能含恶意指令/脚本；MVP 只做静态启发式审查 + 不执行脚本，不构成安全保证。
- **真实效果评测**（A/B/C 对照、渲染质量/FPS/成本）属 P4 范围，本阶段未开始，不伪造数据。
- 真实技能样本许可证各不同（MIT/Apache-2.0 为主），仅本地导入验证；不将第三方正文分发进本仓库。
