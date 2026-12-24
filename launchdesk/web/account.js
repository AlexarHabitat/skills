function platformPage(){
 let a=platforms().filter(c=>(F.cat==='全部'||c.group===F.cat)&&(F.filters==='全部'||(F.filters==='已注册')===(account(c.id).status?.[0]==='已完成'))&&c.name.toLowerCase().includes(F.keyword.toLowerCase()))
 return '<div class="between">'+tabs('cat',['全部',...new Set(platforms().map(c=>c.group))],F.cat)+group(pick('filters',['全部','已注册','未完成注册'],F.filters),btn('find','搜索平台','search'))+'</div>'+
 block('渠道库 · '+a.length,slim('go:身份与收款','注册资料库','lock'),a.length?table(['平台','渠道类型','变现方式','注册','实名','收款',''],a.map(c=>{let a=account(c.id);return tr(named(c.id),esc(c.group),esc(c.money),...[0,1,2].map(i=>tag(a.status?.[i]||'未开始')),group(btn('next:'+c.id,'下一步','','btn nextMini'),slim('account:'+c.id,'管理'),link(panel(c.id),a.consoleUrl||['tap','wx','dy','ks','itch','poki','crazy','playgama','yandex','gd','gm','toy','ng'].includes(c.id)?'控制台':'入口')))}).join('')):blank('暂无匹配的平台'))+sub('入口包括开发者控制台、合作申请及公开文档。入驻规则、活动期限和收款资格请以当期官方说明为准。')
}
function newChan(signal){
 dialog('新增平台',field('name','平台名称',signal?.title,'text','required maxlength="70"')+field('group','发行方向','海外直发',['小游戏','海外直发','聚合分发','内容与流量','条件准入'])+field('reg','入驻或资料链接',signal?.url,'url','required')+field('consoleUrl','官方控制台','','url')+field('money','收益渠道','','text','required')+field('hint','主体、审核、扶持与结算说明',signal?.note,'area')+sub('选择“小游戏”会启用软著与本渠道备案检查。'),f=>{
 if(!f.name.trim()||platforms().some(c=>c.name.toLowerCase()===f.name.trim().toLowerCase())||!safeUrl(f.reg))throw Error('请检查名称是否重复和入驻地址是否正确')
 return change('新平台已加入',s=>s.custom.unshift({...f,id:id(),name:f.name.trim(),short:f.name[0],color:'#5055b8',links:[],mini:f.group==='小游戏'}),'平台与账号')
 })
}
function accountBox(c){
 const x=chan(c),a=account(c),status=acctStates
 dialog(x.name+' · 入驻管理',group(tag(x.group),tag(x.money,'purple'),link(x.reg||x.consoleUrl,'注册 / 入驻'),link(panel(c),'平台入口'))+tip(esc(x.hint))+
 group(slim('next:'+c,'下一步','list'),...x.links.map(([t,u])=>link(u,t)),slim('personal:'+c,'调用本机注册资料','lock'))+
 '<div class="fields">'+field('alias','账号别名（非密码）',a.alias)+field('devId','开发者 ID',a.devId)+field('consoleUrl','我的控制台地址',a.consoleUrl,'url','placeholder="可保存登录后常用页面，勿含令牌"','full')+
 checks.map((t,i)=>field('s'+i,t+'状态',a.status?.[i],status)).join('')+field('subject','注册主体',a.subject,['个人','个体工商户','企业','待确认'])+field('method','结算方式',a.method,['待确认','人民币银行转账','国际电汇','PayPal','Payoneer','支付宝','微信支付','其他','无直接收益'])+field('time','审核用时 / 难度',a.time)+field('threshold','最低付款额与周期',a.threshold)+field('note','准入条件、流量扶持、变现要求（请勿录入证件或账号）',a.note,'area','','full')+'</div>'+sub('验证与绑定在官方平台操作，此处按实际结果登记。需保存实名或完整收款账号时请使用加密资料库。'),f=>{
 if(f.consoleUrl&&!safeUrl(f.consoleUrl))throw Error('请输入有效的控制台地址')
 return change('平台状态已更新',s=>s.accounts[c]={...s.accounts[c],...f,status:checks.map((_,i)=>f['s'+i])})
 },'保存平台资料',true)
}
const personalFields=[['name','证件姓名'],['en','英文 / 拼音姓名'],['country','国家或地区'],['kind','证件类型'],['number','证件号码'],['expires','证件有效期'],['phone','手机号码'],['email','注册邮箱'],['address','联系地址'],['zip','邮编'],['addressEn','英文地址'],['company','主体 / 工作室名称']]
const payFields=[['alias','账户别名'],['via','收款方式'],['owner','账户持有人'],['currency','结算币种'],['number','银行账号或收款邮箱'],['bank','银行名称及分行'],['swift','SWIFT / BIC'],['region','开户地区']]
const vKey='launchdesk-sealed-v1'
let vault=null,vaultKey=null,salt=null,expiry=null,lastSeal=null,restoreRaw=null
const bytes64=bytes=>btoa(Array.from(new Uint8Array(bytes),c=>String.fromCharCode(c)).join(''))
const un64=t=>Uint8Array.from(atob(t),c=>c.charCodeAt(0))
const enc=new TextEncoder()
const randomBytes=n=>crypto.getRandomValues(new Uint8Array(n))
async function derive(pass,s){
 let secret=await crypto.subtle.importKey('raw',enc.encode(pass),'PBKDF2',false,['deriveKey'])
 return crypto.subtle.deriveKey({name:'PBKDF2',salt:s,iterations:600000,hash:'SHA-256'},secret,{name:'AES-GCM',length:256},false,['encrypt','decrypt'])
}
async function seal(v,k,s){
 let iv=randomBytes(12)
 return JSON.stringify({format:'desk-vault-1',salt:bytes64(s),iv:bytes64(iv),data:bytes64(await crypto.subtle.encrypt({name:'AES-GCM',iv},k,enc.encode(JSON.stringify(v))))})
}
async function unseal(raw,pass){
 const r=JSON.parse(raw);if(r.format!=='desk-vault-1')throw Error('格式错误')
 const salt=un64(r.salt),k=await derive(pass,salt),v=JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:un64(r.iv)},k,un64(r.data))))
 if(!v.identity||!Array.isArray(v.pay)||!v.use)throw Error('格式错误')
 return {v,k,salt}
}
function timer(){if(!vault)return;clearTimeout(expiry);expiry=setTimeout(()=>{lockVault();if(page==='身份与收款'){closeBox();render();toast('资料库已自动锁定')}},180000)}
function lockVault(){clearTimeout(expiry);vault=null;vaultKey=null;salt=null;lastSeal=null;restoreRaw=null}
async function saveVault(v){
 if(!vaultKey)throw Error('资料库已锁定')
 const raw=await seal(v,vaultKey,salt)
 if(storage.get(vKey)!==lastSeal)throw Error('另一个窗口已更新资料，请重新解锁')
 storage.set(vKey,raw);lastSeal=raw;vault=v;timer();closeBox();render();toast('已在此浏览器加密保存')
}
function unlock(raw=null){
 if(demo){flip();navigate('身份与收款');return}
 if(!window.isSecureContext||!crypto.subtle)throw Error('请使用本机服务或 HTTPS 页面')
 const previous=storage.get(vKey),saved=raw||previous
 dialog(raw?'从加密备份恢复':saved?'解锁个人资料':'创建本机资料库',tip(raw?'恢复将替换当前浏览器中的资料，请先备份。需输入备份对应的口令。':saved?'解锁后 3 分钟无操作将自动上锁。':'使用独立长口令。口令不会保存，忘记后无法恢复。')+field('pass','资料库口令','','password','required minlength="12" maxlength="256" placeholder="至少 12 位"')+(!saved?field('again','再次输入','','password','required'):'')+(raw&&previous?check('agree','我已有旧资料备份，确认替换'):''),async f=>{
 if(raw&&previous&&!f.agree)throw Error('请确认替换')
 if(!saved&&f.pass!==f.again)throw Error('两次口令不一致')
 let opened
 if(saved){try{opened=await unseal(saved,f.pass)}catch{throw Error('口令错误或备份不完整')}}
 else{const salt=randomBytes(16);opened={v:{identity:{},pay:[],use:{}},k:await derive(f.pass,salt),salt}}
 if(page!=='身份与收款'||!$('dialog').open||document.hidden)return
 let sealed=saved||await seal(opened.v,opened.k,opened.salt)
 if(storage.get(vKey)!==previous)throw Error('资料已变更，请重试')
 storage.set(vKey,sealed);vault=opened.v;vaultKey=opened.k;salt=opened.salt;lastSeal=sealed;timer();closeBox();render()
 },raw?'验证并恢复':saved?'解锁':'创建')
}
function vaultRows(obj,fields,key){return fields.filter(([k])=>obj?.[k]).map(([k,t])=>{
 let s=obj[k];return `<div class="line"><span>${t}</span><b class="grow">${esc(s.length>5?'•••• '+s.slice(-4):'••••')}</b>${slim('vcopy:'+key+':'+k,'复制','copy')}</div>`}).join('')||blank('尚未填写，按注册需要添加资料')}
