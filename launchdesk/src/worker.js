export default {async fetch(request,env){
 const user=request.headers.get('oai-authenticated-user-id')
 if(!user||!env.BUCKET)return new Response('请使用私有站点账号登录',{status:403})
 const base=encodeURIComponent(user)+'/',key=base+'desk.json',b=env.BUCKET
 const store={
 async read(){const obj=await b.get(key);return obj?{value:await obj.json(),rev:obj.etag}:{value:null,rev:''}},
 async write(value,rev){const obj=await b.put(key,JSON.stringify(value),{onlyIf:rev?{etagMatches:rev}:{etagDoesNotMatch:'*'}});return obj?.etag},
 async save(id,v){return b.put(base+id,v,{onlyIf:{etagDoesNotMatch:'*'}})},
 async load(id){return (await b.get(base+id))?.body}
 }
 return handle(request,env,store,html,monitors)
}}
