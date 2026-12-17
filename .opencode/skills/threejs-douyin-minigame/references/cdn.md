# 通过共享 CDN 服务发布抖音资源

## 构建和拆包

从一张首屏图和一个带纹理的模型追踪逻辑名 → 清单 → 暂存文件 → 对象路径 → 公网 URL → 下载缓存 → 解码。H5 使用独立配置和 web 目录。主包保留启动代码、平台层、加载界面及其依赖。其他本地代码或静态资源按需放分包，加载完成后再引用。大模型、图片、声音和数据可走 CDN。

按本技能的交付要求同时检查主包 ≤ 4 MB 和本地总包 ≤ 20 MB。总包已包含主包。即使未配置分包或后台显示其他额度，也沿用这两个上限。CDN 下载量另计。平台区分不同配置，见[抖音代码包说明](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/guide/basic-function/subpackages/introduction)。

对干净的小游戏产物运行 `python "$skill/scripts/check_package.py" "$buildRoot"`。按 1 MB = 1,048,576 字节估算，输出各包字节数和主包前五大文件。退出 1 表示超限，2 表示配置或目录异常。仅排除根目录 .dy-game-cache，未模拟 IDE 的忽略规则、转译和压缩，提包前复核 IDE 包分析。检查最终包中模型、纹理和 WASM 是否实际存在，对照[可上传文件类型](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/guide/dev-guide/bytedance-mini-game)逐个排查被过滤的扩展名。

### 分包时最容易漏的三件事

1. 以 game.json 的 subPackages 为准。root 可指定含 game.js 的目录或单个 JS 文件。只生成 chunks 或建立名为 subpackages 的目录，未声明的内容仍计入主包。检查 bundler 的静态 import 和公共依赖是否把大块代码又拉回入口。
2. [tt.loadSubpackage](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/api/javascript-api/foundation/subpackages/tt-loadsubpackage) 会自动执行入口。让入口注册模块，在 success 后使用，避免再次执行初始化。合并同一分包的并发请求，显示进度，失败后允许重试。按[分包引用规则](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/guide/basic-function/subpackages/basic)，兄弟分包不能直接依赖彼此的代码或资源。共享逻辑可由主包注入，注意 Three 和解码器是否被重复打包。
3. 主包超限而总包未超时，延后非首屏功能和本地解码器。总包也超限时，仅挪进分包不会降低合计值。用哈希查重复文件，剔除调试产物和未用解码路径，再外置静态素材。

### 远程包只放静态资源

沿构建清单和运行时消费方式双向检查。模型、图片、音频和纯数据可远程化。JS、动态 import 代码块、Worker、WASM、Basis/Draco/Meshopt 解码代码、着色器源码和带脚本的页面均留在本地或在构建期消除。禁止改后缀、压缩、塞进 JSON 或从下载内容动态执行。检查 loader 默认的转码器路径是否仍指向外网。历史项目中曾有带内联脚本的片头 HTML 混入素材目录，可将片头逻辑打进本地包并单独导出图片和声音。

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

校验器在导出前拦截常见代码扩展名、WASM 文件头、部分活动标记和待拆检的压缩包。它无法证明任意二进制、文本或嵌套数据不含代码。继续核对生成来源和加载调用点，发现问题时修正构建规则、重建并复查，不能只删清单条目。服务递归上传整个源目录，仅交付已核对的公开资源目录。无清单时也要逐项执行相同审查。禁止直接选择项目根目录。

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
