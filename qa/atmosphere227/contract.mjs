import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import {roadAmbient227,homeAmbient227} from "../../frontend/src/audio/context227.ts";
import {roadAtmosphere227,roomAtmosphere227} from "../../frontend/src/game/atmosphere227Model.ts";
import {elderFoot227,elderWalkBones227,roomWalkDuration227} from "../../frontend/src/combat061/elderWalk227.ts";
import {sampleWorld182} from "../../frontend/src/combat061/hero179dMotion.ts";
import {groundedBones179d,worldPoint179d} from "../../frontend/src/combat061/hero179dModel.ts";

const forest="REG_045_BLACKWOODS",mire="REG_045_ROTTEN_MIRE",rift="REG_045_ROOT_RIFT";
test("weather plan uses current area and state; never more than two layer textures",()=>{
 const regions=[forest,mire,rift,"REG_045_DEAD_VILLAGE","REG_045_DROWNED_MILL",undefined];
 for(const r of regions)for(const part of ["day","dawn","dusk","night"])for(const weather of ["clear","rain","fog","wind","storm"]){
  const q=roadAtmosphere227(r,{part,weather});
  assert.ok(!q||q.layers.length<=2);
  if(weather==="rain"||weather==="storm")assert.ok(q.rain);
  if(weather==="fog")assert.equal(q.layers.length,2);
  if(q?.layers.some(x=>x.art==="black_plague"))assert.equal(r,rift);
 }
 assert.equal(roadAtmosphere227(forest,undefined),undefined);
 assert.equal(roadAtmosphere227(forest,{weather:"clear",part:"day"}).id,"forest");
 assert.equal(roadAtmosphere227(forest,{weather:"clear",part:"night"}),undefined);
});
test("hearth and underground do not show fire particles when cold or repaired alone",()=>{
 for(const fire of ["cold","damaged","prepared",undefined])assert.ok(!roomAtmosphere227("izba",fire,false)?.layers.some(x=>x.art==="fire_embers"||x.art==="hearth_smoke"));
 assert.equal(roomAtmosphere227("izba","burning",true).id,"hearth");
 assert.equal(roomAtmosphere227("izba","normal",true).id,"hearth");
 assert.equal(roomAtmosphere227("izba","dying",false).id,"embers");
 assert.equal(roomAtmosphere227("smeltery_3","cold",true,false).id,"cellar_dust");
 assert.equal(roomAtmosphere227("smeltery_3","cold",true,true).id,"forge");
});
test("audio routes weather, time and actual fire without new unlicensed files",()=>{
 assert.equal(roadAmbient227(forest,undefined,{part:"night",weather:"clear"}),"night");
 assert.equal(roadAmbient227(forest,undefined,{part:"dawn",weather:"rain"}),"rain");
 assert.equal(roadAmbient227(mire,undefined,{part:"day",weather:"fog"}),"pond");
 assert.equal(roadAmbient227("REG_045_DROWNED_MILL",undefined,{part:"day",weather:"clear"}),"mill");
 assert.equal(roadAmbient227(rift,undefined,{part:"night",weather:"fog"}),"nav-dungeon");
 assert.equal(homeAmbient227("izba","cold",false,"rain",false,false),"rain");
 assert.equal(homeAmbient227("izba","burning",true,"rain",false,false),"campfire");
 assert.equal(homeAmbient227("smeltery_3","cold",false,"clear",true,false),"forge");
});
test("elder actual sole target and no forward support slide; other visual route durations untouched",()=>{
 const rig=JSON.parse(fs.readFileSync(new URL("../../frontend/public/assets/hero179d/herbalist.json",import.meta.url),"utf8"));
 let maxError=0,maxSlip=0,oldSlip=0,prior;
 for(let d=0;d<=490;d+=2){
  const walk={distance:d,weight:1,horizontal:1};
  const sample=sampleWorld182("herbalist",d/680*1000,false,"stepForward");
  const actual=elderWalkBones227(rig,sample.angles,walk);
  const old=groundedBones179d(rig,sample.angles,sample.support,sample.step,sample.nextSupport,sample.supportMix);
  const points=["foot_near","foot_far"].map((id,i)=>{
   const actualPoint=worldPoint179d(rig,actual,id,rig.soles[id]),q=elderFoot227(walk,i===1);
   const p={actual:actualPoint[0]+d,old:worldPoint179d(rig,old,id,rig.soles[id])[0]+d,swing:q.swing};
   maxError=Math.max(maxError,Math.hypot(actualPoint[0]-rig.soles[id][0]-q.x,actualPoint[1]-rig.soles[id][1]+q.lift));
   if(prior&&!p.swing&&!prior[i].swing){maxSlip=Math.max(maxSlip,Math.abs(p.actual-prior[i].actual));oldSlip=Math.max(oldSlip,Math.abs(p.old-prior[i].old));}
   return p;
  });
  prior=points;
 }
 assert.ok(maxError<5,{maxError});assert.ok(maxSlip<oldSlip/4,{maxSlip,oldSlip});
 assert.equal(roomWalkDuration227(200,"preset_f_herbalist_0"),1360);assert.equal(roomWalkDuration227(200,"preset_m_wanderer_0"),700);
 console.log(JSON.stringify({maxSoleTargetErrorSourcePx:maxError,maxPlantedFrameSlipSourcePx:maxSlip,oldApproxSlipSourcePx:oldSlip}));
});
