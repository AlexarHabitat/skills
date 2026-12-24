async function run(key){
 let [a,x,y]=key.split(':'),s=S.signals.find(t=>t.id===x)
 if(a==='next'||a.startsWith('step'))return stepAction(a,x,y)
 switch(a){
 case 'go': if(x!==page)lockVault();return navigate(x)
 case 'menu':return document.body.classList.toggle('navOpen')
 case 'switch':if(demo){flip();return}return flip()
 case 'reload':return location.reload()
 case 'find':return showFind()
 case 'set':return setFilter(x,y)
 case 'tasks':return dialog('全部待办',group(primary('next','按平台继续办理','list'))+taskList(upcoming()))
 case 'close':return closeBox()
 case 'ideas':return ideaBox()
 case 'idea':return editProject('',+x)
 case 'edit':return editProject(x)
 case 'detail':return detail(x)
 case 'upload':return upload(x)
 case 'file':return getPack(x)
 case 'brief':return download(project(x).name+'-制作任务.md',brief(project(x)))
 case 'release':return release(x)
 case 'paper':return paper(x)
 case 'guide':return guide()
 case 'manifest':return manifest(x)
 case 'account':return accountBox(x)
 case 'newchan':return newChan()
 case 'personal':accountFocus=x;navigate('身份与收款');return
 case 'measure':return measure(x)
 case 'itch':return syncItch()
 case 'watchrun':return watchBatch()
 case 'snapshot':return snapshot()
 case 'csv':return csv()
 case 'template':return csv(true)
 case 'import':return importCSV()
 case 'watch':return watch()
 case 'q':return lookup(decodeURIComponent(x))
 case 'scout':return scout()
 case 'scoutq':navigate('情报雷达');return lookup(suggest[+x],+x===2?'英文新闻':'新闻')
 case 'savehit':return signalBox('',results[+x])
 case 'signal':return signalBox(x)
 case 'convert':return editProject('',undefined,s)
 case 'convertc':return newChan(s)
 case 'rate':return dialog('人工时薪',num('rate','每小时成本（元）',S.rate),f=>change('已更新成本口径',s=>s.rate=+f.rate))
 case 'export':return download('发行中台-'+day()+'.json',JSON.stringify(S,null,2),'application/json')
 case 'restore':return restore()
 default:return vaultAction(a,x,y)
 }
}
document.addEventListener('click',e=>{const b=e.target.closest('[data-do]');if(!b)return;e.preventDefault();run(b.dataset.do).catch(err=>toast(err.message))})
document.addEventListener('change',async e=>{
 if(e.target.dataset.material!==undefined){
   if(busy){e.target.checked=!e.target.checked;toast('正在保存，请稍候');return}
   const box=e.target
   try{await tickMaterial(box.dataset.key,+box.dataset.material,box.checked)}catch(error){box.checked=!box.checked;toast(error.message)}
   return
 }
 const k=e.target.dataset.pick;if(!k)return
 const v=e.target.value
 if(k==='stepGroup'){stepGroup=v;focusedChannel='';focusedStep='';stepFilter='全部';railTop=0;render();return}
 if(k==='searchSource'){searchSource=v;return}
 if(k==='focus'){accountFocus=v;render();return}
 if(k==='pay'){try{if(!accountFocus)throw Error('请先选择注册平台');const copy=structuredClone(vault);copy.use[accountFocus]=v;await saveVault(copy)}catch(e){toast(e.message);render()}return}
 setFilter(k,v)
})
document.addEventListener('submit',e=>{if(e.target.id==='lookup'){e.preventDefault();lookup(new FormData(e.target).get('query')).catch(e=>toast(e.message))}})
document.addEventListener('keydown',e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();if(!$('dialog').open)showFind()}})
$('dialog').oncancel=e=>{e.preventDefault();closeBox()}
$('dialog').onclick=e=>{if(e.target===$('dialog')){const b=e.target.getBoundingClientRect();if(e.clientX<b.x||e.clientX>b.right||e.clientY<b.y||e.clientY>b.bottom)closeBox()}}
init()

