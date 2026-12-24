import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {normalizeRig179d,groundedBones179d,rigSoles179d,worldPoint179d,rigModel179d} from "../frontend/src/combat061/hero179dModel.ts";
import {sampleWorld182,sampleWardrobe179e,duration179d} from "../frontend/src/combat061/hero179dMotion.ts";
import {accessorySecondary179d} from "../frontend/src/combat061/hero179dAccessories.ts";
let samples=0,maxBelow=0, maxHip=0;
const exact=[["male","MALE","preset_m_wanderer_0"],["female","FEMALE","preset_f_scout_0"],["hunter","MALE","preset_m_hunter_0"],["fisher","FEMALE","preset_f_fisher_0"],["herbalist","FEMALE","preset_f_herbalist_0"],["guardsman","MALE","preset_m_guardsman_0"],["fisherman","MALE","preset_m_fisherman_0"],["craftsman","FEMALE","preset_f_craftsman_0"],["leatherworker","FEMALE","preset_f_leatherworker_0"]];
for(const [model,gender,preset] of exact){
 const rig=normalizeRig179d(JSON.parse(readFileSync("frontend/public/assets/hero179d/"+model+".json")),model);
 assert(rig); assert.equal(rigModel179d(gender,preset),model);
 for(const pose of ["breath","stepForward","hurt"]){
  for(let t=0;t<5000;t+=20){
   const s=sampleWorld182(model,t,false,pose);assert.equal(s.step,0,"World path owns movement, rig has no offset");
   const b=groundedBones179d(rig,s.angles,s.support,0,s.nextSupport,s.supportMix);
   const sole=rigSoles179d(rig),y=["foot_near","foot_far"].map(id=>worldPoint179d(rig,b,id,sole[id])[1]-sole[id][1]);
   assert(Math.max(...y)<=1e-6);assert(Math.max(...y)>=-1e-6);
   maxBelow=Math.max(maxBelow,Math.max(...y));
   const pelvis=rig.parts.find(p=>p.id==="pelvis");const delta=Math.abs(b.get("pelvis").x-pelvis.pivot[0]);assert(delta<1e-7);maxHip=Math.max(maxHip,delta);
   assert.deepEqual(sampleWorld182(model,t,true,pose),sampleWardrobe179e(model,0,true));
   assert.equal(accessorySecondary179d("strap",pose,model,t,true),0);
   samples++;
  }
 }
 const a=sampleWorld182(model,0,false,"stepForward"),b=sampleWorld182(model,240,false,"stepForward");
 assert.notDeepEqual(a.angles,b.angles);assert(Math.abs(b.angles.arm_near_fore)<25,"not combat stance");
 assert.notDeepEqual(sampleWorld182(model,0,false,"hurt").angles,sampleWorld182(model,200,false,"hurt").angles);
 assert.equal(sampleWorld182(model,duration179d("hurt",model),false,"hurt").done,true);
}
for(const [gender,preset] of [["FEMALE","preset_m_hunter_0"],["MALE","preset_f_fisher_0"],["FEMALE","preset_m_guardsman_0"],["MALE","preset_f_craftsman_0"],["MALE","preset_f_herbalist_0"],["MALE",undefined]])assert.equal(rigModel179d(gender,preset),undefined);
console.log(JSON.stringify({existingRigs:9,poses:3,samples,maxBelowSourcePx:maxBelow,maxWorldXDrift:maxHip,light:"static",newWorldOffset:false}));
