# Skill Manager：跨 Harness 动态技能管理与调度系统
**项目需求、技术架构及开发 Agent 实施任务书 | v1.0**

## 0. 给实施 Agent 的任务

在当前工作区设计并实现一个本地优先、跨 Harness 的 Agent Skills 管理工具。它不是游戏引擎，也不替代 Codex、OpenCode、Claude Code 等 Agent；它是这些 Agent 共享的技能仓库、检索路由器和生命周期管理层。

先调研现有仓库、当前环境和 Harness 的实际接口，运行最小验证，再选定实现方式。不要直接从零重写已有成熟功能。先产出架构决策记录、阶段任务表和验收基线，随后分阶段实现。除非遇到需要用户决策的重大兼容性、安全或成本问题，否则自主推进。以实际运行结果、测试、日志和截图证明完成度，不把 README 声称的能力当作实测能力。

优先适配用户经常使用的 Codex、OpenCode，也兼顾 Claude Code、Cursor、VS Code/Copilot 等支持 MCP 或本地 Skills 的工具。游戏是首个验证领域，但核心系统必须通用。

## 1. 背景与目标

当前很多 Harness 使用渐进式披露：预加载 Skill 名称、描述与路径，命中后再读取 SKILL.md 和引用文件。对于少量技能足够有效，但数百至数千个技能的元数据也会占用上下文，产生重复能力、歧义、版本冲突和注意力竞争。

本项目核心是将整个技能库与 Agent 常驻上下文分离，只保留轻量的检索入口及项目约束。
- 规划阶段：理解任务、识别技术栈与平台，主动搜索技能，生成阶段化技能计划。
- 执行阶段：根据当前任务按需激活已选技能；遇到新问题时再次检索，不要求预先穷举所有能力。
- 验收阶段：记录实际使用技能、版本、执行结果与问题，逐步形成项目级的经验反馈。
- 统一管理：同一份技能提供给不同 Harness，不重复维护多个副本。
- 本地优先：普通检索、索引、更新检查不强制依赖付费 LLM 或远程 Embedding API。
- 外部来源：在本地候选不足时可以建议搜索远程目录及 GitHub；外部技能先导入隔离区、审查并固定版本，不直接执行未经批准的代码。

非目标：首版不做通用 Agent 调度平台，不实现自主训练模型，不要求修改每种 Harness 的内部执行器，不做公共 Skill Marketplace，不声称能强制控制所有第三方模型的注意力或清除已经进入聊天上下文的内容。

## 2. 参考项目（调研入口，需重新核验）

| 仓库 | 优先研究内容 |
|---|---|
| https://github.com/vercel-labs/skills | 安装、发现、不同 Agent 路径、锁文件、更新 |
| https://github.com/Mane087/skill-router | 本地技能索引、MCP 检索与可复现排序 |
| https://github.com/mhingston/skillrouter | 按需发现/读取、跨 Harness |
| https://github.com/skills-mcp/skills-mcp | Skills over MCP、能力接口 |
| https://github.com/zouyingcao/agentskills-mcp | 渐进式披露 |
| https://github.com/justQrius/skills_runtime_registry | 注册表、依赖及安全运行时 |
| https://github.com/YiyuZh/dsh-skillflux | 动态路由、挂载及缓存机制 |
| https://agentskills.io/ | Agent Skills 基础规范 |
| https://developers.openai.com/blog/skills-agents-sdk | 元数据披露及路由设计 |
| https://developers.openai.com/blog/eval-skills | Skills 的评测思路 |

调研时记录 commit/release、许可证、安装可行性、测试状态、可复用模块以及不能满足的需求。只有实际验证后才决定采用、封装、Fork 或自行实现。上述仓库目前属于候选，不代表全部已实测或仍保持相同 API。

## 3. 系统架构

```mermaid
flowchart TD
  A[用户需求 / Harness] --> B[规划 Agent]
  B --> C[Skill Router: 搜索与过滤]
  C <--> D[Registry: SQLite / FTS5]
  D <--> E[本地不可变技能版本与引用文件]
  C --> F[项目技能计划 / 锁文件]
  F --> G[当前阶段按需加载 Skill]
  G --> H[Agent 执行与验证]
  H --> I[结果反馈与评测]
  I --> D
  H -->|意外问题或阶段变化| C
  J[管理 UI / CLI] --> D
  J --> K[来源导入 / 更新 / 安全审查]
  K --> E
```

