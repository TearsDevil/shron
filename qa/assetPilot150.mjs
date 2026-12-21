import assert from "node:assert/strict";
import {createHash,webcrypto} from "node:crypto";
import {readFileSync} from "node:fs";
import test from "node:test";
import vm from "node:vm";

const body = new TextEncoder().encode("checked texture bytes");
const digest = createHash("sha256").update(body).digest("hex").slice(0,24);
const path = "/assets/by-content/"+digest+"/assets/world078-private/world_map_base.webp";
const origin = "https://shron.test", key = origin+path;
const image = () => new Response(body,{headers:{"Content-Type":"image/webp"}});
const script = readFileSync(new URL("../frontend/build/asset-pilot150.js",import.meta.url),"utf8")
  .replace("__SHRON_PILOT_PATHS150__",JSON.stringify([path]));

function harness(edgeResponse = async () => image(), timer = setTimeout) {
  const handlers = {}, calls = [], samples = [], cachesData = new Map();
  const self = {
    addEventListener(type, cb){ handlers[type]=cb; },location:{origin},
    clients:{get:async () => ({postMessage:x=>samples.push(x)})},
  };
  vm.runInNewContext(script,{self, Request,Response,URL,AbortController,Uint8Array,performance,crypto:webcrypto,
    setTimeout:timer,clearTimeout,caches:{open:async ()=>({
      match:k=>Promise.resolve(cachesData.get(k)?.clone()), put:async(k,v)=>cachesData.set(k,v),
    })},
    fetch:async (x,opts)=>{
      calls.push([typeof x==="string" ? x : x.url,opts]);
      return typeof x==="string" ? edgeResponse(opts) : image();
    },
  });
  const enable=(mode,id="owner")=>handlers.message({data:{type:"shron-pilot150",mode},source:{id},ports:[]});
  function dispatch(url=key,id="owner", options) {
    let output;
    handlers.fetch({request:new Request(url,options),clientId:id,respondWith:x=>{output=x;}});
    return output;
  }
  return {enable,dispatch,calls,samples};
}

test("ordinary launches and non-allowlisted assets are never intercepted", () => {
  const h=harness();
  assert.equal(h.dispatch(),undefined);
  h.enable("cdn");
  assert.equal(h.dispatch(key,"other"),undefined);
  assert.equal(h.dispatch(key.replace(".webp",".mp3")),undefined);
  assert.equal(h.dispatch(key.replace(".webp",".json")),undefined);
  assert.equal(h.dispatch(key+"?arbitrary"),undefined);
  assert.equal(h.dispatch(key,"owner",{headers:{Range:"bytes=0-63"}}),undefined);
  h.enable("off");
  assert.equal(h.dispatch(),undefined);
  assert.equal(h.calls.length,0);
});

test("a >1.25s first-byte response succeeds, one request serves simultaneous consumers and both modes share cache",async()=>{
  const h=harness(async () => {await new Promise(r=>setTimeout(r,1350));return image();});
  h.enable("cdn");
  const results=await Promise.all([h.dispatch(),h.dispatch(),h.dispatch()]);
  for(const r of results) assert.deepEqual(new Uint8Array(await r.arrayBuffer()),body);
  h.enable("render");
  assert.equal((await h.dispatch()).status,200);
  assert.equal(h.calls.length,1);
  assert.equal(h.calls[0][1].credentials,"omit");
  assert.equal(h.calls[0][1].referrerPolicy,"no-referrer");
  assert.equal(h.samples.at(-1).source,"cache");
});

test("explicit Render mode initially fetches only Render", async()=>{
  const h=harness();
  h.enable("render");
  assert.equal((await h.dispatch()).status,200);
  assert.deepEqual(h.calls.map(([url])=>url),[key]);
});

test("404, invalid bytes and timeout each fall back once and cache the valid result", async()=>{
  for (const [fallback,timer] of [
    [async()=>new Response("no",{status:404}),setTimeout],
    [async()=>new Response("wrong",{headers:{"Content-Type":"image/webp"}}),setTimeout],
    [({signal})=>new Promise((_,reject)=>signal.addEventListener("abort",()=>reject(signal.reason))),
      (fn,ms)=>{assert.equal(ms,5000);return setTimeout(fn,0);}],
  ]){
    const h=harness(fallback,timer);
    h.enable("cdn");
    const result=await h.dispatch();
    assert.deepEqual(new Uint8Array(await result.arrayBuffer()),body);
    assert.equal(h.calls.length,2);
    assert.ok(h.calls[0][0].startsWith("https://shron149-cdn-production.up.railway.app"));
    assert.equal(h.calls[1][0],key);
    assert.equal(h.samples.at(-1).source,"Render");
    assert.ok(h.samples.at(-1).reason);
    assert.equal((await h.dispatch()).status,200);
    assert.equal(h.calls.length,2);
  }
});
