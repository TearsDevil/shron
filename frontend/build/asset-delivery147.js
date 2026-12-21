/* CDN pilot only. Never proxies Telegram, auth, API, HTML or game state. */
const edge = "__SHRON_EDGE147__";
const assetPath = /^\/assets\/by-content\/[0-9a-f]{24}\/[\w./-]+\.(?:webp|png|jpe?g|svg|json|mp3|ogg|woff2?)$/i;
const expected = {webp:"image/webp",png:"image/png",jpg:"image/jpeg",jpeg:"image/jpeg",svg:"image/svg+xml",
  json:"application/json",mp3:"audio/mpeg",ogg:"audio/ogg",woff:"font/woff",woff2:"font/woff2"};
let retryAfter=0;
self.addEventListener("install",event=>event.waitUntil(self.skipWaiting()));
self.addEventListener("activate",event=>event.waitUntil(self.clients.claim()));
self.addEventListener("fetch",event=>{
  const request=event.request, url=new URL(request.url);
  if(!edge||url.origin!==self.location.origin||request.method!=="GET"||!assetPath.test(url.pathname)||url.search||Date.now()<retryAfter)return;
  event.respondWith(fromEdge(request,url.pathname));
});
async function fromEdge(request,path){
  const range=request.headers.get("Range");
  // A range on a cached MP3 must keep native range handling on Safari.
  const headers=range?{"Range":range}:{};
  const controller=new AbortController();
  const timeout=setTimeout(()=>controller.abort(),1250);
  try{
    const response=await fetch(edge+path,{mode:"cors",credentials:"omit",redirect:"error",headers,
      referrerPolicy:"no-referrer",signal:controller.signal});
    const mime=(response.headers.get("content-type")||"").split(";")[0].trim();
    if((range?response.status!==206:response.status!==200)||mime!==expected[path.split(".").pop().toLowerCase()]){
      if(response.status>=500 || response.status===200&&mime!==expected[path.split(".").pop().toLowerCase()])retryAfter=Date.now()+45000;
      void response.body?.cancel().catch(()=>{});
      return fetch(request);
    }
    const resultHeaders=new Headers();
    for(const key of ["content-type","content-range","accept-ranges","cache-control","etag","last-modified"]){
      const value=response.headers.get(key);if(value)resultHeaders.set(key,value);
    }
    if(range&&!resultHeaders.has("content-range")){void response.body?.cancel().catch(()=>{});return fetch(request);}
    // Stream from HTTP caching; no CacheStorage copy and no full-file buffers.
    return new Response(response.body,{status:response.status,headers:resultHeaders});
  }catch{
    retryAfter=Date.now()+45000;
    return fetch(request);
  }finally{clearTimeout(timeout);}
}
