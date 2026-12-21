import assert from "node:assert/strict";
import test from "node:test";
import {bellBeat151,bellClips151} from "../frontend/src/combat061/bellringer151.ts";
const meta=clip=>({duration:clip.startsWith("heavy")?1.24:1,impact:clip.startsWith("heavy")?.67:null});
const turn=(fields={})=>({intent:"listen",phaseBefore:1,phaseAfter:1,reply:false,opening:false,
 hit:0,damage:0,healed:0,weaponWear:0,...fields});
test("all phase clips, default guards, no replay after reload",()=>{
 assert.equal(new Set(bellClips151).size,20);
 for(const phase of [1,2,3]){
  const suffix=phase===1?"":String(phase);
  assert.equal(bellBeat151(undefined,200,undefined,phase,"rest",meta).clip,"idle"+suffix);
  assert.equal(bellBeat151(undefined,200,undefined,phase,"bell",meta).clip,"ready"+suffix);
  assert.equal(bellBeat151(undefined,200,undefined,phase,"listen",meta).clip,"guard"+suffix);
  assert.equal(bellBeat151(undefined,200,undefined,phase,"bell",meta).shockAge,Infinity);
 }
});
test("an opening stuns, but never invents an attack or wave",()=>{
 const cue={action:"dodge",bell:turn({intent:"bell",phaseBefore:2,phaseAfter:2,opening:true})};
 const beat=bellBeat151(cue,200,undefined,2,"bell",meta);
 assert.equal(beat.clip,"stun");
 assert.equal(beat.shockAge,Infinity);
 assert.equal(beat.replyHit,Infinity);
});
test("resolved phase uses old attack, then confirmed transition; wave starts at authored impact",()=>{
 const cue={action:"attack",bell:turn({intent:"bell",phaseBefore:2,phaseAfter:3,reply:true,hit:13,damage:23})};
 const active=bellBeat151(cue,400,undefined,3,"rampage",meta);
 assert.equal(active.clip,"heavy2");
 assert.ok(active.shockAge<0);
 const impact=bellBeat151(cue,active.replyHit,undefined,3,"rampage",meta);
 assert.equal(impact.clip,"heavy2");assert.equal(impact.shockAge,0);
 assert.equal(bellBeat151(cue,850,undefined,3,"rampage",meta).clip,"transition3");
 assert.equal(bellBeat151(cue,4500,undefined,3,"rampage",meta).clip,"ready3");
});
test("terminal pose has no ghost counter after a quiet fatal strike",()=>{
 const cue={action:"heavy",bell:turn({intent:"rest",phaseBefore:3,phaseAfter:3,hit:9})};
 const done=bellBeat151(cue,800,"victory",3,"rest",meta);
 assert.equal(done.clip,"fall");
 assert.equal(done.shockAge,Infinity);
});
