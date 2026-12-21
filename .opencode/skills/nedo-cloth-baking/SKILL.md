---
name: nedo-cloth-baking
description: 用 NeDO Blender 离线烘焙裙摆、外套和多层布料，诊断固定点、碰撞和 PC2 缓存，选择修正形状或 Cloth2Bones 与 Dem Bones 转骨骼动画后交付游戏。
---

# 将布料模拟变成可回放资产

适合机位和动作已确定的镜头。收齐动画人体、初始无穿插的单层服装代理、帧率、镜头动作范围和目标引擎限制。保存未烘焙工程。先用最容易穿模的一件衣服和一个动作做闭环。

## 选环境

- [NeDO](https://github.com/zhojyu/nedo) 是研究实现，供核对模型与算例。查清模型权重、示例和输入数据各自的授权。
- 美术制作优先按 [NeDO Blender 服装指南](https://github.com/Ni-zav/nedo-blender/blob/9097170fa7b22d9a9189c5b7cbcad29dd0d556ca/docs/GARMENTS.md) 走 CPU 烘焙。核对 Blender 4.2+、操作系统和原生插件版本。使用与渲染相同的骨架动画。
- Apple Silicon 上评估 [NeDO-Metal](https://github.com/eDeveloperOZ/NeDO-Metal) 时，用同一动作和接触区域对照 Metal 与 CPU 的耗时和穿插。记录具体设备、输入和后处理，另验缓存转换，勿把研究演示帧率当成网页指标。

## 做一次短烘焙

1. 固定单位、缩放、拓扑、顶点顺序与初始间距。保留人体的 Armature，指定其为 Collider。衣物代理设为 Cloth，把厚度、细分、纽扣移到解算之后。先查重复面、尖细三角形和首帧穿插。
2. 在腰头、领口或肩线挑一条窄带作为 Pin Group，把 Pin Target 指向动画人体网格，首次用 Hard Pin。转动骨盆或肩膀确认固定区跟随。排除衣服同时被父级、骨架和求解器重复带动。
3. 以 24 fps 为试例，整组平移动作与根骨关键帧。第 1–24 帧静置，第 25–48 帧试坐下或快速转身。Balanced 质量烘到 Shape Keys。检查固定区漂移、腋下夹布、椅面和大腿穿插。必要时补椅面碰撞，先修单层，再加内外层和自碰撞。
4. 每次只改一个量，清旧缓存后从同一起点重算。抖动先查初始重叠和大跨度动作，穿透先查碰撞代理，再加子步。对比视窗与最终厚度。通过后扩到完整动作，长镜头可用外部 `.pc2`，连同工程记录相对路径、帧范围和帧率。

## 交付分支

- 少数极值姿势可提取坐下、抬臂等修正形状。对已蒙皮衣物，先把差值还原到绑定空间，避免姿态变换算两遍。为修正权重烘关键帧，核对中间插值。不要把数百个逐帧形状全部装进角色。
- 连续褶皱需要压缩时，按 [Cloth2Bones](https://github.com/metyatech/cloth2bones) 的验证环境评估 Windows、PowerShell 与 Blender 5.2+。从同一网格导出静止 FBX 和动画 Alembic，核对顶点顺序、帧数、坐标空间和单位。用 [Dem Bones](https://github.com/electronicarts/dem-bones) 分解权重与刚体运动，再用 Blender 的 clean-rig 路径重建绑定和动画并导出 FBX。该原型只保证评估给定片段的可行性。
- 在 Blender 里对比原缓存和简化结果，再导出 GLB。[glTF 动画](https://github.com/KhronosGroup/glTF/blob/main/specification/2.0/Specification.adoc#animations) 可记录节点变换和形变权重，外部 PC2 或 Alembic 需先转换。裁去预热段时，人物、衣物和道具同步对齐首帧。

交付源工程、参数、缓存索引、简化片段、绑定骨数或形变数、最大偏差帧与同机位对照图。检查循环接缝、暂停、倒回和跳过。压缩误差影响镜头时，优先在接触区加局部修正。
