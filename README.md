# Skill Manager

跨 Harness 的动态 Agent Skills 管理、检索与调度工具（本地优先，Python 标准库 + SQLite FTS5，零第三方运行时依赖）。

它不替代 Codex / OpenCode / Claude Code，而是它们共享的技能库、检索路由器和生命周期管理层：把「整个技能库」与「Agent 常驻上下文」分离，Agent 只需通过 MCP 按任务/阶段检索并加载选定的技能版本。

需求与验收依据：`Skill_Manager_项目需求与实施计划.md`

## 当前状态

| 阶段 | 状态 | 证据 |
|---|---|---|
| P0 调研 + 真实 Harness 实验 | ✅ | `docs/P0-research.md`、`experiments/p0/logs/` |
| P1 Registry + CLI | ✅ | `src/skill_manager/`、`tests/`、`docs/evidence/tests.txt` |
| P2 Router + MCP + Profiles/Plan | ✅（核心） | `docs/evidence/`、`evals/report.json` |
| P3 管理 UI | ⏳ 未开始 | — |
| P4 专项库与真实项目 A/B/C 效果评测 | ⏳ 未开始（不伪造数据） | — |

实测摘要（2026-12-15，Windows / Python 3.13.14 / SQLite 3.53.1 本机）：

- 目录：**251 个技能**（18 个内置样本 + 233 个真实开源技能，来自 5 个 MIT/Apache-2.0 仓库；全部带来源、commit、许可证）。
- 检索基准（`evals/benchmark_tasks.jsonl`，62 条，含中英文/同义词/同名不同源/硬约束/空结果）：**Recall@5 = 62/62 (100%)**，硬冲突进入候选 **0 次**，重复运行排序一致。
- 延迟：251 条目热缓存 p95 **~17 ms**；1000 条目合成规模 p95 **~139 ms**（< 200 ms 目标，见 `evals/report.json`）。
- 自动化测试：**28 项全部通过**（`docs/evidence/tests.txt`）。
- 真实 Harness：Codex CLI `0.178.0-alpha.5` 与 OpenCode CLI `v2.4.5` 均通过正式版 `serve-mcp` 完成检索→加载并回答技能标题（`docs/evidence/codex_mvp_smoke.jsonl`、`opencode_mvp_*.jsonl`）。

## 快速开始

要求：Python >= 3.11（仅标准库；SQLite 需内置 FTS5，标准发行版默认具备）。无需 `pip install` 即可运行，或 `pip install -e .` 安装 `skillman` 命令。

```bash
# 1) 初始化本地工作区（默认 ~/.skillman，或 --home 指定）
python skillman.py --home data/skillman-home init

# 2) 导入内置样本（18 个游戏开发技能，带兼容性/依赖/冲突元数据）
python skillman.py --home data/skillman-home import samples/skills --namespace gamedev

# 3) 导入真实 Git 仓库（浅克隆、记录 commit 与许可证，不执行其中脚本）
python skillman.py --home data/skillman-home import https://github.com/CloudAI-X/threejs-skills --namespace cloudai-threejs

# 4) 检索（中文同义词、硬约束过滤、可解释排序）
python skillman.py --home data/skillman-home search "光照 材质 PBR" --profile threejs-browser

# 5) 查看 / 解析依赖 / 生成阶段计划
python skillman.py --home data/skillman-home show gamedev.threejs-pbr --body
python skillman.py --home data/skillman-home resolve gamedev.threejs-postfx --profile threejs-browser
python skillman.py --home data/skillman-home plan create samples/plans/threejs-douyin-demo.json --name douyin-demo --profile threejs-douyin

# 6) 启动 MCP stdio 服务（给 Harness 用）
python skillman.py --home data/skillman-home serve-mcp
```

一键重建演示库（需要本机有克隆的第三方仓库，或去掉 `--repos-dir` 直接联网克隆）：

```bash
python scripts/bootstrap_demo.py --home data/skillman-home --repos-dir <克隆目录>
```

### CLI 命令

