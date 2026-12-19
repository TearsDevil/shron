import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {chains,CLIPS,inspect104,leg104,rig104} from '../frontend/src/hero104/rig104.mjs';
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
test('strike gathers rearward, links hip and chest ahead of contact, follows through and settles',()=>{
 const at=u=>rig104('attack',u*CLIPS.attack,j);
 const neutral=at(0), gather=at(.31), lead=at(.40), contact=at(.51), through=at(.59), settle=at(.98);
 const x=p=>p.map.nearHand.p[0];
 assert.ok(gather.root[0]<-10 && gather.angles.pelvis>5 && gather.angles.torso>8);
 assert.ok(x(gather)<x(neutral)-20);
 assert.ok(lead.angles.pelvis<0 && lead.angles.torso>0);
 assert.ok(contact.root[0]>13 && contact.angles.pelvis<-4 && contact.angles.torso<-11);
 const prepareSpeed=(x(neutral)-x(gather))/.31;
 const commitSpeed=(x(contact)-x(lead))/.11;
 assert.ok(commitSpeed>prepareSpeed*6);
 assert.ok(x(through)>x(contact)+5 && through.map.nearHand.a<contact.map.nearHand.a);
 assert.ok(dist(settle.map.nearHand.p,neutral.map.nearHand.p)<4);
 for(let i=0;i<240;i++)for(const c of Object.values(at(i/240).contacts)){
  assert.equal(c.overreach,0);
  assert.ok(dist(c.target,c.ankle)<.01);
 }
});
test('gait transfers pelvis and counter-swings shoulders; roll is airborne only',()=>{
 const at=u=>rig104('walk',u*CLIPS.walk,j), right=at(.11), left=at(.61);
 assert.ok(right.root[0]>3 && left.root[0]<-3);
 assert.ok(right.angles.pelvis>2 && left.angles.pelvis<-2);
 assert.ok(right.angles.torso+right.angles.pelvis<-.5);
 assert.ok(right.angles.nearShoulder>12 && right.angles.farShoulder<-10);
 assert.ok(left.angles.nearShoulder<-12 && left.angles.farShoulder>10);
 for(let i=0;i<240;i++){
  const p=at(i/240);
  for(const [side,c] of Object.entries(p.contacts)){
   const a=p.map[side+'Foot'].a;
   if(c.support)assert.equal(a,0);
   else assert.ok(Number.isFinite(a) && Math.abs(a)<.22);
  }
 }
 assert.ok(at(.78).contacts.near.lift>16);
});

const privateManifest=process.env.SHRON_D6_PRIVATE_MANIFEST;
if(privateManifest)test('D6 source pack: planted sole support remains reachable over repeated cycles',()=>{
 const {joints}=inspect104(JSON.parse(readFileSync(privateManifest,'utf8')));
 for(const [clip,seconds] of Object.entries(CLIPS)){
  const world={};
  for(let i=0;i<960;i++){
   const p=rig104(clip,i/480*seconds,joints);
   for(const [side,c] of Object.entries(p.contacts)){
    if(!c.support){delete world[side];continue;}
    assert.ok(c.overreach<.01);
    assert.ok(dist(c.target,c.ankle)<.01);
    assert.equal(p.map[side+'Foot'].a,0);
    const x=c.ankle[0]+p.scroll;
    if(world[side]!==undefined)assert.ok(Math.abs(world[side]-x)<.01);
    world[side]=x;
   }
  }
 }
});
