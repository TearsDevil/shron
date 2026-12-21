import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync} from "node:fs";

const origin=new URL(process.env.SHRON147_ORIGIN??"http://127.0.0.1:58448").origin;
assert.equal(new URL(origin).hostname,"127.0.0.1");
const manifest=JSON.parse(readFileSync("frontend/dist/.vite/content-assets147.json","utf8"));
const paths=[
 "assets/055/forest.jpg","assets/056/vault.jpg","assets/0513/stride.png","assets/world078-private/world_map_base.webp",
 "assets/0515/d5.webp","assets/travel081-private/travel_swamp_path.webp","assets/046/01-yav.mp3","assets/live140/foe.json",
 ...JSON.parse(readFileSync("frontend/public/assets/live140/foe.json","utf8")).pages.map(p=>"assets/live140/"+p.src),
];
const root=await fetch(origin+"/");
assert.equal(root.headers.get("cache-control"),"no-store");
const html=await root.text();
const intro="/assets/by-content/"+manifest["assets/055/forest.jpg"]+"/assets/055/forest.jpg";
assert.ok(html.includes('href="'+intro+'"')&&html.includes("url('"+intro+"')"),
  "The intro preload and displayed backdrop must use one cache key");
assert.ok(!(await fetch(origin+"/asset-delivery147.js").then(r=>r.text())).includes("https://"));
for(const path of paths){
 const digest=manifest[path];
 assert.match(digest,/^[0-9a-f]{24}$/);
 const url=origin+"/assets/by-content/"+digest+"/"+path;
 const r=await fetch(url);
 assert.equal(r.status,200,path);
 assert.equal(r.headers.get("cache-control"),"public, max-age=31536000, immutable");
 const bytes=new Uint8Array(await r.arrayBuffer());
 assert.equal(createHash("sha256").update(bytes).digest("hex").slice(0,24),digest);
 if(path.endsWith(".webp"))assert.equal(r.headers.get("content-type"),"image/webp");
 if(path.endsWith(".mp3")){
  const range=await fetch(url,{headers:{Range:"bytes=0-63"}});
  assert.equal(range.status,206);
  assert.equal(range.headers.get("content-type"),"audio/mpeg");
  assert.equal((await range.arrayBuffer()).byteLength,64);
 }
 const conditional=await fetch(url,{headers:{"If-None-Match":r.headers.get("etag")}});
 assert.equal(conditional.status,304,path);
}
const wrong=await fetch(origin+"/assets/by-content/"+"ab".repeat(12)+"/assets/055/forest.jpg");
assert.equal(wrong.status,404);
assert.equal(wrong.headers.get("cache-control"),"no-store");
console.log("Production-build assets:",paths.length,"immutable, exact bytes and correct validators; audio Range OK; legacy root is not cached.");
