import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {normalizeRig179d,rigSoles179d,worldPoint179d} from '../frontend/src/combat061/hero179dModel.ts';
import {roadBones232,pace232} from '../frontend/src/combat061/roadGait232.ts';
for(const model of 'male female herbalist hunter guardsman fisherman fisher craftsman leatherworker'.split(' ')){
 test(model+' | both feet pass, support sticks, stance repeats',()=>{
  const rig=normalizeRig179d(JSON.parse(readFileSync(new URL('../frontend/public/assets/hero179d/'+model+'.json',import.meta.url))),model);
  const step=pace232(model),soles=rigSoles179d(rig);
  for(const h of [1,.5,0]){
   let diff=[],start;
   for(let i=0;i<=120;i++){
    const q=i/60,b=roadBones232(rig,{}, {distance:q*step,horizontal:h,weight:1});
    const feet=['foot_near','foot_far'].map((id,j)=>{
     const pt=worldPoint179d(rig,b,id,soles[id]);
     assert.ok(pt.every(Number.isFinite));
     const t=(q+.5+j)%2;
     if(t<1){
      const expectedX=rig.ground[0]+(2*j-1)*(26+45*(1-h))+(.5-t)*step*h;
      assert.ok(Math.abs(pt[0]-expectedX)<.01 && Math.abs(pt[1]-soles[id][1])<.01);
     }else if(Math.abs(t-1.5)<.01)assert.ok(pt[1]<soles[id][1]-28);
     return pt;
    });
    diff.push(feet[0][0]-feet[1][0]);
    if(i===0)start=feet.flat();
    if(i===120)assert.ok(feet.flat().every((v,k)=>Math.abs(v-start[k])<.01));
   }
   if(h===1)assert.ok(Math.min(...diff)<-120 && Math.max(...diff)>120);
  }
 });
}

import {routeWalk232} from '../frontend/src/combat061/roadGait232.ts';
import {sampleWardrobe179e} from '../frontend/src/combat061/hero179dMotion.ts';
import {groundedBones179d} from '../frontend/src/combat061/hero179dModel.ts';
for(const model of 'male female herbalist hunter guardsman fisherman fisher craftsman leatherworker'.split(' ')){
 test(model+' | short steps, direction changes, grounded settling, four projections',()=>{
  const rig=normalizeRig179d(JSON.parse(readFileSync(new URL('../frontend/public/assets/hero179d/'+model+'.json',import.meta.url))),model);
  const idle=sampleWardrobe179e(model,1700,false).angles,grounded=groundedBones179d(rig,idle,'both'),soles=rigSoles179d(rig);
  for(const css of [.08,.105,.111,.127])for(const length of [20,70,135,330,620]){
   const total=length*css,segments=[
    {from:0,offset:.25,start:0,length:total*.25,horizontal:1,facing:1},
    {from:.25,offset:.5,start:total*.25,length:total*.25,horizontal:.45,facing:1},
    {from:.5,offset:.75,start:total*.5,length:total*.25,horizontal:.92,facing:-1},
    {from:.75,offset:1,start:total*.75,length:total*.25,horizontal:.1,facing:-1},
   ];
   let prev;
   for(let k=0;k<=100;k++){
    const p=k/100,walk=routeWalk232(segments,total,p,css,model);
    const bones=roadBones232(rig,{},walk,idle);
    assert.ok(walk.distance>=-1e-8&&walk.distance<=length+1e-8&&walk.horizontal>=0&&walk.horizontal<=1&&walk.weight>=0&&walk.weight<=1);
    const feet=['foot_near','foot_far'].map(id=>worldPoint179d(rig,bones,id,soles[id]));
    for(let i=0;i<2;i++)assert.ok(feet[i][1]<=soles[i?'foot_far':'foot_near'][1]+.01);
    assert.ok(Math.min(...feet.map((f,i)=>Math.abs(f[1]-soles[i?'foot_far':'foot_near'][1])))<.02);
    // At stop and reversal the driven pose settles to precisely the idle
    // rig, not a different wide-legged walk frame. Mirroring itself remains
    // a 2D art operation at a confirmed direction change.
    if(k===0||k===50||k===100){
     assert.ok(walk.weight<1e-7);
     for(const [id,a] of bones){const b=grounded.get(id);assert.ok(Math.hypot(a.x-b.x,a.y-b.y)<.001,model+' stop '+id);}
    }
    if(prev)assert.ok(feet.every((f,i)=>Math.hypot(f[0]-prev[i][0],f[1]-prev[i][1])*css<12),'abrupt foot step '+model+' '+length+' '+p);
    prev=feet;
   }
  }
 });
}
