import test from "node:test";
import assert from "node:assert/strict";
import {shishigaBeat154} from "../frontend/src/combat061/shishiga154.ts";

const damage=(target,amount)=>({type:"damage",target,amount});
const strike=(...events)=>({action:"attack",events});
const retreat={action:"retreat",events:[]};
const timing=clip=>({duration:clip==="idle"?1.5:clip==="leave"?.5:1,impact:clip==="incoming"?.73:null});
const frame=(cue,ms,outcome,arrived=1000)=>shishigaBeat154(cue,ms,arrived,outcome,timing);

test("only authoritative scratch animates a counter and exposes the pack impact time",()=>{
 const confirmed=strike(damage("enemy",8),damage("player",9));
 assert.equal(frame(confirmed,200).clip,"hurt");
 const reply=frame(confirmed,385);
 assert.equal(reply.clip,"incoming");
 assert.ok(reply.replyAt>600&&reply.replyAt<650);
 for(const cue of [strike(damage("enemy",8)),strike(damage("player",0)),strike()]){
   assert.notEqual(frame(cue,400).clip,"incoming");
   assert.equal(frame(cue,400).replyAt,undefined);
 }
});

test("victory, voluntary retreat and forced escape interpret distinct receipts",()=>{
 const hit=strike(damage("enemy",8));
 assert.equal(frame(hit,190,"victory").clip,"fall");
 assert.equal(frame(retreat,30,"retreat").clip,"leave");
 assert.equal(frame(retreat,300,"retreat").visible,false);
 assert.equal(frame(strike(damage("player",9)),390,"escape").clip,"incoming");
 assert.equal(frame(strike(damage("player",9)),780,"escape").clip,"leave");
 assert.equal(frame(strike(damage("player",9)),1100,"escape").visible,false);
});

test("a fresh entry only appears or breathes and a restored outcome cannot replay",()=>{
 assert.equal(frame(undefined,0,undefined,10).clip,"appear");
 assert.equal(frame(undefined,0).clip,"idle");
 for(const outcome of ["victory","retreat","escape"]){
  const restored=frame(undefined,0,outcome);
  assert.equal(restored.visible,false);
  assert.equal(restored.replyAt,undefined);
 }
});
