// The lists describe what to have at hand. Only the channel can attest acceptance.
const directions={
 tap:['注册 TapTap 开发者','用可用的 TapTap 账号进入开发者中心，注册后确认能进入厂商后台。认证开发者是下一项。','TapTap 登录账号','可验证的手机和邮箱','拟用的中文厂商名'],
 wx:['注册微信小游戏','在微信公众平台注册小程序并核对小游戏类目。先确认所选主体能使用目标能力。','可接收激活邮件的邮箱','管理员微信与手机号','拟用名称和主体类型'],
 dy:['开通抖音开放平台账号','注册或登录开放平台，进入控制台核对开发者主体和小游戏创建入口。','未绑定的手机号、邮箱或抖音号（三选一）','管理员联系方式','主体类型和游戏类目'],
 ks:['先确认企业入驻资格','快手小游戏公开规范要求企业主体。若只有个人身份，先核对准入条件，仍不符合时可先换个平台，留待复查。','企业主体资格','营业执照与统一社会信用代码','管理员和企业授权信息'],
 hw:['确认华为快游戏资格','进入华为开发者联盟，先确认所选地区和主体能申请的游戏服务。','华为账号及验证手机','开发者主体与注册地区','拟接入的快游戏类型'],
 '4399':['咨询 H5 发行合作','先确认合作方式、可接受的主体以及由谁提交备案。','作品介绍及试玩链接','开发者联系方式','版权说明与备案进度'],
 itch:['创建 itch.io 创作者账号','完成注册并验证邮箱，打开 Dashboard 确认可以创建项目。','用户名及公开主页名','可验证邮箱'],
 crazy:['进入开发者门户','注册后查看提交权限，区分测试发行与可变现的正式发行。','开发者联系邮箱','开发者或工作室名称','作品链接或可玩原型'],
 poki:['提交试玩申请','打开分享游戏入口，按表单提供可玩的作品。收到门户访问权限后再更新结果。','免登录试玩或实机视频','团队、引擎与玩法介绍','已发行平台清单与作品权属','游戏截图 3 张（每张不超过 5 MiB）'],
 yandex:['创建 Yandex Games 开发者资料','登录控制台建立开发者资料。另行确认广告合作和付款地区。','Yandex ID','公开开发者名称','联系邮箱与所在地区'],
 playgama:['申请 Playgama 开发者权限','确认个人主体所在地区可合作，核对账号能否进入开发者后台。','开发者名称及联系邮箱','所在国家或地区与主体类型','作品或开发者主页'],
 gd:['申请发行合作','核对 GameDistribution 合作方式及授权范围，申请开发者后台。','个人或公司资料','联系邮箱与作品 URL','可分发地区和排除站点'],
 gm:['开通开发者账户','注册后在 My games 查看上传权限。','开发者名称与邮箱','所在地区','可用的 HTML5 作品资料'],
 gp:['申请合作伙伴账号','查看 GamePix 合作入口，先确认收款地区和分发条件。','开发者主页','联系邮箱','HTML5 试玩与授权范围'],
 flare:['联系发行合作方','确认自有站点与下游站点的收益划分。','联系资料','作品演示','可授权站点清单'],
 push:['开通 GamePush 项目','确认账号身份、可用分发站和审核队列条件。','登录邮箱','项目名称及类型','候选站点与已签独家协议'],
 toy:['申请 B 站 Toy 发布权限','登录 B 站后检查 Toy 入口能否发布，未开通按官方说明申请。Toy 按引流管理。','B 站账号与 UID','创作方向和可演示作品','发布权限申请入口'],
 space:['确认互动活动入口','检查活动是否仍在征集、是否有限定创作工具或挂载方式。','抖音账号','活动页面与截止时间','作品玩法短视频草稿'],
 xhs:['申请小工具权限','核对小工具与小游戏的适用范围，再申请创作权限。','小红书账号','小工具用途与目标人群','内容演示与联系方式'],
 yoola:['确认 Yoola 投稿资格','核对当期开放入口、运行时限制和稿件要求。','快手账号','创作者资料','运行环境与作品示例'],
 kong:['确认开发者计划资格','登录社区并核对当前的作品提交和收益计划。','账号及联系邮箱','可玩作品和来源说明','开发者激励计划适用条件'],
 yt:['核对 Playables 邀请','先确认频道和开发者门户权限，普通频道权限不代表获得游戏发行资格。','YouTube 频道及管理员账号','邀请或开放资格说明','试玩链接与开发者资料'],
 devvit:['开通 Reddit 开发者权限','确认 Devvit 权限、目标社区和激励计划适用地区。','Reddit 开发者账号','测试社区及管理权限','拟发布应用说明'],
 ng:['核对 AI 内容准入','先按官方规范核实 AI 使用范围。作品不符合要求时请暂缓该渠道。','Newgrounds 账号','原创与 AI 使用说明','素材许可和缩略图来源'],
 tiktok:['确认 TikTok Minis 准入','确认地区、合作资格与当前运行环境。','开发者账号','目标地区与邀请资料','运行时适配计划'],
 x:['准备 X 推广账号','核实可正常登录和发布，另行确认推广链接规则。','登录账号与验证方式','公开头像与简介','作品主页或宣传链接'],
 reddit:['准备 Reddit 推广账号','检查目标社区规则、链接限制和发帖资格。','有效 Reddit 账号','目标社区清单','作品链接和披露说明']
}
const howtoLinks={
 tap:['https://developer.taptap.cn/minigameapidoc/quick-start/guide/registration-login/','https://developer.taptap.cn/minigameapidoc/quick-start/monetization/IAA-game/'],
 ks:['https://open.kuaishou.com/miniGameDocs/operation/specification/qualifications.html'],
 dy:['https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/guide/minigame/register','https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/operation1/norms/credential-norms-for-mini-game'],
 itch:['https://itch.io/docs/creators/html5','https://itch.io/docs/creators/payments'],
 crazy:['https://docs.crazygames.com/requirements/intro/','https://docs.crazygames.com/payouts/'],
 poki:['https://developers.poki.com/guide/share','https://developers.poki.com/guide/revenue-deal-types'],
 yandex:['https://yandex.com/dev/games/doc/en/console/manage-account','https://yandex.com/support/partner/en/payments/'],
 playgama:['https://wiki.playgama.com/playgama/quick-start','https://wiki.playgama.com/playgama/faq/payments-and-statistics']
}
const launchNeeds={
 tap:['实际发行的 H5 ZIP 或对应引擎包','游戏图标、操作说明与截图','SDK 自测结果及版本号'],
 wx:['小游戏工程与正确的 AppID','开发者工具预览及真机测试记录','类目、隐私与功能说明'],
 dy:['已审核的游戏基本信息','开发者工具上传的测试版本','测试路径及平台要求的资质说明'],
 toy:['包含 index.html 的作品包','封面、图标与玩法简介','关联视频或动态草稿'],
 itch:['含 index.html 的网页 ZIP','封面、截图与浏览器运行设置','AI 使用披露和素材授权说明'],
 crazy:['可玩的网页构建物','封面素材和操作说明','对应发行阶段的 SDK 验收结果'],
 poki:['试玩链接或构建包','SDK 集成与测试结果','已确认的授权范围及期限'],
 playgama:['游戏包与 Bridge 接入记录','多语言描述及宣传图','排除的直发站点清单'],
 yandex:['游戏 ZIP 与 SDK 接入记录','游戏说明、截图与图标','本地化与内容分级信息']
}
const nextLabels=['注册入驻','主体认证','收款设置','变现开通']
const acctStates=['未开始','进行中','已提交','待确认','需补充','已完成','不适用']
const financialFirst=new Set(['tap','crazy','yandex'])
function prepFor(c,n){
 const p=chan(c),a=account(c),cn=p.group==='小游戏',corporate=a.subject==='企业'||a.subject==='个体工商户'||c==='ks'
 let data
 if(n===0)data=directions[c]||['申请平台账号',p.hint||'打开官方入驻入口，确认所选主体符合要求。','登录邮箱或手机号','开发者资料与主体类型','代表作品或主页（按需）']
 if(n===1){
 data=corporate?['核验开发者主体','在官方页面选择实际经营主体，按当期要求核验管理员与授权关系。','营业执照与主体全称','统一社会信用代码','管理员联系方式及身份证明','负责人授权文件（如要求）']:
 cn?['完成个人开发者认证','在官方后台确认个人主体是否可用。按页面提示完成本人核验，无法使用个人主体时先核对准入。','有效身份证明','本人姓名、手机号和邮箱','管理员账号或扫码设备']:
 ['确认身份验证要求','在平台确认是否需要独立身份核验。若由支付服务商在收款时一并完成，可将本项记为不适用。','账号实名或商户验证入口','主体所在国家或地区','与注册主体一致的身份证明（按需）']
 if(c==='tap'&&!corporate)data=['认证个人开发者','进入开发者中心，选择个人开发者认证。姓名与证件保持一致，扫描件上的关键信息应清晰可读。','中文厂商名称','本人真实姓名及常用地址','有效身份证正反面扫描件','可验证手机号和邮箱','紧急联系人信息（按页面要求）']
 if(c==='dy'&&!corporate)data=['完成个人主体认证','在控制台按实际证件信息填写，按提示由本人核验。确认能创建目标类目的小游戏。','有效身份证正反面照片（每面不超过 5 MB）','姓名、证件号码、有效期与所在地区','本人实名手机号和同名银行账户']
 if(c==='wx'&&!corporate)data=['确认小游戏管理员与主体','在公众平台核对个人主体、管理员信息和可用的验证方式。以当前后台为准。','主体证件信息','管理员微信与可验证手机号','注册邮箱与扫码设备']
 }
 if(n===2){
 data=cn?['设置收款账户','进入财务或结算页面，核对收款主体和已认证主体的关系。只在官方页面填写完整账号。',corporate?'主体对公账户信息':'与主体匹配的收款人姓名','开户行及银行账号','平台支持的结算方式及地区']:
 ['核对并绑定收款方式','先核对所在地、币种与付款服务商，再在财务后台设置。不要把税号或账号写在普通备注中。','受益人名称、国家或地区','可用的收款渠道及币种','收款账户资料','税务声明或居住证明（按需）']
 if(c==='itch')data=['选择 itch.io 收款模式','网页项目先核对是否接受赞赏。免费展示无需先绑定收款。使用平台代收时按要求完成税务访谈。','销售或赞赏计划','可用的支付服务商账户','平台代收所需税务访谈资料（按模式）']
 if(c==='crazy')data=['设置 Tipalti 收款','提交游戏前先完成 Account / Billing。暂不绑定付款方式时核实能否选 Hold payments。','付款服务邀请或后台权限','受益人资料及付款地区','当地支持的收款信息与税务资料']
 if(c==='yandex'&&!corporate)data=['申请 YAN 个人合作与结算','投稿前核对合作协议状态。个人走广告网络合作入口，实际文件和结算币种以所在地区为准。','收款人拉丁字母姓名和地址','居住证明（按地区要求）','银行名称、账号、SWIFT 与币种','已确认的 YAN 合作协议']
 if(c==='poki')data=['补充发行后的结算资料','作品发布后进入 Team settings / Billing，按约定选择收款方式。','团队结算权限','受益人名称和地址','电汇或 PayPal 收款资料']
 if(c==='tap')data=['完善财务收款信息','进入 TapTap 开发者中心的财务设置，按认证主体核对收款信息。','收款账户名称','开户行信息','银行账号']
 }
 if(n===3){
 data=['核对变现资格',p.money+'。在平台核对作品条件、可用地区和协议，看到开通结果后再更新。','授权或合作条款','作品 ID 与审核记录','分成方式、结算周期和最低付款额']
 if(cn)data=['申请小游戏变现','先核对广告或内购业务准入，广告与内购条件分别确认。未取得资格时登记复查日期。','小游戏 AppID 与审核记录','平台要求的运营指标或授权材料','广告位及 SDK 测试记录（按业务）','结算主体与协议']
 if(c==='tap')data=['申请激励视频广告','在对应游戏的小游戏广告入口申请激励视频。按要求联调、自测并核对审核结果。','已认证的开发者账号','已完善的财务收款信息','游戏与广告位信息','激励视频接入及测试结果']
 if(c==='crazy')data=['确认完整发行资格','先核实作品是否进入 Full Launch。基础测试流量不要当作可结算收益。','游戏审核反馈','Full Launch 资格','完整 SDK 与广告联调记录']
 if(c==='poki')data=['核实合作与独家范围','先阅读合作条款，再决定其他网页渠道能否同时发行。','平台合作意向或协议','授权地域、期限与独家范围','已直发与代发的站点清单']
 if(c==='playgama')data=['核实分发与分成范围','核对地区和个人收款资格，检查聚合分发和自行直发是否冲突。','开发者合作条款','已签约与需排除的站点','Bridge 联调或 QA 结果']
 if(c==='itch')data=['确认定价与支持选项','检查项目页的价格、赞赏选项及实际可用的收款入口。仅免费展示时可选不适用。','项目页面','价格或赞赏策略','支付设置及页面预览']
 }
 const [title,how,...materials]=data
 const preferred={dy:['','https://developer.open-douyin.com/docs/resource/zh-CN/developer/join/join-into-developer-platform/','https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/guide/business-guide/revenue/introduction/douyin-games-guide'],poki:['','','https://developers.poki.com/guide/payouts-billing'],ks:['','https://open.kuaishou.com/platformDocs/newGuide/entry.html','https://open.kuaishou.com/miniGameDocs/operation/pay/introduction']}[c]?.[n]
 const ref=preferred||howtoLinks[c]?.[n>=2?1:0]||p.links.find(([t])=>n>=2&&/分成|收款|结算|变现|支付/.test(t))?.[1]||p.reg||p.links[0]?.[1]||''
 const official=c==='yandex'&&n===2&&!corporate?'https://partner.yandex.com/':n===0&&['itch','poki','gm','ng','gd','toy'].includes(c)?p.reg:panel(c)||p.reg
 return {title,how,materials,ref,official}
}