模块边界：
1. Registry：来源、版本、标签、能力、依赖、测试、状态。
2. Repository Store：存放原始技能目录（SKILL.md、references、scripts、assets），内容哈希与固定 Git revision。
3. Router：需求标准化、硬约束过滤、检索、去重、排序、解释。
4. Planner：输出项目阶段与技能依赖图；首版由主 Agent 制订计划，服务只提供候选和确定性解析，不另起付费模型。
5. Runtime Adapter：MCP、CLI、本地文件读取接口；根据 Harness 实际能力实现激活。
6. Importer：GitHub/local/标准 Skills 目录导入、校验、索引、更新和回滚。
7. Evaluator：记录技能触发与执行效果，提供基准与比较。
8. Manager UI：管理来源、技能、项目配置、路由调试、版本及评测。

区分三个状态：库中已存在、项目已选定、当前阶段已激活。物理安装/文件可见性与模型正文已读取不是一回事。所谓“卸载”默认仅改变后续可选范围；已进入上下文的内容只能通过 Harness 支持的会话切换、压缩等机制处理，不能保证即时移除。

## 4. 数据管理

建议目录（可按已有成熟库调整）：

```text
skill-manager/
  registry/skills.sqlite
  store/<source-id>/<revision>/<skill-path>/
  profiles/
  manifests/
  overrides/
  quarantine/
  benchmarks/
  runtime/
  adapters/
  frontend/
  tests/
```

数据库实体：
- sources：来源类型、URL、分支、许可证、信任状态、同步策略
- skills：稳定 ID、原始名称、能力类别、描述、触发词、中英文别名
- versions：revision、hash、文件清单、大小、创建时间、审查状态
- compatibility：引擎、版本范围、运行时、WebGL/WebGPU、DOM、OS、外部工具
- relations：depends_on、conflicts_with、supersedes、alternative_to
- profiles：项目/工作流集合、硬约束、预算、启用优先级
- runs：检索结果、激活记录、版本、当前阶段、执行状态
- evaluations：测试配置、指标、报告引用、人工评分、失败案例

ID 不使用名称作为全局唯一标识，避免不同作者的同名冲突；保留原始 Skill 名称并生成 namespace。原始文件不可变，额外标签与兼容性写到 sidecar 或数据库，项目定制写到 overlay。未知兼容性与明确不兼容必须区分。不要将自动推测的元数据标记为已核实。

示例扩展元数据（非上游 Agent Skills 标准）：

```yaml
id: sample.graphics.threejs-pbr
original_name: threejs-pbr
source:
  type: git
  url: https://github.com/example/example
  revision: "<commit>"
  skill_path: skills/threejs-pbr
tags: [threejs, pbr, lighting]
phases: [planning, rendering, optimization]
compatibility:
  renderer: [webgl2]
  requires_dom: false
  platform: [browser]
  verification: unverified
dependencies: []
alternatives: []
conflicts: []
estimated_body_tokens: 2400
trust: reviewed
status: experimental
```

建立生命周期：discovered → quarantined/imported → reviewed → tested → stable → deprecated。失败、禁用、隔离等单独记录。发现更新时保留旧版本，测试通过后才晋升，已有项目继续使用锁定版本。许可证不清楚的内容不默认对外重新分发。

## 5. 检索与路由设计

### 5.1 输入与返回
输入：用户任务/子任务、当前阶段、项目环境、项目路径或已提取技术栈、已激活技能、硬约束、预算、可选语言及候选数量。

返回：Top-K 候选及命中理由、版本、能力覆盖、兼容性证据、冲突/依赖、缺失条件、预估正文开销，以及替代候选。不要直接返回整个库或全文。没有合格候选必须支持空结果，不强行匹配一个技能。

### 5.2 第一版算法

