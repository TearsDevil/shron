import assert from "node:assert/strict";
import {makeActors,session,read,localRig,closeAll,failureShots} from "./hero185_world.mjs";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
const folder=process.env.SHR191_PEER_PROOF||"/tmp/shr191-peer";mkdirSync(folder,{recursive:true});
const pairs=[["160_leech_spear","160_marsh_crusher"],["160_boundary_pike","160_watch_cleaver"]];
const bases={"160_leech_spear":"hunter_spear","160_marsh_crusher":"marsh_crusher","160_boundary_pike":"polearm_pike","160_watch_cleaver":"iron_cleaver"};
const result=[];
try{
 for(const [i,weapons] of pairs.entries()){
  const people=await makeActors("room",i===0?["preset_f_craftsman_0","preset_f_leatherworker_0"]:["preset_m_hunter_0","preset_m_wanderer_0"]);
  people.forEach((p,j)=>execFileSync("python",["qa/hero191_seed.py",p.id,weapons[j]],{stdio:"pipe"}));
  const viewers=[await session(people[0],390,folder),await session(people[1],320,folder)];
  for(const [j,viewer] of viewers.entries()){
   await localRig(viewer).waitFor();
   const other=people[1-j],weapon=weapons[1-j],peer=viewer.page.locator(".neighbor").filter({has:viewer.page.locator('[data-remote-character="'+other.id+'"]')});
   await peer.waitFor();
   const packet=(await read(viewer,"/hut/snapshot")).residents.find(x=>x.id===other.id);
   assert.equal(packet.visual182.weapon.code,bases[weapon]);assert.equal(packet.visual182.weapon.visualVariant189,weapon);assert.equal(packet.visual182.weapon.condition,1);
   const mode=await viewer.page.waitForFunction(({id,weapon,preset})=>{
    const scene=document.querySelector(".hearth-scene"),hit=scene?.querySelector('[data-remote-character="'+id+'"]'),outer=hit?.closest(".neighbor");
    if(!outer||hit.getAttribute("data-remote-preset")!==preset)return false;
    const rig=outer.querySelector('[data-room-hero-remote182="true"] [data-hero-render="skeletal179d"]');
    if(rig?.dataset.heroPreset===preset&&(rig.dataset.heroEquipment||"").split(",").includes(weapon))return "exact";
    if(scene.dataset.room182Budget==="light"&&!outer.querySelector(".hero179d-canvas")&&[...outer.querySelectorAll("img")].some(im=>im.complete&&im.naturalWidth>0&&im.src.includes(preset)))return "light-exact";
    return false;
   },{id:other.id,weapon,preset:other.preset},{timeout:30000});
   await viewer.shot("peer-"+weapon);result.push({preset:other.preset,weapon,mode:await mode.jsonValue(),metrics:await viewer.proof()});
   assert.deepEqual(viewer.errors,[]);assert.deepEqual(viewer.assets,[]);
  }
  for(const viewer of viewers)await viewer.ctx.close();
 }
 writeFileSync(join(folder,"peer-results.json"),JSON.stringify(result,null,2));console.log(JSON.stringify(result));
}catch(e){await failureShots(folder);throw e}finally{await closeAll()}
