import {test} from "node:test";
import assert from "node:assert/strict";
import {gateBeat140,gateClips140,phase140} from "../frontend/src/combat061/gatekeeper140.ts";
const meta=clip=>({duration:2,impact:/heavy/.test(clip)?1.05:/incoming/.test(clip)?.7:null});
const choose=(cue,ms,terminal,phase=1,intent="strike")=>gateBeat140(cue,ms,terminal,phase,intent,meta);
const evt=(type,target,source,amount=1)=>({type,target,source,amount});
const c=(action,intent,gatePhase,events)=>({key:"turn",action,intent,gatePhase,events});
test("all three phases telegraph/read restored state without replay",()=>{
 for(const phase of [1,2,3]){
  const suffix=phase===1?"":phase;
  assert.equal(choose(undefined,1000,undefined,phase).clip,"idle"+suffix);
  assert.equal(choose(undefined,1000,undefined,phase,"heavy").clip,"ready"+suffix);
 }
 assert.equal(choose(undefined,200,undefined,3,"brace").clip,"guard3");
 assert.equal(new Set(gateClips140).size,17);
 assert.equal(phase140(99),1);
});
test("server-confirmed strike, dodge and shield counter use the phase that acted",()=>{
 assert.equal(choose(c("guard","strike",1,[evt("block","player","guard")]),10,undefined,2).clip,"incoming");
 const heavy=choose(c("dodge","heavy",3,[evt("dodge","player","enemy")]),150,undefined,3,"brace");
 assert.equal(heavy.clip,"heavy3");assert.ok(Math.abs(heavy.replyHit-396.226)<.02);
 const recoil=c("heavy","brace",2,[evt("damage","player","recoil")]);
 assert.equal(choose(recoil,500,undefined,3).clip,"guard2");
 assert.equal(choose(recoil,620,undefined,3).clip,"incoming2");
 assert.equal(choose(c("guard","brace",2,[evt("damage","player","poison")]),300,undefined,2).clip,"idle2");
});
test("hit, fall and relief are distinct; retreat has no invented attack",()=>{
 const hit=c("attack","brace",3,[evt("damage","enemy","attack",18)]);
 assert.equal(choose(hit,230,undefined,3).clip,"hurt");
 assert.equal(choose(hit,230,"victory",3).clip,"fall");
 assert.equal(choose(hit,3000,undefined,3).clip,"idle3");
 assert.equal(choose(c("retreat","heavy",1,[]),100,undefined,1).clip,"idle");
});
