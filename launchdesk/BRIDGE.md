# 本地发行助手

把 `bridge.mjs` 放进自己的游戏仓库。在仓库目录运行命令，使用 Node.js 22 或更高版本。脚本不依赖第三方 Node 模块。看发布单和检查 ZIP 完全离线，不需要平台账号。真正上传或查数时才需要对应平台的工具和授权。

## 第一次使用

从中台导出发布单并下载对应 ZIP，保留原始文件名。下面以 `game.zip` 为例。文件路径可包含空格，命令行中用引号包住路径。

```sh
node bridge.mjs plan release.json
node bridge.mjs upload release.json "./game.zip"
```

第一条命令显示目标和版本。第二条检查 ZIP 的目录记录、文件名、根目录下唯一且非空的 `index.html`，并输出 SHA-256。若发布单带 `sha256` 字段，会同时核对摘要。没有摘要时，同名文件可能来自不同构建，请自行核对版本。助手不会解压或运行游戏，也不会校验每个文件的内容、SDK、素材授权或平台审核条件。请用普通单卷 ZIP，避免 ZIP64、符号链接、加密和超大目录。

发布单示例，两种格式分别用于两个平台。在命令中只选择其中一份。

```json
{"platform":"itch","target":"alice/tea:html5","version":"1.0.0","filename":"game.zip"}
```

```json
{"platform":"tap","devId":"123","appId":"456","version":"1.0.0","filename":"game.zip"}
```

`devId` 和 `appId` 使用 TapTap 开发者中心的字符串 ID。使用 itch.io 时，`target` 是开发者名称、项目短名和渠道名，均使用小写。不要把密钥、登录凭据或 Cookie 放进发布单、仓库或聊天记录。

## 确认上传

仅以下命令会尝试上传。先核对账号、项目、版本、包摘要和平台可见范围。

```sh
node bridge.mjs upload release.json "./game.zip" --send
```

- **itch.io**　先在 [Dashboard](https://itch.io/dashboard) 新建未发布的草稿。安装 [butler](https://itch.io/docs/butler/) 并执行 `butler login`。在本机通过密钥管理器将同一账号的 API 凭据注入环境变量 `ITCH_API_KEY`，需要 `profile:games` 权限。公开渠道的常规推送可能立即让玩家拿到更新，所以助手会核对项目网址及未发布状态，随后使用 `--hidden` 推送。不匹配、已发布或无法核对的项目会中止。自定义域名请改用官方后台操作。上传期间不要更改草稿状态。上传后在后台核实文件隐藏状态，手动设置浏览器游玩、披露生成式 AI 使用并决定何时发布。
- **TapTap H5**　按 [官方说明](https://developer.taptap.cn/v3/cli/) 全局安装 `npm i -g @taptap/cli`，执行 `taptap-cli auth login`。Windows 下确保 npm 全局命令目录位于 PATH 中。助手先运行 `upload-h5-package --dry-run`，只有命令成功退出才运行正式上传。发布单中的版本号用于本地识别，H5 版本以平台返回为准。脚本不调用提审、上架或发帖命令，不支持 Tap 原生小游戏包。上传后在 [控制台](https://developer.taptap.cn/console) 核对解析结果和自测入口。

`upload-command-succeeded` 只说明底层 CLI 正常退出。遇到超时、中断或错误时，先在平台后台检查上传结果，避免重复创建版本。助手不会自动重试。上传工具的原始日志不会显示，以免意外暴露授权信息。

## 读取数据

```sh
node bridge.mjs itch-snapshot > itch-snapshot.json
node bridge.mjs tap-stats release.json mini_device 2026-12-01 2026-12-20 > tap-stats.json
```

命令按 UTF-8 输出 JSON。建议每次使用不同的文件名保存记录，在 PowerShell 7.4+ 中使用上面的重定向命令。旧版 Windows PowerShell 可改用 `node bridge.mjs itch-snapshot | Set-Content -Encoding utf8 itch-snapshot.json`。输出可能包含未发布项目和经营数据，请妥善保管。

| 数据源 | 返回内容 | 核对重点 |
| --- | --- | --- |
| itch.io | `platform=itch`、`kind=cumulative`、UTC 时间 `capturedAt` 和数组 `games` | 每个项目保留 `id`、`title`、`url`、`published`、`views_count`、`downloads_count`、`purchases_count`、`earnings`。只需要 ITCH_API_KEY，无需 butler。 |
| TapTap | `platform=tap`、`kind=daily`、`devId`、`appId`、`metric`、`start_date`、`end_date`、`capturedAt`、`data` | `data` 保留 CLI 查询结果的 JSON 结构，敏感字段会被遮盖。按后台实际日期、单位和指标定义核对。 |

itch.io 首次快照作为基线。相邻快照按游戏 ID 和币种分别求差，得到两次采集之间的增量。缺失值保持未知，负差需核对退款或平台修订。浏览、下载、游玩和广告点击是不同指标。收入保留 `currency`、`amount` 和 `amount_formatted`，例如 USD 5047 表示 50.47 美元。不要跨币种直接相加，也不要把累计收入当作当日到账额。

TapTap 每次查询一个指标。支持 `pv` 商店页浏览、`position` 推荐位曝光、`launcher_button` 启动按钮、`mini_device` 小游戏设备、`mini_ret` 留存、`mini_conversion` 转化、`mini_duration` 时长。具体可用性取决于账号权限和游戏类型。

## 官方文档

[butler 上传行为](https://itch.io/docs/butler/pushing.html) · [itch.io 接口](https://itch.io/docs/api/serverside) · [itch.io 创作说明](https://itch.io/docs/creators/quality-guidelines) · [TapTap H5 上传](https://developer.taptap.cn/v3/cli/en/command-reference/) · [TapTap 数据指标](https://developer.taptap.cn/v3/cli/skills/taptap-dashboard-stats/)