function personal(){
 if(demo)return block('本机加密资料库','',blank('演示区不接收真实身份与收款信息。',primary('unlock','进入我的工作区','lock')))
 let have=!!storage.get(vKey)
 if(!vault)return block('本机加密资料库',tag('已锁定'),'<div class="start"><div><i class="badge lilac">'+icon('lock',26)+'</i><h2>'+(have?'解锁后使用注册资料':'为注册准备一份个人资料')+'</h2><p>实名信息、地址与多个收款账户只保存在当前浏览器，使用独立口令加密。可以按平台选择账户，逐项复制到官方表单。</p>'+group(primary('unlock',have?'解锁资料库':'创建资料库','lock'),btn('restorevault','恢复备份','upload'),have?btn('backupvault','备份密文','download'):'')+'</div></div>')+tip('不收集证件照片、密码、验证码、银行卡安全码。清除站点数据或更换设备前请备份密文。请在可信设备使用，剪贴板内容可能被系统保留。')
 let a=vault.use[accountFocus]||'',pm=vault.pay.find(x=>x.id===a)
 return '<div class="between">'+group(tag('已解锁','green'),sub('3 分钟无操作或页面隐藏时上锁'))+group(btn('backupvault','备份密文','download'),primary('lock','立即锁定','lock'))+'</div>'+
 block('注册时使用',accountFocus?group(link(chan(accountFocus)?.reg||panel(accountFocus),'前往官方入口'),slim('account:'+accountFocus,'登记验证结果'),slim('next:'+accountFocus,'回到任务卡','list')):'',group(pick('focus',[['','选择注册平台'],...platformList()],accountFocus),pick('pay',[['','指定收款账号'],...vault.pay.map((x,i)=>[x.id,x.alias||'收款账户 '+(i+1)])],a))+sub(accountFocus?'当前平台收款账户　'+(pm?.alias||'尚未指定')+'。注册与核验请在平台完成。':'选择平台后可关联一个默认收款账户。'))+
 '<div class="twin">'+block('实名与联系信息',slim('vedit:identity','编辑','edit'),vaultRows(vault.identity,personalFields,'identity'))+block('收款账户',slim('vedit:new','新增账户','plus'),vault.pay.length?[...vault.pay].sort((x,y)=>Number(y.id===a)-Number(x.id===a)).map(x=>'<div class="between"><b>'+esc(x.alias||'收款账户')+'</b>'+group(x.id===a?tag('当前平台','green'):'',slim('vedit:'+x.id,'编辑'))+'</div>'+vaultRows(x,payFields,x.id)).join(''):blank('可分别登记本地收款和海外收款信息。'))+'</div>'+tip('点击复制会将完整字段写入系统剪贴板。请在可信网页粘贴。备份口令不可找回。')
}
function editVault(key){
 let personal=key==='identity',a=personal?vault.identity:vault.pay.find(x=>x.id===key)||{},fields=personal?personalFields:payFields
 dialog(personal?'实名与联系信息':'收款账户',tip('资料仅供本人注册时调用。请勿保存密码、动态码、CVV 或私钥。')+'<div class="fields">'+fields.map(([k,t])=>field(k,t,a[k],'text','maxlength="300" '+(k==='alias'?'required':''))).join('')+'</div>',async f=>{
 let v=structuredClone(vault);if(personal)v.identity=f;else if(key==='new')v.pay.push({...f,id:id()});else v.pay[v.pay.findIndex(x=>x.id===key)]={...f,id:key}
 await saveVault(v)
 },'加密保存',true)
}
async function vaultAction(action,x,k){
 if(action==='unlock')return unlock()
 if(action==='lock'){lockVault();render();return}
 if(action==='backupvault')return download('个人资料加密备份.json',storage.get(vKey),'application/json')
 if(action==='restorevault')return dialog('选择密文备份',field('file','备份文件','','file','required accept=".json"'),async f=>{if(f.file.size>2e6)throw Error('文件过大');unlock(await f.file.text())},'继续')
 if(!vault)throw Error('请先解锁')
 if(action==='vedit')return editVault(x)
 if(action==='vcopy'){let d=x==='identity'?vault.identity:vault.pay.find(t=>t.id===x);return copy(d[k])}
}
document.addEventListener('visibilitychange',()=>{if(document.hidden&&page==='身份与收款'){lockVault();closeBox();render()}})
for(let e of ['keydown','pointerdown','input'])document.addEventListener(e,timer)

