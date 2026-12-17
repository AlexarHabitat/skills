# 按启动阶段适配

## 入口与画布

先核对 lockfile 和打包结果中的 THREE.REVISION，核心、addons 和适配层应使用兼容版本。用实际游戏画布验证 webgl2 能否创建、最小 shader 能否编译并出图。自 [Three.js r163](https://github.com/mrdoob/three.js/wiki/Migration-Guide/1b3d50022d43b551125fc7f0afb4899a6d8dc8bb) 起，WebGLRenderer 已移除 WebGL 1 支持。仅将 context 改成 webgl 无法降级。遇到不支持的设备，明确最低要求或单独验证兼容渲染路径。采用 [platformize 适配器](https://github.com/deepkolos/platformize/tree/main/packages/platformize-three) 时，逐项验证小游戏端 loader、Worker 和文件接口，不能从小程序示例推断小游戏可用。

1. 先从原版记录一条可重复的路径，如启动、进关、移动、存档、重进。抽离资源、输入、时钟、存储和音频边界，保留玩法与渲染主体。浏览器用独立配置，避免虚拟手柄常驻 connected 导致键鼠被禁用。
2. 在依赖执行前安装平台层。ESM 静态 import 会先执行依赖，检查最终 bundle 顺序。需要时用独立 bootstrap 加载本地模块。若全局属性只读或跨模块取值不一致，改调用点或构建期注入局部 helper。按首条异常补 TextDecoder、TextEncoder、atob、Intl 具体方法。模块顶层初始化也要测。
3. 找出 adapter 是否已持有主画布。[tt.createCanvas](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/api/javascript-api/drawing/picture/tt-create-canvas) 首次调用创建上屏画布。复用它创建 WebGLRenderer，核对当前 Three 版本要求的 WebGL 上下文。加载页和游戏共享 renderer，2D HUD 用离屏画布转纹理。主画布先取 2D 会阻断 WebGL。
4. 先测纯色清屏、简单几何，再接场景和 HUD。清屏可见但 UI 全空时检查正交相机、深度和三角形绕序。临时 DoubleSide 验证背面剔除，修复索引后复测。自定义几何 position 补齐 xyz，避免包围球 NaN。原生 GL 可用时避免给每个调用套 Proxy。
5. 用实时窗口宽高计算逻辑尺寸，旋转后重算相机投影、安全区、HUD 和触摸映射。renderer.setPixelRatio(dpr) 后 setSize 传逻辑尺寸，避免重复乘 DPR。用真机帧耗时和内存选择上限。

## 模型加载成功却没有贴图

- KTX2 和 Draco 同时使用时分别测几何解码和纹理转码。按实际 renderer 调用 [KTX2Loader.detectSupport](https://threejs.org/docs/pages/KTX2Loader.html)，再通过 GLTFLoader.setKTX2Loader 绑定。为同一渲染环境复用一个加载器，按内存控制 Worker 并发，全部任务结束且不再复用后才 dispose。参考[多实例导致的性能警告](https://discourse.threejs.org/t/dispose-of-the-ktx-loader-with-r3f-when-asset-is-laoded/74689)。若初始化报动态执行受限，检查锁定版本的 [Basis 转码胶水代码](https://github.com/mrdoob/three.js/issues/34389)，优先验证本地兼容构建或离线转码。
- 从一个失败材质反查 GLB images、bufferView、纹理扩展和实际字节头。若内嵌图片依赖 Blob URL 而目标环境不支持，构建期提取并改写引用，保留色彩空间和采样设置。子资源也要经过 LoadingManager 或自定义 loader 的路径映射，检查相对目录、大小写和哈希文件名。
- KTX2 魔数以 AB 4B 54 58 20 开头。即使扩展名是 png，也需正确转码或配置可用的 KTX2 解码链。检查 KHR_texture_basisu 指向、解码器路径及真实可加载的回退图。记录请求数、完成数、失败数、超时和上屏材质。曾有 89 个报错归零但 Worker 回包仍为零的情况。
- 对 Worker 做最小 ping/pong，再测真实解码任务及 transferable。若无回包，先看包内脚本路径、事件包装和二进制传递，再考虑构建期转码或分帧主线程计算。预解 Draco 后重新统计网格体积。可重复生成的世界可按种子、尺寸、生成器版本预烘焙，验证命中和未命中路径。
- WASM 按目标基础库和项目加载器验证包内路径、压缩格式、实例化与首个导出调用。音频在交互后验证播放，切后台时暂停，恢复时防止重复启动帧循环。rAF 不推进先测回调计数，定时器降级要保证单一时钟。

## 能看见但不能玩

按触摸事件、坐标换算、UI 命中、游戏状态门控、帧末清零的顺序查。监听 tt.onTouchStart/Move/End/Cancel，按 identifier 分离多指。UI 和命中共用布局变换，处理留黑与安全区。依赖 document 事件的 FairyGUI Stage 需要桥接输入，避免同时触发手写热区。摇杆数值正确仍不动时检查教程、模态层、暂停及 update 分支。

联网项目分别记录匹配 HTTP、socket open、加入确认和首个同步状态。SDK 传入的协议可能在 options.protocols 内。发送 TypedArray 视图时按 byteOffset 和 byteLength 截取有效字节，避免连底层缓冲区一起发出。曾有 socket 已连接但单字节 ACK 错误导致房间一直等待的案例。

性能回归在相同关卡与镜头下比较帧耗时、JS 时间、draw calls、三角面和纹理内存。先分别关闭后处理、远景、粒子做对照，再决定 LOD、合批或 DPR 调整。菜单帧率不能代表游玩阶段。

## 首局正常，换关后黑图或闪退

1. 按解码后的像素估算峰值。2048² RGBA8 约 16 MiB，完整 mip 链约 21.3 MiB，另计解码副本、深度缓冲、MSAA 和后处理目标。下载文件小不代表显存低。按设备能力选择 ASTC、ETC2 或低分辨率回退，参照[抖音内存优化](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/guide/performance-optimization-both/performance-optimization/runtime-performance/optimize-game-memory)。
2. 重复进入、退出同一关卡，预热后在相同位置采样 renderer.info.memory、待解码数和系统内存。看计数是否持续增长，计数不能直接当字节数。移出 scene 后分别释放不再共享的 geometry、material、texture 和 render target。ImageBitmap 在确定无需继续上传、共享或恢复后才 close。参考[Three.js 资源释放说明](https://threejs.org/manual/pages/how-to-dispose-of-objects.html)。
3. 若只在部分 iOS 设备出现黑贴图，用同一资产分别降低并发、减小分辨率、切换图片解码路径以定位问题。[论坛案例](https://discourse.threejs.org/t/textures-in-gltf-sometimes-display-black-but-only-on-ios/30520/29)来自 Safari，需在抖音真机复现后再决定是否回退。支持 [tt.onMemoryWarning](https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/develop/api/javascript-api/foundation/performance/tt-on-memory-warning) 时暂停预加载，回收闲置缓存和离屏目标。回到前台重置帧时间基准，检查触点是否残留、音频和渲染循环是否重复恢复。
