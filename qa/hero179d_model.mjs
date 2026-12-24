// Pure deterministic verification against the actual two derivative manifests.
// Run with Node 22+ --experimental-strip-types (or the project's TS runner).
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {normalizeRig179d,bones179d,worldPoint179d,groundedBones179d,rigModel179d,rigSoles179d} from '../frontend/src/combat061/hero179dModel.ts';
import {poses179d,clips179d,sample179d,duration179d} from '../frontend/src/combat061/hero179dMotion.ts';
assert.equal(poses179d.length,21);
assert.equal(rigModel179d('MALE','preset_m_wanderer_0'),'male');
assert.equal(rigModel179d('female','preset_m_wanderer_0'),undefined);
assert.equal(rigModel179d('female','preset_f_herbalist_0'),'herbalist');
assert.equal(rigModel179d('male','preset_m_guardsman_0'),'guardsman');
assert.equal(rigModel179d('male','preset_m_fisherman_0'),'fisherman');
assert.equal(rigModel179d('female','preset_m_guardsman_0'),undefined);
assert.equal(rigModel179d('female','preset_m_fisherman_0'),undefined);
assert.equal(rigModel179d('male','preset_f_herbalist_0'),undefined);
let samples=0;
for(const model of ['male','female','hunter','fisher','herbalist','guardsman','fisherman','craftsman','leatherworker']){
 const base=new URL('../frontend/public/assets/hero179d/',import.meta.url);
 const raw=JSON.parse(readFileSync(new URL(model+'.json',base)));
 const rig=normalizeRig179d(raw,model);assert(rig);const sole=rigSoles179d(rig);
 if(model!=='male'&&model!=='female'){const noSole=structuredClone(raw);delete noSole.soles;assert.equal(normalizeRig179d(noSole,model),null);const badSole=structuredClone(raw);badSole.soles.foot_near=[0,900];assert.equal(normalizeRig179d(badSole,model),null);}
 assert.equal(createHash('sha256').update(readFileSync(new URL(model+'.webp',base))).digest('hex'),rig.atlas.sha256);
 const bad=structuredClone(raw);bad.parts[0].parent=bad.parts[0].id;assert.equal(normalizeRig179d(bad,model),null);
 const bad2=structuredClone(raw);bad2.parts[0].rect[2]=9999;assert.equal(normalizeRig179d(bad2,model),null);
 const bad3=structuredClone(raw);bad3.sockets.main.part='foot_far';assert.equal(normalizeRig179d(bad3,model),null);
 const neutral=bones179d(rig,{});for(const part of rig.parts){const point=worldPoint179d(rig,neutral,part.id,part.pivot);assert.deepEqual(point,part.pivot);}
 for(const pose of poses179d){
  const clip=clips179d[pose],duration=duration179d(pose,model);assert(clip.frames.length>=2);assert.equal(clip.frames[0].t,0);assert.equal(clip.frames.at(-1).t,1);
  for(let t=0;t<=duration;t+=16){
   const frame=sample179d(pose,model,t),bones=groundedBones179d(rig,frame.angles,frame.support,frame.step,frame.nextSupport,frame.supportMix);
   for(const transform of bones.values())assert(Object.values(transform).every(Number.isFinite));
   for(const id of ['main','off'])assert(worldPoint179d(rig,bones,rig.sockets[id].part,rig.sockets[id].point).every(Number.isFinite));
   if(frame.support!=='fall'&&frame.nextSupport!=='fall'){
    const soles=['foot_near','foot_far'].map(id=>{return worldPoint179d(rig,bones,id,sole[id])[1]-sole[id][1]});
    assert(Math.abs(Math.max(...soles))<.00001);
   }
   for(const p of rig.parts){if(!p.parent)continue;const parent=rig.parts.find(q=>q.id===p.parent),a=bones.get(p.id),b=bones.get(parent.id);assert(Math.abs(Math.hypot(a.x-b.x,a.y-b.y)-Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1]))<.00001);}
   samples++;
  }
  assert.notDeepEqual(sample179d(pose,'male',duration*.3).angles,sample179d(pose,'female',duration*.3).angles);
 }
 for(const [pose,ms] of [['attack',190],['heavy',450],['side',190]]){
  const mark=clips179d[pose].frames.find(f=>f.t===clips179d[pose].impact);
  assert(mark);
  assert.equal(sample179d(pose,'male',ms).angles.arm_near_upper,mark.angles.arm_near_upper);
 }
}
console.log('21 distinct clips × 9 actual rigs: '+samples+' FK samples, atlas digest, strict invalid paths, exact sockets and preserved limb length OK.');
