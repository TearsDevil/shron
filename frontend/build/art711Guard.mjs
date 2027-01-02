import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,readdirSync,lstatSync} from "node:fs";
import {resolve} from "node:path";
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
const assets=resolve(process.argv[2]??"frontend/public/assets");
const payload=readFileSync(new URL("./art711-manifest.json",import.meta.url));
assert.equal(sha(payload),"0722775a7eab4d1ee85df4f22218663bf447e039e3ee8a2c2d181efb3a21af70","reviewed art711 manifest changed");
const {schema,items}=JSON.parse(payload);
assert.equal(schema,"art711-approved-v1");
const expected={"combat-vfx711":["hit","guard","heal"],category711:["attack","defense","dodge","counter","tactical","spell","curse","consumable"]};
assert.equal(items.length,11);
const prefix="frontend/public/assets/";
assert.deepEqual(items.map(x=>x.path).sort(),Object.entries(expected).flatMap(([dir,ids])=>ids.map(id=>prefix+dir+"/"+id+".webp")).sort());
for(const [dir,ids] of Object.entries(expected)){
 assert.ok(lstatSync(resolve(assets,dir)).isDirectory());
 assert.deepEqual(readdirSync(resolve(assets,dir)).sort(),ids.map(id=>id+".webp").sort(),dir+" unexpected extra or missing asset");
}
for(const x of items){
 const match=x.path.match(/^frontend\/public\/assets\/(combat-vfx711|category711)\/([a-z]+)\.webp$/);
 assert.ok(match);
 const [,dir,id]=match;
 assert.equal(id,x.id);
 assert.deepEqual([x.width,x.height],dir==="combat-vfx711"?[1024,256]:[96,96]);
 const path=resolve(assets,dir,id+".webp");
 assert.ok(lstatSync(path).isFile());
 const bytes=readFileSync(path);
 assert.equal(bytes.length,x.bytes);
 assert.equal(sha(bytes),x.sha256);
}
console.log("SHR-711/712 exact 3 effect strips + 8 category symbols; "+items.reduce((sum,x)=>sum+x.bytes,0)+" B. No masters or extras.");
