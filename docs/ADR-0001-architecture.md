# ADR-0001：Skill Manager 架构与数据模型

- 状态：已接受（2026-12-15，基于 `docs/P0-research.md` 实测结论）
- 决策范围：P0 技术选型、P1/P2 的 MVP 实现基线

## 1. 背景与约束

需求见 `Skill_Manager_项目需求与实施计划.md`。P0 实测确认：

1. 真实 Harness（Codex CLI 0.178、OpenCode 2.4.5）都能通过 stdio MCP 调用外部工具；把技能目录放在 MCP 后方可使常驻上下文开销与目录规模解耦（200 技能：原生 +4,566 tokens vs MCP +71 tokens）。
2. 候选开源项目各有缺口（无许可证、需 Node≥24/Go、只读无版本库、强绑定宿主），没有一个能直接满足"跨 Harness + 不可变版本 + 本地检索 + profile/锁/回滚"。
3. 本机 Python 3.13 + SQLite 3.53（FTS5 可用）完备，且零第三方依赖可离线复现。

## 2. 决策

- **实现语言/栈**：Python 3.13 标准库（`sqlite3`、`argparse`、`http.server` 仅用于未来 UI）+ SQLite FTS5；零第三方运行时依赖。MCP 用 stdio JSON-RPC 2.0 自行实现（协议格式简单，已在 P0 实测与 Codex/OpenCode 互通）。
- **核心不绑定任何 Harness**：核心库只读写自身 home 目录；Harness 差异集中在 `adapters.py`（路径表 + 配置片段生成），不修改外部配置除非显式 `--write`。
- **以 MCP 为主通道、CLI 为回退**：普通 Agent 只拿到 6 个受限工具；导入/更新/回滚等管理能力只在 CLI（后续可加受限管理接口）。
- **一份技能库、多 Harness 共享**：Store 保存不可变副本，Harness 原生目录不必放技能；通过项目 `AGENTS.md` bootstrap 指令引导 Agent 先检索再加载。
- **不执行第三方脚本**：MVP 只读、索引、静态审查；脚本执行留待 P5 受限运行器。

## 3. 模块边界与流程

```mermaid
flowchart LR
  CLI[CLI 管理端] --> REG[Registry / Store 导入器]
  CLI --> ROUTER[Router 检索/解析]
  CLI --> EVAL[Evaluator 基准]
  MCP[MCP stdio 服务] --> ROUTER
  MCP --> REG
  REG --> DB[(SQLite + FTS5)]
  REG --> STORE[(不可变版本文件)]
  ROUTER --> DB
  ROUTER --> STORE
  PROFILE[Profile / Stage Plan] --> ROUTER
  ADAPTER[Harness Adapters] -.生成配置/AGENTS.md.-> H[Codex / OpenCode / Claude Code]
  H -.MCP tools.-> MCP
```

| 模块 | 文件 | 职责 |
|---|---|---|
| Parser | `parser.py` | 解析 SKILL.md frontmatter（含嵌套 metadata/列表）、校验名称、提取兼容性/触发词、估算 token |
| Registry/Store | `registry.py` | init、导入本地/Git 目录、不可变存储、哈希、版本生命周期、review、update/check-updates、rollback、静态安全审查、FTS 重建 |
| Router | `router.py` | 中英文分词/同义词、FTS5 初筛、硬约束过滤、可解释排序、去重、依赖/冲突/预算求解 |
| Profiles/Plans | `profiles.py` | 4 个内置 profile 预设、阶段计划→锁文件（固定 revision/hash） |
| MCP Server | `mcp_server.py` | stdio JSON-RPC；`search_skills`/`resolve_skills`/`load_skill`/`list_references`/`get_reference`/`report_result` |
| Adapters | `adapters.py` | Codex/OpenCode/Claude Code/通用 `.agents` 的配置片段与路径；AGENTS.md bootstrap 模板 |
| CLI | `cli.py` | `init/import/scan/search/show/resolve/profile/plan/check-updates/update/rollback/doctor/serve-mcp/eval/adapter` |
| Evaluator | `evals/run_benchmark.py` | 读取 `evals/benchmark_tasks.jsonl`，计算 Recall@5、硬冲突入计划数、p95 延迟、确定性 |

## 4. 数据模型（SQLite: `<home>/registry/skills.sqlite`）

