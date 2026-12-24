import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {normalizeRig179d,groundedBones179d} from "../frontend/src/combat061/hero179dModel.ts";
import {normalizeCoat179d,coatTransform179d,equippedCoat179d,equippedCoatCode179d} from "../frontend/src/combat061/hero179dCoat.ts";
import {duration179d,poses179d,sample179d} from "../frontend/src/combat061/hero179dMotion.ts";
const actual={code:"hide_coat",name:"Куртка ходока",slot:"BODY",condition:100};
assert(equippedCoat179d([actual]));
for(const malformed of [{...actual,condition:0},{...actual,condition:null},{...actual,slot:"MAIN_HAND"},{...actual,name:"Пальто"},{...actual,name:undefined},{...actual,code:"160_road_coat"}])assert(!equippedCoat179d([malformed]));
assert(!equippedCoat179d());assert(!equippedCoat179d([]));
const rare={code:"160_wolf_coat",name:"Куртка волчьей тропы",slot:"BODY",condition:100};
assert.equal(equippedCoatCode179d([rare]),rare.code);
assert.equal(equippedCoatCode179d([rare,actual]),undefined);
assert.equal(equippedCoatCode179d([{...rare,condition:0}]),undefined);
assert.equal(equippedCoatCode179d([{...rare,code:"hide_coat"}]),undefined);
let samples=0,rareSamples=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"]){
 const root=new URL("../frontend/public/assets/",import.meta.url);
 const base=normalizeRig179d(JSON.parse(readFileSync(new URL("hero179d/"+model+".json",root))),model);assert(base);
 for(const item of ["hide_coat","160_wolf_coat"]){
 const raw=JSON.parse(readFileSync(new URL("hero179r1-coat/"+model+(item==="hide_coat"?"-coat":"-wolf-coat")+".json",root)));
 const coat=normalizeCoat179d(raw,base,item);assert(coat);
 assert(!normalizeCoat179d(raw,base,item==="hide_coat"?"160_wolf_coat":"hide_coat"));
 assert.equal(createHash("sha256").update(readFileSync(new URL("hero179r1-coat/"+coat.atlas.src,root))).digest("hex"),coat.atlas.sha256);
 for(const mutation of [x=>x.suppress.push("head"),x=>x.suppress.push("hand_near"),x=>x.parts[0].parent="other_rig",x=>x.baseAtlasSha256="0".repeat(64),x=>x.preset="preset_fake_0",x=>x.parts[0].rect[2]=3000,x=>x.parts[0].parent=x.parts[0].id]){
  const candidate=structuredClone(raw);mutation(candidate);assert.equal(normalizeCoat179d(candidate,base,item),null);
 }
 for(const clip of poses179d)for(let t=0;t<=duration179d(clip,model);t+=32){
  const f=sample179d(clip,model,t),bones=groundedBones179d(base,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
  for(const p of coat.parts){const a=coatTransform179d(p,base,bones),b=bones.get(p.parent),parent=base.parts.find(x=>x.id===p.parent);
   assert([a.x,a.y,a.a].every(Number.isFinite));
   assert.equal(a.a,b.a);
   assert(Math.abs(Math.hypot(a.x-b.x,a.y-b.y)-Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1]))<.00001);
   if(item==="hide_coat")samples++;else rareSamples++;
  }
 }
 }
}
console.log(JSON.stringify({coatAttachedPartSamples:samples,rareAttachedPartSamples:rareSamples,exactPresetRigs:9,poses:21,invalidCoats:"rejected",unsupportedAndBroken:"not acquired"}));
