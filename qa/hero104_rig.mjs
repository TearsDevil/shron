import test from 'node:test';
import assert from 'node:assert/strict';
import {chains,CLIPS,leg104,rig104} from '../frontend/src/hero104/rig104.mjs';
const dist=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const j={pelvis:[190,327],torso:[190,309],head:[190,157],farShoulder:[222,170],farElbow:[247,251],farHand:[255,320],nearShoulder:[146,169],nearElbow:[124,254],nearHand:[119,323],farThigh:[216,337],farShin:[227,433],farFoot:[238,550],nearThigh:[168,337],nearShin:[158,436],nearFoot:[152,550]};
test('analytical knee clamps impossible target without extending segments',()=>{
 for(const t of [[2,6],[1,40],[0,0],[-13,0]]){
  const res=leg104([0,0],t,5,4);
  assert.ok(Math.abs(dist([0,0],res.knee)-5)<1e-7);
  assert.ok(Math.abs(dist(res.knee,res.ankle)-4)<1e-7);
 }
});
test('all five clips preserve each bone length and guard/attack/hit move different joints',()=>{
 for(const [clip,seconds] of Object.entries(CLIPS))for(let i=0;i<120;i++){
  const pose=rig104(clip,i/120*seconds,j);
  for(const [bone,parent] of Object.entries(chains))if(parent)
   assert.ok(Math.abs(dist(pose.map[bone].p,pose.map[parent].p)-dist(j[bone],j[parent]))<1e-7,bone);
 }
 assert.notEqual(rig104('attack',.7,j).map.nearHand.a,rig104('hit',.5,j).map.nearHand.a);
 assert.notEqual(rig104('guard',.7,j).map.nearHand.a,rig104('idle',.7,j).map.nearHand.a);
});
test('planted foot stays at fixed world position, zero angle and no lift',()=>{
 const world={};
 for(let i=0;i<120;i++){
  const pose=rig104('walk',i/120*CLIPS.walk,j);
  for(const [side,c] of Object.entries(pose.contacts)){
   if(c.support){
    assert.ok(c.overreach<.01);
    assert.ok(Math.abs(c.ankle[1]-j[side+'Foot'][1])<.01);
    assert.equal(pose.map[side+'Foot'].a,0);
    const x=c.ankle[0]+pose.scroll;
    if(world[side]!==undefined)assert.ok(Math.abs(world[side]-x)<.01);
    world[side]=x;
   }else{delete world[side];assert.ok(c.lift>=0);}
  }
 }
});
