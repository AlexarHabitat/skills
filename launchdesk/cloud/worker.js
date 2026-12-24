import {Buffer} from 'node:buffer'
const limit=10_000_000_000
async function bucketUsage(bucket){
 let packages=0,packageBytes=0,cursor
 do{
 const page=await bucket.list({cursor})
 for(const obj of page.objects){packages++;packageBytes+=obj.size}
 cursor=page.truncated?page.cursor:undefined
 }while(cursor)
 return {packages,packageBytes}
}
export default {async fetch(request,env){
 const auth='Basic '+btoa('desk:'+env.PASSWORD)
 const actual=request.headers.get('authorization')||''
 if(!env.PASSWORD||actual.length!==auth.length||!crypto.subtle.timingSafeEqual(Buffer.from(actual),Buffer.from(auth)))
 return new Response('请登录发条 Studio',{status:401,headers:{'WWW-Authenticate':'Basic realm="LaunchDesk"','Cache-Control':'no-store'}})
 const db=env.DB,q=(sql,...args)=>db.prepare(sql).bind(...args)
 const path=new URL(request.url).pathname
 if(path==='/api/storage'&&request.method==='GET'&&request.headers.get('X-Desk')==='1'){
 const {results,meta}=await db.prepare("SELECT count(distinct k) packages,coalesce(sum(bytes),0) packageBytes FROM chunks WHERE k!='state'").all()
 const usage=await bucketUsage(env.PACKAGES)
 const {reserved}=await db.prepare('SELECT coalesce(sum(size),0) reserved FROM r2_uploads').first()
 return response({provider:'Cloudflare R2 Standard + D1',databaseBytes:meta.size_after,legacyPackages:results[0].packages,...usage,limitBytes:limit,remainingBytes:Math.max(0,limit-Math.max(reserved,usage.packageBytes)),warning:usage.packageBytes>=limit*.8})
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
 async save(id,v){
 if(await q('SELECT 1 FROM chunks WHERE k=?',id).first())return false
 // Reserve atomically so concurrent uploads cannot overrun the application budget.
 const result=await q('INSERT OR IGNORE INTO r2_uploads(id,size) SELECT ?,? WHERE (SELECT coalesce(sum(size),0) FROM r2_uploads)+?<=?',id,v.length,v.length,limit).run()
 if(!result.meta.changes){
 if(await q('SELECT 1 FROM r2_uploads WHERE id=?',id).first())return false
 throw Error('R2_LIMIT')
 }
 let saved=false
 try{
 const usage=await bucketUsage(env.PACKAGES)
 if(usage.packageBytes+v.length>limit)throw Error('R2_LIMIT')
 const obj=await env.PACKAGES.put('packages/'+id+'.zip',v,{onlyIf:{etagDoesNotMatch:'*'},httpMetadata:{contentType:'application/zip'}})
 if(!obj)return false
 saved=true
 await q('UPDATE r2_uploads SET ready=1 WHERE id=?',id).run()
 return true
 }finally{
 if(!saved)await q('DELETE FROM r2_uploads WHERE id=? AND ready=0',id).run()
 }
 },
 async load(id){
 const obj=await env.PACKAGES.get('packages/'+id+'.zip')
 if(obj)return obj.body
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

