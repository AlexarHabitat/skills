const response=(v,status=200)=>Response.json(v,{status,headers:{'cache-control':'no-store','X-Content-Type-Options':'nosniff'}})
const err=(error,status=400)=>response({error},status)
function clean(s){return String(s??'').replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g,'$1').replace(/<[^>]*>/g,' ').replace(/&amp;/g,'&').replace(/&quot;/g,'"').replace(/&#39;|&apos;/g,"'").replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/\s+/g,' ').trim()}
const when=d=>isNaN(Date.parse(d))?'':new Date(d).toISOString().slice(0,10)
function readRSS(text,src){
 if(!/<rss\b|<feed\b/i.test(text))throw Error('无法解析此信息源')
 return Array.from(text.matchAll(/<item\b[^>]*>([\s\S]*?)<\/item>/gi),([,it])=>{
 const tag=k=>clean(it.match(new RegExp('<'+k+'(?:\\s[^>]*)?>([\\s\\S]*?)</'+k+'>','i'))?.[1])
 return {title:tag('title'),url:tag('link'),date:when(tag('pubDate')),source:tag('source')||src}
 })
}
async function remote(url,headers={}){
 let r;try{r=await fetch(url,{headers,redirect:'error',signal:AbortSignal.timeout(12000)})}catch{throw Error('来源网络不可达或超时')}
 if(!r.ok)throw Error('来源暂不可用（HTTP '+r.status+'）')
 let reader=r.body.getReader(),n=0,s='',dec=new TextDecoder()
 while(true){let {done,value}=await reader.read();if(done)break;n+=value.length;if(n>3500000){await reader.cancel();throw Error('来源响应过大')}s+=dec.decode(value,{stream:true})}return s+dec.decode()
}
async function search(u,env){
 let q=u.searchParams.get('q')?.trim(),src=u.searchParams.get('src'),hits=[]
 if(!q||q.length>120)return err('请填写 1 至 120 字的关键词')
 const term=encodeURIComponent(q)
 if(src==='新闻'||src==='英文新闻'){
 const lang=src==='新闻'?'hl=zh-CN&gl=CN&ceid=CN:zh-Hans':'hl=en-US&gl=US&ceid=US:en'
 hits=readRSS(await remote('https://news.google.com/rss/search?q='+term+'&'+lang),src)
 }else if(src==='itch.io'){
 hits=readRSS(await remote('https://itch.io/feed/new.xml'),src).filter(r=>r.title.toLowerCase().includes(q.toLowerCase()))
 }else if(src==='Hacker News'){
 hits=JSON.parse(await remote('https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=20&query='+term)).hits.map(h=>({title:h.title,date:when(h.created_at),source:src,url:h.url||'https://news.ycombinator.com/item?id='+h.objectID}))
 }else if(src==='X'){
 if(!env.X_BEARER_TOKEN)return err('未配置 X 授权，使用 X 原站链接搜索',403)
 const j=JSON.parse(await remote('https://api.x.com/2/tweets/search/recent?max_results=10&tweet.fields=created_at&query='+term,{Authorization:'Bearer '+env.X_BEARER_TOKEN}))
 hits=(j.data||[]).map(h=>({title:h.text.slice(0,170),date:when(h.created_at),url:'https://x.com/i/status/'+h.id,source:src}))
 }else if(src==='Reddit'){
 if(!env.REDDIT_ACCESS_TOKEN||!env.REDDIT_USER_AGENT)return err('未配置经批准的 Reddit 授权，请使用原站检索',403)
 const j=JSON.parse(await remote('https://oauth.reddit.com/search?sort=new&t=week&type=link&limit=15&q='+term,{Authorization:'Bearer '+env.REDDIT_ACCESS_TOKEN,'User-Agent':env.REDDIT_USER_AGENT}))
 hits=j.data.children.map(({data:h})=>({title:h.title,date:when(new Date(h.created_utc*1000)),source:src,url:'https://www.reddit.com'+h.permalink}))
 }else return err('请选择支持的来源')
 let seen=new Set()
 return response({results:hits.filter(r=>r.title&&/^https?:\/\//.test(r.url)&&!seen.has(r.url)&&seen.add(r.url)).slice(0,20)})
}
async function handle(request,env,store,html,monitors){
 const u=new URL(request.url),path=u.pathname,method=request.method
 if(path==='/'&&method==='GET')return new Response(html,{headers:{'Content-Type':'text/html;charset=utf-8','Cache-Control':'no-store','Referrer-Policy':'no-referrer','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}})
 if(request.headers.get('X-Desk')!=='1'||(request.headers.has('origin')&&request.headers.get('origin')!==u.origin)||['cross-site','same-site'].includes(request.headers.get('sec-fetch-site')))return err('仅允许本工作区访问',403)
 try{
 if(path==='/api/state'){
 if(method==='GET')return response(await store.read())
 if(method==='PUT'){
 const text=await request.text();if(new TextEncoder().encode(text).length>8388608)return err('单个工作区超过 8 MiB，请先备份再精简数据',413)
 let {value,rev}=JSON.parse(text)
 if(value?.schema!==1||!Array.isArray(value.projects)||!Array.isArray(value.metrics)||typeof rev!=='string'||'vault' in value)return err('工作区数据无效')
 const saved=await store.write(value,rev)
 return saved?response({rev:saved}):err('工作区已被其他窗口修改，请刷新后再操作',409)
 }}
 if(/^\/api\/file\/[0-9a-f-]{36}$/.test(path)){
 const id=path.slice(10)
 if(method==='GET'){let f=await store.load(id);return f?new Response(f,{headers:{'Content-Type':'application/zip','Content-Disposition':'attachment; filename="package.zip"','Cache-Control':'no-store','X-Content-Type-Options':'nosniff'}}):err('未找到版本包',404)}
 if(method==='PUT'){let bytes=new Uint8Array(await request.arrayBuffer())
 if(bytes.length>52428800||bytes[0]!==80||bytes[1]!==75||bytes[2]!==3||bytes[3]!==4)return err('ZIP 无效或过大')
 return await store.save(id,bytes)?response({id}):err('标识重复',409)
 }}
 if(path==='/api/itch'&&method==='GET'){
 if(!env.ITCH_API_KEY)return err('服务未配置 ITCH_API_KEY，请配置并重启，或导入本地快照',403)
 let j=JSON.parse(await remote('https://api.itch.io/profile/games',{Authorization:'Bearer '+env.ITCH_API_KEY,Accept:'application/json'}))
 if(!Array.isArray(j.games))return err('请检查账户的 profile:games 访问权限')
 let games=j.games.map(g=>({id:g.id,title:g.title,url:g.url,views_count:g.views_count??null,downloads_count:g.downloads_count??null,purchases_count:g.purchases_count??null,earnings:(g.earnings||[]).map(e=>({currency:e.currency,amount:e.amount,amount_formatted:e.amount_formatted}))}))
 return response({kind:'cumulative',platform:'itch',games,capturedAt:new Date().toISOString()})
 }
 if(path==='/api/search'&&method==='GET')return await search(u,env)
 if(path==='/api/monitor'&&method==='GET'){
 let dest=monitors[u.searchParams.get('c')]
 if(typeof dest!=='string'||!dest.startsWith('https://'))return err('不支持此监测来源')
 const raw=await remote(dest),t=clean(raw.replace(/<(script|style|noscript)\b[^>]*>[\s\S]*?<\/\1>/gi,''))
 if(t.length<160||/just a moment|captcha|access denied|challenge-platform|^%PDF/i.test(t))return err('页面暂时无法提取正文，请人工核对')
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(t))),n=>n.toString(16).padStart(2,'0')).join('')
 return response({url:dest,hash,date:new Date(Date.now()+28800000).toISOString().slice(0,10)})
 }
 return err('无此操作',404)
 }catch(e){if(e.message==='R2_LIMIT')return err('超出中台 10 GB 存储上限，已停止上传',413);return err(/来源|信息源/.test(e.message)?e.message:'操作失败，请核对服务连接和数据格式',502)}
}
export {handle,readRSS}


