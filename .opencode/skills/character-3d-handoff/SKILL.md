---
name: character-3d-handoff
description: 从 2D 立绘、角色卡和多视图制作一致的 3D 游戏角色。用 PoseWear 整理参考，选择 Sleepy 或自有角色表，指导 Humanoit 捏人、换装、Game-ready GLB 交付和导出验收。
---

# 立绘到可演出的角色

先取原角色 ID、经授权的设定图、实际机位、需要的动作、服装变体、表情和目标格式。输出逐人资产表。若只需方案，标出待验证项，保留原角色 ID 和剧情数据。

## 固定角色身份

1. 用原立绘定义脸型、眉眼距离、发际线、头身比、主色和轮廓。正面、侧面、背面共用身高线、眼线和地面，额外保留游戏机位的三分之二侧脸。标出背面、被衣服挡住的关节等推测内容。单张透视图只能约束所见角度。
2. 自有角色表记下身份图、发型、服装、鞋、姿态与图源授权。已有 [Sleepy](https://github.com/sleepy-zone/sleepy-character-lab/blob/main/COMMERCIAL-LICENSE.md) 使用权时可用 `sleepy-zone.sleepy-character-studio` 维护这些记录。未获商用许可的商业项目直接使用自有表格和自有素材。
3. 需要姿势或搭配参考时用 [PoseWear](https://posewear.pages.dev/#studio) 或 `posewear.posewear`。按库和 ID 查角度，保留 URL、作者、授权范围，明确哪张只提供衣服、哪张只提供动作。服装图转网格见 `garment-pattern-fitting`。
4. 先比较同一机位的灰模剪影，再检查近景脸和材质。身份错位时单独切换镜头、姿态和体型，每次只改一项。原始参考和暂定补画分开保留。

## 选择 Humanoit 工序

- 已有项目用 `humanoit.humanoit` 检查配对、权限和忙碌状态。新角色的向导用 `humanoit.humanoit-wizard`。记录版本和返回的状态，断线后先复查，避免重复生成和计费。
- 先用 `humanoit-fitting` 对齐姿态和视角，再用 `humanoit-body` 调比例。分别检查 `humanoit-face`、`humanoit-hands`、`humanoit-feet`。遇到下颌阴影断层用 `humanoit-smoothing` 区分几何和光照。各专用技能的完整 ID 以 `humanoit.` 开头。
- 立绘风格用 `humanoit-stylization`、`humanoit-anime`。确需额外几何参考且允许上传素材时才用 `humanoit-tripo`。最后做 `humanoit-hair` 和 `humanoit-clothing`，存下独立的衣装与发型版本。

## 检查实际交付物

| 核对项 | 检查方法 |
|---|---|
| 工程与导出 | 留可编辑工程。按本次[导出选项](https://github.com/azakhary/humanoit/blob/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4/src/app/dialogs.js#L218-L225)，Game-ready GLB 的基线是中性 A 姿、52 根 Mixamo 命名骨骼、51 个面部形变。其他导出模式另记。 |
| 骨架与衣物 | 在全新场景重开文件，列出骨名、根变换、实际蒙皮影响数、可见服装、动作剪辑、形变通道和材质槽。用坐下、转头、抬手试播。动作库和布料求解单独交付。 |
| 脸与风格 | 对照原立绘、编辑器截图和引擎画面。Anime 预览中的头部、发束和光照可能与原生网格导出不同。按实际文件重建材质。检查闭眼、微笑和张嘴，VRM 另验人形骨与表情映射。 |
| 来源 | 按 [LICENSES.md](https://github.com/azakhary/humanoit/blob/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4/LICENSES.md) 分开登记模型、发型、材质和生成服务。SAFE-Hair 照片生发组合限内部非商业研究。 |

逐个角色交付“原 ID / 工程版本 / 导出文件 / 骨架配置 / 衣装 ID / 表情表 / 参考来源 / 同机位对比 / 待修差异”。同一骨架规格也要抽查不同身高和体型。
