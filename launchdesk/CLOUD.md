# 发条 Studio 云端版

在 launchdesk 下执行 node cloud/build.mjs 生成 dist/cloud.mjs。作为 ES module Worker 部署，启用 nodejs_compat，兼容日期 2025-09-01。新 D1 数据库执行 cloud/schema.sql，绑定 DB。已有数据库仅执行 schema.sql 中新增的 CREATE TABLE IF NOT EXISTS r2_uploads 语句。创建专用私有 R2 Standard 桶 launchdesk-packages，绑定 PACKAGES，保持公开访问关闭。设置高强度随机 Worker secret PASSWORD，用户名 desk。仅通过 HTTPS 使用。原本地版见 README.md。

GET /api/storage 和 GET /api/state 均要求 Basic 认证和 X-Desk: 1。统计 D1 库占用和 R2 桶实时对象数及字节数，包含未关联包。旧 D1 包可继续下载。每次查询和上传会调用 R2 List。10 GB 为中台自设上限，8 GB 提醒，不代表账户月度剩余额度或费用保证。D1 表 r2_uploads 记录预留，若手动删包需核实对象和项目引用后同步清理预留。上传和写入项目记录分两步，冲突时保留已传包。远端检索所需第三方密钥需单独配置。

Windows 用户可用 Get-Credential -UserName desk -Message LaunchDesk | Export-Clixml "$env:LOCALAPPDATA/LaunchDesk.xml" 保存自己的登录凭据。工具见 ../.opencode/skills/upload_cloudflare。更换域名需同步修改脚本的 base。

