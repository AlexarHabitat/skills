const unit={点击量:'clicks',游玩量:'plays',收益:'revenue',到账:'paid'}
const value=(k,v)=>['revenue','paid'].includes(k)?yuan(v):fmt(v)
const trendData=(rows,k,prev=0)=>Array.from({length:days()},(_,i)=>sum(rows.filter(r=>r.date===day(days()-1-i+prev)),k))
function pathFor(data,w,h,max,base=0){
 let last=null,d=''
 data.forEach((v,i)=>{if(v==null){last=null;return}let x=i/(data.length-1)*w,y=h-(v-base)/(max-base||1)*h;d+=last?`C${(last[0]+x)/2},${last[1]} ${(last[0]+x)/2},${y} ${x},${y}`:`M${x},${y}`;last=[x,y]});return d
}
function kpis(rows,prev){
 return '<div class="kpis">'+[['点击量','click','lilac','#7555ed'],['游玩量','play','sky','#2780f4'],['收益','money','aqua','#10ad8a'],['到账','wallet','apricot','#f59934']].map(([name,ico,c,color])=>{
 let k=unit[name],v=sum(rows,k),p=sum(prev,k),delta=p&&v!=null?(v-p)/p*100:null,ds=trendData(rows,k),values=ds.filter(x=>x!=null),spar=pathFor(ds,102,35,Math.max(...values,1),Math.min(...values,1e9)*.86)
 return `<button class="box kpi" data-do="set:metric:${name}"><div class="inline"><i class="badge ${c}">${icon(ico,18)}</i>${{收益:'应计收益',到账:'实际到账',点击量:'总点击量',游玩量:'总游玩量'}[name]}</div><strong>${value(k,v)}</strong><div class="inline"><span class="delta ${delta==null?'':delta>=0?'up':'neg'}">${delta==null?'—':(delta>=0?'↗ ':'↘ ')+fmt(Math.abs(delta),1)+'%'}</span> 较上期</div>
 ${values.length>1?`<svg class="spark" viewBox="0 -4 102 45" preserveAspectRatio="none"><defs><linearGradient id="${c}" x1="0" y1="0" x2="0" y2="1"><stop stop-color="${color}" stop-opacity=".19"/><stop offset="1" stop-color="${color}" stop-opacity="0"/></linearGradient></defs>${!ds.includes(null)?`<path d="${spar} L102 42 H0Z" fill="url(#${c})"/>`:''}<path d="${spar}" stroke="${color}" stroke-width="2" fill="none" vector-effect="non-scaling-stroke"/></svg>`:''}</button>`
 }).join('')+'</div>'
}
function graph(rows,prev){
 const name=F.metric,k=unit[name],a=trendData(rows,k),b=trendData(prev,k,days()),maximum=Math.max(...a,...b,1),step=10**Math.floor(Math.log10(maximum/4)),max=4*Math.ceil(maximum/4/step)*step,d=pathFor(a,600,180,max)
 const money=['收益','到账'].includes(name)
 const label=n=>(money?'¥':'')+(n>=10000?+(n/10000).toFixed(2)+'万':fmt(n,n%1?2:0))
 let inner=`<div class="legend"><span>本期${name}</span><span>上期${name}</span></div><div class="chart"><div class="yaxis">${[4,3,2,1,0].map(n=>'<span>'+label(max*n/4)+'</span>').join('')}</div><div class="plot">
 <svg viewBox="0 0 600 180" preserveAspectRatio="none"><defs><linearGradient id="grad" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#7356f7" stop-opacity=".26"/><stop offset="1" stop-color="#846cfb" stop-opacity=".018"/></linearGradient></defs>
 ${[0,45,90,135,180].map(y=>`<path d="M0 ${y}h600" stroke="#e7e9ef" stroke-dasharray="4 4"/>`).join('')}
 ${!a.includes(null)?`<path d="${d}L600 180H0Z" fill="url(#grad)"/>`:''}
 <path d="${pathFor(b,600,180,max)}" stroke="#b7bcca" fill="none" stroke-width="1.8" stroke-dasharray="5 5" vector-effect="non-scaling-stroke"/>
 <path d="${d}" stroke="#694df1" stroke-width="2.8" fill="none" vector-effect="non-scaling-stroke"/>
 ${a.map((n,i)=>n!=null&&(i===a.length-1||a[i-1]==null||a[i+1]==null)?`<circle cx="${i*600/(days()-1)}" cy="${180-n/max*180}" r="3.5" fill="#684cf1" stroke="white" stroke-width="1.5"/>`:'').join('')}</svg>
 <div class="axis">${Array.from({length:days()===7?7:6},(_,i)=>'<span>'+day(Math.round((days()-1)*(1-i/(days()===7?6:5)))).slice(5).replace('-','/')+'</span>').join('')}</div>
 <div class="vline" hidden></div><div id="hover" hidden></div></div></div>`
 return block('数据趋势',tabs('metric',Object.keys(unit),name),a.every(x=>x==null)&&b.every(x=>x==null)?blank('此时段暂无'+name+'数据',btn('measure','录入日报','plus')):inner,'graph')
}
function chartEvents(){
 let el=$('.plot');if(!el)return
 let k=unit[F.metric],a=trendData(visibleRows(),k),b=trendData(visibleRows(true),k,days())
 el.onpointermove=e=>{let x=(e.clientX-el.getBoundingClientRect().left)/el.clientWidth,i=Math.min(days()-1,Math.max(0,Math.round(x*(days()-1)))),pos=i/(days()-1)*100,tip=$('#hover'),line=$('.vline')
 tip.hidden=line.hidden=false;line.style.left=pos+'%';tip.style.left='clamp(0px, '+pos+'% - 78px, 100% - 156px)';tip.style.top='5%';tip.innerHTML='<b>'+day(days()-1-i)+'</b><div>本期　'+value(k,a[i])+'</div><div>上期　'+value(k,b[i])+'</div>'}
 el.onpointerleave=()=>{$('#hover').hidden=$('.vline').hidden=true}
}
function dashboard(){
 const rows=visibleRows(),prev=visibleRows(true),todos=upcoming()
 if(!S.projects.length)return block('开始第一个项目',btn('ideas','使用选题模板','file'),'<div class="start"><div>'+logo+'<h2>把一个选题带到第一个平台</h2><p>建立项目后，制作清单、渠道申请和收益会归到同一份记录下。</p>'+group(primary('edit','新建项目'),btn('go:情报雷达','检索选题','radar'))+'</div></div>')+block('准备发行', '',taskList([{t:'整理个人注册信息',d:'本机加密保存，可在注册时按项复制',ico:'user',action:'go:身份与收款'},{t:'选择平台',d:'对比注册要求、变现渠道与官方入口',ico:'globe',action:'go:平台与账号'}]))
 return kpis(rows,prev)+'<div class="pair">'+graph(rows,prev)+block('待办事项',slim('tasks','查看全部 ('+todos.length+')'),'<div class="tasks">'+taskList(todos.slice(0,4))+'</div>','todo')+'</div>'+block('项目表现',slim('go:项目制作','全部项目'),table(['项目名称','状态','分发平台','点击量','游玩量','应计收益',''],S.projects.slice(0,6).map(p=>{
 let l=S.releases.filter(x=>x.pid===p.id),r=rows.filter(x=>x.pid===p.id)
 return tr(pcell(p),tag(p.stage),'<div class="inline smallgap">'+(l.slice(0,4).map(x=>mark(x.c)).join('')||'—')+(l.length>4?' +'+(l.length-4):'')+'</div>',fmt(sum(r,'clicks')),fmt(sum(r,'plays')),'<b>'+yuan(sum(r,'revenue'))+'</b>',slim('detail:'+p.id,'详情'))}).join('')))
}
function analytics(){
 const rows=visibleRows(),prev=visibleRows(true),by=F.rank==='按项目'?'pid':'c'
 const rank=[...new Set(rows.map(r=>r[by]))].map(k=>[k,rows.filter(r=>r[by]===k)]).sort((a,b)=>sum(b[1],'revenue')-sum(a[1],'revenue'))
 let top='<div class="between">'+barFilters()+group(range(),btn('csv','导出 CSV','download'))+'</div>'
 let report=rank.map(([k,a])=>{let p=project(k),rev=sum(a,'revenue'),b=a.filter(r=>r.revenue!=null&&r.plays!=null),n=sum(b,'plays'),cost=by==='pid'&&!F.platform?p.hours*S.rate+p.cost:null
 return tr(by==='pid'?pcell(p):named(k),fmt(sum(a,'views')),fmt(sum(a,'clicks')),ratio(a,'clicks','views'),fmt(sum(a,'plays')),ratio(a,'done','plays'),ratio(a,'again','done'),yuan(rev),yuan(sum(a,'paid')),n?yuan(sum(b,'revenue')/n*1000):'—',yuan(cost))}).join('')
 return top+kpis(rows,prev)+graph(rows,prev)+itchReport()+block('渠道与项目对比',tabs('rank',['按项目','按平台'],F.rank),report?table([by==='pid'?'项目':'平台','曝光','点击','点击率','游玩','首局完成率','二局启动率','应计','到账','千次游玩','累计成本'],report)+sub('金额统一为人民币。比例只使用分子与分母均有数据的行。累计成本按项目全部工时和现金支出计算，不分摊到平台。'):blank('当前条件下没有日报'))+
 block('日报明细',group(btn('snapshot','读取平台快照','file'),btn('itch','同步 itch.io','sync')),rows.length?table(['日期','项目','平台','点击','游玩','应计','到账','数据来源',''],[...rows].sort((a,b)=>b.date.localeCompare(a.date)).slice(0,90).map(r=>tr(esc(r.date),esc(project(r.pid).name),named(r.c),fmt(r.clicks),fmt(r.plays),yuan(r.revenue),yuan(r.paid),esc(r.source),slim('measure:'+keyOf(r.pid,r.c)+'@'+r.date,'编辑'))).join(''))+sub('显示最近 90 条，可导出所选范围全部记录。'):blank('可以录入日报或导入 CSV'))
}
const cols=['views','clicks','plays','done','again','revenue','paid'],names=['曝光','点击','游玩','完成首局','进入第二局','分成后应计（元）','实际到账（元）']
function validateRow(r){
 if(!/^\d{4}-\d\d-\d\d$/.test(r.date)||isNaN(Date.parse(r.date))||new Date(r.date).toISOString().slice(0,10)!==r.date||r.date>day())throw Error('请使用有效的非未来日期')
 if(cols.every(k=>r[k]==null))throw Error('至少填写一项指标')
 cols.forEach((k,i)=>{let v=r[k];if(v!=null&&(typeof v!=='number'||!isFinite(v)||v<0||v>1e10||(i<5&&!Number.isInteger(v))||Math.abs(Math.round(v*100)-v*100)>.001))throw Error(names[i]+'格式有误')})
 if((r.done!=null&&r.plays!=null&&r.done>r.plays)||(r.again!=null&&r.done!=null&&r.again>r.done))throw Error('请检查游玩、完成首局和第二局人数的顺序')
}
function rowFrom(f,source){const r={date:f.date,pid:f.pid,c:f.c,source};for(let k of cols)r[k]=f[k]==null||String(f[k]).trim()===''?null:Number(f[k]);validateRow(r);return r}
const keyRow=r=>[r.pid,r.c,r.date].join('@')
async function applyRows(rows,confirm=true){
 let keys=new Set(rows.map(keyRow)),old=S.metrics.filter(r=>keys.has(keyRow(r))).length
 if(keys.size!==rows.length)throw Error('文件中存在重复的项目、平台和日期')
 if(old&&confirm){dialog('确认替换日报',tip('共 '+rows.length+' 行，其中 '+old+' 行将替换同一项目、平台和日期的完整记录。留空项将变为未知。'),()=>applyRows(rows,false),'确认替换');return}
 await change('已保存 '+rows.length+' 条日报',s=>s.metrics=s.metrics.filter(r=>!keys.has(keyRow(r))).concat(rows))
}
function measure(key=''){
 if(!S.releases.length)return needRelease()
 const old=S.metrics.find(r=>keyRow(r)===key),list=S.releases.map(r=>[keyOf(r.pid,r.c),project(r.pid).name+' / '+chan(r.c).name])
 dialog(old?'编辑日报':'录入日报',tip('按平台报表的业务日录入。缺失项请留空，真实零值填 0。不要混入广告点击或累计值。')+'<div class="fields">'+field('k','项目 / 平台',old?keyOf(old.pid,old.c):key||keyOf(F.project,F.platform),list,old?'disabled':'','full')+field('date','日期',old?.date||day(),'date','required max="'+day()+'" '+(old?'readonly':''))+cols.map((k,i)=>num(k,names[i],old?.[k],i<5)).join('')+'</div>',f=>{let [pid,c]=(f.k||key).split('@');return applyRows([rowFrom({...f,pid,c},'手动')],!old)})
}
function csv(template=false){
 let rows=template?S.releases.map(r=>({...r,date:day()})):visibleRows()
 const quote=x=>'"'+String(x??'').replace(/^[=+@\-\t\r]/,"'$&").replaceAll('"','""')+'"'
 download(template?'日报模板.csv':'发行日报.csv','\ufeff'+[['日期','项目','平台',...names],...rows.map(r=>[r.date,project(r.pid).name,chan(r.c).name,...cols.map(k=>r[k])])].map(a=>a.map(quote).join(',')).join('\r\n'),'text/csv')
}
function readCSV(text){
 let all=[],row=[],val='',quoted=false
 for(let i=0;i<text.length;i++){let c=text[i];if(c==='"'){if(quoted&&text[i+1]==='"'){val+='"';i++}else quoted=!quoted}
 else if(!quoted&&[',','\n','\r'].includes(c)){row.push(val.trim());val='';if(c!==','){if(row.some(Boolean))all.push(row);row=[]}}else val+=c}
 if(quoted)throw Error('引号不配对');row.push(val.trim());if(row.some(Boolean))all.push(row);return all
}
function importCSV(){
 if(!S.releases.length)return needRelease()
 dialog('导入日报',tip('下载模板后按原列顺序填写。使用 UTF-8 CSV，金额折算人民币。日期、项目和平台联合去重。')+btn('template','下载带渠道的模板','download')+field('csv','日报文件','','file','accept=".csv" required'),async(f)=>{
 const list=readCSV((await f.csv.text()).replace(/^\uFEFF/,'')),h=list.shift()
 if(h?.join()!==['日期','项目','平台',...names].join())throw Error('表头不匹配，请从模板开始')
 const rows=list.map(([date,p,platform,...a],i)=>{const match=n=>n.replace(/^(?=[=+@\-\t\r])/,"'"),pid=S.projects.find(x=>match(x.name)===p)?.id,c=platforms().find(x=>match(x.name)===platform)?.id;if(!S.releases.some(r=>r.pid===pid&&r.c===c)||a.length!==7)throw Error('第 '+(i+2)+' 行未匹配发布计划或列数有误')
 return rowFrom({date,pid,c,...Object.fromEntries(cols.map((k,j)=>[k,a[j]]))},'CSV')})
 if(!rows.length)throw Error('文件没有数据');dialog('核对导入',tip('共 '+rows.length+' 条，应计合计 '+yuan(sum(rows,'revenue'))+'，到账合计 '+yuan(sum(rows,'paid'))+'。'),()=>applyRows(rows),'导入')
 },'预览')
}
function snapshot(){dialog('核对平台快照',tip('导入配套工具的 itch.io 累计快照或 TapTap 原始报表。浏览量、下载数与游玩量口径不同，快照仅供核对，不直接计入日报。')+field('snap','JSON 文件','','file','accept=".json" required'),async f=>{
 let j=JSON.parse(await f.snap.text());if(!['itch','tap'].includes(j.platform))throw Error('无法识别的快照')
 dialog('平台快照 · '+j.capturedAt, (j.platform==='itch'?table(['项目','浏览','下载','购买','累计收益'],j.games.map(g=>tr(esc(g.title),fmt(g.views_count),fmt(g.downloads_count),fmt(g.purchases_count),esc((g.earnings||[]).map(e=>e.amount_formatted||e.currency).join(' / ')||'—'))).join('')):'<pre>'+esc(JSON.stringify(j.data,null,2))+'</pre>')+btn('measure','录入核实后的日报','plus'),null,'',true)
 },'查看')}


