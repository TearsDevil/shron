import assert from "node:assert/strict";
import test from "node:test";
import {acceptRidgeAtlas134,acceptWolf133,ridgeAtlasPose134,wolfClips133} from "../frontend/src/ridge067/wolf133.ts";
import {borderCue134,isRidgeLive134,ridgeCue134} from "../frontend/src/ridge067/border134.ts";

const battle=(intent="brace",enemyHp=54,hp=100,id="boundary_guard")=>({enemy:{id,hp:enemyHp,intent:{id:intent}},player:{hp}});

function atlas(){
 return {version:1,profile:"boundary_guard",complete:true,sourceCount:20,pages:[{src:"foe-0.webp"}],clips:Object.fromEntries(wolfClips133.map(clip=>[
  clip,{duration:1,impact:(clip==="incoming"||clip==="heavy")?.4:null,frames:[[0,0,0,0,200,210,-130,-220],[.5,0,202,0,200,210,-182,-230],[.999,0,404,0,200,210,-130,-220]]},
 ]))};
}
test("guard art is validated against only its own atlas profile",()=>{
 const a=atlas();
 assert.ok(acceptRidgeAtlas134(a,"boundary_guard"));
 assert.equal(acceptWolf133(a),false);
 assert.equal(acceptRidgeAtlas134({...a,sourceCount:19},"boundary_guard"),false);
 a.clips.heavy.frames[0][7]=-500;
 assert.equal(acceptRidgeAtlas134(a,"boundary_guard"),false);
 assert.equal(isRidgeLive134("boundary_guard"),true);
 assert.equal(isRidgeLive134("deaf_bellringer"),false);
});
test("visual brace impact needs actual damage; successful flank and passive rest do not attack",()=>{
 const after=battle("thrust",50,95);
 assert.equal(borderCue134(battle(),after,1,false,0),undefined);
 assert.deepEqual(borderCue134(battle(),after,1,true,0,undefined,"attack")?.clips,["hurt","heavy"]);
 assert.deepEqual(borderCue134(battle(),battle("thrust",48),1,true,0,undefined,"flank")?.clips,["hurt"]);
 assert.equal(borderCue134(battle(),battle("thrust"),1,true,0,undefined,"cover"),undefined);
 assert.equal(borderCue134(battle("rest"),battle(),1,true,0,undefined,"guard"),undefined);
 assert.deepEqual(borderCue134(battle("thrust"),battle(),1,true,0,undefined,"dodge")?.clips,["incoming"]);
});
test("entry and terminal are only freshly confirmed, and next brace is only ready",()=>{
 const a=atlas(), b=battle();
 const intro=borderCue134(undefined,b,1,true,0);
 assert.deepEqual(intro?.clips,["approach","roar"]);
 assert.equal(ridgeAtlasPose134(a,undefined,46,true)[0],"ready");
 assert.equal(borderCue134(b,undefined,2,true,0,"retreat","retreat"),undefined);
 assert.deepEqual(borderCue134(b,undefined,2,true,0,"victory","attack")?.clips,["fall"]);
 assert.deepEqual(ridgeCue134(battle("pounce",42,100,"slope_wolf"),battle("circle",42,100,"slope_wolf"),2,true,0)?.clips,["heavy"]);
});
