import assert from "node:assert/strict";
import test from "node:test";
import {acceptWolf133,wolfClips133,wolfCue133,wolfPose133} from "../frontend/src/ridge067/wolf133.ts";

function atlas(){
 return {version:1,profile:"slope_wolf",complete:true,sourceCount:20,pages:[{src:"foe-0.webp"}],clips:Object.fromEntries(wolfClips133.map(clip=>[
  clip,{duration:1,impact:(clip==="incoming"||clip==="heavy")?.4:null,frames:[[0,0,0,0,100,100,-130,-140],[.5,0,102,0,100,100,-200,-150],[.999,0,204,0,100,100,-130,-140]]},
 ]))};
}
function battle(intent="pounce",ehp=42,hp=100,id="slope_wolf"){
 return {enemy:{id,hp:ehp,intent:{id:intent}},player:{hp}};
}
test("manifest: exact wolf profile, complete pack, no unlisted pages, finite strictly sorted frames",()=>{
 assert.ok(acceptWolf133(atlas()));
 for(const wrong of [
  {...atlas(),profile:"bell_raven"},
  {...atlas(),sourceCount:19},
  {...atlas(),pages:[{src:"../foe-0.webp"}]},
  {...atlas(),clips:{...atlas().clips,approach:undefined}},
 ]){
  assert.equal(acceptWolf133(wrong),false);
 }
 const invalid=atlas();invalid.clips.ready.frames[0][1]=1;
 assert.equal(acceptWolf133(invalid),false);
 const broken=atlas();broken.clips.ready.frames[2][0]=.5;
 assert.equal(acceptWolf133(broken),false);
});
test("no synthetic or replayed attacks; use previous accepted server intent and preserve misses",()=>{
 const before=battle(), after=battle("circle",42,100);
 assert.equal(wolfCue133(before,after,1,false,0),undefined);
 assert.equal(wolfCue133(before,after,2,true,0,"retreat"),undefined);
 assert.equal(wolfCue133(battle("pounce",42,100,"bell_raven"),after,1,true,0),undefined);
 assert.deepEqual(wolfCue133(before,after,1,true,0,undefined,"dodge")?.clips,["heavy"]);
 assert.deepEqual(wolfCue133(battle("circle"),battle("pounce",42,96),1,true,0,undefined,"guard")?.clips,["incoming"]);
 assert.deepEqual(wolfCue133(battle("circle"),battle("rest",38),1,true,0,undefined,"flank")?.clips,["hurt","approach"]);
 assert.equal(wolfCue133(battle("rest"),after,1,true,0),undefined);
});
test("pure visual approach, anticipation and terminal poses are isolated",()=>{
 const a=atlas(), b=battle();
 const first=wolfCue133(undefined,b,1,true,0);
 assert.deepEqual(first?.clips,["approach","roar"]);
 assert.equal(wolfPose133(a,first,30,"pounce")[0],"approach");
 assert.equal(wolfPose133(a,first,1020,"pounce")[0],"roar");
 assert.equal(wolfPose133(a,undefined,44,"pounce")[0],"ready");
 assert.equal(wolfPose133(a,undefined,44,"rest")[0],"idle");
 const win=wolfCue133(battle("rest",10),undefined,2,true,0,"victory","attack");
 assert.deepEqual(win?.clips,["fall"]);
 assert.deepEqual(wolfPose133(a,undefined,1000,"pounce",true),["fall",1]);
});
