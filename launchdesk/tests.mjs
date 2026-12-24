import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {build} from './build.mjs'
import {handle,readRSS} from './src/api.mjs'
const {html,monitors}=build(false)
function app(){
 const code=html.split('<script>')[1].split('</script>')[0].replace(/init\(\)\s*$/,'')
 const stub={open:false,innerHTML:'',querySelector(){return {}},showModal(){this.open=true},close(){this.open=false},contains(){return false},append(){},classList:{remove(){}}}
 const document={querySelector(q){return ['.plot','.stepList','.stepRow.selected'].includes(q)?null:stub},querySelectorAll(){return []},addEventListener(){},body:stub}
 const ctx=Function('window','document','location','localStorage',code+';return {platformPlan,allPlans,currentSteps,recordStep,tickMaterial,openNext,library,empty,day,init,validState,demoData,render,run,get:()=>S,set:s=>S=s,pages:Object.keys(titles),goto:n=>{page=n;render();return document.body.innerHTML},stageBlocks,readCSV,validateRow,rowFrom,ratio,sum,applyRows,seal,unseal,derive,randomBytes,modal:()=>modalFn,real:()=>{demo=false;real=S},lockVault,saveVault,news,signalBox,editProject,release,measure,accountBox,paper,detail,open:()=>document.body.innerHTML}')
 const fields=new Map()
 return ctx({scrollTo(){}},document,{protocol:'file:'},{getItem:k=>fields.get(k)??null,setItem:(k,v)=>fields.set(k,v)})
}
test('27 个渠道及 10 个页面可生成含数据与空白视图',()=>{
 let a=app();assert.equal(a.library.length,27);assert.equal(a.pages.length,10)
 for(let data of [a.empty(),a.demoData()]){a.validState(data);a.set(data);for(let p of a.pages){let ui=a.goto(p);assert.ok(ui.includes('<main>'),p);assert.doesNotMatch(ui,/undefined|NaN/)}}
 
})
test('弹窗、项目和资料状态',async()=>{
 let a=app();a.set(a.demoData())
 for(let key of ['detail:p0','edit:p2','paper:p0@soft','account:wx','release:p0@wx','measure:p0@tap','signal:s0','tasks','guide','newchan','ideas','watch','import','snapshot','rate']){await a.run(key);assert.ok(a.open().includes('<form'))}
})
test('从新项目生成实际工作区记录，测试提审允许，正式发布阻断，再办理通过并记账',async()=>{
 let a=app();a.set(a.empty());a.real()
 a.editProject();await a.modal()({name:'示例体验',stage:'制作中',version:'1.0',type:'工具',hours:'8',cost:'5',budget:'12'})
 const pid=a.get().projects[0].id,k=pid+'@dy'
 a.release(k);await a.modal()({state:'备案测试提审',version:'1.0',date:a.day()})
 a.release(k);assert.throws(()=>a.modal()({state:'已上线',checked:'on'}),/软著/)
 a.paper(pid+'@soft');await a.modal()({state:'已通过',fee:''})
 a.paper(k);await a.modal()({state:'已通过',icp:'已通过',fee:''})
 a.release(k);await a.modal()({state:'已上线',checked:'on',version:'1.0',date:a.day()})
 a.measure(k);await a.modal()({k,date:a.day(),clicks:'11',revenue:'3.14'})
 assert.equal(a.get().metrics[0].revenue,3.14);assert.equal(a.get().metrics[0].paid,null)
 a.measure(k);await a.modal()({k,date:a.day(),clicks:'12',revenue:'4.00'});await a.modal()()
 assert.equal(a.get().metrics.length,1);assert.equal(a.get().metrics[0].clicks,12)
 assert.match(a.goto('数据分析'),/4\.00/)
})
test('平台隔离，软著不代替渠道资质，独家不得重发',()=>{
 let a=app(),d=a.demoData();a.set(d)
 let r={pid:'p0',c:'dy',checked:true}
 assert.equal(a.stageBlocks(r).length,2);d.papers['p0@dy']={state:'已通过'}
 assert.equal(a.stageBlocks(r).length,1);d.papers['p0@dy'].icp='已通过';assert.equal(a.stageBlocks(r).length,0)
 assert.ok(a.stageBlocks({...r,exclusive:true}).length)
 assert.equal(a.stageBlocks({...r,c:'wx'}).length,1)
 assert.equal(a.stageBlocks({pid:'p3',c:'itch'}).length,0)
})
test('区分未知和零，拒绝无效日报，解析带逗号与引号的 CSV',()=>{
 const a=app();assert.equal(a.sum([{n:null}],'n'),null);assert.equal(a.sum([{n:0}],'n'),0)
 assert.equal(a.ratio([{n:1,d:4},{d:100}],'n','d'),'25.0%')
 assert.throws(()=>a.validateRow({date:'2026-02-30',clicks:1}))
 assert.throws(()=>a.validateRow({date:a.day(),plays:4,done:5}))
 assert.deepEqual(a.readCSV('"one,two","a""b"\r\n三,四'),[['one,two','a"b'],['三','四']])
})
test('加密备份往返、错误口令与篡改密文失败',async()=>{
 const a=app(),salt=a.randomBytes(16),pass='example-only-test',key=await a.derive(pass,salt),v={identity:{name:'private-example'},pay:[],use:{}}
 const r=await a.seal(v,key,salt);assert.ok(!r.includes('private-example'));assert.deepEqual((await a.unseal(r,pass)).v,v)
 await assert.rejects(a.unseal(r,'wrong-password'))
 let t=JSON.parse(r);t.data=(t.data[0]==='A'?'B':'A')+t.data.slice(1);await assert.rejects(a.unseal(JSON.stringify(t),pass))
})
test('源站 RSS 清洗，服务入口、跨站拦截、版本冲突、文件和缺失授权',async()=>{
 let a=app(),rev='',value=null,blob=null;const store={read:()=>({rev,value}),write(v,r){if(r!==rev)return false;value=v;return rev='written'},save:(k,b)=>blob=b,load:()=>blob}
 let url='http://127.0.0.1:4187',endpoint=(p,method='GET',body,headers={})=>handle(new Request(url+p,{method,body,headers:{'X-Desk':'1',...headers}}),{},store,html,monitors)
 assert.equal((await endpoint('/')).status,200);assert.equal((await endpoint('/api/state','GET',undefined,{origin:'https://outside.example'})).status,403)
 let body=JSON.stringify({value:a.empty(),rev:''});assert.equal((await endpoint('/api/state','PUT',body)).status,200);assert.equal((await endpoint('/api/state','PUT',body)).status,409)
 assert.equal((await (await endpoint('/api/state')).json()).rev,'written')
 let path='/api/file/'+crypto.randomUUID();let data=new Uint8Array([80,75,3,4,5])
 assert.equal((await endpoint(path,'PUT',data)).status,200);assert.deepEqual(new Uint8Array(await (await endpoint(path)).arrayBuffer()),data)
 for(let src of ['X','Reddit'])assert.equal((await endpoint('/api/search?src='+src+'&q=game')).status,403)
 assert.equal((await endpoint('/api/monitor?c=unknown')).status,400)
 assert.equal(readRSS('<rss><item><title>a &amp; b</title><link>https://test.example</link></item></rss>','新闻')[0].title,'a & b')
})
test('搜索及文档变化监测，模拟平台响应',async t=>{
 t.mock.method(globalThis,'fetch',async(url,opts)=>new Response(url.includes('api.x.com')?'{"data":[{"text":"sample","id":"20"}]}':url.includes('reddit.com')?'{"data":{"children":[{"data":{"title":"post","permalink":"/test","created_utc":1234}}]}}':url.includes('algolia')?'{"hits":[{"title":"game","objectID":"12"}]}':url.includes('rss')||url.includes('feed')?'<rss><item><title>game</title><link>https://test.example</link></item></rss>':'<article>'+'public page '.repeat(55)+'</article>'))
 let r=async path=>handle(new Request('https://example.org/api/'+path,{headers:{'X-Desk':'1'}}),{X_BEARER_TOKEN:'test',REDDIT_ACCESS_TOKEN:'test',REDDIT_USER_AGENT:'example'},{},html,monitors)
 for(let src of ['新闻','英文新闻','Hacker News','itch.io','X','Reddit']){let result=await (await r('search?src='+encodeURIComponent(src)+'&q=game')).json();assert.equal(result.results.length,1,src)}
 let m=await (await r('monitor?c=tap')).json();assert.equal(m.hash.length,64)
})


