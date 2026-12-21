import assert from "node:assert/strict";
import {test} from "node:test";
import {mkdtempSync,mkdirSync,writeFileSync,readFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {runInNewContext} from "node:vm";
import {address147,contentAssets147,indexAssets147} from "../frontend/build/contentAssets147.mjs";

test("content URL stable across builds; replacing a single asset changes only its path",()=>{
 const root=mkdtempSync(join(tmpdir(),"shron147-"));
 try{
  const pub=join(root,"public"), dest=join(pub,"assets","x");
  mkdirSync(dest,{recursive:true});
  writeFileSync(join(dest,"a.webp"),"same");
  writeFileSync(join(dest,"b.mp3"),"sound");
  writeFileSync(join(dest,"b.txt"),"not deployable");
  const first=indexAssets147(pub);
  writeFileSync(join(dest,"a.webp"),"changed");
  const next=indexAssets147(pub);
  assert.equal(first["assets/x/b.mp3"],next["assets/x/b.mp3"]);
  assert.notEqual(first["assets/x/a.webp"],next["assets/x/a.webp"]);
  assert.equal(Object.keys(next).length,2);
  const p=contentAssets147();
  p.config({root},{command:"build"});
  const result=p.transform('const x="/assets/x/a.webp";const y="https://other.invalid/assets/x/a.webp";',join(root,"src/a.ts"));
  assert.ok(result.code.includes(address147(next["assets/x/a.webp"],"assets/x/a.webp")));
  assert.ok(result.code.includes("https://other.invalid/assets/x/a.webp"));
 }finally{rmSync(root,{recursive:true,force:true});}
});

function worker(handler){
 const listeners={}, requests=[];
 const source=readFileSync(new URL("../frontend/build/asset-delivery147.js",import.meta.url),"utf8")
  .replace("__SHRON_EDGE147__","https://cdn-test.up.railway.app");
 runInNewContext(source,{URL,Headers,Response,AbortController,setTimeout,clearTimeout,Date,
  self:{location:{origin:"https://game.example"},addEventListener:(type,fn)=>listeners[type]=fn},
  fetch:(...args)=>{requests.push(args);return handler(...args);}});
 return {requests, dispatch(path,options){
  let pending;
  listeners.fetch({request:new Request("https://game.example"+path,options),respondWith:value=>{pending=value;}});
  return pending;
 }};
}
const webp="/assets/by-content/"+"b1".repeat(12)+"/assets/x/a.webp";
test("worker reads exact opted-in content, no credentials or arbitrary rewrites",async()=>{
 const w=worker(async()=>new Response("sample",{status:200,headers:{"Content-Type":"image/webp"}}));
 assert.equal(w.dispatch("/v030/snapshot"),undefined);
 assert.equal(w.dispatch("/auth/telegram",{method:"POST"}),undefined);
 assert.equal(w.dispatch(webp+"?private=1"),undefined);
 assert.equal(w.dispatch("/assets/plain.webp"),undefined);
 const result=await w.dispatch(webp);
 assert.equal(await result.text(),"sample");
 const [[url,options]]=w.requests;
 assert.equal(url,"https://cdn-test.up.railway.app"+webp);
 assert.equal(options.credentials,"omit");
 assert.equal(options.referrerPolicy,"no-referrer");
});
test("worker falls back to original for CDN 404, HTML error and unsupported byte range",async()=>{
 for(const failure of [()=>new Response("",{status:404}),()=>new Response("<html>",{headers:{"content-type":"text/html"}}),
      ()=>Promise.reject(Error("simulated offline")),()=>new Response("whole",{headers:{"content-type":"image/webp"}})]){
  const w=worker(async url=>typeof url==="string"?failure():new Response("render",{headers:{"Content-Type":"image/webp"}}));
  const result=await w.dispatch(webp,{headers:{"Range":"bytes=0-4"}});
  assert.equal(await result.text(),"render");
  assert.equal(w.requests.length,2);
 }
 const w=worker(async()=>new Response("chunk",{status:206,headers:{"content-type":"image/webp","content-range":"bytes 0-4/10"}}));
 const result=await w.dispatch(webp,{headers:{"Range":"bytes=0-4"}});
 assert.equal(result.status,206);
 assert.equal(result.headers.get("content-range"),"bytes 0-4/10");
});
