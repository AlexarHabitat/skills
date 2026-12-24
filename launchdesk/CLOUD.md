# 发条 Studio 云端版

在 launchdesk 下执行 node cloud/build.mjs 生成 dist/cloud.mjs。作为 ES module Worker 部署，启用 nodejs_compat，兼容日期 2025-09-01。新 D1 数据库执行 cloud/schema.sql，绑定 DB。设置高强度随机 Worker secret PASSWORD，用户名 desk。仅通过 HTTPS 使用。原本地版见 README.md。

GET /api/storage 和 GET /api/state 均要求 Basic 认证和 X-Desk: 1。统计本 D1 库占用、包数和原始 ZIP 字节数，包含尚未关联的包，不表示账户总配额。ZIP 和工作区分块以 Base64 存储，库占用会高于源文件。上传和写入项目记录分两步，冲突时保留已传包。远端检索所需第三方密钥需单独配置。

Windows 用户可用 Get-Credential -UserName desk -Message LaunchDesk | Export-Clixml "$env:LOCALAPPDATA/LaunchDesk.xml" 保存自己的登录凭据。工具见 ../.opencode/skills/upload_cloudflare。更换域名需同步修改脚本的 base。
