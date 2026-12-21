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

当前策展清单包含 **175 个技能**，其中 166 个来自 48 个 GitHub 仓库，9 个随本仓库提供。按既有演示库的 251 项快照合计 426 项。共 **246 项**带有方向、关键词、推荐分和 MCP 标注，详见[精选目录](docs/curated-catalog.md)。

[3D 角色与固定镜头演出](docs/character-3d.md) 收录 7 个本仓库工作流及 15 个固定版本的上游技能。可按 `character-3d` 检索捏人、制衣、布料、动作、口型和五人同屏调度。

历史实测摘要（2026-12-15，Windows / Python 3.13.14 / SQLite 3.53.1 本机，未包含本次新增项）

- 检索基准（`evals/benchmark_tasks.jsonl`，62 条，含中英文/同义词/同名不同源/硬约束/空结果）：**Recall@5 = 62/62 (100%)**，硬冲突进入候选 **0 次**，重复运行排序一致。
- 延迟：403 条目热缓存 p95 **~32 ms**；1000 条目合成规模 p95 **~163 ms**（< 200 ms 目标，见 `evals/report.json`）。
- 自动化测试：**35 项全部通过**（`docs/evidence/tests.txt`，含策展标注/筛选、繁简归一化、GBK 解析、MCP 参数过滤等）。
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

`init`、`import <path|git-url>`、`scan <path>`、`list`、`search <task>`、`show <id>`、`resolve <ids...>`、`review <id>`、`rollback <id>`、`annotate`、`profile list|show|set|delete`、`plan create|list|show`、`check-updates`、`update <namespace>`、`doctor`、`serve-mcp`、`eval`、`adapter <harness>`。

常用选项：`--json` 机器可读输出；`--home` 指定工作区；`search --profile/--phase/--constraints/--allow-unverified/--direction/--min-score/--keyword/--sort relevance|recommend|name`；`list --direction/--min-score`。

## 关注方向与标注筛选（Curated Catalog）

按以下 17 个方向整理本仓库和 GitHub 来源的技能，每条标注 **directions / keywords / recommendation(score,level,reason) / mcp**（写入 `skill-manager.json` sidecar 或 `curated/annotations.json`，API/MCP/CLI 都可过滤）：

| 方向 id | 方向 | 技能数 |
|---|---|---|
| `threejs-rendering` | Three.js 高端渲染管线 | 46 |
| `blender-procedural` | Blender 程序化建模 | 42 |
| `ai-3d-generation` | 公开模型下载 + AI 模型生成/图生模型 | 20 |
| `rigging-animation` | 骨骼绑定与动画 | 13 |
| `character-3d` | [3D 角色与固定镜头演出](docs/character-3d.md) | 22 |
| `vfx-particles` | 动效与粒子特效 | 14 |
| `cocos-creator` | Cocos Creator 编辑器与调试 | 14 |
| `fairygui` | FairyGUI 编辑器与运行时 | 6 |
| `pixi` | Pixi.js | 4 |
| `minigame` | 抖音 / 微信小游戏 | 7 |
| `canvas-dom-ui` | 单一 Canvas 的 DOM UI 转化 | 13 |
| `unpack-decompile` | Three.js/Web、Unity、Cocos、UE、Godot 解包反编译 | 23 |
| `game-paradigm` | 游戏开发范式 | 34 |
| `game-motion` | 游戏动效 | 27 |
| `game-feel` | 打击感调校 | 22 |
| `ui-animation` | UI 动画 | 26 |
| `transition-fx` | 转场特效 | 9 |

> 统计为多标签（一个技能可属于多个方向），完整清单/评分/理由/关键词/许可证见 `docs/curated-catalog.md` 与 `curated/sources.json`。

```bash
# 按方向 + 最低推荐分 + 按推荐分排序
python skillman.py --home data/skillman-home search "打击感 顿帧 屏幕震动 受击反馈" \
  --direction game-feel --min-score 80 --sort recommend --limit 5
python skillman.py --home data/skillman-home search "FairyGUI 设计图 控制器 组件 XML" --direction fairygui
python skillman.py --home data/skillman-home list --direction unpack-decompile --min-score 80
python skillman.py --home data/skillman-home show local.fairygui-ui-design
```

