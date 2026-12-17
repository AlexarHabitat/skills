# 验收报告（P0–P2）

日期：2026-12-15
环境：Windows，Python 3.13.14，SQLite 3.53.1（FTS5 可用），Node 22.23.4（仅用于验证 Vercel Skills CLI / 参考）
范围：`Skill_Manager_项目需求与实施计划.md` 的 P0、P1、P2（核心）；P3/P4 未开始，如实列出。另含 2026-12-15 的方向策展目录扩展（见 §4.1）。

## 1. 交付物对照（需求第 12 节）

| 需求产物 | 状态 | 位置/证据 |
|---|---|---|
| 可启动本地工具、源码、测试 | ✅ | `skillman.py`、`src/skill_manager/`、`tests/`（35 项通过，`docs/evidence/tests.txt`） |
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
| 真实技能 ≥50（或标注混合样本） | **403 个技能**：18 个内置样本（`gamedev.*`，标注为自写）+ 385 个真实开源技能（首批 233 个 + 2026-12-15 策展新增 152 个，来自 45 个 GitHub 仓库 + 1 个本地技能目录）。`docs/evidence/catalog.txt` 含每个来源 URL、commit、许可证（MIT×4、Apache-2.0×1 等）；`curated/sources.json` 按 commit 固定修订。arjun988 仓库含 190 个 SKILL.md 目录，其中 95 对内容完全一致，按幂等规则去重为 95 个版本 |
| 自动测试：解析异常、重复名、更新、索引、路径安全 | ✅ 35 项测试覆盖：frontmatter（折叠/nested）、幂等导入、同名冲突加哈希后缀、更新/回滚恢复哈希、高风险隔离、路径穿越拒绝、FTS 重建一致、硬约束/互斥/依赖/环/缺失依赖/预算、MCP 协议与副作用、CLI、adapter、策展标注/方向过滤/排序、GBK 编码回退 |
| 搜索、查看、版本锁定、回滚 | ✅ `search` 中文同义词；`show`；`rollback`；`plan` 锁文件含 version_id/revision/content_hash；`load_skill(revision=...)` 固定版本 |
| 生命周期与隔离 | ✅ `imported/reviewed/tested/stable/deprecated/quarantined`；`curl|bash` 样本自动 quarantined 且不参与搜索/解析 |

`doctor`（`docs/evidence/doctor.txt`）：目录、skills/versions、FTS 数量、profiles、store 存在性、全部 active 哈希、schema_version=2 全部 PASS。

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
| 检索基准 | 62 条任务：**Recall@5 = 62/62 = 100%**；`forbidden_hits = 0`；两次运行结果完全一致；403 条目热缓存延迟 p50 15.27ms / p95 32.45ms / mean 19.81ms / max 186.84ms；1000 条目合成基准 p50 22.96ms / **p95 162.55ms** / mean 47.51ms / max 180.57ms（冷启动与索引另计，单进程本机；见 `evals/report.json`） |

说明与诚实边界：
- 基准集由本次实现者按维度编写并标注，Recall 100% 只说明实现与标注一致，不代表通用语义检索能力；存在过拟合风险，P5/P4 需独立评测集与实际项目效果验证。
- 1000 条目为合成任务（40 次查询）；首查（含首次读盘解析）最慢约 186.84ms，报告取全量 40 次分位值；设备为普通 Windows 桌面环境，非低端移动设备。
- 一次 OpenCode 运行因本地模型 provider `ECONNRESET` 失败，重试成功；不归因于 MCP 服务。

## 4.1 主题方向策展与过滤（2026-12-15 扩展）

需求：围绕 Three.js 高端渲染管线、Blender 程序化建模、公开模型下载与 AI 图生 3D、骨骼绑定动画、动效与粒子特效、Cocos Creator、FairyGUI、Pixi.js、抖音/微信小游戏、单 Canvas DOM UI 转化、Three.js/Unity/Cocos/UE/Godot 项目解包反编译，以及游戏开发范式、游戏动效、打击感调校、UI 动画、转场特效等方向，检索 GitHub 技能并按方向/关键词/推荐度打标，便于筛选，并给出对应 MCP。

