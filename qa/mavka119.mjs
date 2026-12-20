import assert from "node:assert/strict";
import test from "node:test";
import {acceptMavka119,buildLiving117,liveEnemy119,liveEnemyReady119,livingPlan117,livingPlayback117} from "../frontend/src/combat061/living117.ts";

test("the unpublished branch cannot fetch the Mavka pack",async()=>{
 assert.equal(liveEnemy119("mavka"),undefined);
 assert.equal(liveEnemy119("mavka",true),"mavka");
 assert.equal(liveEnemy119("bog_wraith"),"bog_wraith");
 assert.equal(liveEnemy119("Mavka"),undefined);
 let requests=0;
 const old=globalThis.fetch;
 globalThis.fetch=async()=>{requests++;throw new Error("network prohibited")};
 try{
  assert.equal(await buildLiving117({},async()=>null,"foe","mavka"),null);
  assert.equal(requests,0);
  assert.equal(liveEnemyReady119("mavka"),false);
 }finally{globalThis.fetch=old;}
});
test("a partial package cannot replace existing art",()=>{
 const clip={duration:1,frames:[[0],[1]]}, clips=Object.fromEntries(["idle","incoming","heavy","hurt","fall"].map(k=>[k,clip]));
 const exact={version:1,profile:"mavka",sourceCount:18,complete:true,clips};
 assert.equal(acceptMavka119(exact),true);
 assert.equal(acceptMavka119({...exact,sourceCount:10}),false);
 assert.equal(acceptMavka119({...exact,profile:"bog_wraith"}),false);
 assert.equal(acceptMavka119({...exact,complete:false}),false);
 assert.equal(acceptMavka119({...exact,clips:{idle:clip}}),false);
});
test("Mavka takes the existing server intent only; no false hit on brace or recovery",()=>{
 const curse={key:"mire:6",action:"guard",intent:"heavy",events:[{target:"player",type:"stamina",source:"curse",amount:9}]};
 assert.equal(livingPlan117(curse,"mavka").response,true);
 assert.equal(livingPlan117(curse,"bog_wraith").response,false);
 assert.equal(livingPlan117({...curse,intent:"brace"},"mavka").response,false);
 assert.equal(livingPlayback117(undefined,500,undefined,"mavka").foe,"idle");
 assert.equal(livingPlayback117(curse,600,undefined,"mavka").foe,"heavy");
});
