const sources=['新闻','英文新闻','Hacker News','itch.io','X','Reddit','Steam','Steam Demo','B站']
const dest=(s,q)=>{
 let x=encodeURIComponent(q)
 return {'新闻':'https://news.google.com/search?hl=zh-CN&gl=CN&ceid=CN:zh-Hans&q='+x,'英文新闻':'https://news.google.com/search?hl=en-US&gl=US&ceid=US:en&q='+x,'Hacker News':'https://hn.algolia.com/?sort=byDate&type=story&query='+x,'itch.io':'https://itch.io/search?q='+x,'X':'https://x.com/search?f=live&q='+x,'Reddit':'https://www.reddit.com/search/?sort=new&t=week&type=posts&q='+x,'Steam':'https://store.steampowered.com/search/?filter=recentnew&term='+x,'Steam Demo':'https://store.steampowered.com/search/?filter=recentnew&category1=10&term='+x,'B站':'https://search.bilibili.com/all?keyword='+x}[s]
}
let loading=false,searchId=0
const suggest=['小游戏 流量扶持','开发者激励 招募','HTML5 game developer program','indie games demo','小游戏 备案 新规']
function news(){
 let list=S.signals.filter(s=>F.sign==='全部'||s.kind===F.sign)
 return block('跨平台检索',group(slim('watchrun','检查关注项','sync'),slim('watch','管理关注词','star')),
 '<form id="lookup" class="lookup">'+pick('searchSource',sources,searchSource)+'<input name="query" aria-label="搜索关键词" maxlength="120" required value="'+esc(q)+'" placeholder="搜索新闻、游戏热点、扶持计划…"><button class="btn primary" '+(loading?'disabled':'')+'>'+icon('search')+(loading?'检索中…':'检索')+'</button></form>'+
 '<div class="tools suggestions">'+[...new Set([...S.watch,...suggest])].slice(0,9).map(t=>btn('q:'+encodeURIComponent(t),t,'','chip')).join('')+'</div><div class="tools">'+sources.map(s=>link(dest(s,q),s)).join('')+'</div>'+
 (searchStatus?tip(esc(searchStatus)):'')+results.map((r,i)=>'<div class="line"><span class="grow"><b>'+esc(r.title)+'</b>'+sub(r.source+' · '+(r.date||'日期未知'))+'</span>'+group(link(r.url,'原文'),slim('savehit:'+i,'收录','plus'))+'</div>').join('')+
 sub('站外链接使用上次提交的关键词。X、Reddit 可直接打开原站，服务端授权后可在此检索。itch.io 在最新公开条目中筛选。'))+
 block('情报收件箱',tabs('sign',['全部','选题','平台机会','政策变化'],F.sign),list.length?list.map(s=>
 '<div class="line intel"><span class="grow">'+group(tag(s.kind,'purple'),tag(s.source),s.due?tag('截止 '+s.due,'orange'):'')+'<h4>'+esc(s.title)+'</h4>'+sub(s.note||s.date)+'</span>'+group(link(s.url,'来源'),slim('signal:'+s.id,'编辑'),s.pid?btn('detail:'+s.pid,'查看项目'):s.kind==='选题'?btn('convert:'+s.id,'转项目','plus'):btn('convertc:'+s.id,'转平台','plus'))+'</div>'
 ).join(''):blank('收录公开链接，跟进活动或转为制作项目。',primary('signal','添加情报')))
}
async function lookup(text=q,src=searchSource){
 const job=++searchId;q=text.trim().slice(0,120);if(!q)throw Error('请输入关键词')
 searchSource=src;results=[];loading=false
 if(fileMode||['Steam','Steam Demo','B站'].includes(src)){searchStatus='请使用上方「'+src+'」原站链接查看结果，复制目标链接后添加情报。'+(fileMode?'启动完整服务可在站内查阅支持的数据源。':'');render();return}
 loading=true;searchStatus='正在检索 '+src+'…';render()
 try{let x=await api('search?'+new URLSearchParams({q,src}));if(job!==searchId)return;results=x.results;searchStatus=x.note||('本次返回 '+results.length+' 条。可打开原文核实发布日期。')}
 catch(e){if(job===searchId)searchStatus=e.message+'，可点击上方原站链接继续。'}
 finally{if(job===searchId){loading=false;if(page==='情报雷达')render()}}
}
function watch(){
 const selected=S.monitor||[]
 dialog('关注与监测',tip('在完整服务中，检查关注项会查询前 5 个关键词的新闻、比较最多 5 个公开页面。有变化时加入情报箱。不会调用付费 X 接口。')+field('words','新闻关键词，每行一个',S.watch.join('\n'),'area','rows="4" placeholder="小游戏创作激励"')+
 '<div class="fields">'+Array.from({length:5},(_,i)=>field('site'+i,'监测页面 '+(i+1),selected[i],[['','不监测'],...library.map(c=>[c.id,c.name])])).join('')+'</div>'+
 check('auto','在我的工作区保持打开时，每 2 小时检查一次',S.auto)+sub('开启后只有本页运行期间才会发出请求。新闻关键词会发送给 Google 新闻。'+(S.lastWatch?'上次执行 '+S.lastWatch:'')),
 f=>change('已保存监测设置',s=>{s.watch=[...new Set(f.words.split('\n').map(t=>t.trim().slice(0,120)).filter(Boolean))].slice(0,20);s.auto=!!f.auto;s.monitor=[...new Set(Array.from({length:5},(_,i)=>f['site'+i]).filter(Boolean))]}),'保存',true)
}
let watchBusy=false
async function watchBatch(auto=false){
 if(fileMode||demo){if(!auto)toast(fileMode?'请在完整服务中检查关注项':'请先进入我的工作区');return}
 if(watchBusy){if(!auto)toast('正在检查，请稍候');return}
 if(!S.watch.length&&!S.monitor?.length){if(!auto)watch();return}
 if(auto&&($('dialog').open||document.hidden||$('#lookup input:focus')||busy))return
 watchBusy=true;const origin=S
 if(!auto)toast('正在检查已配置的来源…')
 try{
 let tasks=[...S.watch.slice(0,5).map(q=>['','search?src='+encodeURIComponent('新闻')+'&q='+encodeURIComponent(q)]),...(S.monitor||[]).slice(0,5).map(c=>[c,'monitor?c='+encodeURIComponent(c)])]
 let items=await Promise.allSettled(tasks.map(async ([c,u])=>[c,await api(u)])),fail=items.filter(i=>i.status==='rejected').length
 if(S!==origin||demo||busy||(auto&&$('dialog').open))return
 let hits=[],checks=[],urls=new Set(S.signals.map(x=>x.url))
 for(let r of items){if(r.status!=='fulfilled')continue
 let [c,x]=r.value
 if(c){let prev=account(c).probe;checks.push([c,x])
 if(prev&&prev.hash!==x.hash)hits.push({id:id(),title:chan(c).name+' · 官方页面有变动',c,url:x.url,source:chan(c).name,date:day(),due:day(),kind:'政策变化',note:'请打开原文核对，可能只是页面更新。'})
 }else for(let hit of x.results.slice(0,3))if(!urls.has(hit.url)){urls.add(hit.url);hits.push({...hit,id:id(),kind:'选题',type:'热点改编',found:day()})}
 }
 let msg='新增 '+hits.length+' 条情报，检查 '+checks.length+' 个页面，失败 '+fail+' 项'
 await change(msg,s=>{s.signals.unshift(...hits);for(let [c,x] of checks)(s.accounts[c]??={}).probe=x;s.lastWatch=new Date().toLocaleString('zh-CN')+' · '+msg},'',false)
 }finally{watchBusy=false}
}
if(typeof window.setInterval==='function')window.setInterval(()=>{if(!demo&&S.auto&&!fileMode)watchBatch(true).catch(()=>{})},7200000)
function signalBox(key='',item=null){
 let old=S.signals.find(x=>x.id===key),a=old||item||{}
 dialog(old?'编辑情报':'收录情报','<div class="fields">'+field('title','标题 / 自己的选题笔记',a.title,'text','required maxlength="200"','full')+field('kind','用途',a.kind||(/扶持|招募|program/.test(q)?'平台机会':'选题'),['选题','平台机会','政策变化'])+field('source','信息来源',a.source||searchSource,'text','required')+field('url','原始链接',a.url,'url','','full')+field('type','选题方向',a.type||'热点改编',types)+field('due','截止 / 复查日期',a.due,'date')+field('date','原文日期',a.date||day(),'date')+field('c','关联平台',a.c,[['','暂不关联'],...platformList()])+field('note','要验证的玩法、主体要求、扶持条件、金额或审核时间',a.note,'area','','full')+'</div>'+check('done','已完成跟进',a.done),f=>{
 if(f.url&&(!safeUrl(f.url)||S.signals.some(t=>t.id!==key&&t.url===f.url)))throw Error('来源链接无效或已收录')
 return change('情报已保存',s=>{s.signals=s.signals.filter(t=>t.id!==key);s.signals.unshift({...a,...f,id:key||id(),done:!!f.done,found:a.found||day()})},'情报雷达')
 },'保存情报',true)
}
function scout(){
 dialog('发现平台与活动',tip('检索新渠道和扶持计划，或比对已登记平台的公开规则。变化仅表示可读内容发生变化，请以原文核实。')+
 group(...suggest.slice(0,3).map((t,i)=>btn('scoutq:'+i,t)))+
 field('channel','选择要检查的平台','tap',library.map(c=>[c.id,c.name]))+
 '<div id="monitor"></div>',async f=>{
 const c=f.channel
 if(fileMode)throw Error('请启动完整服务以监测官方页面')
 const out=await api('monitor?c='+encodeURIComponent(c)),prev=account(c).probe,changed=prev&&prev.hash!==out.hash
 await change('监测记录已保存',s=>{
 let a=s.accounts[c]??={};a.probe=out
 if(changed)s.signals.unshift({id:id(),title:chan(c).name+' · 公开页面内容变化',kind:'政策变化',type:'其他',source:chan(c).name,c,url:out.url,date:day(),due:day(),note:'上次检查 '+prev.date+'。请核实注册、审核、扶持或分成条件是否受影响。'})
 },'情报雷达');toast(!prev?'已建立页面基准':changed?'发现内容变化，已加入情报箱':'页面内容未变化')
 },'检查并记录')
 const a=$('dialog select');a.onchange=()=>{let p=account(a.value).probe,c=chan(a.value);$('#monitor').innerHTML=group(link(c.links[0]?.[1]||c.reg||c.consoleUrl,'核对来源'),sub(p?'最近检查 '+p.date:'未建立基准'))};a.onchange()
}
function settings(){
 return '<div class="twin">'+block('工作区与成本',btn('switch',demo?'进入我的工作区':'查看演示','sync'),tip(demo?'当前为虚构演示，刷新后重置。真实项目与演示相互隔离。':fileMode?'单文件版保存在当前浏览器。更换文件路径、清除站点数据前请导出。':'业务记录保存在当前服务。个人资料密文仅保留在当前浏览器。')+'<div class="line">人工时薪 <b>'+yuan(S.rate)+'</b>'+slim('rate','调整')+'</div>'+group(btn('export','导出业务 JSON','download'),btn('restore','导入业务 JSON','upload'))+sub('不含加密资料和版本包原件。版本包请在项目中另行下载。'))+
 block('数据源与权限','',group(tag(fileMode?'单文件版':'完整服务','purple'),slim('go:情报雷达','打开雷达'))+'<p>新闻、Hacker News 和 itch.io 支持服务端检索。X 与 Reddit 可用原站搜索，站内查询需单独的服务授权。</p>'+group(link('https://docs.x.com/x-api/posts/search/quickstart/recent-search','X 授权'),link('https://support.reddithelp.com/hc/en-us/articles/16160319875092-Reddit-Data-API-Wiki','Reddit 要求'),slim('guide','发行工具说明'))+sub('本地服务环境变量 X_BEARER_TOKEN、REDDIT_ACCESS_TOKEN、REDDIT_USER_AGENT。X 查询可能计费。'))+'</div>'+
 block('操作记录',sub('最近 150 次'),S.log.length?S.log.map(t=>'<div class="line"><b>'+esc(t.msg)+'</b>'+sub(new Date(t.at).toLocaleString('zh-CN'))+'</div>').join(''):blank('暂时没有操作记录'))
}
function restore(){
 if(demo)throw Error('先切换到我的工作区')
 dialog('导入业务备份',tip('仅导入本应用导出的可信备份。将替换当前业务记录，不影响独立资料库。请先导出当前数据。')+field('file','JSON 工作区','','file','accept=".json" required')+check('yes','已备份并同意替换'),async f=>{
 if(!f.yes)throw Error('请先确认已备份')
 if(f.file.size>8*1024*1024)throw Error('文件超过 8 MiB')
 let data=JSON.parse(await f.file.text(),(k,v)=>['__proto__','prototype','constructor'].includes(k)?undefined:v);validState(data)
 return change('已恢复业务记录',s=>Object.assign(s,{prep:{}},data),'总览')
 },'导入并替换')
}

