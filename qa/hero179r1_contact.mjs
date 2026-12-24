/** Deterministic visual mechanics: real source rig and exact approved
 * prop pixel points. Native gameplay/boss data not modified. */
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {normalizeRig179d,worldPoint179d} from "../frontend/src/combat061/hero179dModel.ts";
import {contactFrame179d,solveContact179d,propHeads179d,contactTime179d,contactVector179d} from "../frontend/src/combat061/hero179dContact.ts";
import {duration179d} from "../frontend/src/combat061/hero179dMotion.ts";
import {leshyComposition179} from "../frontend/src/combat061/leshyComposition179.ts";
const props={
 ember_brand:[36,512,.5,.6151226158,940,false],
 knotted_cudgel:[24,100,.45,.83,510,false],spiked_club:[30,100,.51,.84,510,false],
 iron_cleaver:[24,100,.44,.82,500,false],marsh_crusher:[160,160,.25,.75,460,false],
 hunter_spear:[160,160,.37,.63,940,true],polearm_pike:[128,128,.35,.66,520,true],
};
let cases=0,maxError=0,maxAdvance=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"]){
 const raw=JSON.parse(readFileSync(new URL("../frontend/public/assets/hero179d/"+model+".json",import.meta.url)));
 const rig=normalizeRig179d(raw,model);assert(rig);
 for(const hand of ["near","far"]){assert(rig.parts.some(p=>p.id==="hand_"+hand+"_grip"));assert(rig.parts.some(p=>p.id==="hand_"+hand+"_grip_front"));}
 for(const [w,h] of [[320,184],[375,230],[390,240],[402,300],[430,340]])for(const duo of [false,true]){
  const layout=leshyComposition179(w,h,undefined,duo);
  if(duo){assert.deepEqual(layout.heroFacings,[1,-1]);assert(layout.heroXs[0]<layout.bossX&&layout.heroXs[1]>layout.bossX);}
  const css=layout.heroHeight/(rig.ground[1]-Math.min(...rig.parts.map(p=>p.origin[1])));
  for(let i=0;i<layout.heroXs.length;i++)for(const [code,data] of [...Object.entries(props),["bare",null]])for(const pose of ["attack","heavy","side"]){
   let prop;if(data){const [width,height,x,y,length,pierce]=data;prop={width,height,grip:[x,y],head:propHeads179d[code],size:length/(width===height?Math.hypot(width,height):Math.max(width,height)),pierce};assert(Math.hypot(...contactVector179d(prop))>1);}
   const q=prop?layout.heroTargets[i]:layout.heroTargets[i].bare;
   const target=[rig.ground[0]+(q.x-layout.heroXs[i])/css*layout.heroFacings[i],rig.ground[1]+(q.y-layout.floor)/css];
   const result=solveContact179d(rig,pose,prop,target,q.maxAdvance/css);
   const frame=contactFrame179d(rig,pose,contactTime179d(pose),false,prop,result);
   const error=Math.hypot(target[0]-frame.tip[0],target[1]-frame.tip[1])*css;
   assert(error<=3,JSON.stringify({model,w,h,duo,i,code,pose,error}));
   assert(result.advance>=0&&result.advance*css<=q.maxAdvance+.01);
   assert(result.angles.arm_near_upper>=-112&&result.angles.arm_near_upper<=80);
   assert(result.angles.arm_near_fore>=-138&&result.angles.arm_near_fore<=44);
   assert(Math.abs(result.angles.hand_near)<=72);
   assert.equal(contactFrame179d(rig,pose,0,false,prop,result).advance,0);
   assert.equal(contactFrame179d(rig,pose,duration179d(pose,model),false,prop,result).advance,0);
   // FK preserves physical bone lengths at the solved contact.
   for(const p of rig.parts){if(!p.parent)continue;const parent=rig.parts.find(q=>q.id===p.parent),a=frame.bones.get(p.id),b=frame.bones.get(parent.id);
    assert(Math.abs(Math.hypot(a.x-b.x,a.y-b.y)-Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1]))<.00001);}
   maxError=Math.max(maxError,error);maxAdvance=Math.max(maxAdvance,result.advance*css);cases++;
  }
 }
 const malformed=structuredClone(raw);malformed.parts.find(p=>p.id==="hand_near_grip").parent="head";assert.equal(normalizeRig179d(malformed,model),null);
}
console.log(JSON.stringify({cases,maxContactErrorCSS:Math.round(maxError*1000)/1000,maxAdvanceCSS:Math.round(maxAdvance*100)/100,exactRigs:9,notes:"Actual weapon atlas points; deterministic visual geometry only, native browser pixel proof separate."}));
