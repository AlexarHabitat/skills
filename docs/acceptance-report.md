# 验收报告（P0–P2）

日期：2026-12-15
环境：Windows，Python 3.13.14，SQLite 3.53.1（FTS5 可用），Node 22.23.4（仅用于验证 Vercel Skills CLI / 参考）
范围：`Skill_Manager_项目需求与实施计划.md` 的 P0、P1、P2（核心）；P3/P4 未开始，如实列出。

## 1. 交付物对照（需求第 12 节）

| 需求产物 | 状态 | 位置/证据 |
|---|---|---|
| 可启动本地工具、源码、测试 | ✅ | `skillman.py`、`src/skill_manager/`、`tests/`（28 项通过，`docs/evidence/tests.txt`） |
| README（中文）、上手、安装/卸载、MCP/CLI 示例 | ✅ | `README.md`、`docs/operations.md` |
| 迁移/版本/锁文件文档、索引重建、备份恢复 | ✅ | `docs/operations.md`、`docs/ADR-0001-architecture.md` |
| 样本技能目录/导入列表、4 个 profiles、AGENTS.md 模板 | ✅ | `samples/skills`（18）、`scripts/bootstrap_demo.py`、`profiles.py`、`adapters.bootstrap_text` |
| 评测脚本、真实日志、可复现报告、风险 | ✅（检索基准）；真实项目效果评测未做 | `evals/`、`docs/P0-research.md` §5、本文件 §5 |
| 管理界面真实截图与 e2e | ⏳ 未实现（P3） | — |
| 后续开发清单与阶段记录 | ✅ | `docs/MVP-plan.md` §5、本文件 §6 |

## 2. P0 验收

| 验收项 | 结果 |
|---|---|
| 调研 ≥2–3 个 Router/Registry 项目与 Skills CLI | 7 个仓库全部克隆核实 commit/许可证/源码/测试；Vercel `skills@1.11.0` CLI 实跑成功 |
| 收集 Harness 真实配置、激活机制、限制 | Codex 0.178.0-alpha.5 / OpenCode 2.4.5 本机配置+CLI 实读；Claude Code 文档级（无 CLI） |
| 最小 MCP/CLI 让实际 Agent 检索并读取测试技能 | 最小 MCP 服务被 Codex 与 OpenCode 实际调用（`experiments/p0/logs/`）；正式 `serve-mcp` 也完成同样闭环（`docs/evidence/`） |
| ADR、数据模型、MVP 范围、风险、基准任务 | `docs/ADR-0001-architecture.md`、`docs/MVP-plan.md`、`evals/benchmark_tasks.jsonl` |

**关键实测结论**：
- 原生 200 技能 vs 空项目：输入 tokens `12,706 → 17,272`（+4,566，约 22.8/技能）；MCP 200 技能：`12,777`（+71，固定工具描述）。
- 会话中新增技能：Codex `exec resume` 同一 thread 也能看到新的原生技能（该版本自动刷新）；MCP 目录新增 `mcp-beta` 后同一会话立即 `search`/`load` 成功，无需改 Harness 目录或重启。
- Codex `exec` MCP 工具需 `--approve-for-me`；`approval_policy=never` 反而报错。Windows 管道需 UTF-8 强制读写（已在正式实现修复）。

## 3. P1 验收

| 项 | 结果 |
|---|---|
| 导入目录/Git，解析、命名、版本、哈希、SQLite/FTS5、状态、查询 | ✅ |
| 真实技能 ≥50（或标注混合样本） | **251 个技能**：18 个内置样本（`gamedev.*`，标注为自写）+ 233 个真实开源技能（`arjun988-blender` 95、`gamedev-awesome` 83、`el4cteo-blender` 32、`cloudai-threejs` 13、`majid-threejs-game` 10）。`docs/evidence/catalog.txt` 含每个来源 URL、commit、许可证（MIT×4、Apache-2.0×1）。arjun988 仓库含 190 个 SKILL.md 目录，其中 95 对内容完全一致，按幂等规则去重为 95 个版本 |
| 自动测试：解析异常、重复名、更新、索引、路径安全 | ✅ 28 项测试覆盖：frontmatter（折叠/nested）、幂等导入、同名冲突加哈希后缀、更新/回滚恢复哈希、高风险隔离、路径穿越拒绝、FTS 重建一致、硬约束/互斥/依赖/环/缺失依赖/预算、MCP 协议与副作用、CLI、adapter |
| 搜索、查看、版本锁定、回滚 | ✅ `search` 中文同义词；`show`；`rollback`；`plan` 锁文件含 version_id/revision/content_hash；`load_skill(revision=...)` 固定版本 |
| 生命周期与隔离 | ✅ `imported/reviewed/tested/stable/deprecated/quarantined`；`curl|bash` 样本自动 quarantined 且不参与搜索/解析 |

