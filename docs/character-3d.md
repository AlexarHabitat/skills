# 3D 角色与固定镜头演出

`character-3d` 包含 **7 个本仓库技能和 15 个上游技能**。已有 2D 剧情、同屏最多五人、只允许镜头小幅转动时，建议从[五人排练单](../.opencode/skills/fixed-camera-3d-staging/references/five-person.md)开始。先让简模完成一次提问、等待、选择和读档，再替换为可播放的角色。

## 导入和检索

在仓库根目录用 Python 3.11+ 执行。只需要本仓库的中文工作流时，第一条命令就够了。

```bash
python scripts/curate.py --home data/skillman-home --only local
python skillman.py --home data/skillman-home search "五人同屏固定镜头对话" --direction character-3d --limit 3
python skillman.py --home data/skillman-home show local.fixed-camera-3d-staging --body
```

需要上游技能时联网导入。商业项目未取得 Sleepy 商用授权时，从下列命令中去掉 `,sleepy-zone`，角色表用自有格式。

```bash
python scripts/curate.py --home data/skillman-home --only humanoit,posewear,sleepy-zone
python skillman.py --home data/skillman-home list --direction character-3d
python skillman.py --home data/skillman-home search "Humanoit 捏脸" --direction character-3d
python skillman.py --home data/skillman-home doctor
```

两步都运行后，本方向应列出 22 项，跳过 Sleepy 时为 21 项。`local` 同时会导入库内已有的两个其他方向技能。按来源筛选时，`annotations applied` 中的 `missing` 包含没有导入的其他方向。核对每个选定来源的导入计数、失败数和筛选后的 ID。

已连接 Skill Manager MCP 的客户端可用 `search_skills` 指定 `direction="character-3d"`，再用 `load_skill` 加载相应 ID。取排练单用 `get_reference`，指定 `id="local.fixed-camera-3d-staging"` 与 `relative_path="references/five-person.md"`。外部编辑器、模型、动作、插件与付费服务需要单独准备。导入只登记技能与参考文件。

## 按问题选择技能

| 工作环节 | 技能 ID 与正文 | 交给下一环节的内容 |
|---|---|---|
| 原剧情如何演 | [`local.fixed-camera-3d-staging`](../.opencode/skills/fixed-camera-3d-staging/SKILL.md) | 原事件对照表、中心与极限构图、1/3/5 人性能记录 |
| 立绘如何变成同一个人 | [`local.character-3d-handoff`](../.opencode/skills/character-3d-handoff/SKILL.md) | 原角色 ID、多视图、授权表、Humanoit 工程与 GLB 验收表 |
| 参考图如何变成能穿的衣服 | [`local.garment-pattern-fitting`](../.opencode/skills/garment-pattern-fitting/SKILL.md) | GarmentCode 版片或重拓扑网格、Blender 蒙皮、坐姿修正 |
| 已知动作怎样保留裙摆运动 | [`local.nedo-cloth-baking`](../.opencode/skills/nedo-cloth-baking/SKILL.md) | NeDO / NeDO Blender / NeDO-Metal 试算，修正形状或 Cloth2Bones + Dem Bones 辅助骨 |
| 哪些衣物值得实时模拟 | [`local.threejs-runtime-cloth`](../.opencode/skills/threejs-runtime-cloth/SKILL.md) | XPBD 代理、Three-Drape / WebGPU、ClothLab 3D 交互边界与回退 |
| 多人如何递物、转身和做手势 | [`local.threejs-character-acting`](../.opencode/skills/threejs-character-acting/SKILL.md) | Mixamo 重定向、Blender NLA、Three.js 独立播放器、手脚 IK 与接触帧 |
| 谁在说话，其他人在看谁 | [`local.vrm-dialogue-animation`](../.opencode/skills/vrm-dialogue-animation/SKILL.md) | three-vrm / TalkingHead 适配表、口型时序、表情、注视和中断恢复 |

### 上游技能与许可

