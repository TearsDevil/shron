// SHR-708: exact scoped derivative guard. No masters or closed reserve.
// Run alongside release097CardGuard (updated separately to old+3 hashes).
// The legacy card097 allowlist still owns the entire directory.
import assert from "node:assert/strict";
import {readFileSync,readdirSync,lstatSync} from "node:fs";
import {createHash} from "node:crypto";
import {resolve,relative,dirname} from "node:path";
const sha=bytes=>createHash("sha256").update(bytes).digest("hex");
const assets=resolve(process.argv[2]??"frontend/public/assets");
const manifestPath=process.argv[3]??new URL("./art708-manifest.json",import.meta.url);
const payload=readFileSync(manifestPath);
assert.equal(sha(payload),"d289f359711ca3187d842874e92faf7835e6ab0069d51e9f9af5567a3073e819","SHR-708 reviewed manifest bytes changed");
const {schema,items}=JSON.parse(payload);
assert.equal(schema,"art708-approved-v1");
assert.equal(items.length,37);
const enemies=["forest_ghoul","graveyard_ghoul","feral_dog","stone_guardian","water_ghoul","defiled_guard","rift_creature","sluice_shadow"];
const poses=["idle","warning","attack","defeated"];
const prefix="frontend/public/assets/";
const expected={
 enemy704:enemies.flatMap(id=>poses.map(pose=>id+"-"+pose+".webp")),
 "arena706-approved":["root-rift.webp","tikhovodie.webp"],
 card097:["c454_022.webp","c454_031.webp","c454_103.webp"],
};
assert.deepEqual([...new Set(items.map(x=>x.path))].sort(),Object.entries(expected).flatMap(([dir,files])=>files.map(f=>prefix+dir+"/"+f)).sort());
assert.equal(items.reduce((sum,x)=>sum+x.bytes,0),2011338);
for(const [dir,files] of Object.entries(expected)){
 if(dir!=="card097")assert.deepEqual(readdirSync(resolve(assets,dir)).sort(),[...files].sort(),dir+" unexpected extra/missing files");
 // Old + new card097 complete directory is already guarded by release097CardGuard;
 // this guard independently requires only approved additions, never accepts extras.
}
for(const x of items){
 assert.equal(Object.keys(x).sort().join(","),"bytes,id,path,pose,sha256");
 assert.match(x.sha256,/^[a-f0-9]{64}$/);
 assert.ok(Number.isSafeInteger(x.bytes)&&x.bytes>0);
 const match=x.path.match(/^frontend\/public\/assets\/(enemy704|arena706-approved|card097)\/([a-z0-9_-]+)\.webp$/);
 assert.ok(match,"unexpected path");
 const [,dir,file]=match;
 if(dir==="enemy704"){assert.ok(enemies.includes(x.id)&&poses.includes(x.pose));assert.equal(file,x.id+"-"+x.pose)}
 else{assert.equal(file,x.id);assert.equal(x.pose,null)}
 const local=resolve(assets,dir,file+".webp");
 assert.equal(relative(assets,local),dir+"/"+file+".webp");
 assert.ok(lstatSync(local).isFile(),"not a regular asset file: "+x.path);
 const bytes=readFileSync(local);
 assert.equal(bytes.length,x.bytes,"size mismatch "+x.path);
 assert.equal(sha(bytes),x.sha256,"SHA256 mismatch "+x.path);
}
console.log("SHR-708 exact 32 enemy + 2 arena + 3 card derivatives; "+2011338+" B. No extra enemy/arena files.");
