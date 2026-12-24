const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)]
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const safeUrl=s=>{try{let u=new URL(s);return /^https?:$/.test(u.protocol)&&!u.username&&!u.password?u.href:''}catch{return ''}}
const link=(url,title,cl='link')=>safeUrl(url)?`<a rel="noopener noreferrer" target="_blank" href="${esc(safeUrl(url))}" class="${cl}">${esc(title)}${icon('ext',14)}</a>`:''
const fmt=(n,d=0)=>n==null?'—':Number(n).toLocaleString('zh-CN',{minimumFractionDigits:d,maximumFractionDigits:d})
const yuan=n=>n==null?'—':'¥'+fmt(n,2)
const pct=(x,y)=>y&&x!=null?fmt(x/y*100,1)+'%':'—'
const id=()=>crypto.randomUUID()
const sum=(a,k)=>a.some(d=>d[k]!=null)?Math.round(a.reduce((s,d)=>s+(d[k]??0),0)*100)/100:null
function ratio(a,k,b){const rows=a.filter(r=>r[k]!=null&&r[b]!=null);return pct(sum(rows,k),sum(rows,b))}
const opts=(o,v)=>o.map(p=>{let [k,n]=Array.isArray(p)?p:[p,p];return `<option value="${esc(k)}" ${v===k?'selected':''}>${esc(n)}</option>`}).join('')
const field=(k,t,v='',type='text',attrs='',cl='')=>`<label class="field ${cl}"><span>${esc(t)}</span>${Array.isArray(type)?`<select name="${k}" ${attrs}>${opts(type,v)}</select>`:type==='area'?`<textarea name="${k}" ${attrs}>${esc(v)}</textarea>`:`<input autocomplete="off" type="${type}" name="${k}" value="${esc(v)}" ${attrs}>`}</label>`
const num=(k,t,v,integer=false)=>field(k,t,v,'number',integer?'min="0" step="1" max="10000000000"':'min="0" max="10000000000" step="0.01"')
const check=(name,label,yes=false)=>`<label class="check"><input name="${name}" type="checkbox" ${yes?'checked':''}> ${esc(label)}</label>`
const btn=(key,title,ico='',cl='btn',d='')=>`<button type="button" data-do="${esc(key)}" class="${cl}" ${d}>${ico?icon(ico):''}${esc(title)}</button>`
const primary=(k,t,i='plus')=>btn(k,t,i,'btn primary')
const slim=(k,t,i='')=>btn(k,t,i,'link')
const tag=(t,c='')=>`<span class="tag ${c||(/已通过|已完成|上线|运营中/.test(t)?'green':/退回|补正|未通过|逾期|需修改/.test(t)?'red':/审核|核验|待|进行中/.test(t)?'orange':/制作|测试|受理|提交/.test(t)?'purple':'')}">${esc(t||'未开始')}</span>`
const mark=c=>{let x=chan(c);return `<i class="brandmark" style="background:${/^#[a-f0-9]{6}$/i.test(x?.color)?x.color:'#596885'}">${esc(x?.short||'·')}</i>`}
const named=c=>`<div class="inline">${mark(c)}<b>${esc(chan(c)?.name)}</b></div>`
const block=(title,action,body,style='')=>`<section class="box ${style}"><header><h3>${esc(title)}</h3><div class="tools">${action||''}</div></header>${body}</section>`
const table=(heads,body)=>`<div class="scroll"><table><thead><tr>${heads.map(t=>'<th>'+esc(t)+'</th>').join('')}</tr></thead><tbody>${body}</tbody></table></div>`
const tr=(...cells)=>'<tr>'+cells.map(c=>'<td>'+c+'</td>').join('')+'</tr>'
const blank=(t,action='')=>`<div class="blank">${icon('inbox',30)}<span>${esc(t)}</span>${action}</div>`
const tip=t=>'<div class="tip">'+t+'</div>',sub=s=>'<div class="sub">'+esc(s)+'</div>'
const group=(...a)=>'<div class="tools">'+a.join('')+'</div>'
const pick=(k,items,v)=>`<select aria-label="${k}" data-pick="${k}">${opts(items,v)}</select>`
const tabs=(k,items,v)=>`<div class="tabs">${items.map(i=>btn('set:'+k+':'+i,i,'',i===v?'chosen':'plain')).join('')}</div>`
const pidList=()=>S.projects.map(p=>[p.id,p.name])
const platformList=()=>platforms().map(p=>[p.id,p.name])
let S=empty(),real=null,example=demoData(),demo=true,rev='',fileMode=location.protocol==='file:'||!!window.standalone,sessionOnly=false,online=false,busy=false
let page='总览',modalFn=null,closeFn=null,clock,results=[],q='小游戏 流量扶持',searchStatus='',searchSource='新闻',accountFocus=''
let F={range:'近 30 天',metric:'收益',cat:'全部',platform:'',project:'',filters:'全部',sign:'全部',keyword:'',task:'全部',rank:'按项目',stage:'全部',pdf:'',status:'全部',tag:'全部'}
function toast(t){let a=$('#toast');if($('dialog').open)$('dialog').append(a);else document.body.append(a);a.textContent=t;a.hidden=false;clearTimeout(clock);clock=setTimeout(()=>a.hidden=true,3800)}
function closeBox(){let a=$('dialog');if(a.open)a.close();if(a.contains($('#toast')))document.body.append($('#toast'));a.innerHTML='';modalFn=null;let fn=closeFn;closeFn=null;fn?.()}
function dialog(t,body,fn=null,submit='保存',wide=false){
 closeBox();const d=$('dialog');d.className=wide?'wide':''
 d.innerHTML=`<form autocomplete="off"><header><h2>${esc(t)}</h2>${btn('close','','x','round','aria-label="关闭"')}</header><div class="formbody">${body}</div>${fn?`<footer>${btn('close','取消')}<button type="submit" class="btn primary">${esc(submit)}</button></footer>`:''}</form>`
 modalFn=fn;d.showModal();d.querySelector('form').onsubmit=async e=>{e.preventDefault();if(!modalFn||busy)return;let b=e.submitter||d.querySelector('button[type=submit]');if(b)b.disabled=true;try{await modalFn(Object.fromEntries(new FormData(e.target)),e.target)}catch(e){toast(e.message)}finally{if(b)b.disabled=false}}
}
function download(file,content,type='text/plain'){const a=document.createElement('a');a.href=URL.createObjectURL(content instanceof Blob?content:new Blob([content],{type}));a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)}
async function copy(t){try{await navigator.clipboard.writeText(t);toast('已复制到剪贴板')}catch{toast('浏览器禁止复制，请手动选择文字')}}
const storage={get(k){try{return localStorage.getItem(k)}catch{return null}},set(k,v){localStorage.setItem(k,v);if(localStorage.getItem(k)!==v)throw Error('本机存储不可用')}}
async function api(path,opts={}){
 const r=await fetch('/api/'+path,{cache:'no-store',...opts,headers:{'X-Desk':'1',...opts.headers}});let j;try{j=await r.json()}catch{throw Error('服务未返回有效数据，请检查连接')}
 if(!r.ok)throw Error(j.error||'请求失败');return j
}
async function init(){
 try{
 if(fileMode){const obj=JSON.parse(storage.get('desk-v1')||'null');real=obj?.value||empty();rev=obj?.rev||'';try{storage.set('desk-probe','1')}catch{sessionOnly=true}}
 else{const obj=await api('state');real=obj.value||empty();rev=obj.rev;online=true}
 demo=!window.cfDesk&&!rev&&storage.get('desk-view')!=='real';S=demo?example:real;render()
 }catch(e){$('#app').innerHTML=blank('载入失败 · '+e.message,btn('reload','重新连接'))}
}
function validState(v){
 if(!v||v.schema!==1||!Array.isArray(v.projects)||!Array.isArray(v.custom)||!Array.isArray(v.metrics)||!Array.isArray(v.releases)||!Array.isArray(v.signals)||!Array.isArray(v.watch)||!Array.isArray(v.log)||!v.papers||!v.accounts)throw Error('工作区格式不正确')
 const okId=s=>typeof s==='string'&&/^[\w-]{1,80}$/.test(s)&&!(s in Object.prototype)
 const ids=new Set(v.projects.map(p=>p.id)),pl=new Set([...library,...v.custom].map(c=>c.id))
 if(ids.size!==v.projects.length||pl.size!==library.length+v.custom.length||[...ids,...pl,...v.signals.map(s=>s.id)].some(x=>!okId(x)))throw Error('项目或平台标识无效')
 if([...v.projects].some(p=>typeof p.name!=='string'||typeof p.hours!=='number'||typeof p.cost!=='number'||(p.files&&!Array.isArray(p.files)))||typeof v.rate!=='number'||!isFinite(v.rate))throw Error('项目字段格式不正确')
 for(const p of v.projects)for(const f of p.files||[])if(!/^[-a-f0-9]{36}$/.test(f.id))throw Error('版本标识无效')
 for(const k of Object.keys(v.papers)){const [pid,c,...rest]=k.split('@');if(!ids.has(pid)||(c!=='soft'&&!pl.has(c))||rest.length)throw Error('办理事项不匹配')}
 if(v.custom.some(c=>!Array.isArray(c.links)||typeof c.name!=='string'||c.mini!==(c.group==='小游戏')))throw Error('渠道资料无效')
 if(v.signals.some(s=>s.pid&&!ids.has(s.pid)))throw Error('情报关联无效')
 if(v.prep!==undefined&&(!v.prep||Array.isArray(v.prep)||typeof v.prep!=='object'||Object.values(v.prep).some(e=>!e||typeof e!=='object'||(e.list!==undefined&&(!Array.isArray(e.list)||e.list.some(x=>typeof x!=='string')))||(e.due&&!/^\d{4}-\d\d-\d\d$/.test(e.due)))))throw Error('材料准备进度无效')
 const delivery=new Set()
 for(const r of v.releases){const k=keyOf(r.pid,r.c);if(!ids.has(r.pid)||!pl.has(r.c)||delivery.has(k)||!statuses.includes(r.state))throw Error('发布记录不匹配');delivery.add(k)}
 let rows=new Set()
 for(const r of v.metrics){let k=keyOf(r.pid,r.c);if(!delivery.has(k)||rows.has(k+r.date))throw Error('日报缺少渠道或重复');validateRow(r);rows.add(k+r.date)}
}
async function change(msg,update,go='',exit=true){
 if(busy)throw Error('上一项正在保存');busy=true
 try{
 const next=structuredClone(S);update(next);validState(next);next.log.unshift({at:new Date().toISOString(),msg});next.log=next.log.slice(0,150)
 if(!demo){
 if(sessionOnly)throw Error('浏览器禁用持久化，请换用本地服务')
 if(fileMode){
 const v=JSON.parse(storage.get('desk-v1')||'null')
 if((v?.rev||'')!==rev)throw Error('其他窗口已修改工作区，请刷新')
 const key=id();storage.set('desk-v1',JSON.stringify({value:next,rev:key}));rev=key
 }else{const out=await api('state',{method:'PUT',body:JSON.stringify({value:next,rev})});rev=out.rev}
 real=next
 }else example=next
 S=next;if(exit)closeBox();if(go)navigate(go);else render();toast(msg+(demo?' · 演示修改仅本次有效':''))
 }finally{busy=false}
}
function navigate(n){if(n==='下一步'&&page!=='下一步'&&!focusedChannel){stepFilter='全部';stepGroup=''}if(n!=='身份与收款'&&vault)lockVault();closeBox();page=n;F.keyword='';F.cat='全部';F.platform='';F.project='';F.stage='全部';F.filters='全部';F.sign='全部';F.status='全部';F.tag='全部';document.body.classList.remove('navOpen');render();window.scrollTo(0,0)}
function flip(){if(busy)return;focusedChannel='';focusedStep='';stepFilter='全部';stepGroup='';lockVault();demo=!demo;S=demo?example:real;results=[];searchStatus='';accountFocus='';try{storage.set('desk-view',demo?'demo':'real')}catch{};navigate('总览');if(!demo)toast('已进入我的工作区，演示数据已隔离')}
function setFilter(k,v){F[k]=v;render()}
function stats(from,to,pi='',ci=''){return S.metrics.filter(r=>(!pi||r.pid===pi)&&(!ci||r.c===ci)&&r.date>=from&&r.date<=to)}
const days=()=>Number(F.range.match(/\d+/)?.[0]||30)
const visibleRows=(prev=false)=>stats(day((prev?2:1)*days()-1),day(prev?days():0),F.project,F.platform)
function stageBlocks(r,v=S){
 let reasons=[],p=keyOf(r.pid,r.c),c=[...library,...v.custom].find(x=>x.id===r.c),f=v.papers[p]||{}
 if(c?.mini){
 if(v.papers[regKey(r.pid,'soft')]?.state!=='已通过')reasons.push('软著未通过')
 if(f.state!=='已通过')reasons.push((r.c==='tap'?'前置核准':'备案')+'未通过')
 if(r.c==='dy'&&f.icp!=='已通过')reasons.push('ICP 未通过')
 if(!r.checked)reasons.push('待确认主体、版号等其他资质')
 }
 if(r.exclusive&&v.releases.some(t=>t.pid===r.pid&&r.c!==t.c&&['正式审核中','已上线'].includes(t.state)))reasons.push('存在其他已发行渠道，核对独家约定')
 if(v.releases.some(t=>t.pid===r.pid&&r.c!==t.c&&t.exclusive&&['正式审核中','已上线'].includes(t.state)))reasons.push('已有独家渠道')
 return reasons
}
function upcoming(){
 let tasks=[]
 for(const [k,f] of Object.entries(S.papers)){
 let [pid,c]=k.split('@');if(!project(pid)||(f.state==='已通过'&&(c!=='dy'||f.icp==='已通过')))continue
 if(['需补正','待核验','未通过'].includes(f.state)||f.due)tasks.push({t:(c==='soft'?'软著登记':chan(c)?.name+'备案')+' · '+f.state,d:project(pid).name,action:'paper:'+k,ico:c==='soft'?'file':'shield',due:f.due,hot:true})
 }
 for(const r of S.releases){
 if(['已上线','已下架'].includes(r.state))continue
 const b=stageBlocks(r),k=keyOf(r.pid,r.c)
 if(tasks.some(t=>t.action==='paper:'+k))continue
 tasks.push({t:b.length?b[0]:r.state+' · '+chan(r.c)?.name,d:project(r.pid).name+' / '+chan(r.c)?.name,action:b.length&&chan(r.c)?.mini?'paper:'+(b[0].startsWith('软著')?r.pid+'@soft':k):'release:'+k,ico:'send',due:r.due})
 }
 for(const c of platforms()){
 const a=account(c.id)
 if(!a.status&&!S.prep)continue
 const t=platformPlan(c.id).pending.find(t=>t.record==='account'&&(t.state!=='未开始'||t.count||t.due))
 if(t)tasks.push({t:c.name+' · '+t.short,d:t.state==='未开始'?'准备材料':t.state,action:'next:'+c.id+':'+t.key,ico:'wallet',due:t.due})
 }
 for(const s of S.signals)if(s.due&&!s.done)tasks.push({t:s.title,d:'活动截止',action:'signal:'+s.id,ico:'radar',due:s.due})
 for(const p of S.projects)if(p.due&&!['已归档','运营中'].includes(p.stage))tasks.push({t:p.name,d:p.stage,action:'edit:'+p.id,ico:'box',due:p.due})
 return tasks.sort((a,b)=>(a.due||'9999').localeCompare(b.due||'9999'))
}