test('模拟 itch.io 同步只保留汇总字段，不回传凭证和无关资料',async t=>{
 t.mock.method(globalThis,'fetch',async()=>new Response(JSON.stringify({games:[{title:'Example',id:7,views_count:2,secret:'private',earnings:[{amount:125,currency:'USD',amount_formatted:'$1.25'}]}]})))
 const r=await handle(new Request('http://127.0.0.1:4187/api/itch',{headers:{'X-Desk':'1'}}),{ITCH_API_KEY:'private'},{},html,monitors)
 const s=await r.text();assert.ok(!s.includes('private'));assert.equal(JSON.parse(s).games[0].views_count,2)
})
test('实用工作区的初始化、平台关联、词表及档案空状态',async()=>{
 let a=app();await a.init();await a.run('switch')
 await a.run('account:tap');await a.modal()({alias:'测试',s0:'已完成',s1:'进行中'})
 assert.equal(a.get().accounts.tap.status[0],'已完成')
 await a.run('watch');await a.modal()({words:'test\ntest\nword',site0:'tap',auto:'on'})
 assert.deepEqual(a.get().watch,['test','word']);assert.deepEqual(a.get().monitor,['tap'])
 assert.match(a.goto('身份与收款'),/创建资料库/)
 assert.match(a.goto('数据与设置'),/导出工作区/)
})

