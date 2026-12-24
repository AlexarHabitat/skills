import http from 'node:http'
import { mkdirSync,readFileSync,writeFileSync,renameSync,existsSync } from 'node:fs'
import {randomUUID} from 'node:crypto'
import {fileURLToPath} from 'node:url'
import {handle} from './src/api.mjs'
import {build} from './build.mjs'
import {spawn} from 'node:child_process'
const root=fileURLToPath(new URL('.',import.meta.url))
process.chdir(root)
const {html,monitors}=build(false)
const port=Number(process.env.DESK_PORT||4187)
const base='http://127.0.0.1:'+port
mkdirSync('data',{recursive:true})
const state='data/workspace.json'
const store={
 read(){return existsSync(state)?JSON.parse(readFileSync(state,'utf8')):{rev:'',value:null}},
 write(value,rev){if(rev!==this.read().rev)return false;let next=randomUUID();writeFileSync(state+'.tmp',JSON.stringify({rev:next,value}),{mode:0o600});renameSync(state+'.tmp',state);return next},
 save(id,v){let file='data/'+id+'.zip';if(existsSync(file))return false;writeFileSync(file,v,{flag:'wx',mode:0o600});return true},
 load(id){let file='data/'+id+'.zip';return existsSync(file)?readFileSync(file):null}
}
const server=http.createServer(async(req,res)=>{
 try{
 if(req.headers.host!==base.slice(7)||!req.url.startsWith('/')||req.url.startsWith('//')){res.writeHead(403).end();return}
 let chunks=[],n=0
 for await(let data of req){n+=data.length;if(n>52428800){res.writeHead(413).end();return}chunks.push(data)}
 const request=new Request(base+req.url,{method:req.method,headers:req.headers,body:n?Buffer.concat(chunks):undefined})
 const r=await handle(request,process.env,store,html,monitors)
 res.writeHead(r.status,Object.fromEntries(r.headers));res.end(Buffer.from(await r.arrayBuffer()))
 }catch{res.writeHead(500).end()}
})
server.on('error',e=>{console.error(e.code==='EADDRINUSE'?'端口被占用，请检查是否已启动 '+base:e.code);process.exitCode=1})
server.listen(port,'127.0.0.1',()=>{console.log('LaunchDesk  '+base+'  ·  Ctrl+C 停止服务')
 if(process.argv.includes('--open')&&process.platform==='win32')spawn('explorer.exe',[base],{stdio:'ignore'}).unref()
})