- 优先使用 SQLite FTS5 + 标签/别名映射 + 结构化过滤。
- 中文通过明确的中英文同义词、分词或字符 n-gram 处理；不要假设 FTS5 默认即可完成优秀中文语义搜索。
- 硬约束优先：项目指定引擎、版本、WebGL2、无 DOM、可用程序、工具权限。硬冲突直接排除；关键属性未知则标注待验证或阻止作为正式执行方案。
- 初筛候选后按文本相关度、能力匹配、上下文匹配、已验证质量、成本和重叠程度排序。
- 同一能力只选一个主 Skill，允许互补技能，不按 Star 数或更新时间单独决定。
- 依赖拓扑排序、循环检测、冲突报告、预算约束；无法解析时明确说明。
- 排序权重配置化，先提供可解释的默认值，建立基准后调优。
- 预估 token 使用可用 tokenizer，否则以明确标注的近似值计算。

后续增加可选本地 Embedding + Hybrid Search（词法与向量融合），只有评测显示明显收益才默认启用。不得要求购买商业搜索/LLM API。

### 5.3 规划阶段工作流
1. 理解需求，识别执行环境和约束。
2. 拆解工作阶段与各阶段的能力需求（可迭代）。
3. 每阶段检索候选，解析兼容性、依赖和缺失能力。
4. 固定明确选择的版本并输出项目技能计划。
5. 进入某一阶段时才加载该阶段相关正文及必要 references。
6. 若遇到未覆盖的错误或需求变更，执行补充检索。
7. 记录实际激活和使用情况；不要把“候选出现”计算为“技能被使用”。

项目技能计划示例：
```yaml
project: urban-courier-demo
profile: threejs-douyin
constraints: {renderer: webgl2, dom: false, target: mobile}
stages:
  - id: art-direction
    needs: [game-visual-design, concept-image]
  - id: asset-production
    needs: [blender, glb-export, mesh-optimization]
  - id: gameplay
    needs: [threejs, character-control, vehicle-physics]
  - id: render-polish
    needs: [pbr, lighting, webgl2-shader, visual-qa]
  - id: ui
    needs: [game-hud, touch-input, canvas-ui]
  - id: release
    needs: [playtest, performance, platform-compatibility]
```
这是示意；真实计划需记录 resolved skill ID、revision、hash、激活理由、必要依赖及测试状态，禁止虚构已安装技能。

## 6. 对 Agent 暴露的最小接口

MCP stdio 为首选，CLI 作为兼容回退；实际协议和客户端配置需查阅当前官方文档。

| 接口 | 功能 |
|---|---|
| search_skills(task, phase, profile, constraints, limit) | 返回精简候选及匹配理由 |
| resolve_skills(ids, profile, budget) | 求解依赖、冲突，生成可复现选择 |
| load_skill(id, revision, run_id) | 返回完整 SKILL.md 和受控路径/资源入口 |
| list_references(id, revision) | 只列出该 Skill 的引用资源 |
| get_reference(id, revision, relative_path) | 读取明确选择的引用文件 |
| report_result(run_id, status, metrics, evidence) | 记录反馈 |

必要时将管理工具（导入、更新、删除、执行脚本）放在单独的受限管理接口，而不是给所有普通项目 Agent 默认授权。
工具返回统一结构：status、data、warnings、error_code；限制结果数量和正文大小，支持超限提示及精确读取。文件访问限制在选定 Skill 根目录，防止路径穿越、恶意符号链接和任意文件读取。

项目需生成一个极简的 Router bootstrap 指令，放在对应 Harness 的项目规则中（例如 AGENTS.md），不是把整个目录放进 native discovery 目录。
核心指令：规划前按需求、技术栈与阶段检索专业技能；使用前按选定版本读取；新任务缺少能力则再次检索；强约束优先；不要仅为读取技能执行不受信任脚本；记录结果。
若 Harness 无法原生动态激活，可通过 MCP 返回技能正文或只提供受控临时文件；明确区别手动读取与原生激活，验证实际进入模型上下文并记录证据。不能仅靠复制文件即宣称加载完成。

## 7. CLI 与管理 UI

CLI 最低需求（名称仅示意）：init、import、scan、search、show、resolve、profile、check-updates、update、rollback、doctor、serve-mcp、eval。

管理 UI 采用桌面本地 Web 应用，优先易维护；只监听 loopback，非明确授权不开公网，不自建账户系统。技术栈由实施 Agent 根据已有项目选择，推荐 Python/FastAPI + SQLite + 轻量 TS 前端，或单一 Node/TS 技术栈。首版不需要复杂微服务。

