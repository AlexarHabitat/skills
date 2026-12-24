const extraLinks={"4399":[["规范","https://www.4399.com/zishen/"]],"TapTap 小游戏 · H5":[["变现","https://developer.taptap.cn/minigameapidoc/quick-start/monetization/IAA-game/"],["流量","https://developer.taptap.cn/minigameapidoc/quick-start/guide/operation-guide/organic-growth/"],["备案","https://developer.taptap.cn/minigameapidoc/quick-start/guide/pre-filing/"],["CLI","https://developer.taptap.cn/minigameapidoc/dev/engine/cli-guide/package-upload/"],["H5","https://developer.taptap.cn/minigameapidoc/dev/engine/h5-adaptation/"]],"B站 Toy":[["FAQ","https://www.bilibili.com/opus/1241171666570051585"],["推流","https://www.bilibili.com/toy/intro?act=s16"]],"小红书小工具":[["环境","https://miniapp-sandbox.xiaohongshu.com/minitool/guide/docs/container-runtime"],["协议","https://agree.xiaohongshu.com/h5/terms/ZXXY20260630004/-1"],["赞赏","https://miniapp-sandbox.xiaohongshu.com/minitool/guide/docs/platform-api-reward"]],"抖音互动空间":[["活动","https://forum.trae.cn/t/topic/611218"]],"快手 Yoola":[["文档","https://p4-ad.adbkwai.com/kcdn/cdn-kcdn113239/Yoola/doc/doc-standalone.html"]],"Yandex Games":[["新品","https://yandex.com/dev/games/doc/en/concepts/ranking-and-featuring"],["广告结算","https://yandex.com/support/partner/en/payments/"],["重复规则","https://yandex.com/dev/games/doc/zh/requirements/3/6"]],"CrazyGames":[["测试","https://docs.crazygames.com/"],["结算","https://docs.crazygames.com/payouts/"],["合同","https://files.crazygames.com/documents/developer_terms_20250818.pdf"]],"Kongregate":[["计划","https://blog.kongregate.com/hc/en-us/articles/44770578988429-2026-Welcome-Back-Revenue-Share-Program"],["结算","https://blog.kongregate.com/hc/en-us/articles/44203946902285-PAYMENT-How-and-when-are-developers-paid"]],"Poki":[["合同类型","https://developers.poki.com/guide/revenue-deal-types"],["分成","https://developers.poki.com/guide/working-with-poki"]],"itch.io":[["收款","https://itch.io/docs/creators/html5"],["上传","https://itch.io/docs/butler/"]],"Playgama":[["MCP","https://wiki.playgama.com/playgama/mcp.md"],["分成","https://wiki.playgama.com/playgama/faq/payments-and-statistics"],["覆盖","https://wiki.playgama.com/playgama"],["排除渠道","https://wiki.playgama.com/playgama/submitting-a-game"]],"GameDistribution":[["合同","https://static.gamedistribution.com/terms/developer.html"],["支付","https://gamedistribution.com/developers/faq/general-questions/when-will-i-get-paid/"]],"GamePix":[["FAQ","https://partners.gamepix.com/faq"]],"GameMonetize":[["FAQ","https://gamemonetize.com/faq"]],"GameFlare":[["合作","https://distribution.gameflare.com/developers/"]],"GamePush":[["分成","https://docs.gamepush.com/docs/distribution/"],["送审","https://gamepush.com/en/news/new-limits-for-game-distribution-submissions/"]],"YouTube Playables":[["准入","https://developers.google.com/youtube/gaming/playables/developer_portal"],["分成","https://developers.google.com/youtube/gaming/playables/support/monetization_faq?hl=en"]],"Reddit Devvit":[["计划","https://support.reddithelp.com/hc/en-us/articles/50860336905108-Reddit-Developer-Funds-H2-2026-Terms"],["地区","https://support.reddithelp.com/hc/en-us/articles/37760672112660-Earning-money-on-Reddit"]],"Newgrounds":[["奖金","https://www.newgrounds.com/bbs/topic/1565237"],["AI 规范","https://www.newgrounds.com/wiki/help-information/terms-of-use/game-guidelines"]],"TikTok Minis":[["迁移","https://developers.tiktok.com/docs/zh-Hans/migrate-from-html-to-native-runtime"]]}
const library=[
['tap','TapTap 小游戏 · H5','小游戏','激励广告','认证个人开发者，H5 可通过 CLI 上传。备案时需选择测试包，关注首发推荐。','https://developer.taptap.cn/console','https://developer.taptap.cn/minigameapidoc/quick-start/guide/registration-login/','#05afa9','Tap'],
['wx','微信小游戏','小游戏','广告 / 内购待核','用小游戏主体注册并建 AppID，确认类目、资质和流量主条件。需专用工程。','https://mp.weixin.qq.com/','https://mp.weixin.qq.com/','#1cb77b','微'],
['dy','抖音小游戏','小游戏','广告 / 内购待核','完成主体认证。无版号新游戏先通过基本信息和测试版本审核，再跟进平台申报。','https://developer.open-douyin.com/console','https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/guide/minigame/register','#161821','♪'],
['ks','快手小游戏','小游戏','广告 / 发行合作','先复核可用主体类型。游戏详情内发起 ICP 核准。与 Yoola 分开管理。','https://open.kuaishou.com/','https://open.kuaishou.com/miniGameDocs/operation/specification/ICP-Guidelines.html','#ff631f','快'],
['hw','华为快游戏','小游戏','广告 / 游戏联运','确认主体准入与快游戏运行时适配，按接入商分别核准。','https://developer.huawei.com/consumer/cn/','https://developer.huawei.com/consumer/cn/doc/games-guides/games-quickgame-faq-recordal-0000002425133922/','#c9374f','华'],
['itch','itch.io','海外直发','赞赏 / 销售','创建项目页，HTML5 包需包含 index.html。按实际用途披露 AI 材料。','https://itch.io/dashboard','https://itch.io/register','#f55b60','it'],
['crazy','CrazyGames','海外直发','广告分成','先做基础测试，确认完整发行与 SDK 要求后再估算收入。','https://developer.crazygames.com/','https://developer.crazygames.com/','#6246d5','C'],
['yandex','Yandex Games','海外直发','广告 / 内购','控制台创建草稿，接 SDK、上传 ZIP、送审。复核收款地区。','https://games.yandex.com/console/','https://yandex.com/dev/games/doc/en/console/manage-account','#e84434','Ya'],
['poki','Poki','海外直发','授权 / 分成','先提交试玩，核对网页独家范围与期限后决定是否跨平台。','https://app.poki.dev/signin/','https://developers.poki.com/guide/share','#087ab7','P'],
['playgama','Playgama','聚合分发','广告 / 分成','Bridge SDK、QA、审核。个人开户需核对收款地区，排除已直发站点。','https://developer.playgama.com/','https://playgama.com/developers/','#6438d1','Pg'],
['gd','GameDistribution','聚合分发','广告分成','申请合作、接入 SDK、上传并等待 QA。核对下游覆盖和付款条件。','https://gamedistribution.com/dev-panel/','https://gamedistribution.com/developers/partnership/','#307bef','GD'],
['gm','GameMonetize','聚合分发','广告分成','注册开发者后在 My games 内上传并验证 SDK。','https://gamemonetize.com/account/login.php','https://gamemonetize.com/account/register.php','#119c87','GM'],
['toy','B站 Toy','内容与流量','视频引流','申请发布权限，独立统计视频收益和游戏点击。注意发布时同步动态的设置。','https://www.bilibili.com/toy/publish','https://www.bilibili.com/toy/intro','#e8679a','B'],
['space','抖音互动空间','内容与流量','活动曝光','核对活动期限、挂载、视频与话题要求，单独记录获得的曝光。','https://forum.trae.cn/t/topic/611218','','#191b2c','♪'],
['xhs','小红书小工具','内容与流量','赞赏 / 引流','核对小工具容器与赞赏开通条件。','https://miniapp-sandbox.xiaohongshu.com/minitool/guide/docs/container-runtime','','#ef334f','红'],
['yoola','快手 Yoola','内容与流量','激励广告','检查运行时和包体限制，确认投稿入口是否仍开放。','','','#f77d36','Y'],
['4399','4399','小游戏','合作分成','咨询 H5 合作与材料代交方式，先确认备案和联运条款。','https://www.4399.com/zishen/','','#629d12','43'],
['gp','GamePix','聚合分发','广告分成','确认接入、分成和最低付款门槛。','https://partners.gamepix.com/','','#3e58ec','GP'],
['flare','GameFlare','聚合分发','合作分成','区分自站和下游收益。','https://distribution.gameflare.com/developers/','','#de7235','GF'],
['push','GamePush','聚合分发','代理发行','关注同时送审数、个人分成和回款条件。','https://gamepush.com/','','#3355bb','GP'],
['kong','Kongregate','海外直发','激励计划','核实新作招募和当期活动条件。','https://www.kongregate.com/','','#bb3856','K'],
['yt','YouTube Playables','条件准入','邀请 / 分成','先检查开发者门户准入与地区条件。','https://developers.google.com/youtube/gaming/playables/developer_portal','','#e53a42','YT'],
['devvit','Reddit Devvit','条件准入','开发者激励','需适配 Devvit，确认活动时间、结算地区及资格。','https://developers.reddit.com/','','#ff5425','R'],
['ng','Newgrounds','条件准入','社区 / 赛事','先核对 AI 使用规则。提示生成的游戏不建议投递，缩略图须符合要求。','https://www.newgrounds.com/projects','https://www.newgrounds.com/passport/signup','#ce8e12','NG'],
['tiktok','TikTok Minis','条件准入','地区合作','核实邀请资格和最新运行时要求。','https://developers.tiktok.com/','','#182236','T'],
['x','X','内容与流量','社区引流','按帖子区分引流来源，记录外链点击。','https://x.com/','','#20222d','X'],
['reddit','Reddit','内容与流量','社区引流','核对社区发帖规则，使用独立推广链接。','https://www.reddit.com/','','#ee542f','R']
].map(([id,name,group,money,hint,consoleUrl,reg,color,short])=>({id,name,group,money,hint,consoleUrl:consoleUrl||extraLinks[name]?.[0]?.[1]||'',reg,short,color,links:extraLinks[name]||[],mini:group==='小游戏'}))
const ideas=[
['满杯出发','经典机制','45 秒内送达一杯饮料。近路快但颠簸，点按调整车身姿态减少泼洒。',8],
['再等一单','新游观察','在订单即将超时时，选择现在出发还是等一单顺路订单。',6],
['只许挖三勺','热点改编','三勺完成随机配方，挖开的空位由上层食材填补。',2],
['沙发怎么上楼','经典机制','轮流拖动沙发两端，在转角处切换领路人，避免卡住。',6]
]
const platforms=()=>[...library,...S.custom]
const chan=id=>platforms().find(p=>p.id===id)
const project=id=>S.projects.find(p=>p.id===id)
const account=id=>S.accounts[id]||{}
const panel=id=>account(id).consoleUrl||chan(id)?.consoleUrl
const keyOf=(p,c)=>p+'@'+c
const regKey=(p,c)=>p+'@'+c
const types=['经典机制','新游观察','热点改编','原创玩法','工具','其他']
const stages=['构思中','制作中','测试中','待发行','运营中','已归档']
const statuses=['准备中','已上传测试包','备案测试提审','待正式提审','正式审核中','已上线','需修改','已下架']
const papers=['未开始','准备材料','已提交','已受理','待核验','需补正','已通过','未通过']
const checks=['注册','实名认证','收款设置','变现开通']
const empty=()=>({schema:1,projects:[],custom:[],accounts:{},papers:{},releases:[],metrics:[],signals:[],watch:[],log:[],rate:50})
const day=(ago=0)=>new Date(Date.now()+288e5-ago*864e5).toISOString().slice(0,10)
const demoData=()=>{
 let a=empty()
 a.projects=ideas.map(([name,type,brief,budget],i)=>({id:'p'+i,name,type,brief,budget,stage:['运营中','运营中','运营中','测试中'][i],art:i,engine:['Three.js','Cocos Creator','Canvas','Web'][i],version:['1.3.2','1.1.0','1.0.4','0.8.1'][i],hours:[8,6,2,3][i],cost:[68,56,28,12][i],created:day(44-i),updated:day(i)}))
 a.accounts=Object.fromEntries(['tap','itch','crazy','wx','dy','playgama','toy'].map(c=>[c,{status:['已完成','已完成',c==='dy'?'进行中':'已完成','待确认'],alias:'个人开发者'}]))
 for(let [i,c] of [[0,'tap'],[0,'itch'],[0,'playgama'],[1,'crazy'],[1,'itch'],[2,'toy'],[2,'itch'],[0,'wx'],[1,'dy'],[3,'tap']]){
 const pid='p'+i,on=!['wx','dy'].includes(c)&&i!==3
 a.releases.push({pid,c,state:on?'已上线':c==='wx'?'待正式提审':'准备中',version:a.projects[i].version,date:day(on?32:1),checked:on})
 if(['tap','wx','dy'].includes(c)){
 a.papers[pid+'@soft']={state:i===3?'需补正':'已通过',due:i===3?day(-1):'',note:i===3?'补充操作说明书截图':''}
 a.papers[pid+'@'+c]={state:c==='wx'?'待核验':on?'已通过':'准备材料',due:c==='wx'?day():'',icp:'未开始'}
 }
 }
 let v=[15,20,18,29,23,34,32,45,43,51,39,36,42,35,55,62,56,43,49,48,65,71,52,56,69,64,81,72,83,95]
 for(let i=0;i<60;i++)a.releases.slice(0,7).forEach(({pid,c},j)=>{
 const n=Math.round((v[(59-i)%30]+10*Math.sin((i+2*j)*.65))*(8-j)*(i<30?1.55:1.17)),clicks=n*3,plays=Math.round(n*(1.4+j*.09)),done=Math.round(plays*.72),again=Math.round(done*(.32+j*.03)),revenue=c==='toy'?null:Math.round((plays*(.82+.12*j))*2.6)/100
 a.metrics.push({pid,c,date:day(i),clicks,plays,done,again,views:clicks*11,revenue,paid:i>17?revenue:null,source:'示例'})
 })
 a.signals=[['Steam','新发布的路线规划游戏里，玩家如何权衡速度和收益？','新游观察'],['Reddit','单手操作的街机原型，如何让失误原因一目了然？','经典机制'],['X','收集适合用三次操作完成挑战的饮品话题','热点改编']].map(([source,title,type],i)=>({id:'s'+i,source,title,type,date:day(i),kind:'选题',note:'示例选题笔记'}))
 return a
}