function itchReport(){
 let x=S.itchData?.[0],old=S.itchData?.[1]
 if(!x||(F.platform&&F.platform!=='itch'))return ''
 let a=x.games.filter(g=>!F.project||S.releases.some(r=>r.pid===F.project&&r.c==='itch'&&String(r.appId)===String(g.id)))
 let body=a.map(g=>{let o=old?.games.find(t=>t.id===g.id),delta=o?.views_count!=null&&g.views_count!=null?g.views_count-o.views_count:null
 let assoc=S.releases.find(t=>t.c==='itch'&&t.appId===String(g.id))
 return tr(esc(g.title)+sub(assoc?project(assoc.pid).name:'AppID '+g.id),fmt(g.views_count),fmt(delta),fmt(g.downloads_count),fmt(g.purchases_count),esc(g.earnings.map(e=>e.amount_formatted||e.currency).join(' / ')||'—'))}).join('')
 return block('itch.io 累计数据',sub(new Date(x.capturedAt).toLocaleString('zh-CN')),body?table(['作品','浏览','较上次','下载','购买','平台累计收入'],body)+sub('与上次同步快照比较，按 AppID 匹配项目。此表不受日期范围限制，不计入应计或到账。'):blank('没有匹配的 AppID'))
}
async function syncItch(){
 if(demo||fileMode)return dialog('同步 itch.io',tip(demo?'请在我的工作区同步真实数据。':'完整服务配置 ITCH_API_KEY 后可以同步。此版本可导入工具生成的快照。')+(demo?btn('switch','进入我的工作区'):btn('snapshot','打开快照')))
 toast('读取 itch.io 官方数据…')
 let x=await api('itch')
 if(!demo)await change('已同步 '+x.games.length+' 个 itch.io 作品',s=>s.itchData=[x,...(s.itchData||[]).slice(0,1)])
}

