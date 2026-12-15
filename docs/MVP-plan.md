# MVP 实施计划与验收基线

依据：`Skill_Manager_项目需求与实施计划.md`、`docs/P0-research.md`、`docs/ADR-0001-architecture.md`

## 1. 范围与阶段

| 阶段 | 内容 | 本仓库状态 |
|---|---|---|
| P0 | 调研 7 个开源项目 + 3 个 Harness 接口；真实 Codex/OpenCode × MCP 实验；ADR/数据模型/基准任务 | ✅ 已完成（`docs/P0-research.md`、`experiments/p0/logs/`） |
| P1 | Registry + CLI：本地/Git 导入、标准解析、稳定 ID/命名空间、不可变版本、SHA-256 哈希、SQLite/FTS5、中英文检索、状态生命周期、版本锁定/回滚、静态安全审查、doctor；≥50 真实技能导入 + 自动测试 | ✅ 本阶段实现并实测（见 `docs/acceptance-report.md`） |
| P2 | Router + MCP：硬约束过滤、可解释排序、去重、依赖/冲突/预算解析、4 个 profile、阶段计划锁文件、MCP 6 工具、Harness 适配器与 AGENTS.md bootstrap | ✅ 核心实现并实测（CLI + MCP 测试 + Codex/OpenCode smoke） |
| P3 | 管理 UI（Web 本地桌面应用、路由实验台、导入审批页面、e2e 截图） | ⏳ 未开始（后续阶段） |
| P4 | 专项库与真实项目 A/B/C 效果评测（Three.js WebGL2 Demo、Blender GLB 等） | ⏳ 未开始（不伪造数据） |
| P5 | 本地 Embedding 混合检索、受限脚本运行器、团队 profile、跨平台安装 | 按评测收益再定 |

## 2. 检索基准任务（`evals/benchmark_tasks.jsonl`，≥50 条）

覆盖维度：
- 语言：中文 / 英文 / 中英混合；
- 同义词：「光照」→ lighting、「烘焙」→ bake、「着色器」→ shader、「导出」→ export；
- 必须空结果：如「量子期货交易」不应命中任何游戏技能；
- 同名不同源：`animation` 同时存在于 `el4cteo-blender-skills` 与 `arjun988-blender-skills`；
- 硬约束互斥：WebGPU 技能不得进入 `threejs-douyin`(webgl2) 计划；`requires_dom=true` 技能不得进入 `dom:false` 计划；
- 跨引擎：Cocos 任务在 threejs profile 下应排除或空；
- 无 DOM/移动端：触控/Canvas UI 类技能命中。

标注字段：`id, task, phase, profile, constraints, expected_ids, expected_empty, forbidden_ids, language, kind`。
指标：Recall@5（主技能出现在前 5 或空结果判定正确）、硬冲突进入 `resolve` 计划次数（必须 0）、确定性（重复运行结果一致）、冷启动检索 p95 延迟（目标 <200ms @ 1000 条目；基准同时记录实际值）。

验收基线（来自需求文档）：
- Recall@5 ≥ 90%（公布测试集与失败案例；若实测低于基线，分析原因并如实报告）；
- 已知硬性不兼容候选进入正式执行计划次数 = 0；
- 1000 条目本地检索 p95 < 200 ms（另注规模与设备；记录实际值）；
- 未授权脚本不执行（MVP 不执行任何技能脚本）、越界读取拒绝（`get_reference` 拒绝 `..`/绝对路径/外部符号链接）、循环依赖报错、回滚恢复锁定哈希；
- 增量索引后结果与重建索引一致；相同输入与版本排序稳定。

## 3. P1 验收清单

- [ ] `skillman init` 生成 `registry/skills.sqlite` 与目录结构；
- [ ] `skillman import` 导入本地目录 / Git 仓库；≥50 个真实技能（标注来源、commit、许可证）；
- [ ] `skillman scan` 只扫描不导入；
- [ ] 解析异常/重复名/同名不同源/非法名称/超大或符号链接文件有明确告警或拒绝；
- [ ] `search` 支持中英文同义词与空结果；
- [ ] `show` 查看详情与正文；
- [ ] `rollback` 版本回滚恢复锁定哈希；FTS 与重建一致；
- [ ] 单元/集成测试全部通过。

## 4. P2 验收清单

- [ ] `resolve` 依赖拓扑、循环检测、冲突检测、预算约束、硬约束排除与 `needs_verification` 标记；
- [ ] `profile` 4 个预设：`threejs-browser`、`threejs-douyin`、`cocos-creator`、`blender-assets`；
- [ ] `plan create` 生成阶段计划与锁文件（固定 revision/content_hash）；
- [ ] `serve-mcp` 6 个工具可被 MCP 客户端（探针 + 真实 Codex/OpenCode）调用；
- [ ] `get_reference` 路径安全测试；
- [ ] `adapter` 输出 Codex/OpenCode/Claude Code 配置片段与 AGENTS.md bootstrap；
- [ ] `eval` 产出基准报告 JSON。

## 5. 后续开发清单（P3+）

1. 管理 UI：技能库/来源/路由实验台/调用评测/Harness 接入页面，真实后端 + 浏览器 e2e + 截图；
2. 阶段计划由主 Agent 迭代生成（当前由 CLI/JSON 输入）；
3. 本地 Embedding 混合检索 + 评测驱动开关；
4. 真实游戏项目 A/B/C 效果对照；
5. 受限脚本运行器与团队 profile 同步。