`init`、`import <path|git-url>`、`scan <path>`、`list`、`search <task>`、`show <id>`、`resolve <ids...>`、`review <id>`、`rollback <id>`、`profile list|show|set|delete`、`plan create|list|show`、`check-updates`、`update <namespace>`、`doctor`、`serve-mcp`、`eval`、`adapter <harness>`。

常用选项：`--json` 机器可读输出；`--home` 指定工作区；`search --profile/--phase/--constraints/--allow-unverified`。

## MCP 接口

`serve-mcp` 通过 stdio 暴露 6 个受限工具（普通 Agent 不拥有导入/更新/删除权限）：

| 工具 | 作用 |
|---|---|
| `search_skills(task, phase?, profile?, constraints?, limit?, allow_unverified?)` | 检索 Top-K 候选与命中理由、兼容性、预计 tokens；不返回整个库；无合格候选返回空 |
| `resolve_skills(ids, profile?, budget?, allow_unverified?)` | 依赖拓扑、冲突/循环/预算/硬约束求解，产出可复现计划 |
| `load_skill(id, revision?, run_id?)` | 返回完整 SKILL.md 与引用清单；带 `run_id` 时记录激活 |
| `list_references(id, revision?)` | 列出该技能版本的引用/资源文件 |
| `get_reference(id, relative_path, revision?)` | 读取引用文件；拒绝绝对路径、`..`、越界符号链接 |
| `report_result(run_id, status, metrics?, evidence?)` | 记录一次实际使用结果与指标 |

统一返回结构：`{status: ok|error, data, warnings, error_code}`。

## Harness 接入（已实测）

> 适配器只生成配置片段，不自动修改外部配置；`adapter` 输出需你确认后自行粘贴或显式 `--write-agents <path>` 写入。

**Codex CLI**（`~/.codex/config.toml`）：

```toml
[mcp_servers.skill_manager]
command = "python"
args = ["D:/skills/skillman.py", "serve-mcp", "--home", "D:/skills/data/skillman-home"]
```

- 非交互 `codex exec` 中调用 MCP 工具需要 `--approve-for-me`（否则会以"需要审批"拒绝；`approval_policy="never"` 也不行，已实测）。
- 原生技能目录：项目 `.agents/skills`（向上到仓库根）、用户 `~/.agents/skills`、系统 `~/.codex/skills/.system`。

**OpenCode**（项目 `opencode.json`，`opencode mcp add` 生成的即为该结构）：

```json
{
  "mcp": {
    "servers": {
      "skill_manager": {
        "type": "local",
        "command": ["python", "D:/skills/skillman.py", "serve-mcp", "--home", "D:/skills/data/skillman-home"]
      }
    }
  }
}
```

原生技能目录：`.opencode/skills`、`.claude/skills`、`.agents/skills` 及全局同名目录（向上到 git 根）。

**Claude Code**（`.mcp.json` / `~/.claude.json`）：

```json
{"mcpServers": {"skill_manager": {"command": "python", "args": ["D:/skills/skillman.py", "serve-mcp", "--home", "D:/skills/data/skillman-home"]}}}
```

> 本机仅装有 Claude Code VS Code 扩展、无 `claude` CLI，所以 Claude Code 仅按官方文档整理配置，**未做 CLI 实测**；详情与三 Harness 对比见 `docs/harness-integration.md`。

生成项目 `AGENTS.md` 的最小 Router bootstrap 指令：

```bash
python skillman.py adapter generic --bootstrap --profile threejs-douyin
python skillman.py adapter generic --bootstrap --write-agents AGENTS.md   # 显式写入当前项目
```

## 项目 Profile 与阶段计划

内置 4 个 profile：

| Profile | 硬约束 | 预算(tokens) |
|---|---|---|
| `threejs-browser` | engine=threejs, renderer=webgl2, platform=browser | 12000 |
| `threejs-douyin` | engine=threejs, renderer=webgl2, platform=douyin-minigame, requires_dom=false | 8000 |
| `cocos-creator` | engine=cocos-creator | 10000 |
| `blender-assets` | engine=blender | 12000 |

`plan create` 对每个阶段的每个 need 先 `search` 取最高分候选，再整体 `resolve`（依赖/冲突/预算/硬约束）；未解析的 need 会使计划失败而不是虚构技能。锁文件写入 `<home>/manifests/<name>.json`，固定 `version_id / revision / content_hash / status / score / reason`。

