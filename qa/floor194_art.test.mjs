import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,readdirSync} from "node:fs";
const folder=new URL("../frontend/public/assets/194-sanctum/",import.meta.url);
const manifest=JSON.parse(readFileSync(new URL("manifest.json",folder)));
assert.deepEqual(readdirSync(folder).sort(),["altar.webp","bg.webp","manifest.json"]);
assert.equal(manifest.room,"sanctum_5");
assert.deepEqual(manifest.coordinateSpace,{width:540,height:960});
for(const item of [manifest.background,manifest.altar]){
 const b=readFileSync(new URL(item.file,folder));
 assert.equal(b.length,item.bytes);
 assert.equal(createHash("sha256").update(b).digest("hex"),item.sha256);
 assert.equal(b.subarray(8,12).toString(),"WEBP");
}
assert.deepEqual(manifest.altar.placement,{x:350,y:647,width:102,height:69,depthY:716});
console.log("2 approved WebP + 1 manifest: verified SHA256, placement, no original sources");