[来源清单](../curated/sources.json)记录完整提交号和技能路径。只在导入时读取所选目录，保留其附属参考文件。该清单固定的是技能版本，实际使用的素材、模型、驱动和服务版本请另记。

| 来源与固定提交 | 导入内容 | 使用边界 |
|---|---|---|
| [Humanoit · 7c9c898](https://github.com/azakhary/humanoit/tree/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4) | `humanoit.humanoit` 连接编辑器。其余 ID 以 `humanoit.humanoit-` 开头，见下表 | 原创代码与文档为 MIT。[模型、发型与贴图条款](https://github.com/azakhary/humanoit/blob/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4/LICENSES.md)分别适用。 |
| [PoseWear · 069d394](https://github.com/atuizz/posewear/tree/069d3946634be6a128dcb85970e3f7ee24ea1a7b) | `posewear.posewear` 选姿势与服装参考，保存图源、角度和组合提示词 | 代码为 MIT。[图库条款](https://github.com/atuizz/posewear#素材来源与许可)按图源核对。需要另做版片、网格与绑定。 |
| [Sleepy · a97e6b0](https://github.com/sleepy-zone/sleepy-character-lab/tree/a97e6b0953599c8e01885fda8bbd40e379964e83/skills/sleepy-character-studio) | `sleepy-zone.sleepy-character-studio` 维护角色卡、参考图和外观资产 | PolyForm Noncommercial 1.0.0。[商业工作流与交付需另获许可](https://github.com/sleepy-zone/sleepy-character-lab/blob/a97e6b0953599c8e01885fda8bbd40e379964e83/COMMERCIAL-LICENSE.md)。 |

| Humanoit 专项 | ID 后缀 |
|---|---|
| 新建角色、相似度与代理扫描 | `wizard`、`fitting`、`tripo` |
| 体型、脸、手、脚与下颌修整 | `body`、`face`、`hands`、`feet`、`smoothing` |
| 风格与立绘 | `stylization`、`anime` |
| 发型与衣装 | `hair`、`clothing` |

[Humanoit MCP 与 PoseWear MCP](mcp-recommendations.md) 可按需要接入。ClothLab 3D 在所查版本未见根许可证，仅收录工作流分析和源码链接。技能库不分发这些项目的源码包、模型或图库。

## 复用库里已有的技术

下列 ID 随相应来源单独导入，未计入新增 22 项。按需检索时去掉 `--direction character-3d`。

| 任务 | 已有技能 |
|---|---|
| 生成网格与代理 | `meshy-3d-agent.meshy-3d-generation`、`generative-media-skills.tripo-3d`、`generative-media-skills.tencent-hunyuan3d`、`generative-media-skills.3d-asset-production` |
| Blender 绑定、动作、GLB | `full-aigc-blender.blender-character-rigging`、`full-aigc-blender.blender-character-animation`、`gamedev.blender-glb-export` |
| Three.js 灯光、材质、后期、WebGPU | `cesartevisual-threejs.threejs-lighting`、`cloudai-threejs.threejs-materials`、`cesartevisual-threejs.threejs-postprocessing`、`cesartevisual-threejs.threejs-webgpu` |
| 动画与性能 | `cloudai-threejs.threejs-animation`、`gamedev.threejs-performance` |

`gamedev` 来自内置样本，`cloudai-threejs` 来自演示库，导入方式见 [README](../README.md#快速开始)。其余来源可给 `scripts/curate.py --only` 传入 ID 第一个点之前的名称。

## 首场验收

- 一套原服装、一个固定机位、五名演员、一次道具接触、一个可等待的选择点。镜头转动范围由项目决定。保留原版对话框和存读档。
- 先验证原剧情分支与画面状态一致，再测试阴影、表情与布料。只为能看清差异的衣物增加动态，优先复用离线结果。
- 在同一目标设备以相同分辨率分别试 1、3、5 人，预热后各录 60 秒。记录帧时间 p95、峰值、内存趋势和画面缺陷。30 fps 档可先按 33.3 ms 评估，单独记下首次进场与连续切场的卡顿。
