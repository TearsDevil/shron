import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {normalizeRig179d} from "../frontend/src/combat061/hero179dModel.ts";
import {contactFrame179d,solveContact179d,propHeads179d,contactTime179d} from "../frontend/src/combat061/hero179dContact.ts";
import {duration179d} from "../frontend/src/combat061/hero179dMotion.ts";
import {ridgeFoes186,ridgeHeroLayout186,confirmedRidgeCue186} from "../frontend/src/combat061/ridgeHeroLayout186.ts";
const base=new URL("../frontend/",import.meta.url);
const files={...JSON.parse(readFileSync(new URL("src/ridge067/art/manifest.json",base))),...JSON.parse(readFileSync(new URL("src/ridge067/art/manifest-p2.json",base)))};
const names={boundary_guard:"ridge_foe_stone_guard",slope_wolf:"ridge_foe_wolf",bell_raven:"ridge_foe_raven",frost_wanderer:"ridge_foe_frost_wanderer",lost_watchman:"ridge_foe_lost_sentinel"};
const props={ember_brand:[36,512,.5,.6151226158,940,false],knotted_cudgel:[24,100,.45,.83,510,false],spiked_club:[30,100,.51,.84,510,false],iron_cleaver:[24,100,.44,.82,500,false],marsh_crusher:[160,160,.25,.75,460,false],hunter_spear:[160,160,.37,.63,940,true],polearm_pike:[128,128,.35,.66,520,true]};
const clamp=(min,n,max)=>Math.max(min,Math.min(max,n));
let cases=0,maxError=0,errors=[],maxAdvance=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"]){
 const rig=normalizeRig179d(JSON.parse(readFileSync(new URL("public/assets/hero179d/"+model+".json",base))),model);assert(rig);
 for(const [w,h] of [[320,568],[375,812],[390,844],[402,874],[430,932]])for(const foe of Object.keys(ridgeFoes186))for(const live of ((foe==="boundary_guard"||foe==="slope_wolf")?[false,true]:[false])){
  const kind=ridgeFoes186[foe].kind,width=kind==="foe"?clamp(126,w*.44,233):kind==="wolf"?clamp(156,w*.53,266):clamp(94,w*.32,166);
  const x=w*(kind==="raven"?.70:.72),y=h*(kind==="raven"?h>=660?.54:.49:kind==="wolf"?h>=660?.69:.62:h>=660?.66:.58);
  const info=files[names[foe]],sw=info.runtimeSize[0],sh=info.runtimeSize[1],ax=info.anchorPx[0],ay=info.anchorPx[1];
  let box={x:x-width*ax/sw,y:y-width*ay/sw,width,height:width*sh/sw};
  if(live){
   const j=JSON.parse(readFileSync(new URL("public/assets/"+(foe==="boundary_guard"?"live134":"live133")+"/foe.json",base)));
   const visible=Math.max(...j.clips.idle.frames.map(r=>r[foe==="boundary_guard"?5:4]));
   const ww=width*(foe==="boundary_guard"?445:449)/visible,hh=ww*340/540;
   box={x:x-ww*300/540,y:y-hh*260/340,width:ww,height:hh};
  }
  const layout=ridgeHeroLayout186(w,h,foe,box,live);
  const css=layout.height/(rig.ground[1]-Math.min(...rig.parts.map(p=>p.origin[1])));
  for(const [code,data] of [...Object.entries(props),["bare",null]])for(const pose of ["attack","heavy"]){
    let prop;if(data){const [width,height,x,y,length,pierce]=data;prop={width,height,grip:[x,y],head:propHeads179d[code],size:length/(width===height?Math.hypot(width,height):Math.max(width,height)),pierce};}
    const q=prop?layout.target:layout.target.bare;
    const target=[rig.ground[0]+(q.x-layout.left)/css,rig.ground[1]+(q.y-layout.ground)/css];
    const result=solveContact179d(rig,pose,prop,target,q.maxAdvance/css);
    const frame=contactFrame179d(rig,pose,contactTime179d(pose),false,prop,result);
    const error=Math.hypot(target[0]-frame.tip[0],target[1]-frame.tip[1])*css;
    if(error>3)errors.push({model,w,h,foe,live,code,pose,error:Math.round(error*100)/100,layout});
    assert(result.advance>=0&&result.advance*css<=q.maxAdvance+.01);
    assert.equal(contactFrame179d(rig,pose,0,false,prop,result).advance,0);
    assert.equal(contactFrame179d(rig,pose,duration179d(pose,model),false,prop,result).advance,0);
    maxError=Math.max(maxError,error);maxAdvance=Math.max(maxAdvance,result.advance*css);cases++;
  }
 }
}
const prev={player:{hp:100,maxHp:100},enemy:{hp:80,id:"boundary_guard",intent:{id:"thrust"}}};
const next={player:{hp:85,maxHp:100},enemy:{hp:65,id:"boundary_guard",intent:{id:"brace"}}};
assert.equal(confirmedRidgeCue186(prev,next,1,false,"attack",true,100),undefined);
assert.equal(confirmedRidgeCue186(undefined,next,1,true,"attack",true,100),undefined);
assert.equal(confirmedRidgeCue186(prev,undefined,1,true,"retreat",true,100,"retreat"),undefined);
const a=confirmedRidgeCue186(prev,next,1,true,"attack",true,100);assert.equal(a.hit,true);assert.equal(a.reaction.pose,"hurt");
const die=confirmedRidgeCue186(prev,undefined,1,true,"guard",true,100,"defeat",true);assert.equal(die.reaction.pose,"death");
const injured=confirmedRidgeCue186(prev,undefined,1,true,"guard",true,100,"defeat",false);assert.equal(injured.reaction.pose,"defeat");
console.log(JSON.stringify({cases,maxError,maxAdvance,failures:errors.length,firstFailures:errors.slice(0,20)}));
assert.equal(errors.length,0,"Unreachable art contact");
