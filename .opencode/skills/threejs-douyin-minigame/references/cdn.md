# 通过共享 CDN 服务发布抖音资源

## 构建和拆包

从一张首屏图和一个带纹理的模型追踪逻辑名 → 清单 → 暂存文件 → 对象路径 → 公网 URL → 下载缓存 → 解码。H5 使用独立配置和 web 目录。主包保留启动代码、平台层、加载界面及其依赖。其他本地代码或静态资源按需放分包，加载完成后再引用。大模型、图片、声音和数据可走 CDN。

按当前后台和 IDE 规则分别核算主包、各分包和本地总包，另报首局下载量。历史工程的 4 MB 主包与 20 MB 本地总包是当时的预算，不能互换或直接当成当前额度。检查最终包内文件类型和漏打资源，超限时按大小排查重复素材、调试文件、内嵌数据和意外打入的远程目录。

从 package.json 拆出仅构建的命令，例如需要时先 build:wasm 再 build:douyin。检查构建钩子，避免触发旧 OSS 上传脚本。统一通过本机 cdn-upload 服务上传，凭据由服务管理。不要读取密钥或会话文件，也不要因服务离线改用项目私有上传器。

## 两种项目的迁移区别

- files[逻辑名] 含 path、hash、size 时，path 才是要上传的相对路径。多个逻辑名可能共用同一个对象。旧上传脚本可能自动递增版本并改写包内 assets/remote-manifest.json。共享服务不会做这两步，先确定新版本和预期地址，验证后更新实际被读取的清单及项目配置。
- files[相对路径] 含 sha256、size 时，键就是对象路径。检查构建器是否向 game.js 内联 baseUrl 和文件表。历史地址可能为 项目/版本，服务地址包含 项目/douyin/版本。验证后修正生成器的地址拼接及 objectRoot，重新生成包。仅修改外部清单不能修复内联旧地址。重新构建后对比文件集合和摘要，防止远程资源漂移。

## 离线预检

在项目目录使用 PowerShell。以下变量替换为真实值，$skill 是本技能绝对目录，$manifest 为清单，$stage 为本批资源根目录。$publicDir 使用暂存目录外的新路径。

```powershell
$cdn = 'D:\skills\cdn-service\client.cjs'
$publicDir = Join-Path $env:TEMP ("dy-public-" + [guid]::NewGuid())
python "$skill/scripts/check_remote.py" "$manifest" "$stage" --export "$publicDir"
if ($LASTEXITCODE -ne 0) { throw '资源预检失败，停止使用本次导出目录' }
$targetArgs = @($projectKey, 'douyin', $version, $publicDir)
node $cdn plan @targetArgs
```

脚本使用 Python 3.11+。省略 --export 时只读。校验非空 douyin/remote 清单、HTTPS 地址、版本字段、文件大小及 SHA-256 前缀（10 至 64 位小写十六进制），有汇总时核对汇总。退出 1 表示条目失败，2 表示参数、清单或导出异常。其他清单格式先确认构建器的算法与路径映射。

服务会递归上传整个源目录。检查导出内容确实可公开，仅包含清单指向的对象。旧暂存目录可能多出 remote-manifest.json 或调试文件。无清单时单独生成已核对的公开资源目录。禁止直接选择项目根目录。

plan 离线运行。核对 files 和 bytes 对应脚本的 objects 和 object_bytes，按唯一对象统计。核对 baseUrl 和 firstUrl 的项目、平台、版本及目录层级。服务路径为 res/down/public/项目/douyin/版本/相对路径。项目标识优先取现有配置或 CDN 地址，勿从游戏显示名猜测。plan 不检查远端冲突。

## 授权上传与失败处理

仅在用户已授权公开上传该批内容时执行。先运行 node $cdn status，确认服务为 shared-cdn。若未启动，按本机 cdn-upload 技能提示双击桌面 CDN-Upload.bat 并保留窗口。没有客户端时报告缺失依赖，保留构建和离线校验结果。

```powershell
node $cdn upload @targetArgs
if ($LASTEXITCODE -ne 0) { throw '停止上传，核对已完成数量和失败路径' }
node $cdn verify @targetArgs
if ($LASTEXITCODE -ne 0) { throw '保留旧版本引用，检查远端对象' }
```

409 表示已存在，禁止覆盖。并发失败时已成功对象仍保留。记录完成数量和失败路径，先查明哪些对象缺失，勿盲目重跑整批。补单文件时用同一项目、平台和版本，把源改成单文件，追加使用正斜杠的原相对路径，重新 plan 后再补传，最后 verify 整批。内容不一致或无法确认旧对象时使用获准的新版本。

## 公网和运行时验证

1. verify 检查 OSS 对象存在及大小。用服务返回的 baseUrl 真实 GET 首屏依赖、模型及子贴图，查状态码、重定向、文件头、长度及摘要，排除返回 HTML 的 200 和边缘旧缓存。Web 跨域另查 CORS。按[抖音网络请求说明](https://developer.open-douyin.com/docs/resource/zh-cn/mini-game/develop/guide/basic-function/network)核对 request、downloadFile、socket 合法域名。
2. 校验成功后更新引用并复查最终包。包内走文件系统，远程按需用 tt.request 或 tt.downloadFile。检查 statusCode，下载后验证内容再写入缓存索引。键用内容摘要或版本加路径。合并并发请求，缓存损坏只清对应条目。
3. 测试冷启动、再次启动、断网恢复和变更资源后的缓存命中。保存包、清单、版本、对象前缀的对应关系。回滚时恢复配套旧包或旧配置并重建，验证旧资源仍可取。
