---
name: threejs-character-acting
description: 在 Blender 与 Three.js 给多名角色制作待机、转身、说话手势和递物动作。处理 Mixamo 重定向、GLB 动画剪辑、局部叠加、手脚 IK 和多人同步。
---

# 从动作片段到多人表演

取得角色骨架与静止姿态、可使用的 FBX 或 GLB 动作、座椅和道具变换、镜头范围、台词节拍。先做待机、提问手势、接触道具各一条。记录每条片段的时长、循环区间、涉及骨骼、接触帧和结束姿态。

## 校准和烘焙

1. 在 Blender 里并排比较源和目标的身高、单位、前向、髋部位置、肩肘轴向和 A/T 姿势。建立骨名及左右映射，先校准静止姿态，再转移动画。Mixamo 同名骨不保证绑定矩阵相同。缺指骨时保留放松手型。
2. 原地动作移除多余水平根位移，保留坐下时髋部的垂直运动。场景落点与骨骼根运动只能由一处驱动。检查转身是否漂移、手腕翻转、脚掌滑步。
3. 多人递文件在同一 Blender 时间轴放好桌椅。给接收和递出手各放一个目标，明确手腕朝向与肘部弯曲方向。接触前后渐入渐出 IK。道具在交接帧保持世界变换，只切换一次父节点。身高变化较大时重定接触点，微调可用 [CCDIKSolver](https://threejs.org/docs/#CCDIKSolver)，限制关节范围。
4. 将约束结果采样为可变形骨骼关键帧，把一次性动作与循环段拆成独立 Action。按 [Blender glTF 导出器](https://github.com/KhronosGroup/glTF-Blender-IO) 的 Actions 或 NLA Tracks 模式核对命名与范围。重新导入 GLB，检查第一帧、接触帧、末帧、循环缝和遗漏轨道。

## Three.js 播放

- 用 [SkeletonUtils.clone](https://threejs.org/docs/#SkeletonUtils) 从含网格和完整骨架的根节点复制演员。每人独立 AnimationMixer 和动作权重。兼容骨架可共享只读剪辑，改色前复制要改的材质。用一人抬手、其余人不动验证隔离。
- 底层循环坐姿或站姿，一次性手势只选胸、肩、臂和手的轨道。绝对姿势用权重过渡，增量叠加先克隆剪辑并以匹配的中性帧用 [makeClipAdditive](https://threejs.org/docs/#AnimationUtils) 转为差值。排除由注视与表情系统写入的轨道。
- [AnimationMixer](https://threejs.org/docs/#AnimationMixer) 每帧按秒推进一次。交接动作从共同起点采样，恢复时按场景进度直接定位。先更新动作与世界矩阵，再求接触修正，最后更新附属物。不要同时对同一轨道推进和重新定位。
- 中途打断时撤销旧监听，恢复道具归属和等待姿态。逐帧检查接触前后一帧、掉帧跨过交接时刻、跳过、换装和重复进场。交付剪辑表、骨名映射、接触截图与未修正偏差。

[Mixamo](https://www.mixamo.com/) 的使用和再分发范围按 [Adobe FAQ](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html) 核对，技能库不收录原始动作或模型。