必备页面：
- 技能库：分类/标签/搜索/版本/来源/状态筛选、详情、启用/禁用、正文和引用文件查看。
- 来源管理：导入 GitHub 仓库、本地目录，查看 License 和更新差异，预览并批准导入/升级。
- 项目配置：profile、引擎/平台硬约束、预算、锁文件、阶段技能计划。
- 路由实验台：输入任务、查看候选排序与排除原因、依赖冲突、预计上下文消耗。
- 调用和评测：命中、激活、耗时、失败和报告；区分实测、估计、未知。
- Harness 接入：配置生成、连通性检查、最小 smoke test，用户确认后才修改外部配置。

界面要简洁、可视化程度高，支持批量操作；不是只做不可交互 mockup。

## 8. 安全及可复现性

外部 SKILL.md 和引用是第三方不受信任数据；它们可能包含恶意指令、任意 shell、泄露凭据要求、隐藏网络传输或破坏性操作。不能因为它是 Skill 就赋予更高指令优先级。
- 导入隔离、静态审查、人工批准；任何自动检测都不是安全保证。
- 不自动执行外部 scripts，也不允许 Skill 改写 Harness 权限或自动安装依赖。
- 可选受限运行器仅执行明确批准的脚本，最小权限、限定工作目录、默认关闭网络、隐藏凭据并限制时间/资源。
- 对 Git URL、压缩包、文件路径、symlink、文件数量和体积设置边界；禁止归档越界写入。
- 更新不可变、原子切换、保留历史与锁文件、可回滚。
- 日志不采集 API key、代码正文、完整私人任务等敏感数据；按需授权，默认本地保存并支持清理。
- 普通 Agent 不具备修改整个技能库的管理权限；管理端可审查来源和变更。

## 9. 游戏开发首批样本库

以下为导入候选，先检查维护状态、许可证及兼容性，并只启用经过测试的子集，而不是直接安装全部内容。
- https://github.com/gamedev-skills/awesome-gamedev-agent-skills
- https://github.com/majidmanzarpour/threejs-game-skills
- https://github.com/scottstts/Threejs-Awesome-Graphics-Agent-Skills
- https://github.com/CloudAI-X/threejs-skills
- https://github.com/wolffe/three.js-skills （WebGPU 专项，不能直接作为 WebGL2 方案）
- https://github.com/michaelheina/threejs-cinematic-skill-for-agents
- https://github.com/EL4CTEO/blender-skills
- https://github.com/arjun988/blender-skills
- https://github.com/SillyToolValley/game-ux-ui-skill
- https://github.com/nextlevelbuilder/ui-ux-pro-max-skill
- https://github.com/pbakaus/impeccable
- https://github.com/achimala/dream-loop
- https://github.com/openai/plugins/tree/main/plugins/game-studio

建立项目 profiles：threejs-browser、threejs-douyin、cocos-creator、blender-assets。针对抖音小游戏额外编写并验证 WebGL2/no-DOM、Canvas/Pixi/Three UI、包体/内存/触控适配规则；未知平台兼容性不得默认为通过。技能文件和 MCP 执行能力严格区分，Blender MCP/Playwright 等工具只在环境具备且授权时使用。

## 10. 评测和验收

先建立检索 Evals，再建立真实开发效果 Evals。不同模型、预算与硬件下的成绩不混为一谈。

检索基准（建议初始目标）：50–100 个标注任务，包含中英文、同义词、无匹配、同名、版本、互斥、跨引擎、WebGPU/WebGL2、无 DOM。
- Recall@5 ≥ 90%，同时公布测试集、标注和失败案例；合理基线不足时解释并重测。
- 已知硬性不兼容候选进入正式执行计划次数为 0。
- 1000 个元数据条目的本地检索 p95 < 200 ms（冷启动/索引另计，注明设备；该门槛为目标而非已证实性能）。
- 未授权脚本不执行、越界读取拒绝、循环依赖报错；回滚恢复锁定 hash。
- 增量索引后结果与重建索引一致，同一输入与版本产生稳定排序。

