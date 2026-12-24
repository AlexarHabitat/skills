const processList=['确定核心玩法和目标玩家','制作可重复游玩的原型','真机、触控与低帧率测试','核实 AI 素材来源及使用范围','接统计、存档与广告接口','准备图标、截图和商店介绍','构建并验证发行包']
const progress=p=>Math.round((p.steps||[]).length/processList.length*100)
function projects(){
 let a=S.projects.filter(p=>F.stage==='全部'||p.stage===F.stage)
 return '<div class="between">'+tabs('stage',['全部',...stages],F.stage)+sub(a.length+' 个项目')+'</div><div class="cards">'+a.map(p=>{
 let n=progress(p)
 return `<section class="box card"><header>${pcell(p)}${tag(p.stage)}</header><p>${esc(p.brief||'暂无说明')}</p><div class="between"><small>制作清单 · ${n}%</small><small>${esc(p.engine)}</small></div><div class="meter"><i style="width:${n}%"></i></div><div class="between">${sub(fmt(p.hours,1)+' h / '+p.budget+' h · '+(p.files?.length||0)+' 个版本包')}${slim('detail:'+p.id,'管理')}</div></section>`
 }).join('')+'</div>'+(!a.length?blank('此阶段还没有项目',primary('edit','创建项目')):'')
}
function ideaBox(){dialog('从选题模板创建',ideas.map(([name,type,brief,budget],i)=>`<button class="line" data-do="idea:${i}" type="button">${cover({art:i})}<span class="grow"><b>${name}</b>${sub(brief)}</span>${tag(budget+' h')}</button>`).join(''))}
function editProject(pid='',index,signal){
 let old=project(pid),a=ideas[index]||[],p=old||{name:a[0]||signal?.title,type:a[1]||signal?.type,brief:a[2]||signal?.note,budget:a[3]||6,engine:'Three.js',version:'0.1.0',art:index??4,link:signal?.url}
 dialog(old?'编辑项目':'新建项目',(demo?tip('当前在演示区，刷新将丢弃修改。'+slim('switch','进入我的工作区')):'')+'<div class="fields">'+field('name','项目名称',p.name,'text','required maxlength="100"','full')+field('type','选题来源',p.type,types)+field('stage','项目阶段',p.stage,stages)+field('engine','技术栈',p.engine,'text','required')+field('version','当前版本',p.version,'text','required')+field('brief','玩法、目标与验收标准',p.brief,'area','placeholder="例如，45 秒内将饮料送达，剩余量决定得分"','full')+field('link','选题来源链接',p.link,'url','','full')+num('budget','预算工时',p.budget)+num('hours','已投入工时',p.hours||0)+num('cost','现金支出（元）',p.cost||0)+field('due','下一节点',p.due,'date')+'</div>',async f=>{
 const name=f.name.trim();if(!name||S.projects.some(x=>x.id!==pid&&x.name===name))throw Error('项目名不能为空或重复')
 const x={...p,...f,name,id:pid||id(),budget:+f.budget,hours:+f.hours,cost:+f.cost,created:p.created||day(),updated:day()}
 await change(old?'项目已更新':'项目已建立',s=>{s.projects=s.projects.filter(y=>y.id!==pid);s.projects.unshift(x);if(signal){const t=s.signals.find(y=>y.id===signal.id);if(t)t.pid=x.id}},'项目制作');detail(x.id)
 },old?'保存':'创建项目')
}
function brief(p){
 let chans=S.releases.filter(r=>r.pid===p.id).map(r=>chan(r.c).name+' · '+r.version)
 return ['# '+p.name+' · 制作任务书','','技术栈 '+p.engine+'，版本 '+p.version+'。预计人工 '+p.budget+' 小时，已投入 '+p.hours+' 小时。','来源方向 '+p.type+'。'+(p.link||''),'',p.brief||'先确认核心玩法和目标用户。','','## 目标平台',...chans.map(x=>'- '+x),...(!chans.length?['- 先做可本地运行的 Web 原型']:[]),'','## 交付验收',...processList.map((v,i)=>'- ['+(p.steps?.includes(i)?'x':' ')+'] '+v),'','将平台 SDK、存档、广告和统计适配独立封装。区分点击、有效开局、首局完成、第二局启动。确认素材授权、AI 披露与渠道独家条款。','交付完整源码、重现步骤、测试结果与版本包。不得写入个人证件、账号或密钥。未经确认不要提交到外部平台。'].join('\n')
}
function detail(pid){let p=project(pid),rows=S.metrics.filter(r=>r.pid===pid),rev=sum(rows,'revenue'),cost=p.cost+p.hours*S.rate
 dialog(p.name,group(tag(p.stage),tag(p.type),slim('edit:'+pid,'编辑项目','edit'),link(p.link,'选题来源'))+
 '<p>'+esc(p.brief)+'</p>'+tip('累计成本 '+yuan(cost)+'（'+p.hours+' 小时 × '+S.rate+' 元 + '+yuan(p.cost)+'）　应计净收益 '+yuan(rev==null?null:rev-cost)+'　已到账 '+yuan(sum(rows,'paid')))+
 '<h3>制作清单</h3><div class="todoGrid">'+processList.map((v,i)=>check('p'+i,v,p.steps?.includes(i))).join('')+'</div>'+group(btn('brief:'+pid,'下载 AI 任务书','file'),btn('upload:'+pid,'归档版本包','upload'))+
 (p.files||[]).map(f=>'<div class="line">'+esc(f.name)+' · '+esc(f.version)+' · '+fmt(f.size/1024/1024,2)+' MB '+slim('file:'+f.id,'下载')+'</div>').join('')+
 '<h3>平台进度</h3>'+S.releases.filter(r=>r.pid===pid).map(r=>'<div class="line">'+named(r.c)+tag(r.state)+slim('release:'+keyOf(pid,r.c),'管理')+'</div>').join('')+group(btn('paper:'+pid+'@soft','办理软著','shield'),btn('release:'+pid,'安排发布','send')),
 f=>change('制作清单已保存',s=>{let item=s.projects.find(x=>x.id===pid);item.steps=processList.flatMap((_,i)=>f['p'+i]?[i]:[]);item.updated=day()}),'保存清单',true)
}
function blobStore(key,obj){
 return new Promise((ok,fail)=>{let r=indexedDB.open('desk-packages',1);r.onupgradeneeded=()=>r.result.createObjectStore('packages');r.onerror=()=>fail(Error('本地文件存储不可用'));r.onsuccess=()=>{const db=r.result,t=db.transaction('packages',obj?'readwrite':'readonly'),s=t.objectStore('packages'),q=obj?s.put(obj,key):s.get(key);t.oncomplete=()=>{ok(q.result);db.close()};t.onabort=()=>fail(Error('存储失败，请检查可用磁盘空间'))}})
}
function upload(pid){
 let p=project(pid);dialog('归档版本包',tip('仅保存到本工作区，尚未向渠道投稿。请先移除私钥与个人材料。支持 ZIP，单包上限 50 MiB。')+field('version','版本号',p.version,'text','required')+field('zip','项目 ZIP','','file','accept=".zip" required'),async f=>{
 if(demo)throw Error('请切换到我的工作区再保存真实包体')
 let b=f.zip;if(!b.size||b.size>52428800||!b.name.toLowerCase().endsWith('.zip'))throw Error('请选择 50 MiB 内的 ZIP')
 let bytes=await b.arrayBuffer(),m=new Uint8Array(bytes)
 if(m[0]!==80||m[1]!==75||m[2]!==3||m[3]!==4)throw Error('未找到 ZIP 文件头')
 let sha256=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('')
 const key=id();if(fileMode)await blobStore(key,b);else await api('file/'+key,{method:'PUT',body:b})
 await change('已归档 '+f.version,s=>{let t=s.projects.find(x=>x.id===pid);(t.files??=[]).unshift({id:key,version:f.version,name:b.name,size:b.size,date:day(),sha256});t.version=f.version});detail(pid)
 },'保存版本包')
}
async function getPack(key){
 let f=S.projects.flatMap(p=>p.files||[]).find(f=>f.id===key);if(!f||!/^[-a-f\d]{36}$/.test(key))throw Error('无效文件标识')
 let b;if(fileMode)b=await blobStore(key);else{let res=await fetch('/api/file/'+key,{headers:{'X-Desk':'1'}});if(res.ok)b=await res.blob()}
 if(!b||b.size!==f.size)throw Error('原始包不在此工作区，请从原设备重新归档')
 download(f.name,b)
}
function needProject(){dialog('请先新建项目',group(primary('edit','新建项目'),btn('ideas','使用模板')))}
function needRelease(){dialog('请先关联项目和平台',tip('每份日报归属一个项目和一个平台。关联后即可导入或录入数据。')+primary('release','安排发布'))}
const legal={
 soft:['软件著作权登记','https://www.ccopyright.com.cn/','https://www.ncac.gov.cn/xxfb/flfg/bmgz/202410/t20241015_869486.html','通常准备申请表、证明文件、源程序和一种文档。一般交存为各前后连续 30 页，不足 60 页交全部。受理之日起 60 日内审查。'],
 tap:['小游戏前置备案','https://developer.taptap.cn/console','https://developer.taptap.cn/minigameapidoc/quick-start/guide/pre-filing/','商店 / 小游戏管理 / 小游戏资质。选择测试包、填写核准资料、电子核验、提交审核。该平台将小游戏备案与 ICP 核准合并。'],
 dy:['小游戏备案与 ICP','https://developer.open-douyin.com/console','https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/guide/minigame/game-filing-application-works','无版号新作先通过基本信息和测试版本审核，平台自动申报小游戏备案，再跟进 ICP。已有版号获免重复申报时，核实后将游戏备案记为已通过并备注依据。'],
 wx:['微信小游戏备案','https://mp.weixin.qq.com/','https://beian.miit.gov.cn/','先注册并创建 AppID。按微信公众平台当期清单，逐项核对小游戏资质与 ICP，均完成后记录为已通过。']
}
const materialSoft=['登记申请表','源程序鉴别材料','使用说明文档','申请人身份证明','权属及授权材料']
const materialGame=['主体认证与 AppID','测试包及内容说明','著作权及授权核对','负责人核验','隐私与内容自查','ICP 核准确认']
function filings(){
 let records=[]
 S.projects.forEach(p=>{let k=p.id+'@soft';records.push([k,p,'soft',S.papers[k]||{}])
 for(let c of platforms().filter(c=>c.mini)){let k=keyOf(p.id,c.id);if(S.papers[k]||S.releases.some(r=>r.pid===p.id&&r.c===c.id))records.push([k,p,c.id,S.papers[k]||{}])}})
 let list=records.filter(([k,p,c])=>(!F.project||p.id===F.project)&&(F.filters==='全部'||(F.filters==='软著登记')===(c==='soft')))
 return '<div class="between">'+tabs('filters',['全部','软著登记','渠道备案'],F.filters)+pick('project',[['','全部项目'],...pidList()],F.project)+'</div>'+block('办理进度',group(link(legal.soft[1],'版权保护中心'),link('https://beian.miit.gov.cn/','备案查询')),list.length?table(['项目','办理事项','当前进度','已备材料','办理费','下次跟进',''],list.map(([k,p,c,f])=>tr(pcell(p),c==='soft'?'软件著作权登记':named(c),tag(f.state)+(c==='dy'?sub('ICP · '+(f.icp||'未开始')):''),(f.items?.length||0)+' / '+(c==='soft'?5:6),yuan(f.fee),esc(f.due||'—'),slim('paper:'+k,'办理'))).join('')):blank('没有对应的办理事项',primary('paper','新增事项')))+tip('项目共用软著记录，备案按平台分开。测试上传和备案测试可先行。正式提审与上线需软著、对应渠道备案通过，并核对主体及其他适用资质。软著与备案无法替代版号审批。费用需计入项目现金支出，此处仅作明细。')
}
function paper(key=''){
 if(!S.projects.length)return needProject()
 let [pid,c]=key.split('@')
 if(!c){dialog('新增办理事项',field('pid','选择项目',pid||F.project,pidList())+field('c','办理事项','soft',[['soft','软件著作权登记'],...platforms().filter(c=>c.mini).map(c=>[c.id,c.name+' · 备案'])]),f=>paper(keyOf(f.pid,f.c)),'下一步');return}
 let f=S.papers[key]||{},a=legal[c]||[chan(c)?.name+' · 备案',panel(c),'https://beian.miit.gov.cn/','在对应平台发起申请，按平台当前材料及审核要求核实后更新。'],m=c==='soft'?materialSoft:materialGame
 dialog(a[0]+' · '+project(pid).name,tip(esc(a[3]))+group(link(a[1],'官方办理入口'),link(a[2],'要求与查询'),c==='dy'?link('https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/guide/minigame/icp/icp-filings','ICP 指引'):'' )+
 '<div class="todoGrid">'+m.map((t,i)=>check('m'+i,t,f.items?.includes(i))).join('')+'</div><div class="fields">'+field('state',c==='dy'?'小游戏备案进度':'办理进度',f.state,papers)+(c==='dy'?field('icp','ICP 进度',f.icp,papers):'')+field('code','申请号 / 登记号',f.code)+field('version','对应版本',f.version||project(pid).version)+num('fee','办理费（元）',f.fee)+field('start','提交日期',f.start,'date')+field('due','下次跟进日期',f.due,'date')+field('note','补正要求与核对依据（不含个人证件）',f.note,'area','','full')+'</div>'+sub('仅记录实际办理结果。不会代替你提交申请或完成实名。'),form=>change('办理进度已保存',s=>{let x={...form,fee:form.fee===''?null:+form.fee,items:m.flatMap((_,i)=>form['m'+i]?[i]:[]),updated:day()};s.papers[key]=x
 if(c!=='soft'&&!s.releases.some(r=>r.pid===pid&&r.c===c))s.releases.push({pid,c,state:'准备中',version:project(pid).version,date:day()})
 }),'更新进度',true)
}
function releases(){
 let a=S.releases.filter(r=>(!F.project||r.pid===F.project)&&(!F.platform||r.c===F.platform)&&(F.status==='全部'||r.state===F.status))
 return '<div class="between">'+barFilters()+pick('status',['全部',...statuses],F.status)+'</div>'+block('发布记录',slim('guide','上传说明','file'),a.length?table(['项目','平台','发行版本','状态','正式发布检查',''],a.map(r=>{
 let b=stageBlocks(r),k=keyOf(r.pid,r.c)
 return tr(pcell(project(r.pid)),named(r.c),'v'+esc(r.version),tag(r.state)+sub(r.date),b.length?tag(b[0],'orange'):tag(chan(r.c).mini?'已满足内部条件':'按平台要求核对','green'),group(slim('next:'+r.c+':'+releaseTask(r).key,'下一步'),slim('release:'+k,'管理'),link(panel(r.c),'平台入口')))}).join('')):blank('还没有匹配的发布记录',primary('release','添加渠道')))+tip('各渠道独立跟踪版本、AppID、审核和上线地址。这里记录官方回执，不会自动公开投稿。聚合分发请在代理后台排除重复直发站点。')
}
function release(key=''){
 if(!S.projects.length)return needProject()
 const [pid,c]=key.split('@')
 if(!c){dialog('安排发布',field('pid','项目',pid||F.project,pidList())+field('c','目标平台',F.platform,platformList())+tip('可先建立测试计划。已关联的平台将打开原记录。'),f=>release(keyOf(f.pid,f.c)),'继续');return}
 const p=project(pid),ch=chan(c),r=S.releases.find(r=>r.pid===pid&&r.c===c)||{pid,c,version:p.version},b=stageBlocks(r),ac=account(c)
 dialog(p.name+' · '+ch.name,group(link(panel(c),'平台入口'),slim('account:'+c,'注册与验证'),slim('upload:'+pid,'归档包体'),r.state?slim('manifest:'+key,'导出发布单'):'' )+
 tip(esc(ch.hint)+(b.length?'<br><b>正式发布待完成　'+esc(b.join('、'))+'</b>':''))+(ch.mini?group(slim('paper:'+pid+'@soft','项目软著'),slim('paper:'+key,'办理本平台备案')):'')+
 '<div class="fields">'+field('state','平台实际状态',r.state,statuses)+field('version','发行版本',r.version,'text','required')+field('appId','平台 AppID',r.appId)+field('devId','开发者 ID',r.devId||ac.devId)+(c==='itch'?field('target','itch 目标（账号/项目:html5）',r.target,'text','','full'):'')+
 field('pack','关联版本包',r.pack,[['','尚未选择'],...(p.files||[]).map(f=>[f.id,f.version+' · '+f.name])],'','full')+field('url','上线链接',r.url,'url','','full')+field('due','下次跟进',r.due,'date')+field('date','状态日期',r.date||day(),'date','required')+field('note','审核反馈与发布备注',r.note,'area','','full')+'</div>'+check('exclusive','本项目受此渠道独家约束',r.exclusive)+(ch.mini?check('checked','已核对主体、版号、变现及其他适用资质',r.checked):'')+sub('此操作只更新内部记录。独家冲突按项目级提示，请核实具体覆盖范围。'),f=>{
 let x={...f,pid,c,checked:!!f.checked,exclusive:!!f.exclusive},reasons=stageBlocks(x)
 if(['已上线','正式审核中'].includes(f.state)&&reasons.length)throw Error(reasons.join('、'))
 if(f.pack&&p.files.find(a=>a.id===f.pack)?.version!==f.version)throw Error('归档包与发行版本不匹配')
 return change('已更新发布记录',s=>{s.releases=s.releases.filter(t=>t.pid!==pid||t.c!==c);s.releases.unshift(x)},page==='下一步'?'':'发布中心')
 },'保存记录',true)
}
function manifest(key){const r=S.releases.find(t=>keyOf(t.pid,t.c)===key),p=project(r.pid),f=p.files?.find(x=>x.id===r.pack)
 if(!f)throw Error('先归档并关联一个版本包，保存后再导出')
 download('release.json',JSON.stringify({platform:r.c,project:p.name,appId:r.appId,devId:r.devId,target:r.target,version:r.version,filename:f.name,sha256:f.sha256},null,2),'application/json')
}
function guide(){dialog('渠道上传说明',tip('在项目详情归档 ZIP，在发布记录关联版本并保存。重新打开记录，导出 release.json。')+'<h3>TapTap H5 / itch.io</h3><p>使用完整包中的本地工具和官方 CLI。先在本机预演，核对包名、哈希与目标。详见 BRIDGE.md。</p><pre>node bridge.mjs plan release.json\nnode bridge.mjs upload release.json game.zip</pre><p>预演不会上传。授权并显式添加 --send 后可上传开发版本或隐藏草稿，正式提审、公开与结算仍在平台侧确认。</p><h3>其他渠道</h3><p>通过官方入口或 IDE 上传，保存审核进度和上线链接。平台不支持通用网页包时，先构建对应小游戏工程。</p>')}