test('所有渠道均有第一张材料卡，旧工作区和新增平台可直接使用',()=>{
 let a=app(),s=a.empty()
 delete s.prep
 s.custom.push({id:'custom1',name:'自建测试平台',group:'其他',consoleUrl:'https://example.org/',links:[],mini:false})
 a.set(s);a.validState(s)
 let p=a.allPlans()
 assert.equal(p.length,28)
 for(let t of p){assert.equal(t.first.n,0);assert.ok(t.first.materials.length>=2);assert.ok(t.first.official||t.first.ref)}
 assert.equal(a.platformPlan('toy').total,2)
 assert.match(a.platformPlan('tap').acct[1].materials.join(),/身份证/)
 assert.match(a.platformPlan('ks').first.title,/企业/)
 assert.equal(a.platformPlan('crazy').acct[2].n,2)
 assert.equal(a.platformPlan('poki').acct[2].n,3)
})
test('勾选首份材料后平台不切换，刷新保留，审核完成才推进，待确认不会当成完成',async()=>{
 let a=app();a.set(a.empty());a.real();a.openNext()
 await a.run('stepfilter:未开始')
 let t=a.currentSteps().task
 assert.equal(t.c,'tap')
 await a.tickMaterial(t.key,0,true)
 assert.equal(a.currentSteps().task.c,'tap')
 assert.equal(a.currentSteps().task.count,1)
 assert.equal(a.platformPlan('tap').done,0)
 await a.init()
 assert.equal(a.platformPlan('tap').first.count,1)
 a.recordStep(t);await a.modal()({state:'已提交',due:a.day(),note:'测试登记'})
 assert.equal(a.currentSteps().task.n,0)
 assert.equal(a.platformPlan('tap').done,0)
 a.recordStep(a.currentSteps().task);await a.modal()({state:'已完成',note:''})
 assert.equal(a.currentSteps().task.n,1)
 assert.equal(a.currentSteps().task.count,0)
 assert.equal(a.platformPlan('wx').done,0)
 await a.run('stepselect:account@tap@0')
 assert.equal(a.currentSteps().task.count,1)
 assert.equal(a.currentSteps().task.done,true)
})
test('可修正不适用项目，平台做完后可转下一家，记录与原有账号管理互通',async()=>{
 let a=app();a.set(a.empty());a.real();a.openNext('toy')
 a.recordStep(a.currentSteps().task);await a.modal()({state:'已完成'})
 a.recordStep(a.currentSteps().task);await a.modal()({state:'不适用'})
 assert.equal(a.currentSteps().plan.group,'已完成');assert.equal(a.currentSteps().task,undefined)
 await a.run('stepmore');assert.notEqual(a.currentSteps().plan.c,'toy')
 a.openNext('toy');await a.run('stepselect:account@toy@1')
 a.recordStep(a.currentSteps().task);await a.modal()({state:'需补充',note:'回执',due:a.day()})
 assert.equal(a.get().accounts.toy.status[1],'需补充');assert.equal(a.allPlans()[0].c,'toy')
})
test('项目卡跟随软著、测试包、抖音分步备案、其他资质和审核回执',async()=>{
 let a=app(),s=a.demoData()
 s.accounts.dy.status=['已完成','已完成','已完成','已完成']
 delete s.papers['p1@soft']
 a.set(s);a.openNext('dy')
 let t=()=>a.currentSteps().task
 assert.equal(t().paper,'p1@soft');await a.tickMaterial(t().key,0,true)
 assert.deepEqual(a.get().papers['p1@soft'].items,[0]);assert.equal(a.get().papers['p1@soft'].state,'未开始')
 a.recordStep(t());await a.modal()({state:'已通过',fee:'',m0:'on'})
 assert.match(t().title,/上传备案/)
 const save=async state=>{a.recordStep(t());await a.modal()({state,version:'1',date:a.day(),checked:state==='待正式提审'||state==='正式审核中'||state==='已上线'?'on':''})}
 await save('已上传测试包');assert.match(t().title,/提交备案测试/)
 await save('备案测试提审');assert.equal(t().paper,'p1@dy')
 a.recordStep(t());await a.modal()({state:'已通过',icp:'待核验',fee:''})
 assert.ok(t().icp)
 a.recordStep(t());await a.modal()({state:'已通过',icp:'已通过',fee:''})
 assert.match(t().title,/资质/)
 await save('待正式提审');assert.match(t().title,/提审和正式发布/)
 await save('正式审核中');assert.match(t().title,/审核结果/)
 await save('已上线');assert.equal(a.currentSteps().plan.group,'已完成')
})
test('补正和到期优先，材料备忘转义，不把实名内容引入工作区',async()=>{
 const a=app(),s=a.demoData();a.set(s)
 assert.equal(a.allPlans()[0].c,'wx')
 assert.equal(a.platformPlan('tap').first.state,'需补正')
 a.openNext('wx');let t=a.currentSteps().task
 await a.tickMaterial(t.key,1,true)
 assert.deepEqual(a.get().papers['p0@wx'].items,[1]);assert.equal(a.get().papers['p0@tap'].items,undefined)
 a.openNext('itch','account@itch@3')
 a.recordStep(a.currentSteps().task);await a.modal()({state:'需补充',note:'<script>无效</script>'})
 assert.doesNotMatch(a.goto('下一步'),/<script>无效/)
 assert.equal('vault' in a.get(),false)
})