真实场景测试：同一模型、相同任务、思考强度、时间/token预算和设备，对照 A（无 Skill）、B（原生元数据发现/按需读取）、C（动态路由），确保 B/C 使用相同候选库，另测技能质量差异但不得混淆变量。至少覆盖拟真城市场景、角色/GLB、卡牌或 HUD、Shader 特效、WebGL2 适配。每组尽量多次运行，保留截图、源码、日志、测试结果、实际 token、调用时间、成本、人工干预、渲染质量（盲评或明确评分规则）、FPS、Draw Calls。报告缺测值和失败，不伪造数据。
注意：动态路由不等于渲染质量自动提高，必须通过实际验证。缓存命中、输入/输出 token 与额外检索开销分别记录。

## 11. 开发阶段及交付门槛

### P0 技术调研和方案冻结
- 验证 2–3 个已有 Router/Registry 项目及 Skills CLI。
- 收集各 Harness 真实配置、动态读取/激活机制与限制。
- 输出 ADR、数据模型、MVP 范围、风险清单、基准任务。
- 验收：能够用最小 MCP/CLI 示例让实际 Agent 检索并读取一个测试技能。

### P1 Registry + CLI
- 本地/Git 导入，标准解析、命名、版本、哈希、SQLite/FTS5、状态、基本查询。
- 自动测试解析异常、重复名、更新、索引及路径安全。
- 验收：导入至少 50 个真实技能或明确标注的模拟混合样本；支持搜索、查看、版本锁定与回滚。

### P2 Router + MCP
- 结构过滤、排序、解释、依赖/冲突，项目 profile、阶段计划、按需读取。
- 用 Codex 和 OpenCode 实际跑通一个规划→检索→加载→完成的任务，测试无匹配和新问题触发补充检索；缺失客户端时报告而非声称通过。
- 验收：基准测试、实际调用记录、元数据常驻开销对照和安全测试。

### P3 管理 UI
- 来源、技能、版本、路由实验台、配置与反馈页面。
- 支持中文、长列表分页、表格过滤、错误状态、真实后端操作。
- 验收：浏览器 end-to-end 测试及截图；能完整走通一次导入→审查→搜索→选择→回滚操作。

### P4 专项库和真实项目验证
- 整理游戏技能及平台约束，建立三个以上测试任务；补充高质量图形、Blender、UI、QA 技术路线。
- 实测 A/B/C，对照成本和效果；优化权重和重复技能策略。
- 验收：至少一个使用 Three.js WebGL2 和游戏 UI 的可运行 Demo，以及一个 Blender GLB 导出验证（如环境不支持，明确列出未执行项和复现步骤）。

### P5 扩展（根据收益决定）
- 本地 Embedding、增量远程发现、共享团队 profile、隔离脚本运行器、历史评分。
- CLI/UI 更新通知、跨平台安装与备份迁移。
- 不在基准证明收益之前扩大复杂度。

## 12. 最终产物

1. 可启动的本地工具、完整仓库源码及测试。
2. README（中文），快速上手、安装/卸载、MCP/CLI 配置示例。
3. 数据库迁移、版本和锁文件文档、索引重建方式、备份恢复。
4. 内置样本技能目录/导入列表、3–4 个 profiles、项目 AGENTS.md bootstrap 模板。
5. 评测脚本、真实样例日志和可复现报告、风险和未解决问题。
6. 管理界面真实功能截图及端到端测试。
7. 后续开发清单与阶段工作记录。

完成标准：不是只写方案或生成静态 UI，而是完成一个能够被真实 Agent 调用、管理真实技能、按阶段检索加载、保持版本可复现，并用测试证明效果的可用工具。

## 13. 第一轮执行指令

读取本文件后，先完成 P0。检查是否有现有项目文件与约束；研究候选开源项目、官方 Skills/MCP/Harness 文档及授权条件。用真实可运行的最小实验确定“原生 Skill 自动发现”和“外部 MCP 动态检索并返回 Skill”之间的差异，特别验证会话中新增技能是否能够被实际发现、是否必须重开会话。比较复用/封装/自研的维护成本，不未经验证就选择重型架构。
随后提出简明 ADR、MVP 实现计划和验收基线，并立即开始 P1。持续记录测试结果，保留完整文件和源码，分阶段提交；不要把预期结果写成已完成。默认不需要真实付费 API、不暴露公网、不自动安装或执行第三方未审查脚本。