```text
sources(id PK, type, url, ref, revision, license, trust, synced_at, notes)
skills(id PK, original_name, namespace, description, source_id, active_version_id,
       tags_json, phases_json, aliases_json, triggers_json, created_at, updated_at)
versions(id PK AUTOINCREMENT, skill_id, revision, content_hash, status, license,
         skill_path, file_count, total_bytes, body_tokens, security_json, meta_json, created_at,
         UNIQUE(skill_id, content_hash))
version_files(version_id, rel_path, sha256, size, is_binary, PK(version_id, rel_path))
compat(skill_id PK, version_id, renderer_json, platform_json, requires_dom, engines_json,
       tools_json, os_json, verification)        -- verification in verified|inferred|unverified
relations(skill_id, target_id, kind, note, PK(skill_id, target_id, kind))
profiles(name PK, description, constraints_json, budget_tokens, weights_json, created_at)
plans(name PK, project, profile, stages_json, lock_json, created_at)
runs(id PK, project, task, phase, profile, task_kind, candidates_json, created_at)
activations(id PK AUTOINCREMENT, run_id, skill_id, version_id, revision, phase, source, loaded_at)
evaluations(id PK AUTOINCREMENT, run_id, status, metrics_json, evidence_json, created_at)
skill_fts(skill_id UNINDEXED, tokens)   -- FTS5, unicode61；tokens 内含英文词 + 中文 bigram
```

关键约定：
- **稳定 ID 不用裸名称**：`<namespace>.<original-name>`；同名不同源通过 namespace 区分；同 namespace 同名不同内容追加 `-<hash4>` 并告警。
- **不可变**：Store 路径 `<home>/store/<source>/<revision>/<skill-dir>/`，写入后不覆盖；同一内容哈希重复导入幂等。
- **三态区分**：库中存在（`skills`）、项目已选定（plan/lock）、当前阶段已激活（`activations`，仅 `load_skill` 写入）。
- **未知 ≠ 不兼容**：`compat` 缺失记 `NULL` + `verification=unverified`；硬约束命中 NULL 时排除出正式计划并给 `needs_verification` 理由（可用 `allow_unverified` 放宽并保留警告）。
- **扩展元数据不写回原文件**：解析自 `metadata`（domain/triggers/tags/phases/engine/platform/renderer/requires_dom）或 sidecar `skill-manager.json`（若存在），来源可信度标 `inferred`/`unverified`。
- **状态生命周期**：`discovered → imported → reviewed → tested → stable → deprecated`；`quarantined` 由静态审查/人工隔离产生，不参与正式解析。

## 5. 检索与排序算法（MVP）

1. 查询处理：小写英文词 + 中文 unigram/bigram；用内置中英同义词表双向扩展（如 光照↔lighting、烘焙↔bake、性能↔performance、着色器↔shader、导出↔export）。
2. FTS5 初筛：`tokens : (t1 OR t2 ...)` 取最多 200 个候选（无词元则返回空）。
3. 硬约束过滤（profile.constraints）：显式冲突直接排除；关键属性未知 → `needs_verification`；记录 `excluded` 与原因。
4. 打分（可配置权重，写进 profile）：`lexical(字段加权 name/aliases/tags/description/body) + phase + context + verified_quality - cost_penalty`；`reason` 写明命中字段与约束结论。
5. 去重：与更高分候选标签/领域 Jaccard ≥ 0.72 的标记为 `overlap_with`，默认只保留一个主技能（保留为替代候选）。
6. 空结果合法：返回 `candidates: []`，不强行凑数。
7. 确定性：无随机、无时间依赖，同输入同版本排序一致。

依赖求解（`resolve`）：`depends_on` 拓扑排序；检测环、`conflicts_with`（双向）、预算超限、缺失依赖、状态/兼容性不合格 → 返回明确 `error_code` 与详情，不静默裁剪。

## 6. 被否决的方案

| 方案 | 否决原因 |
|---|---|
| 直接集成/内嵌 vercel `skills` CLI | Node 依赖 + 只做副本安装，不解决索引/版本/路由 |
| 直接采用 skill-router / skillrouter | 只读、无版本库/锁/回滚/中文处理；运行条件不满足（Node 24/Go） |
| 纯文件系统 + grep | 无 FTS5/索引/结构化约束/可解释排序；1000 条延迟与中文召回不可控 |
| 用付费 LLM/Embedding 做默认检索 | 违反本地优先；P0 证明词法 + 结构过滤已可给出确定性结果；Embedding 留到 P5 由评测决定 |
| Web UI 先行 | 需求明确反对静态界面；先做可运行核心与 MCP，UI 属 P3 |

## 7. 风险

- 静态安全审查是启发式，不是安全保证；不执行脚本。
- 原生技能的兼容性元数据大量缺失 → 默认 `unverified`，需用户/审查补全才能进入严格 profile 计划。
- MCP 客户端审批策略差异（Codex exec 需 `--approve-for-me`）需写入适配器文档与 smoke test。
- SQLite FTS5 中文依赖 bigram + 同义词表，语义泛化有限；评测集扩充后再评估混合检索。
