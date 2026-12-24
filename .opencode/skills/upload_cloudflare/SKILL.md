---
name: upload_cloudflare
description: 将项目 ZIP 私有归档到发条 Studio 的 Cloudflare R2，查看存储占用、校验版本或打开中台。适用于用户要求上传项目到发条中台，不用于公开发布网站。
---

使用 Windows PowerShell 调用本目录 upload.ps1。凭据由当前 Windows 用户的 DPAPI 保护，不打印密码或读取 Cloudflare 令牌。

```powershell
$tool = 'D:\skills\.opencode\skills\upload_cloudflare\upload.ps1'
& $tool status
& $tool upload '项目名称' '1.0.0' 'D:\build\game.zip'
& $tool verify '项目名称' '1.0.0' 'D:\build\game.zip'
```

仅在用户授权上传时执行 upload。用实际项目名、版本和已检查的 ZIP 替换示例，单包最多 50 MiB，上传前用 status 核对 remainingBytes。中台按私有桶 10 GB 限制上传，warning 表示已用至少 80%。D1 只保存业务记录与预留信息。确认不含密钥、个人材料或私有配置。按名称匹配项目，缺少时新建，同版本停止。上传将更新当前版本并回读比对 SHA-256。报告项目、版本、验证结果和需要登录的下载地址。若状态写入失败，记录包 ID，先检查中台再处理可能未关联的包，不自动重试。命令行上传后刷新已打开的中台。

用户需要网页登录时双击 open.cmd，用户名 desk，密码会复制到剪贴板。凭据不存在时需由部署者配置，勿将凭据提交仓库。

