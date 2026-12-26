import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {cartArena230} from "../../frontend/src/combat061/cartArena230.ts";
import {stageHeroLayout186} from "../../frontend/src/combat061/stageHero186.ts";
import {normalizeRig179d} from "../../frontend/src/combat061/hero179dModel.ts";
import {contactFrame179d,solveContact179d,contactTime179d} from "../../frontend/src/combat061/hero179dContact.ts";
const models=["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"];
let cases=0,maxError=0;
for(const [w,h] of [[320,568],[390,844],[402,874],[430,932]]){
 const a=cartArena230(w,h);
 for(const p of [a.hero,a.foe]){
  assert.ok(p.x>w*.12&&p.x<w*.88);
  assert.ok(p.y<h*.66&&p.y>h*.48);
  // Same inverse artwork transform; both physical contact points are on
  // the road right of x=477 crate. No viewpoint places them on the box.
  assert.ok((p.x-a.x)/a.scale>477);
 }
 assert.ok(a.height/a.scale/110>1.5);
 for(const model of models){
  const rig=normalizeRig179d(JSON.parse(readFileSync(new URL("../../frontend/public/assets/hero179d/"+model+".json",import.meta.url))),model);
  assert(rig);
  for(const live of [true,false]){
   const l=stageHeroLayout186(w,h,"shishiga",live,undefined,true);
   const scale=l.height/(rig.ground[1]-Math.min(...rig.parts.map(p=>p.origin[1])));
   const q=l.target.bare;
   const target=[rig.ground[0]+(q.x-l.left)/scale,rig.ground[1]+(q.y-l.ground)/scale];
   const result=solveContact179d(rig,"attack",undefined,target,q.maxAdvance/scale);
   const frame=contactFrame179d(rig,"attack",contactTime179d("attack"),false,undefined,result);
   const error=Math.hypot(target[0]-frame.tip[0],target[1]-frame.tip[1])*scale;
   assert.ok(error<=3,{model,w,h,live,error});
   maxError=Math.max(error,maxError);cases++;
  }
 }
}
console.log(JSON.stringify({cases,maxError}));
