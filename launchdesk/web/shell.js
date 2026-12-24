const icons={
 home:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 box:'M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5M12 12v10M7.5 4.5l9 5',
 globe:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M2 12h20M12 2q-8 10 0 20 8-10 0-20',
 radar:'M21 9a10 10 0 1 1-6-6M18 12a6 6 0 1 1-6-6M12 12l9-9M13 12a1 1 0 1 1-2 0 1 1 0 1 1 2 0',
 search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5',
 shield:'M12 2 3.5 5.5v6q.5 7 8.5 10.5 8-3.5 8.5-10.5v-6zM8.5 12l2.5 2.5 5-5',
 send:'M12 15 9 12c0-4 6-10 12-9 1 6-5 12-9 12ZM10 8 5 9l-3 4 7-1M16 14l-1 5-4 3 1-7M7 16l-4 5 5-2M17 7h-.5v.5h.5z',
 chart:'M3 3v18h18M8 16v-5M13 16V5M18 16V8',
 wallet:'M20 7H5a2 2 0 0 1 0-4h12v4M3 5v14q0 2 2 2h15V7M20 11h-5v5h5M17 13.5h.1',
 user:'M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2',
 file:'M14 2H5v20h14V7zM14 2v6h5M8 12h8M8 16h5',
 plus:'M12 5v14M5 12h14', x:'M6 6l12 12M6 18 18 6', ext:'M14 4h6v6M20 4l-9 9M10 5H4v15h15v-6',
 bell:'M4 17h16l-2-4V9a6 6 0 0 0-12 0v4zM10 20q2 3 4 0M12 2v1',
 cal:'M3 5h18v16H3zM7 3v4M17 3v4M3 10h18M8 14h1M14 14h1M8 17h1',
 down:'M6 9l6 6 6-6',next:'M10 6l6 6-6 6',menu:'M3 6h18M3 12h18M3 18h18',
 click:'M9 9l12 5-5 2-2 5zM4 4l2 2M10 2v3M2 10h3M4 16l2-2M16 4l-2 2',
 play:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M10 8l6 4-6 4z',
 money:'M3 5h18v14H3zM15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0M6 12h.1M18 12h.1',
 inbox:'M3 13l3-9h12l3 9v7H3zM3 13h5l2 3h4l2-3h5',
 download:'M12 3v12M7 10l5 5 5-5M4 15v6h16v-6',upload:'M12 16V3M7 8l5-5 5 5M4 15v6h16v-6',
 lock:'M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3M12 14v3', db:'M3 6a9 3.5 0 1 0 18 0 9 3.5 0 1 0-18 0v12a9 3.5 0 0 0 18 0V6M3 12a9 3.5 0 1 0 18 0',
 copy:'M8 8h12v13H8zM4 16V3h12',edit:'M3 21l5-1L21 7l-4-4L4 16zM14 6l4 4',
 sync:'M20 10A8 8 0 0 0 6 6L3 9M3 4v5h5M4 14a8 8 0 0 0 14 4l3-3M21 20v-5h-5',
 check:'M4 12l5 5L20 6',list:'M9 6h12M9 12h12M9 18h12M3 6h1M3 12h1M3 18h1',
 trend:'M3 18l6-7 4 4 8-10M14 5h7v7',grid:'M3 4h18v16H3zM3 10h18M10 10v10',star:'M12 2l3 7 7 1-5 5 1 7-6-4-6 4 1-7-5-5 7-1z'
}
function icon(k,s=18){return `<svg class="ic" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[k]||icons.box}"/></svg>`}
const logo='<svg viewBox="0 0 40 40" width="36" height="36" fill="none"><rect width="40" height="40" rx="12" fill="#674cf4"/><path fill="white" d="m8 21 9-13h8l-9 13zm7 10 9-14h8l-9 14z"/><circle cx="11" cy="28" r="3" fill="#b0fbd4"/></svg>'
const nav=[['工作空间',['总览','home'],['下一步','list'],['情报雷达','radar'],['平台与账号','globe']],['项目发行',['项目制作','box'],['软著与备案','shield'],['发布中心','send'],['数据分析','chart']],['个人管理',['身份与收款','user'],['数据与设置','db']]]
const titles={'下一步':'下一步','总览':'运营总览','情报雷达':'情报雷达','平台与账号':'平台与账号','项目制作':'项目制作','软著与备案':'软著与备案','发布中心':'发布中心','数据分析':'数据分析','身份与收款':'身份与收款','数据与设置':'数据与设置'}
const actions={'下一步':()=>btn('go:平台与账号','平台与账号','globe'),'总览':()=>range()+btn('next','下一步','list')+primary('edit','新建项目'),'情报雷达':()=>btn('watch','关注词','star')+primary('signal','添加情报'),'平台与账号':()=>btn('scout','发现平台','radar')+primary('newchan','添加平台'),'项目制作':()=>btn('ideas','从选题模板创建','file')+primary('edit','新建项目'),'软著与备案':()=>primary('paper','新增办理事项'),'发布中心':()=>primary('release','安排发布'),'数据分析':()=>btn('import','导入数据','upload')+primary('measure','录入日报'),'数据与设置':()=>btn('export','导出工作区','download')}
const range=()=>'<div class="range">'+icon('cal')+pick('range',['近 7 天','近 14 天','近 30 天','近 60 天'],F.range)+'</div>'
function render(){
 const tasks=upcoming()
 let navs=nav.map(([group,...items])=>'<label>'+group+'</label>'+items.map(([t,i])=>btn('go:'+t,t,i,'nav '+(page===t?'active':''))).join('')).join('')
 let main={'下一步':nextPage,'总览':dashboard,'项目制作':projects,'情报雷达':news,'平台与账号':platformPage,'软著与备案':filings,'发布中心':releases,'数据分析':analytics,'身份与收款':personal,'数据与设置':settings}[page]
 $('#app').innerHTML=`<aside><div class="logo">${logo}<span>发条 <strong>Studio</strong></span></div><nav>${navs}</nav>
 <div class="sidefoot"><button data-do="switch" class="space"><span class="avatar">${demo?'演':'我'}</span><span><b>${demo?'演示工作区':'我的工作区'}</b>${sub(demo?'切换到我的工作区':fileMode?'浏览器本地存储':'私有存储')}</span>${icon('sync',16)}</button></div></aside><div class="veil" data-do="menu"></div>
 <div class="content"><div class="top"><div class="inline">${btn('menu','','menu','mobile round','aria-label="展开导航"')}<span class="crumb">游戏发行中台</span><span class="crumb">${icon('next',15)}</span><b>${page}</b></div>
 <div class="tools">${btn('find','搜索项目、平台…','search','quick','aria-label="全局搜索"')}<button class="round notification" data-do="tasks" aria-label="待办事项">${icon('bell',21)}${tasks.length?'<i></i>':''}</button>${btn('go:身份与收款','', 'user','round usericon','aria-label="身份与收款"')}</div></div>
 <main><div class="pagehead"><div class="inline"><h1>${titles[page]}</h1>${demo?btn('switch','演示数据','', 'tag purple sample','title="切换到我的工作区"'):''}</div><div class="tools">${actions[page]?.()||''}</div></div>
 ${sessionOnly?tip('此窗口禁用了持久存储，仅可试用演示。'):''}
 ${window.cfDesk?`<div class="cfbar"><strong>Cloudflare R2</strong><span id="cfUsage">读取中…</span><button id="cfRefresh">刷新</button><button id="cfUpload">上传项目 ZIP</button></div>`:""}${main()}</main></div>`
 if(page==='数据分析'||page==='总览')chartEvents()
 if(page==='下一步')stepReady()
 if(window.cfDesk){
 const label=$('#cfUsage')
 const refresh=async()=>{
 try{
 const d=await api('storage'),mb=n=>(n/1048576).toFixed(2)+' MiB'
 const gb=n=>(n/1e9).toFixed(2)+' GB'
 label.textContent=(d.warning?'⚠ 已达 80% 用量提醒 · ':'')+d.packages+' 个包 · 已用 '+mb(d.packageBytes)+' · 中台剩余 '+gb(d.remainingBytes)+' / 10 GB · D1 '+mb(d.databaseBytes)
 label.title='仅统计本桶实时占用。账户免费额度按月共享，操作次数单独计费。'
 label.style.color=d.warning?'#a33d08':''
 }catch{label.textContent='暂时无法读取存储状态'}
 }
 $('#cfRefresh').onclick=refresh
 $('#cfUpload').onclick=()=>{
 if(demo)return dialog('上传项目',tip('先切换到我的工作区，再创建或选择项目。')+btn('switch','进入我的工作区'))
 if(!S.projects.length)return editProject()
 dialog('选择归档项目',S.projects.map(p=>'<div class="line">'+esc(p.name)+btn('upload:'+p.id,'上传 ZIP','upload')+'</div>').join('')+btn('edit','新建项目'))
 }
 refresh()
 }
}
function showFind(){
 dialog('全局搜索','<input id="find" placeholder="输入项目、平台、选题或页面名称…" autofocus><div id="found"></div>')
 function run(){let q=$('#find').value.trim().toLowerCase()
 $('#found').innerHTML=[...S.projects.map(p=>[p.name,'项目','detail:'+p.id]),...Object.keys(titles).map(p=>[p,'页面','go:'+p]),...platforms().map(c=>[c.name,c.group,'account:'+c.id]),...S.signals.map(s=>[s.title,'情报','signal:'+s.id])].filter(([t])=>t.toLowerCase().includes(q)).slice(0,20).map(([t,g,k])=>`<button type="button" class="line" data-do="${k}">${esc(t)}${tag(g)}</button>`).join('')||blank('没有找到结果')}
 $('#find').oninput=run;run()
}
function taskList(items){return items.map((t,i)=>`<button type="button" class="task" data-do="${t.action}"><i class="badge ${['lilac','apricot','aqua','sky'][i%4]}">${icon(t.ico,19)}</i><span class="grow"><b>${esc(t.t)}</b>${sub(t.d)}</span>${t.due?tag(t.due===day()?'今天':t.due<day()?'逾期':t.due===day(-1)?'明天':t.due.slice(5),t.due<=day()?'red':'orange'):icon('next',16)}</button>`).join('')||blank('当前没有待办事项',slim('go:发布中心','查看发布中心'))}
function cover(p){
 const k=p.art??4
 const art=[
 '<rect width="44" height="44" fill="#fbb65e"/><circle cx="31" cy="11" r="8" fill="#fff2b1"/><path fill="#f28450" d="M0 18h7v-6h5v15h10v-9h7v5h4v-4h8v-8h4v33H0z"/><path d="M0 35h44v9H0z" fill="#514d69"/><g fill="#292541" stroke="#292541" stroke-width="2"><circle cx="12" cy="34" r="4"/><circle cx="32" cy="34" r="4"/><path d="M13 32h12l4-11 4 11" fill="#fff1b0"/></g><path fill="#e94731" d="M6 22h10v9H6zm10-7 10-2 1 7-6 1-2 6 5 2-2 5h-7z"/><path fill="#302744" d="M16 15v-4h9v4zm5 5h5v3h-5z"/>',
 '<rect width="44" height="44" fill="#71bdfa"/><path fill="#fff" d="M2 12h4V9h9v6H2zm22-6h9v3h6v3H24z"/><path d="M0 19h8v-4h7v11h11v-8h8v3h10v24H0z" fill="#3762a7"/><path fill="#332e51" d="M0 33h44v11H0z"/><path d="M6 19h21v6h6l6 6v5H6z" fill="#ffba35"/><path fill="#493956" d="M29 27h4l3 4h-7z"/><circle cx="14" cy="36" r="4" fill="#191731"/><circle cx="32" cy="36" r="4" fill="#191731"/><path fill="white" d="M10 23h12v2H10zm0 4h8v2h-8z"/>',
 '<rect width="44" height="44" fill="#feb3cc"/><circle cx="22" cy="23" r="17" fill="#ffe5eb"/><path d="M12 15h20l-3 23H15z" fill="#d67c40" stroke="#5d3543" stroke-width="2"/><path d="M12 15h20l-1 9H13z" fill="#ffe2ae"/><path d="M23 18 29 4M10 14h24" stroke="#683c54" stroke-width="3"/><g fill="#67354d"><circle cx="20" cy="33" r="2"/><circle cx="25" cy="28" r="2"/><circle cx="26" cy="34" r="2"/><circle cx="17" cy="28" r="2"/></g>',
 '<rect width="44" height="44" fill="#8ddbcc"/><path d="M0 39h13v-7h10v-7h10v-7h11v26H0z" fill="#2e8c7d"/><g transform="rotate(-24 22 22)" fill="#7566c3" stroke="#3c3470" stroke-width="2"><rect x="8" y="13" width="28" height="17" rx="4"/><path d="M6 22h6v3h20v-3h6v11H6z" fill="#b1a6f5"/></g>'
 ][k]||'<rect width="44" height="44" fill="#7159cc"/><path fill="#dacfff" d="M9 12h26v20H9z"/><path fill="#6351b4" d="M12 20h10v3H12zm4-4h3v11h-3zm10 6h4v4h-4zm4-5h3v3h-3z"/>'
 return '<svg class="cover" viewBox="0 0 44 44">'+art+'</svg>'
}
function pcell(p){return `<button class="pname" data-do="detail:${p.id}">${cover(p)}<span><b>${esc(p.name)}</b>${sub(p.type+' · v'+p.version)}</span></button>`}
function barFilters(){return group(pick('project',[['','全部项目'],...pidList()],F.project),pick('platform',[['','全部平台'],...platformList()],F.platform))}



