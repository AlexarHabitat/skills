# MCP 推荐清单（按方向）

面向本仓库关注方向的 MCP 服务器调研结果。连接方式均为 MCP stdio/本地服务或 HTTP，**使用前请核对各仓库 README、许可证与凭据要求**；本仓库不自动安装 MCP。

## Three.js 高端渲染管线（`threejs-rendering`）

- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。
- **Chrome DevTools MCP**（`chrome-devtools-mcp`）：Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。  
  仓库：https://github.com/ChromeDevTools/chrome-devtools-mcp ｜ 许可证：BSD-3-Clause ｜ ★63672  
  用法：定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。

## Blender 程序化建模（`blender-procedural`）

- **Blender MCP (mcp-for-blender)**（`blender-mcp`）：社区最流行的 Blender MCP：让 Agent 直接操作 Blender 场景、建模、材质与渲染（需安装 Blender 插件）。  
  仓库：https://github.com/ahujasid/mcp-for-blender ｜ 许可证：GPL-3.0 ｜ ★39070  
  用法：配合 blender-mcp-setup / Blender 类技能使用；GPL-3.0 注意分发约束。

## 公开模型下载 + AI 模型生成 / 图生模型（`ai-3d-generation`）

- **Blender MCP (mcp-for-blender)**（`blender-mcp`）：社区最流行的 Blender MCP：让 Agent 直接操作 Blender 场景、建模、材质与渲染（需安装 Blender 插件）。  
  仓库：https://github.com/ahujasid/mcp-for-blender ｜ 许可证：GPL-3.0 ｜ ★39070  
  用法：配合 blender-mcp-setup / Blender 类技能使用；GPL-3.0 注意分发约束。
- **Meshy MCP Server**（`meshy-mcp`）：Meshy AI 3D 生成平台 MCP：文生/图生 3D、任务查询与模型下载。  
  仓库：https://github.com/meshy-dev/meshy-mcp-server ｜ 许可证：MIT ｜ ★109  
  用法：需要 Meshy API Key；生成资产可交给 Blender 技能后处理。
- **Tripo Studio MCP**（`tripo-mcp`）：Tripo 3D 生成（文生/图生模型）与资产管理 MCP。  
  仓库：https://github.com/tripo-developer/tripo-studio-mcp ｜ 许可证：见仓库 LICENSE ｜ ★N/A  
  用法：需要 Tripo 账号/API；与 tripo-3d 技能配套。
- **Sozai Search MCP**（`sozai-search-mcp`）：搜索约 36,000 个免费（多为 CC0）3D 模型、材质和 HDRI，并返回真实尺寸，适合“公开模型下载”。  
  仓库：https://github.com/kanaworksai-hue/sozai-search-mcp ｜ 许可证：MIT ｜ ★64  
  用法：检索 CC0 素材后让 Blender 脚本/人工下载导入。
- **Sketchfab MCP**（`sketchfab-mcp`）：发现、浏览并下载 Sketchfab 3D 模型（需要 Sketchfab API 凭据）。  
  仓库：https://github.com/gregkop/sketchfab-mcp-server ｜ 许可证：UNKNOWN (no LICENSE file) ｜ ★51  
  用法：公开模型检索/下载；使用前确认模型许可与仓库许可证。

## 骨骼绑定与动画（`rigging-animation`）

- **Blender MCP (mcp-for-blender)**（`blender-mcp`）：社区最流行的 Blender MCP：让 Agent 直接操作 Blender 场景、建模、材质与渲染（需安装 Blender 插件）。  
  仓库：https://github.com/ahujasid/mcp-for-blender ｜ 许可证：GPL-3.0 ｜ ★39070  
  用法：配合 blender-mcp-setup / Blender 类技能使用；GPL-3.0 注意分发约束。

## 3D 角色与固定镜头演出（`character-3d`）

- **PoseWear MCP**（`posewear-mcp`）：查询姿势、服装和场景图库，返回参考图链接及组合提示词。图片许可随图源而异。  
  仓库：https://github.com/atuizz/posewear/tree/main/mcp ｜ 许可证：MIT ｜ ★N/A  
  用法：在上游项目中配置 Node.js stdio 服务 mcp/server.mjs。按素材 ID 和角度选图，使用 posewear_compose_brief 整理参考。
- **Humanoit MCP**（`humanoit-mcp`）：通过本地服务检查已配对的 Humanoit 编辑器，按授权调整体型、脸、发型与服装。  
  仓库：https://github.com/azakhary/humanoit/tree/main/mcp ｜ 许可证：MIT ｜ ★N/A  
  用法：按编辑器提供的连接配置配对。先用 humanoit_inspect 核对权限和忙碌状态，配对码不入库。模型、发型等素材另查 LICENSES.md。
- **Blender MCP (mcp-for-blender)**（`blender-mcp`）：社区最流行的 Blender MCP：让 Agent 直接操作 Blender 场景、建模、材质与渲染（需安装 Blender 插件）。  
  仓库：https://github.com/ahujasid/mcp-for-blender ｜ 许可证：GPL-3.0 ｜ ★39070  
  用法：配合 blender-mcp-setup / Blender 类技能使用；GPL-3.0 注意分发约束。
