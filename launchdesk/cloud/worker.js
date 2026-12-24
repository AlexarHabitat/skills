import {Buffer} from 'node:buffer'
export default {async fetch(request,env){
 const auth='Basic '+btoa('desk:'+env.PASSWORD)
 const actual=request.headers.get('authorization')||''
 if(!env.PASSWORD||actual.length!==auth.length||!crypto.subtle.timingSafeEqual(Buffer.from(actual),Buffer.from(auth)))
 return new Response('请登录发条 Studio',{status:401,headers:{'WWW-Authenticate':'Basic realm="LaunchDesk"','Cache-Control':'no-store'}})
 const db=env.DB,q=(sql,...args)=>db.prepare(sql).bind(...args)
 const path=new URL(request.url).pathname
 if(path==='/api/storage'&&request.method==='GET'&&request.headers.get('X-Desk')==='1'){
 const {results,meta}=await db.prepare("SELECT count(distinct k) packages,coalesce(sum(bytes),0) packageBytes FROM chunks WHERE k!='state'").all()
 return response({provider:'Cloudflare D1',databaseBytes:meta.size_after,...results[0]})
 }
 const part=1024*1024
 async function write(k,data,prev){
 const rev=crypto.randomUUID(),batch=[]
 // Replace chunk zero only if the client has the latest revision.
 batch.push(q('INSERT INTO chunks SELECT ?,0,?,?,? WHERE ?=\'\' OR EXISTS(SELECT 1 FROM chunks WHERE k=? AND n=0 AND rev=?) ON CONFLICT(k,n) DO UPDATE SET rev=excluded.rev,data=excluded.data,bytes=excluded.bytes WHERE chunks.rev=?',
 k,rev,data.subarray(0,part).toString('base64'),data.length,prev,k,prev,prev))
 if(prev)batch.push(q('DELETE FROM chunks WHERE k=? AND n>0 AND rev=? AND EXISTS(SELECT 1 FROM chunks WHERE k=? AND n=0 AND rev=?)',k,prev,k,rev))
 for(let i=part;i<data.length;i+=part) batch.push(q('INSERT INTO chunks SELECT ?,?,?,?,0 WHERE EXISTS(SELECT 1 FROM chunks WHERE k=? AND n=0 AND rev=?)',k,i/part,rev,data.subarray(i,i+part).toString('base64'),k,rev))
 return (await db.batch(batch))[0].meta.changes?rev:null
 }
 const store={
 async read(){
 const {results}=await db.prepare("SELECT rev,data FROM chunks WHERE k='state' ORDER BY n").all()
 return results.length?{rev:results[0].rev,value:JSON.parse(Buffer.concat(results.map(r=>Buffer.from(r.data,'base64'))).toString())}:{rev:'',value:null}
 },
 write:(v,r)=>write('state',Buffer.from(JSON.stringify(v)),r),
 save:(id,v)=>write(id,Buffer.from(v.buffer,v.byteOffset,v.length),''),
 async load(id){
 const first=await q('SELECT data,bytes FROM chunks WHERE k=? AND n=0',id).first()
 if(!first)return null
 let n=0
 return new ReadableStream({async pull(c){
 const row=n?await q('SELECT data FROM chunks WHERE k=? AND n=?',id,n).first():first
 c.enqueue(Buffer.from(row.data,'base64'))
 if(++n*part>=first.bytes)c.close()
 }})
 }}
 return handle(request,env,store,html,monitors)
}}
