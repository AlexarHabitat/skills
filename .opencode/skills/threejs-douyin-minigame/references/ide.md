# 从本地工程到可玩验证

## 导入和定位

查生成器和 project.config.json，确认小游戏类型、实际根目录、game.js、game.json、横竖屏、分包目录和 AppID 类型。常见产物为 douyin、minigame 或 dist/douyin。先完成源码构建，IDE 重新编译不会自动替你重建外部 bundle。调试时可沿用项目的测试 ID，保留正式配置。

有 douyin-ide 技能时配合其窗口、取证和预览流程。下列 PowerShell 示例按本机 CLI 帮助调整，$project 为绝对导入路径，$wid 由窗口列表按路径匹配，客户端名用实际 agent 名。命令逐条确认结果。无 CLI 时用 IDE 的导入小游戏、编译、模拟器、控制台和网络面板执行相同验证。

```powershell
douyinide check-ide-status -c Codex
douyinide project-list -c Codex
douyinide get-project-windows-info -c Codex
# 目标未打开时
douyinide open-project-window -c Codex --path "$project" --type microgame --mode full
douyinide get-project-windows-info -c Codex
# 记录旧日志末尾和构建标记后，使用匹配的窗口
douyinide simulator-compile -c Codex --window-id $wid
douyinide miniapp-get-console-messages -c Codex --window-id $wid
douyinide miniapp-image-screenshot -c Codex --window-id $wid
```

离线时尝试 douyinide start-ide 并复查状态，未登录时走 IDE 登录。授权被拒后停止该通道。多个同名窗口按绝对路径区分。CLI 返回成功但只有旧日志时，先核对输出时间、构建标记和新启动序号。若仍假死，确认无未保存编辑且任务允许时仅重开目标窗口一次，重新取窗口 ID。仍无新日志则保留错误并检查 IDE 状态，避免循环重启或清空存档。

## 最小可观测路径

调试构建在最早入口捕获同步异常和未处理 Promise 拒绝，在 adapter、GL、资源、场景、首帧、可交互阶段打点。每隔几秒输出一条带固定前缀的紧凑 JSON，出错时立即保留首个栈，例如

```text
[game-state] {"build":"dev-17","boot":2,"phase":"menu","frames":184,"pending":0,"texOK":12,"texFail":0,"lastTouch":null,"error":null}
```

两次采样比较同次启动的 frames、阶段与待加载计数。可用 miniapp-execute-js --js 'typeof globalThis.__gameDebug' 检查已有探针。若 CLI 与游戏 JS 上下文隔离，改读游戏自己打印的状态。按级别和去除时间戳后的消息分组，保留首次错误和出现次数，过滤周期心跳。

| 现象 | 下一步 |
|---|---|
| 连入口标记也没有 | 查导入根、构建产物、语法解析和静态依赖顶层异常 |
| GL 已创建但画面黑 | 查主画布归属、尺寸、帧循环、清屏、相机、遮罩和背面剔除 |
| 加载停住且无异常 | 比对开始、成功、失败、挂起数，沿首个未完成项查下载、解码、Worker、世界数据键 |
| 画面更新但无法操作 | 记录触点、命中对象、教程和暂停门控，核对状态切换 |
| 模拟器可玩、真机失败 | 用相同构建和资源版本比较首个分歧，优先检查真实域名、包内缺件、JS API 和内存 |

## 操作和交付证据

小游戏 Canvas 用坐标。截取当前游戏视口，扣除外框与留白，按 CSS 视口宽高与截图内容宽高的比例换算点位。记录操作前状态，再执行下列动作。CLI 支持快照时点击后立即取快照，Canvas 无元素树时看截图和状态日志。

```powershell
douyinide miniapp-tap -c Codex --window-id $wid --x $x --y $y --type tap
douyinide miniapp-snapshot -c Codex --window-id $wid
douyinide miniapp-image-screenshot -c Codex --window-id $wid
douyinide miniapp-get-console-messages -c Codex --window-id $wid
```

至少验证一个真实操作产生预期变化，如菜单进入关卡、角色位置改变或资源计数变化。首帧、可玩和完整一局分别报告。涉及存档时用测试档验证重进恢复。修复后重建并重复原失败路径。

需要真机时确认已绑定目标项目、版本和预览权限，使用 IDE 小游戏预览扫码。记录系统、机型、宿主和基础库版本、运行模式和资源版本。在 Android 和 iOS 上分别复测冷启动、切后台恢复、多指和关键玩法。用同一关卡比较两端帧耗时。遇到周期性卡顿先记录内存变化、解码并发和 JS 尖峰，再隔离变量。参考[字节小游戏 iOS 卡顿案例](https://forum.cocos.org/t/topic/157480)与[平台运行环境差异](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/guide/performance-optimization-both/performance-optimization/runtime-performance/performance-optimization)，不要套用其他引擎的修复。

发布包去除 GM、测试地址和调试探针，按[分包和 CDN 发布](cdn.md)复核最终包。交付记录分别列出入口包、其他本地包、本地合计及其数据来源，缺少拆分数据时标明未单独测量。另列远程无代码审查结果、CDN 版本和真机覆盖范围。用户要求上传测试版时记录 IDE 返回的版本和状态，提审或上线按单独授权范围执行。