- **Chrome DevTools MCP**（`chrome-devtools-mcp`）：Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。  
  仓库：https://github.com/ChromeDevTools/chrome-devtools-mcp ｜ 许可证：BSD-3-Clause ｜ ★63672  
  用法：定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。

## 动效与粒子特效（`vfx-particles`）

- **Blender MCP (mcp-for-blender)**（`blender-mcp`）：社区最流行的 Blender MCP：让 Agent 直接操作 Blender 场景、建模、材质与渲染（需安装 Blender 插件）。  
  仓库：https://github.com/ahujasid/mcp-for-blender ｜ 许可证：GPL-3.0 ｜ ★39070  
  用法：配合 blender-mcp-setup / Blender 类技能使用；GPL-3.0 注意分发约束。
- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。
- **Chrome DevTools MCP**（`chrome-devtools-mcp`）：Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。  
  仓库：https://github.com/ChromeDevTools/chrome-devtools-mcp ｜ 许可证：BSD-3-Clause ｜ ★63672  
  用法：定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。

## Cocos Creator 编辑器与调试（`cocos-creator`）

- **Funplay Cocos MCP**（`funplay-cocos-mcp`）：Cocos Creator 编辑器 MCP：execute_javascript、资源依赖、截图、prompts/resources。  
  仓库：https://github.com/FunplayAI/funplay-cocos-mcp ｜ 许可证：MIT ｜ ★462  
  用法：Cocos Creator 3.x 编辑器内操作与检查；MIT 可商用评估。
- **Cocos Creator 3.8.x MCP (cc-3-8-x-mcp)**（`cc-3-8-x-mcp`）：Cocos Creator 3.8.x 的 MCP 服务 + 离线 CLI：场景/资源/预览/构建/进程控制，含 headless prefab 读写。  
  仓库：https://github.com/HappyLifeOk/cc-3-8-x-mcp ｜ 许可证：Apache-2.0 ｜ ★165  
  用法：适合自动化构建与 prefab/场景检查。
- **Cocos MCP Server (DaxianLee)**（`cocos-mcp-server`）：Cocos Creator 3.8+ 的 MCP 服务插件（社区流行）。  
  仓库：https://github.com/DaxianLee/cocos-mcp-server ｜ 许可证：UNKNOWN (no LICENSE file) ｜ ★1519  
  用法：无 LICENSE 文件，商用/再分发前需评估许可。
- **Cocos AI MCP (chenShengBiao)**（`cocos-ai-mcp`）：Cocos Creator 3.8 全流程 MCP（42 个工具）+ Skill。  
  仓库：https://github.com/chenShengBiao/cocos-ai-mcp ｜ 许可证：MIT ｜ ★35  
  用法：MIT，工具覆盖广，适合与 Cocos 技能协同。

## FairyGUI 编辑器与运行时（`fairygui`）

- **FairyGUI MCP (kaohum)**（`kaohum-fairygui-mcp`）：FairyGUI 编辑器自动化 MCP 工具集，让 AI 操作编辑器。  
  仓库：https://github.com/kaohum/FairyGUI-MCP ｜ 许可证：MIT ｜ ★42  
  用法：MIT；配合 fairygui-editor / fgui-ui-design 技能。
- **FairyGUI Agent Bridge**（`fgui-agent-bridge-mcp`）：通过 MCP、CLI 与本地 JSON 队列安全操作 FairyGUI Editor；另有 957685825/fgui-agent-bridge 持续维护版。  
  仓库：https://github.com/Wilson520403/fgui-agent-bridge ｜ 许可证：MIT ｜ ★93  
  用法：适合需要可审计操作队列的 FairyGUI 自动化场景。

## Pixi.js（`pixi`）

- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。
- **Chrome DevTools MCP**（`chrome-devtools-mcp`）：Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。  
  仓库：https://github.com/ChromeDevTools/chrome-devtools-mcp ｜ 许可证：BSD-3-Clause ｜ ★63672  
  用法：定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。

## 抖音 / 微信小游戏（`minigame`）

- **WeChat DevTools MCP (WaterTian)**（`wechat-devtools-mcp`）：MCP server + Skill for WeChat DevTools：编译、预览、调试与自动测试小程序/小游戏。  
  仓库：https://github.com/WaterTian/wechat-devtools-mcp ｜ 许可证：MIT ｜ ★179  
  用法：微信小游戏/小程序开发调试；需要本机微信开发者工具。
- **WeChat Dev MCP (jiawei686)**（`wechat-dev-mcp`）：微信开发者工具调试 MCP：截图、模拟触控、读日志、一键重开。  
  仓库：https://github.com/jiawei686/wechat-dev-mcp ｜ 许可证：MIT ｜ ★21  
  用法：配合 wechat-devtools-mcp 或独立使用；配套 wechat-dev-skill。
- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。

## 单一 Canvas 的 DOM UI 转化（`canvas-dom-ui`）

