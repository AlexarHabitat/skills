// Tasks are projections of existing records. Only preparation ticks, reminders and UI choices are additional data.
let focusedChannel='',focusedStep='',stepFilter='全部',stepGroup='',railTop=0
const skippedStatus=s=>s==='已完成'||s==='不适用'
const reminder=(s,key)=>s.prep?.[key]||{}
const guideData=(s,key)=>((s.prep??={})[key]??={})
const savedStatus=(c,n)=>account(c).status?.[n]||'未开始'
function classifyTask(t){
 if(t.done)return '完成'
 if(['待核验','需补充','需补正','未通过','需修改'].includes(t.state))return '待处理'
 if(['已提交','已受理','正式审核中','待确认'].includes(t.state))return '待反馈'
 return '可继续'
}
function rankStep(t){
 if(t.done)return 10
 if(t.due&&t.due<=day())return 0
 if(t.kind==='待处理')return 1
 if(t.kind==='待反馈')return 6
 return 3
}
function furnish(t){
 const saved=reminder(S,t.key)
 t.due=t.done?'':(t.due||saved.due||'')
 t.checked=t.materials.map((m,i)=>t.paper?!!S.papers[t.paper]?.items?.includes(i):saved.list?.includes(m)||false)
 t.count=t.checked.filter(Boolean).length
 t.kind=classifyTask(t)
 t.rank=rankStep(t)
 return t
}
function accountTask(c,n){
 const a=account(c),state=savedStatus(c,n),key='account@'+c+'@'+n
 let t={...prepFor(c,n),key,c,n,state,short:nextLabels[n],done:skippedStatus(state),record:'account'}
 if(c==='tap'&&n===1&&['企业','个体工商户'].includes(a.subject))t.materials.unshift('厂商名称与企业联系地址')
 if(n===1&&['toy','space','reddit','x','yoola'].includes(c)){
 t.title='确认创作者权限';t.how='核对发布、挂载或发帖权限。若无独立核验环节，按实际情况登记为不适用。'
 t.materials=['已登录的创作者账号','发布入口或社区规则','权限反馈或邀请通知（按需）']
 }
 return furnish(t)
}
function releaseTask(r){
 const {pid,c}=r,p=project(pid),x=chan(c),k=keyOf(pid,c),f=S.papers[k]||{},soft=keyOf(pid,'soft')
 let task={c,pid,key:'release@'+k,short:'作品发行',title:'准备首次上传',state:r.state,how:'在官方后台或开发工具上传该项目的测试版本。回到中台保存版本、平台 ID 和返回状态。',materials:launchNeeds[c]||['平台要求的版本包或试玩地址','图标、截图和作品简介','授权资料与自测记录'],official:panel(c),ref:x.links.find(([t])=>/CLI|上传|文档|规范/.test(t))?.[1]||x.reg,due:r.due,record:'release',note:r.note}
 const as=(phase,props)=>furnish({...task,...props,key:phase+'@'+k+'@'+r.version})
 function paperwork(isSoft,icp=false){
 const key=isSoft?soft:k,b=S.papers[key]||{},mode=isSoft?'soft':c
 let [title,official,ref,how]=legal[mode]||[x.name+'备案',panel(c),'https://beian.miit.gov.cn/','从平台后台提交材料，按所选主体和业务核对各项备案要求。']
 if(c==='tap'&&!isSoft)how='在商店的「小游戏管理」中选择「小游戏资质」，选择测试包并填写著作权人、负责人和内容介绍。收到核验短信后注意 24 小时核验期限。'
 if(icp){title='完成 ICP 核准';ref='https://developer.open-douyin.com/docs/resource/zh-CN/mini-game/guide/minigame/icp/icp-filings';how='在抖音后台接续 ICP 申请，按通知完成短信核验。记录结果时请单独更新 ICP 进度。'}
 let state=(icp?b.icp:b.state)||'未开始'
 let materials=isSoft?materialSoft:materialGame
 if(c==='tap'&&!isSoft)materials=['主体认证与小游戏 ID','可选测试包及游戏内容介绍或版号资料','与权属证明一致的著作权人','本人证件、手机、邮箱和应急电话','隐私与内容说明','电子核验及 ICP 短信确认']
 if(c==='dy'&&!isSoft)materials=icp?['已核对的主体及 AppID','与申报一致的版本和内容','小游戏备案或版号资料','负责人证件、手机和邮箱','隐私与服务信息','工信部短信核验结果']:['主体与 AppID','基本信息和测试版本审核结果','软著与授权材料','负责人信息','内容自查与隐私说明','后续 ICP 结果（此步可后补）']
 return furnish({c,pid,key:'paper@'+key,short:isSoft?'项目软著':icp?'ICP 核准':'渠道备案',title,state,how,materials,official,ref,due:b.due,note:b.note,record:'paper',paper:key,icp})
 }
 if(r.state==='需修改')return as('fix',{title:'按退回意见修改版本',how:'打开审核反馈，逐项修正并真机复测。再次上传后更新反馈和进度。',materials:['审核退回原文','修正版构建包','问题复测记录']})
 if(r.state==='正式审核中')return as('review',{title:'跟进正式审核结果',how:'检查版本管理中的审核回执。确认已发布后登记上线链接，退回时填写原因并记为需修改。',materials:['送审版本与记录','平台审核通知','上线链接或退回反馈']})
 if(x.mini){
 if(['需补正','待核验','未通过'].includes(f.state))return paperwork(false)
 if(S.papers[soft]?.state!=='已通过')return paperwork(true)
 if(f.state!=='已通过'){
 if((!f.state||['未开始','准备材料'].includes(f.state))&&r.state==='准备中')return as('upload',{title:'上传备案用测试包'})
 if((!f.state||['未开始','准备材料'].includes(f.state))&&c==='dy'&&r.state==='已上传测试包')return as('test',{title:'提交备案测试版本',how:'核对基本信息审核结果，提交测试版本。审核通过后跟进平台申报进度。已有版号时按后台实际豁免情况登记。'})
 return paperwork(false)
 }
 if(c==='dy'&&f.icp!=='已通过')return paperwork(false,true)
 if(!r.checked)return as('qualify',{title:'核对正式发布资质',how:'确认所选业务、主体和版号等资质要求。在发布记录底部勾选已核对，并保存结果。',materials:['主体及应用 ID','软著和本渠道备案回执','适用的出版、经营或广告资质']})
 }
 const reason=stageBlocks(r)
 if(reason.length)return as('conflict',{title:'核实渠道独家约定',how:reason.join('、')+'。对照合同检查授权范围，在原发布记录中修正不一致项。',materials:['当前合作协议','已发布和在审站点清单','排除站点与授权期限']})
 if(r.state==='准备中')return as('upload',{})
 return as('submit',{title:'跟进提审和正式发布',how:'进入官方后台核对版本与展示物料。按实际结果登记正式审核中、需修改或已上线。',materials:['最终版本和真机测试结果','商店物料与内容披露','平台提交回执或上线地址']})
}
function platformPlan(c){
 const a=account(c),social=['toy','x','reddit','space'].includes(c)||a.method==='无直接收益'
 const order=financialFirst.has(c)?[0,1,2,3]:[0,1,3,2]
 const acct=order.filter(n=>n<2||!social).map(n=>accountTask(c,n))
 const related=S.releases.filter(r=>r.c===c&&project(r.pid)?.stage!=='已归档'&&r.state!=='已下架')
 const projects=related.filter(r=>r.state!=='已上线').map(releaseTask)
 const tasks=[...acct.filter(t=>t.n<2||(financialFirst.has(c)&&t.n===2)),...projects,...acct.filter(t=>t.n===3||(!financialFirst.has(c)&&t.n===2))]
 const pending=tasks.filter(t=>!t.done).sort((a,b)=>a.rank-b.rank||((a.rank===0?a.due:'')||'').localeCompare((b.rank===0?b.due:'')||''))
 // Do not suggest downstream tasks while access to the platform is still pending.
 const access=pending.find(t=>t.n===0)
 const first=access&&pending[0]?.rank>1?access:pending[0],started=!!(related.length||a.alias||a.devId||acct.some(t=>t.count||t.state!=='未开始'||t.due))
 const group=!first?'已完成':started?'在办中':'未开始'
 const total=acct.length+related.length
 const done=acct.filter(t=>t.done).length+related.filter(r=>r.state==='已上线').length
 return {c,acct,projects,tasks,pending,first,group,done,total,started,social,rank:first?(started?first.rank:8):10}
}
function allPlans(){
 return platforms().map(x=>platformPlan(x.id)).sort((a,b)=>a.rank-b.rank||(a.first?.due||'9999').localeCompare(b.first?.due||'9999'))
}
function currentSteps(){
 const plans=allPlans(),picked=plans.find(p=>p.c===focusedChannel)
 if(picked&&stepFilter!=='全部'&&picked.group!==stepFilter)stepFilter=picked.group
 const shown=plans.filter(p=>(stepFilter==='全部'||p.group===stepFilter)&&(!stepGroup||chan(p.c).group===stepGroup))
 let plan=shown.find(p=>p.c===focusedChannel)||shown[0]
 let task=plan?.tasks.find(t=>t.key===focusedStep)||plan?.first
 return {plans,shown,plan,task}
}
function openNext(c='',key=''){
 focusedChannel=c;focusedStep=key;stepFilter='全部';stepGroup='';railTop=0
 navigate('下一步')
}
function stepStatus(t){
 const due=t.due?tag(t.due<day()?'已逾期':t.due===day()?'今天跟进':t.due.slice(5)+' 跟进',t.due<=day()?'red':'orange'):''
 return tag(t.state,t.kind==='待处理'?'red':t.kind==='待反馈'?'orange':t.done?'green':'purple')+due
}
function stepRail({plans,shown,plan}){
 let count=n=>plans.filter(p=>(!stepGroup||chan(p.c).group===stepGroup)&&(n==='全部'||p.group===n)).length
 return '<section class="box stepRail"><header><h3>平台队列</h3>'+pick('stepGroup',[['','全部类型'],...[...new Set(platforms().map(x=>x.group))]],stepGroup)+'</header><div class="stepTabs">'+['全部','在办中','未开始','已完成'].map(n=>btn('stepfilter:'+n,n+' '+count(n),'',stepFilter===n?'on':'')).join('')+'</div><div class="stepList">'+(shown.map(p=>{
 const t=p.first
 return `<button type="button" class="stepRow ${plan?.c===p.c?'selected':''}" aria-pressed="${plan?.c===p.c}" data-do="stepchan:${p.c}">${mark(p.c)}<span class="grow"><b>${esc(chan(p.c).name)}</b><small>${esc(t?(t.kind==='待处理'?t.state+' · ':'')+t.title:'当前事项已完成')}</small></span><span class="fraction">${p.done}/${p.total}</span></button>`
 }).join('')||blank('此分类暂无平台'))+'</div></section>'
}
function guideMilestones(plan,t){
 return '<div class="milestones">'+plan.acct.map((u,i)=>`<button class="${u.key===t?.key?'here':''} ${u.done?'complete':''}" data-do="stepselect:${u.key}" title="${esc(u.state)}"><i>${u.done?icon('check',14):i+1}</i><span>${u.short}</span></button>`).join('')+'</div>'
}
function nextCard(plan,t){
 const {c}=plan,x=chan(c),a=account(c)
 const head='<header><div class="inline">'+named(c)+tag(x.group)+'</div>'+group(slim('account:'+c,'平台资料','edit'),slim('stepadd:'+c,'关联项目','plus'))+'</header>'+guideMilestones(plan,t)
 if(!t)return '<section class="box stepCard">'+head+blank('当前事项已完成。可关联新项目，或继续办理其他平台。',group(primary('stepmore','下一个平台','list'),btn('stepadd:'+c,'关联项目','plus')))+'</section>'
 const future=plan.pending.find(tt=>tt.key!==t.key)
 let follow=reminder(S,t.key),accountMode=t.record==='account'
 let help=t.state==='待核验'?'优先查看通知，在规定时限内完成核验。':t.kind==='待处理'?'先核对补件或退回原因，再更新材料。':t.kind==='待反馈'?'等待平台反馈，先查看进度，避免重复提交。':''
 const checklist=t.materials.map((m,i)=>`<label class="piece ${t.checked[i]?'prepared':''}"><input type="checkbox" data-material="${i}" data-key="${esc(t.key)}" ${t.checked[i]?'checked':''}><span>${esc(m)}</span></label>`).join('')
 const context=t.pid?project(t.pid).name+' · '+t.short:(a.subject||'个人')+' · '+t.short
 const caption=accountMode?(t.done?'修正记录':'记录办理结果'):t.record==='paper'?'更新办理进度':'更新发布记录'
 const note=t.note||follow.note
 const gov=link(t.official,t.record==='paper'&&t.short==='项目软著'?'去版权保护中心':'去平台办理','btn primary')||link(t.ref,'查看官方指引','btn primary')
 return '<section class="box stepCard">'+head+
 '<div class="stepArea"><div class="between">'+sub(context)+group(stepStatus(t))+'</div><h2>'+esc(t.title)+'</h2><p>'+esc(help+t.how)+'</p>'+
 (note?'<div class="memo">'+esc(note)+'</div>':'')+
 '<div class="between listlabel"><h3>准备材料 <small>'+t.count+' / '+t.materials.length+'</small></h3>'+group(t.ref!==t.official?link(t.ref,'官方说明'):'',accountMode?slim('personal:'+c,'注册资料库','lock'):'')+'</div><div class="pieces">'+checklist+'</div>'+
 sub('勾选即保存准备进度。材料按实际主体和官方页面核对，无需在这里提交原件。')+
 '</div><div class="between stepActions">'+group(gov,btn('steprecord',caption,'check'))+slim('stepmore','换个平台','sync')+'</div>'+
 (future?'<div class="stepFoot"><span>接下来</span>'+slim('stepselect:'+future.key,(future.pid?project(future.pid)?.name+' · ':'')+future.title)+'</div>':'')+'</section>'
}
function nextPage(){
 const state=currentSteps(),{plan,task:t}=state
 if(plan)focusedChannel=plan.c
 const extra=plan?.projects.filter(u=>u.key!==t?.key)||[]
 const more=extra.length?block('其他项目任务',sub('按项目分别办理'),extra.map(u=>`<button type="button" class="line" data-do="stepselect:${u.key}"><span class="grow"><b>${esc(project(u.pid).name)}</b>${sub(u.title)}</span>${stepStatus(u)}${icon('next')}</button>`).join('')):''
 return '<div class="stepLayout">'+stepRail(state)+'<div class="stepDetail">'+(plan?nextCard(plan,t)+more:blank('此筛选条件下没有任务。',btn('stepfilter:全部','查看全部平台')))+'</div></div>'
}
function stepReady(){
 const list=$('.stepList'),selected=$('.stepRow.selected')
 if(!list)return
 list.scrollTop=railTop
 if(selected){
 let a=selected.getBoundingClientRect(),b=list.getBoundingClientRect()
 if(a.top<b.top||a.bottom>b.bottom)list.scrollTop+=a.top-b.top-10
 }
 list.onscroll=()=>railTop=list.scrollTop
}
async function tickMaterial(key,index,yes){
 let t=currentSteps().task
 if(!t||key!==t.key||!Number.isInteger(index)||!t.materials[index])throw Error('步骤已更新，请重新选择')
 focusedStep=key
 await change(yes?'材料已勾选':'已取消勾选',s=>{
 if(t.paper){let f=s.papers[t.paper]??={state:'未开始'};const set=new Set(f.items||[]);if(yes)set.add(index);else set.delete(index);f.items=[...set]}
 else{const a=guideData(s,key),set=new Set(a.list||[]);if(yes)set.add(t.materials[index]);else set.delete(t.materials[index]);a.list=[...set]}
 },'',false)
}
function recordStep(t){
 if(t.record==='paper'){focusedStep='';return paper(t.paper)}
 if(t.record==='release'){focusedStep='';return release(keyOf(t.pid,t.c))}
 let {c,n,key}=t,meta=reminder(S,key)
 dialog(chan(c).name+' · '+t.short,tip('按平台真实结果登记。已完成或不适用的步骤会从待办中移出，随时可点上方步骤修正。')+
 field('state','平台办理结果',t.state,acctStates)+field('due','下次跟进日期',t.due,'date')+
 field('note','补件要求或跟进记录（不填证件、账号或密码）',meta.note,'area','maxlength="400"'),
 async f=>{
 const done=skippedStatus(f.state)
 const before=focusedStep
 focusedStep=done?'':key
 stepFilter='全部'
 try{await change(chan(c).name+' · '+t.short+'已更新',s=>{
 const ac=s.accounts[c]??={};ac.status=checks.map((_,i)=>i===n?f.state:(ac.status?.[i]||'未开始'))
 Object.assign(guideData(s,key),{due:done?'':f.due,note:f.note})
 })}catch(e){focusedStep=before;throw e}
 },'保存并继续')
}
async function stepAction(a,x,y){
 if(a==='next')return openNext(x,y)
 if(a==='stepchan'){focusedChannel=x;focusedStep='';render();return}
 if(a==='stepfilter'){stepFilter=x;focusedChannel='';focusedStep='';railTop=0;render();return}
 if(a==='stepselect'){focusedStep=x;render();return}
 if(a==='stepadd'){
 if(!S.projects.length)return needProject()
 return dialog('关联项目 · '+chan(x).name,field('pid','项目','',pidList())+sub('已有发布计划时将打开原记录。'),f=>{focusedStep='';stepFilter='全部';return release(keyOf(f.pid,x))},'继续')
 }
 const {plan,task,shown,plans}=currentSteps()
 if(a==='steprecord'&&task)return recordStep(task)
 if(a==='stepmore'){
 let i=shown.indexOf(plan)
 let p=[...shown.slice(i+1),...shown.slice(0,i)].find(p=>p.first)
 if(!p){stepFilter='全部';stepGroup='';p=plans.find(p=>p.first&&p!==plan)}
 if(!p){render();toast('没有其他待办平台');return}
 focusedChannel=p.c;focusedStep='';render()
 }
}