## 目录与数据

```text
<home>/
  registry/skills.sqlite      # SQLite：sources/skills/versions/version_files/compat/relations/profiles/plans/runs/activations/evaluations + skill_fts(FTS5)
  store/<source>/<revision>/<skill-path>/   # 不可变技能文件（内容哈希校验）
  manifests/  overrides/  quarantine/  benchmarks/  runtime/  adapters/  logs/
```

- 稳定 ID 为 `<namespace>.<original-name>`；同名不同源用 namespace 区分，同源同名冲突追加哈希后缀并告警。
- 版本生命周期：`imported → reviewed → tested → stable → deprecated`；高风险静态审查命中 → `quarantined`（不参与检索/解析）。
- 兼容性三态：`verified` / `inferred` / `unverified`；未知属性不算通过硬约束（默认排除并说明，可 `--allow-unverified` 放宽并保留 warning）。
- 不可变版本保留历史，`rollback` 原子切换并重建该技能的 FTS；`doctor` 校验 store 存在性与哈希。

运维（索引重建、备份恢复、迁移、解锁更新、回滚）见 `docs/operations.md`。

## 评测

```bash
python skillman.py --home data/skillman-home eval --tasks evals/benchmark_tasks.jsonl \
  --out evals/report.json --scale 1000 --json
```

- 任务集：`evals/benchmark_tasks.jsonl`（62 条：英文、中文同义、中英混合、真实仓库、硬约束/forbidden、空结果、同名不同源）。
- 报告：`evals/report.json`（Recall@5、forbidden_hits、确定性、延迟分布、1000 条目规模基准、失败案例）。
- 说明：Recall 在作者标注集上测得，不能替代 P4 真实项目效果评测；A/B/C 对照（无技能 / 原生 / 动态路由）属 P4，尚未执行。

## 安全模型

- 导入的外部技能视为不可信数据：只读、不执行其中脚本/安装命令；静态启发式扫描（`curl|bash`、`rm -rf /`、base64 pipe shell、`~/.ssh` 读取、`eval(`、`subprocess shell=True` 等），高风险自动 `quarantined`，中风险记录 flag。
- 文件边界：单技能 ≤300 文件、单文件 ≤2MB、总计 ≤20MB；拒绝符号链接；`get_reference` 拒绝绝对路径、`..` 与越界解析。
- 静态扫描不是安全保证；不默认联网/不暴露公网/不采集凭据；`report_result` 仅本地保存。
- 普通 Agent 只拿到 6 个 MCP 工具，无导入/更新/删除/执行权限。

## 已知限制与未完成

- **P3 管理 UI 未实现**（无 Web 前端/截图/e2e），当前为 CLI + MCP。
- **P4 真实项目评测未做**（未构建 Three.js Demo / Blender GLB 对照，也未测 FPS/Draw Calls/成本）。
- Claude Code 仅文档级适配（无 CLI 实测）；Codex/OpenCode 的验证基于本机版本（0.178.0-alpha.5 / v2.4.5），不同版本审批策略可能变化。
- 中英文检索依赖内置同义词表 + CJK bigram，非语义模型；P5 的本地 Embedding 混合检索需评测后再决定。
- 阶段计划由人工输入 JSON 触发，尚未实现由主 Agent 迭代生成。
- 许可不明的第三方技能仓库不导入；导入内容的许可证以来源记录为准，不随本仓库分发第三方正文。

## 仓库结构

```text
skillman.py                  # 免安装 launcher
src/skill_manager/           # parser / registry / router / profiles / mcp_server / adapters / evaluator / cli
samples/skills/              # 18 个内置样本技能（含 sidecar 元数据与引用文件）
samples/plans/               # 阶段计划示例
scripts/                     # gen_samples.py / bootstrap_demo.py
evals/                       # benchmark_tasks.jsonl / report.json
experiments/p0/              # P0 最小 MCP 实验脚本与真实日志
docs/                        # P0-research / ADR-0001 / MVP-plan / operations / harness-integration / acceptance-report / evidence
tests/                       # unittest 自动化测试
```
