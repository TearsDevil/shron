import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {normalizeRig179d} from "../frontend/src/combat061/hero179dModel.ts";
import {contactFrame179d,solveContact179d,propHeads179d,contactTime179d} from "../frontend/src/combat061/hero179dContact.ts";
import {duration179d} from "../frontend/src/combat061/hero179dMotion.ts";
import {stageHeroLayout186,duoStageLayout186,liveContact186,stageCue186} from "../frontend/src/combat061/stageHero186.ts";
const base=new URL("../frontend/",import.meta.url);
const files={...JSON.parse(readFileSync(new URL("src/ridge067/art/manifest.json",base))),...JSON.parse(readFileSync(new URL("src/ridge067/art/manifest-p2.json",base)))};
const names={boundary_guard:"ridge_foe_stone_guard",slope_wolf:"ridge_foe_wolf",bell_raven:"ridge_foe_raven",frost_wanderer:"ridge_foe_frost_wanderer",lost_watchman:"ridge_foe_lost_sentinel"};
const props={ember_brand:[36,512,.5,.6151226158,940,false],knotted_cudgel:[24,100,.45,.83,510,false],spiked_club:[30,100,.51,.84,510,false],iron_cleaver:[24,100,.44,.82,500,false],marsh_crusher:[160,160,.25,.75,460,false],hunter_spear:[160,160,.37,.63,940,true],polearm_pike:[128,128,.35,.66,520,true]};
const clamp=(min,n,max)=>Math.max(min,Math.min(max,n));
let cases=0,maxError=0,errors=[],maxAdvance=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"]){
 const rig=normalizeRig179d(JSON.parse(readFileSync(new URL("public/assets/hero179d/"+model+".json",base))),model);assert(rig);
 for(const [w,h] of [[320,360],[375,520],[390,570],[402,595],[430,650],[320,568],[390,844]])for(const foe of Object.keys(liveContact186))for(const live of [true,false]){
  const info=JSON.parse(readFileSync(new URL("src/combat061/art/e3/manifest.json",base)))[foe];
  const frame=info?{...info.poses.idle,size:info.scale}:foe==="shishiga"?undefined:foe==="deaf_bellringer"?{ground:files.ridge_boss_phase01.anchorPx,bounds:files.ridge_boss_phase01.runtimeAlphaBounds,size:1.04,axis:768}:{ground:[265,498],bounds:[71,15,386,503],size:1};
  const layouts=[stageHeroLayout186(w,h,foe,live,frame),...((foe==="gatekeeper"||foe==="bog_wraith")?[duoStageLayout186(w,h,foe,0,live),duoStageLayout186(w,h,foe,1,live)]:[])];
  for(const layout of layouts){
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
}
const cue={key:"3",action:"attack",intent:"heavy",events:[{type:"damage",target:"enemy",amount:10},{type:"damage",target:"player",amount:5}]};
const rigCue=stageCue186(cue,3,0,true);assert.equal(rigCue.hit,true);assert.equal(rigCue.reaction.pose,"hurt");
assert.equal(stageCue186(undefined,3,0,true,"defeat",true).pose,"death");
console.log(JSON.stringify({cases,maxError,maxAdvance,failures:errors.length,firstFailures:errors.slice(0,10)}));
assert.equal(errors.length,0,"Unreachable art contact");