`doctor`（`docs/evidence/doctor.txt`）：目录、skills/versions、FTS 数量、profiles、store 存在性、全部 active 哈希、schema_version=1 全部 PASS。

## 4. P2 验收

| 项 | 结果 |
|---|---|
| 结构过滤、排序、解释、依赖/冲突、profile、阶段计划、按需读取 | ✅ 全部实现；排序权重在 profile 可配；返回 `score_parts` 与 `reasons` |
| 4 个 profiles | `threejs-browser`、`threejs-douyin`、`cocos-creator`、`blender-assets`（已 seed） |
| `plan create`（douyin 示例） | 4 个阶段全部解析并锁定版本；`manifests/douyin-demo.json` 含 revision/hash/score/reason/status；总估算 261/8000 tokens |
| MCP 6 工具 | `search_skills` / `resolve_skills` / `load_skill` / `list_references` / `get_reference` / `report_result`，统一 `status/data/warnings/error_code`；日志 `<home>/logs/mcp.log` |
| 真实 Codex CLI 端到端 | 正式 `serve-mcp` 实跑：`search_skills(抖音小游戏 WebGL2 无 DOM 适配, threejs-douyin)` → `load_skill(gamedev.douyin-minigame-adapter)` → 最终回答 `# Douyin Mini Game Adapter`（`docs/evidence/codex_mvp_smoke.jsonl`） |
| 真实 OpenCode CLI 端到端 | 正式 `serve-mcp` 实跑：检索返回 `gamedev.douyin-minigame-adapter`；`load_skill` 回答 `# Douyin Mini Game Adapter`（`docs/evidence/opencode_mvp_search.jsonl`、`opencode_mvp_load.jsonl`） |
| 硬约束/安全测试 | WebGPU 技能在 `threejs-douyin` 候选被排除并入 `excluded`；`resolve` 返回 `INCOMPATIBLE`；`needs_verification` 默认不放行；`get_reference` 拒绝 `..`/绝对路径；循环/冲突/超预算均返回明确错误码 |
| Harness 适配器 | `adapter codex/opencode/claude-code/generic` 输出配置片段；`--bootstrap` 输出 AGENTS.md 指令模板（需显式 `--write-agents` 才写文件） |
| 检索基准 | 62 条任务：**Recall@5 = 62/62 = 100%**；`forbidden_hits = 0`；两次运行结果完全一致；251 条目热缓存延迟 p50 6.76ms / p95 17.31ms / mean 9.26ms；1000 条目合成基准 p50 17.97ms / **p95 139.44ms** / mean 37.1ms / max 141.51ms（冷启动与索引另计，单进程本机；见 `evals/report.json`） |

说明与诚实边界：
- 基准集由本次实现者按维度编写并标注，Recall 100% 只说明实现与标注一致，不代表通用语义检索能力；存在过拟合风险，P5/P4 需独立评测集与实际项目效果验证。
- 1000 条目为合成任务（40 次查询）；首查（含首次读盘解析）最慢约 148.86ms，报告取全量 40 次分位值；设备为普通 Windows 桌面环境，非低端移动设备。
- 一次 OpenCode 运行因本地模型 provider `ECONNRESET` 失败，重试成功；不归因于 MCP 服务。

## 5. 风险与未解决

1. **P3 缺管理 UI**：无前端/浏览器 e2e/截图；按需求文档属下一阶段。
2. **P4 缺真实项目效果评测**：未做 A/B/C（无技能/原生/动态路由）对照，无 Three.js WebGL2 Demo、Blender GLB 验证、FPS/Draw Calls/成本数据；不得声称动态路由提高渲染质量。
3. **Claude Code 未实测**：本机无 `claude` CLI；配置片段与技能路径来自官方文档，未验证真实连接。
4. **原生技能刷新行为依赖版本**：Codex 0.178 在 resume 时会刷新；其他版本/交互模式未测。
5. **语义检索有限**：同义词表 + CJK bigram 对长尾/跨语言表达可能失效；Embedding 混合检索需评测驱动。
6. **安全**：静态审查为启发式，不构成安全保证；未执行任何第三方技能脚本。
7. **数据规模**：当前 251 技能；SQLite FTS5 与 Python 排序可扩到千级（已测 1000），万级以上未测。

## 6. 复现步骤

```bash
python -m unittest discover -s tests -v                 # 28 tests
python skillman.py --home data/skillman-home doctor
python skillman.py --home data/skillman-home eval --out evals/report.json --scale 1000 --json
# 真实 Harness smoke：见 docs/harness-integration.md §2
```

第三方技能仓库不随本仓库分发；用 `scripts/bootstrap_demo.py` 从记录的 URL 重新克隆导入即可复现 251 条目目录（commit 可能随时间更新）。
