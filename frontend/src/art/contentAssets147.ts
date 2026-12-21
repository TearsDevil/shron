// Vite injects this index; direct local Node tests and development use legacy paths.
declare const __SHRON_CONTENT_ASSETS147__:Readonly<Record<string,string>>|undefined;
const index=typeof __SHRON_CONTENT_ASSETS147__==="undefined"?{}:__SHRON_CONTENT_ASSETS147__;
export function contentAsset147(url:string):string{
 if(!url.startsWith("/assets/")||!Object.hasOwn(index,url.slice(1)))return url;
 return "/assets/by-content/"+index[url.slice(1)]+"/"+url.slice(1);
}

// Low priority HTTP fill only; at most one speculative download, no JS
// arrayBuffer and no retained decoded texture. Foreground images still load normally.
const warmed=new Set<string>();
let job:{url:string;controller:AbortController}|undefined;
export function warmAsset147(raw:string):()=>void{
 const url=contentAsset147(raw);
 if(job||warmed.has(url))return ()=>{};
 const controller=new AbortController();
 const mine=job={url,controller};
 const deadline=globalThis.setTimeout(()=>controller.abort(),4500);
 void (async()=>{
  try{
   const response=await fetch(url,{priority:"low",credentials:"omit",signal:controller.signal});
   if(!response.ok||!response.body)return;
   const reader=response.body.getReader();
   try{while(!(await reader.read()).done){/* Drain bounded streaming chunks. */}}
   finally{reader.releaseLock();}
   if(warmed.size>=4)warmed.delete(warmed.values().next().value!);
   warmed.add(url);
  }catch{/* Next real request still uses the normal source. */}
  finally{globalThis.clearTimeout(deadline);if(job===mine)job=undefined;}
 })();
 return ()=>controller.abort();
}