- [3D 工作流导入与使用](docs/character-3d.md)覆盖 Humanoit、PoseWear、Sleepy、GarmentCode、NeDO、ClothLab 3D、Three-Drape、Mixamo 和 VRM 等技术。Sleepy 商用需另获许可，图片、模型和动作按各自来源核对授权。
- [Three.js 抖音小游戏](.opencode/skills/threejs-douyin-minigame/SKILL.md)（`local.threejs-douyin-minigame`）覆盖运行时移植、开发者工具验证和 CDN 发布。入口包和本地合计分别按 4 MB 和 20 MB 检查，缺少拆分数据时仅核对合计，远程包只放静态资源。离线校验需 Python 3.11+，实际上传使用本机 `cdn-upload` 共享服务。
- **本地 fgui 技能**：`local.fairygui-ui-design`（源目录 `.opencode/skills/fgui-ui-design/`，从 `E:/p_one_more_pack/.../.opencode/skills/fgui-ui-design/` 同步；含 `references/` 与 XML 生成/校验脚本，以及 Window 弹窗、GList 列表推理、设计图元素定位与 `scripts/design_locator.py`。`SKILL.md` 的 name 为 `FairyGUI UI Design`，故 Skill Manager ID 为 `local.fairygui-ui-design`。更新后重新 `import .opencode/skills --namespace local` 即生成新版本，MCP `get_reference` 可读取新增引用）。
- **MCP 与技能搭配**：每个技能返回 `mcp` 建议（如 `blender-mcp`、`meshy-mcp`、`funplay-cocos-mcp`、`kaohum-fairygui-mcp`、`playwright-mcp`）；按方向的 MCP 调研见 `docs/mcp-recommendations.md`（20 个主 MCP + 2 个辅助）。
- **评分口径**：0–100，S≥90 / A≥80 / B≥70 / C<70，综合来源热度（stars / skills.sh 安装量）、维护活跃度、许可证清晰度、与关注方向的贴合度和内容完整度；是**策展推荐分，不是效果实测分**。许可证标为 `UNKNOWN`/`custom` 的仅建议本地个人使用。
- **复现**：`python scripts/build_curation.py --clones <克隆目录> --home data/skillman-home` 生成 `curated/*.json` 与 `docs/curated-catalog.md`；`python scripts/curate.py --home data/skillman-home` 按 `curated/sources.json` 的固定 commit 克隆/导入并应用标注（`skillman annotate --file curated/annotations.json` 可只更新标注）。

## MCP 接口

`serve-mcp` 通过 stdio 暴露 6 个受限工具（普通 Agent 不拥有导入/更新/删除权限）：

| 工具 | 作用 |
|---|---|
| `search_skills(task, phase?, profile?, constraints?, limit?, allow_unverified?, direction?, min_score?, keyword?, sort?)` | 检索 Top-K 候选与命中理由、兼容性、预计 tokens、方向/推荐分/MCP；不返回整个库；无合格候选返回空 |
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
- 文件边界：单技能 ≤2000 文件、单文件 ≤8MB、总计 ≤30MB；拒绝符号链接；`get_reference` 拒绝绝对路径、`..` 与越界解析（放宽上限是为了容纳 vajoy 抖音小游戏官方文档库等大技能）。
- 静态审查命中高风险默认 `quarantined`；可人工复核后用 `review` 标记 `reviewed`（例：crain99 的 `curl|bash` 仅为安装 nvm 的官方说明，已复核放行并在 `curated/sources.json` 记录）。
- 静态扫描不是安全保证；不默认联网/不暴露公网/不采集凭据；`report_result` 仅本地保存。
- 普通 Agent 只拿到 6 个 MCP 工具，无导入/更新/删除/执行权限。

## 已知限制与未完成

- **P3 管理 UI 未实现**（无 Web 前端/截图/e2e），当前为 CLI + MCP。
- **P4 真实项目评测未做**（未构建 Three.js Demo / Blender GLB 对照，也未测 FPS/Draw Calls/成本）。
- Claude Code 仅文档级适配（无 CLI 实测）；Codex/OpenCode 的验证基于本机版本（0.178.0-alpha.5 / v2.4.5），不同版本审批策略可能变化。
- 中英文检索依赖内置同义词表 + CJK bigram，非语义模型；P5 的本地 Embedding 混合检索需评测后再决定。
- 阶段计划由人工输入 JSON 触发，尚未实现由主 Agent 迭代生成。
- 许可不明的第三方技能仓库不导入；导入内容的许可证以来源记录为准，不随本仓库分发第三方正文。当前精选集中有 4 个无 LICENSE 仓库（`kevinbadi-blender`、`zpqq-skills`、`fairygui-automation`、`skill-fgui`）仅作本地个人参考并已在 `docs/curated-catalog.md` 标注。
- 策展推荐分/关键词是本次按方向人工规则 + 热度信号给出的，不是长期实测质量分；同一方向内技能可能存在重叠（检索结果会给出 `alternatives` 与 `overlap_with`）。
- 检索已做简繁归一化（OpenCC 繁→简单字表，`zhconv.py`）与最低相关度阈值 0.06；繁体/简体同义与长尾中文语义仍有限。
- 更新 `scripts/curate.py` 会按 `curated/sources.json` 的固定 commit 重新克隆（48 个仓库）；离线环境需先提供 `--clones-dir` 克隆缓存。`data/` 不入 git，本地专用。

## 仓库结构

```text
skillman.py                  # 免安装 launcher
.opencode/skills/fgui-ui-design/  # 从 p_one_more_pack 同步的 FairyGUI UI Design 技能（含 references/scripts/design_locator.py）
src/skill_manager/           # parser / registry / router / profiles / mcp_server / adapters / evaluator / cli / zhconv
samples/skills/              # 18 个内置样本技能（含 sidecar 元数据与引用文件）
samples/plans/               # 阶段计划示例
curated/                     # sources.json（来源+commit+所选技能）/ annotations.json / mcp.json（17 方向、246 标注、20+2 MCP）
scripts/                     # gen_samples.py / bootstrap_demo.py / build_curation.py / curate.py
evals/                       # benchmark_tasks.jsonl / report.json
experiments/p0/              # P0 最小 MCP 实验脚本与真实日志
docs/                        # P0-research / ADR-0001 / MVP-plan / character-3d / curated-catalog / mcp-recommendations / operations / harness-integration / acceptance-report / evidence
tests/                       # unittest 自动化测试
```