- **FairyGUI MCP (kaohum)**（`kaohum-fairygui-mcp`）：FairyGUI 编辑器自动化 MCP 工具集，让 AI 操作编辑器。  
  仓库：https://github.com/kaohum/FairyGUI-MCP ｜ 许可证：MIT ｜ ★42  
  用法：MIT；配合 fairygui-editor / fgui-ui-design 技能。
- **FairyGUI Agent Bridge**（`fgui-agent-bridge-mcp`）：通过 MCP、CLI 与本地 JSON 队列安全操作 FairyGUI Editor；另有 957685825/fgui-agent-bridge 持续维护版。  
  仓库：https://github.com/Wilson520403/fgui-agent-bridge ｜ 许可证：MIT ｜ ★93  
  用法：适合需要可审计操作队列的 FairyGUI 自动化场景。
- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。

## 项目解包与反编译（`unpack-decompile`）

- **GhidraMCP**（`ghidra-mcp`）：Ghidra MCP：暴露反编译/反汇编/函数与交叉引用，让 Agent 辅助二进制逆向。  
  仓库：https://github.com/LaurieWired/GhidraMCP ｜ 许可证：Apache-2.0 ｜ ★12268  
  用法：Unity IL2CPP/UE/原生库分析；需要 Ghidra 与插件。
- **IDA Pro MCP**（`ida-pro-mcp`）：IDA Pro MCP：AI 助手查询反编译结果、重命名、查看交叉引用等。  
  仓库：https://github.com/mrexodia/ida-pro-mcp ｜ 许可证：MIT ｜ ★13758  
  用法：需要 IDA Pro 许可证；与 apex-re / reversemcp 技能配合。
- **Chrome DevTools MCP**（`chrome-devtools-mcp`）：Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。  
  仓库：https://github.com/ChromeDevTools/chrome-devtools-mcp ｜ 许可证：BSD-3-Clause ｜ ★63672  
  用法：定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。

## 游戏开发范式（`game-paradigm`）

- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。

## 游戏动效（`game-motion`）

- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。
- **Chrome DevTools MCP**（`chrome-devtools-mcp`）：Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。  
  仓库：https://github.com/ChromeDevTools/chrome-devtools-mcp ｜ 许可证：BSD-3-Clause ｜ ★63672  
  用法：定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。

## 打击感调校（`game-feel`）

- **Funplay Unity MCP**（`funplay-unity-mcp`）：Unity Editor MCP：execute_code、输入模拟、截图、Play 模式自动化，适合验证打击感/UI 动效调整效果。  
  仓库：https://github.com/FunplayAI/funplay-unity-mcp ｜ 许可证：MIT ｜ ★339  
  用法：配合 unity-juice-skills 等 Unity 手感/UI 动画技能做 Play 模式验证。
- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。

## UI 动画（`ui-animation`）

- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。
- **Chrome DevTools MCP**（`chrome-devtools-mcp`）：Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。  
  仓库：https://github.com/ChromeDevTools/chrome-devtools-mcp ｜ 许可证：BSD-3-Clause ｜ ★63672  
  用法：定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。

## 转场特效（`transition-fx`）

- **Playwright MCP**（`playwright-mcp`）：浏览器自动化 MCP：导航、截图、点击、读取控制台，适合验证 WebGL/Canvas 渲染与交互回归。  
  仓库：https://github.com/microsoft/playwright-mcp ｜ 许可证：Apache-2.0 ｜ ★41043  
  用法：Three.js/Pixi/单 Canvas UI 的截图与交互验收；也可用于 H5 小游戏调试。
- **Chrome DevTools MCP**（`chrome-devtools-mcp`）：Chrome DevTools for agents：性能 trace、网络、Console、DOM 与 WebGL 调试。  
  仓库：https://github.com/ChromeDevTools/chrome-devtools-mcp ｜ 许可证：BSD-3-Clause ｜ ★63672  
  用法：定位 Three.js/Pixi 帧率与 Draw Call 问题；Web 端 JS 逆向时抓请求与调试。

## 辅助 MCP（引擎侧验证/调试，不直接解包）

- **Godot MCP (Coding-Solo)**（`godot-mcp`）：Godot 引擎启动/运行/调试 MCP（Godot 项目验证，不直接解包 PCK）。 仓库：https://github.com/Coding-Solo/godot-mcp（MIT，★7078）
- **Unreal MCP (ChiR24)**（`unreal-mcp`）：UE MCP（C++ 自动化桥）：控制/检查 Unreal Engine 编辑器。 仓库：https://github.com/ChiR24/Unreal_mcp（MIT，★1102）

## 接入 Skill Manager

把 MCP 配到 Harness（Codex/OpenCode/Claude Code）后，技能返回的 `mcp` 字段给出建议搭配；Skill Manager 自身通过 `skillman serve-mcp` 以 MCP 暴露检索/加载工具，二者互补。
示例（Codex `~/.codex/config.toml` 片段，按仓库文档补全命令/环境变量）：

```toml
[mcp_servers.skill_manager]
command = "python"
args = ["D:/skills/skillman.py", "serve-mcp", "--home", "D:/skills/data/skillman-home"]
```
