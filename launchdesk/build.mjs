import {readFileSync as read,writeFileSync as write,mkdirSync,existsSync} from 'node:fs'
import {pathToFileURL} from 'node:url'
const text=p=>read(p,'utf8')
export function build(out=true){
 const code=['catalog','core','shell','stats','production','account','radar','guides','steps','app'].map(n=>text('web/'+n+'.js')).join('\n;\n')
 const library=Function(text('web/catalog.js')+';return library')()
 const monitors=Object.fromEntries(library.map(c=>[c.id,c.links[0]?.[1]||c.reg||c.consoleUrl]))
 const html='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer"><title>发条 Studio · 游戏发行中台</title><link rel="icon" href="data:,"><style>'+text('web/style.css')+text('web/steps.css')+'</style><body><div id="app">正在打开工作区…</div><dialog></dialog><div id="toast" role="status" hidden></div><script>\n"use strict";\n'+code.replaceAll('</script','<\\/script')+'\n</script></body></html>'
 Function(code)
 if(out){
 mkdirSync('dist/server',{recursive:true})
 if(existsSync('.openai/hosting.json')){mkdirSync('dist/.openai',{recursive:true});write('dist/.openai/hosting.json',text('.openai/hosting.json'))}
 write('dist/server/index.js','const html='+JSON.stringify(html)+',monitors='+JSON.stringify(monitors)+';\n'+text('src/api.mjs').replace('export {handle,readRSS}','')+'\n'+text('src/worker.js'))
 write('../LaunchDesk.html',html.replace('<script>','<script>window.standalone=true;</script><script>'))
 }
 return {html,monitors}
}
if(process.argv[1]&&pathToFileURL(process.argv[1]).href===import.meta.url)build()