| 项 | 结果 |
|---|---|
| 策展数据 | `curated/sources.json`（46 个来源，45 个 GitHub 仓库按 commit 固定 + 1 个本地 `.opencode/skills`）、`curated/annotations.json`（223 条标注，覆盖 `docs/curated-catalog.md`）、`curated/mcp.json`（16 方向，18 个主 MCP + 2 个辅助 MCP，说明见 `docs/mcp-recommendations.md`） |
| 标注维度 | 稳定 ID `<namespace>.<slug>`；`directions`（16 个方向 ID）、`keywords`、`recommend_score` 0–100、`recommend_level`（S/A/B/C）、`recommend_reason`、`mcp` |
| 16 个方向 | `threejs-rendering`、`blender-procedural`、`ai-3d-generation`、`rigging-animation`、`vfx-particles`、`cocos-creator`、`fairygui`、`pixi`、`minigame`、`canvas-dom-ui`、`unpack-decompile`、`game-paradigm`、`game-motion`、`game-feel`、`ui-animation`、`transition-fx` |
| 新增技能 | 导入 152 个策展技能（总计 403），其中 223 个带标注；人工复核 1 个启发式误隔离技能（crain99 安装说明含 nvm 管道语句）并标记 reviewed 后放行 |
| 过滤检索 | CLI `search --direction --min-score --keyword --sort relevance\|recommend\|name`；`list --direction --min-score`；MCP `search_skills` 同名参数；`skillman annotate --file curated/annotations.json` 可增量重打标（实测证据：`docs/evidence/direction-filters.txt`） |
| 中文检索 | 繁体→简体归一化（OpenCC 字符表生成的 `zhconv.py`，3221 对），避免「頓幀/打擊感/螢幕震動」类繁体技能在简体查询下漏检；补充游戏动效/打击感/转场等中英同义词；低相关候选按 `MIN_RELEVANCE_SCORE=0.06` 过滤，避免空任务被策展技能噪声命中 |
| 本地技能迁移/更新 | `.opencode/skills/fgui-ui-design/` 从用户提供的 `E:\p_one_more_pack\code\p_one_more_pack\.opencode\skills\fgui-ui-design\` 原样迁入，附 `skill-manager.json` sidecar（方向 fairygui/canvas-dom-ui/ui-animation，score 88，含 MCP 建议），DB ID `local.fairygui-ui-design`；2026-12-15 17:05 源技能更新后再次同步（新增 Window 弹窗、GList 列表推理、设计图元素定位 3 份 references 与 `design_locator.py`，SKILL.md/脚本同步更新），重新 import 生成新 revision `local-210a8ee29452`，MCP `get_reference` 实测可读取新增脚本 |
| 复现 | `python scripts/build_curation.py` 生成策展数据与文档；`python scripts/curate.py --home <home>` 按 commit 克隆并导入/打标（可 `--clones-dir` 复用缓存） |

诚实边界：`recommend_score` 是策展推荐分，不是实测质量分；部分来源仓库许可证未能确认（kevinbadi-blender、zpqq-skills、fairygui-automation、skill-fgui 等，已在目录中标注），下游使用前需自行核实；GitHub 搜索 API 触发限流后部分元数据来自既有缓存与本地浅克隆，来源 commit 已固定但仓库后续变更未跟踪。

## 5. 风险与未解决

1. **P3 缺管理 UI**：无前端/浏览器 e2e/截图；按需求文档属下一阶段。
2. **P4 缺真实项目效果评测**：未做 A/B/C（无技能/原生/动态路由）对照，无 Three.js WebGL2 Demo、Blender GLB 验证、FPS/Draw Calls/成本数据；不得声称动态路由提高渲染质量。
3. **Claude Code 未实测**：本机无 `claude` CLI；配置片段与技能路径来自官方文档，未验证真实连接。
4. **原生技能刷新行为依赖版本**：Codex 0.178 在 resume 时会刷新；其他版本/交互模式未测。
5. **语义检索有限**：同义词表 + CJK bigram 对长尾/跨语言表达可能失效；Embedding 混合检索需评测驱动。
6. **安全**：静态审查为启发式，不构成安全保证；未执行任何第三方技能脚本。
7. **数据规模**：仓库可复现 404 技能（224 个带策展标注）；SQLite FTS5 与 Python 排序可扩到千级（已测 1000），万级以上未测。
8. **策展评分主观性**：推荐分为人工/规则打分，未经真实使用效果验证；部分仓库许可证未知。

## 6. 复现步骤

```bash
python -m unittest discover -s tests -v                 # 35 tests
python skillman.py --home data/skillman-home doctor
python skillman.py --home data/skillman-home eval --out evals/report.json --scale 1000 --json
python skillman.py --home data/skillman-home search "打击感 震动 受击" --direction game-feel --min-score 70
# 真实 Harness smoke：见 docs/harness-integration.md §2
```

第三方技能仓库不随本仓库分发；用 `scripts/bootstrap_demo.py` 复现首批 251 条目，用 `scripts/curate.py --home <home>` 按 `curated/sources.json` 的 commit 复现 46 个来源/153 个新增技能与 224 条标注（commit 固定，不受仓库后续更新影响）。
