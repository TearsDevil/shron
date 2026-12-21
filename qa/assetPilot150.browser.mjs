import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,readdirSync} from "node:fs";
import http from "node:http";
import {chromium} from "playwright-core";

const from = "frontend/dist";
const generatedWorker = readFileSync(from+"/asset-pilot150.js","utf8");
const manifest=JSON.parse(readFileSync(from+"/.vite/content-assets147.json","utf8"));
const paths=[ "assets/world078-private/world_map_base.webp", "assets/travel081-private/travel_swamp_path.webp" ];
const urls=paths.map(p=>"/assets/by-content/"+manifest[p]+"/"+p);
const files=paths.map(p=>readFileSync(from+"/"+p));
const ui=readdirSync(from+"/assets").find(p=>/^assetPilot150-.*\.js$/.test(p));
assert.ok(ui);
const launchClaim="1234567890."+"a".repeat(64);
const listen=async server=>{await new Promise(r=>server.listen(0,"127.0.0.1",r));return "http://127.0.0.1:"+server.address().port;};
const originHits=[],edgeHits=[],permitHits=[];
const edge=http.createServer((req,res)=>{
  edgeHits.push(req.url);
  if(req.url===urls[0]) {
    setTimeout(()=>res.writeHead(200,{"Access-Control-Allow-Origin":"*","Content-Type":"image/webp"}).end(files[0]),1350);
  } else res.writeHead(404,{"Access-Control-Allow-Origin":"*"}).end();
});
const edgeOrigin=await listen(edge);
const origin=http.createServer((req,res)=>{
  if(req.url==="/asset-pilot150.js")return res.writeHead(200,{"Content-Type":"text/javascript"}).end(
    generatedWorker.replace("https://shron149-cdn-production.up.railway.app",edgeOrigin));
  if(req.url==="/api/telegram/asset-pilot150"&&req.method==="POST"){
    let data="";
    req.on("data",c=>data+=c);req.on("end",()=>{
      let params={};try{params=JSON.parse(data);}catch{}
      permitHits.push(params.claim);
      const allowed=params.claim===launchClaim&&params.init_data==="local-test-only";
      res.writeHead(allowed?200:403,{"Content-Type":"application/json"}).end(JSON.stringify({allowed}));
    });
    return;
  }
  if(req.url==="/")return res.writeHead(200,{"Content-Type":"text/html"}).end(`<!doctype html><script>window.Telegram={WebApp:{initData:'local-test-only'}}</script>
  <script type=module>
   const key=new URLSearchParams(location.search).get("asset150");
   if(key){const m=await import("/assets/${ui}");await m.startAssetPilot150(key);}
  </script>`);
  if(req.url.startsWith("/?")){req.url="/";return origin.emit("request",req,res);}
  if(urls.includes(req.url)){
    originHits.push(req.url);
    return res.writeHead(200,{"Content-Type":"image/webp"}).end(files[urls.indexOf(req.url)]);
  }
  if(/^\/assets\/[\w.-]+\.js$/.test(req.url)) {
    try{return res.writeHead(200,{"Content-Type":"text/javascript"}).end(readFileSync(from+req.url));}catch{}
  }
  res.writeHead(404).end();
});
const base=await listen(origin);
const portable=process.env.SHRON_PORTABLE_CHROME ? (await import("@sparticuz/chromium")).default : null;
const browser=await chromium.launch({
  executablePath:portable?await portable.executablePath():process.env.CHROME,
  args:portable?.args??["--no-sandbox","--disable-dev-shm-usage"],
});
try {
  const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
  const page=await context.newPage();
  await page.goto(base);
  assert.equal(await page.getByText("CDN-тест").count(),0);
  assert.deepEqual(permitHits,[]);
  await page.goto(base+"/?asset150=invalid");
  assert.equal(await page.getByText("CDN-тест").count(),0);
  await page.goto(base+"/?asset150="+launchClaim);
  await page.getByRole("button",{name:"CDN-тест"}).click();
  await page.getByRole("button",{name:"Использовать Render"}).waitFor();
  const fetchImages=async (u,n)=>page.evaluate(async ([url,count])=>Promise.all(
    Array.from({length:count},async ()=>{
      const r=await fetch(url);
      const bytes=await r.arrayBuffer();
      return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes))).map(x=>x.toString(16).padStart(2,"0")).join("");
    })),[u,n]);
  const digest=bytes=>createHash("sha256").update(bytes).digest("hex");
  assert.deepEqual(await fetchImages(urls[0],2),[digest(files[0]),digest(files[0])]);
  assert.deepEqual(edgeHits,[urls[0]]);
  assert.deepEqual(originHits,[]);
  assert.deepEqual(await fetchImages(urls[1],1),[digest(files[1])]);
  await page.getByText(/Render: 1 · кэш: 0 · резерв: 1/).waitFor();
  assert.deepEqual(originHits,[urls[1]]);
  await page.getByRole("button",{name:"Использовать Render"}).click();
  await page.getByRole("button",{name:"Использовать Railway"}).waitFor();
  assert.deepEqual(await fetchImages(urls[0],1),[digest(files[0])]);
  await page.getByText(/кэш: 1 · резерв: 1/).waitFor();
  assert.equal(edgeHits.length,2);
  assert.deepEqual(originHits,[urls[1]]);
  // An ordinary tab sharing this registration still has no pilot config.
  const ordinary=await page.context().newPage();
  await ordinary.goto(base);
  assert.equal(await ordinary.getByText("CDN-тест").count(),0);
  await ordinary.evaluate(u=>fetch(u).then(r=>r.arrayBuffer()).then(b=>b.byteLength),urls[0]);
  assert.deepEqual(originHits,[urls[1],urls[0]]);
  console.log("Chromium: one 1.35s CDN download, CORS/digest, one 404→Render, shared cache across toggle, ordinary tab bypass.");
}finally{await browser.close();origin.close();edge.close();}
