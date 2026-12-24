import assert from "node:assert/strict";
import {makeActors,session,read,command,localRig,travelRig,closeAll,failureShots} from "./hero185_world.mjs";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {execFileSync} from "node:child_process";
const folder=process.env.SHR191_PROOF||"/tmp/shr191-native";mkdirSync(folder,{recursive:true});
const all=[["preset_m_hunter_0",390],["preset_f_leatherworker_0",402],["preset_m_wanderer_0",320],["preset_f_scout_0",375],["preset_f_fisher_0",430],["preset_f_herbalist_0",390],["preset_m_guardsman_0",320],["preset_m_fisherman_0",375],["preset_f_craftsman_0",402]];
const rows=[["160_leech_spear", "Копьё болотного промысловика", "MAIN_HAND", "hunter_spear"], ["160_marsh_crusher", "Костолом тлеющей гати", "MAIN_HAND", "marsh_crusher"], ["160_boundary_pike", "Рогатина каменной межи", "MAIN_HAND", "polearm_pike"], ["160_watch_cleaver", "Последний караул", "MAIN_HAND", "iron_cleaver"]];
const key=s=>JSON.stringify(s.me.inventory.map(x=>[x.id,x.template_code,x.genetics,x.equipped_slot,x.durability,x.quantity]).sort());
const snap=a=>read(a,"/hut/snapshot");
const report=[];
async function visual(loc,expected){
 await loc.waitFor({state:"visible"});
 await loc.evaluate(async(e,expected)=>{const end=performance.now()+14000;while(performance.now()<end){if(expected.every(code=>(e.dataset.heroEquipment||"").split(",").includes(code)))return;await new Promise(r=>setTimeout(r,70));}throw Error("actual prop not drawn: "+JSON.stringify(e.dataset));},expected);
}
try{
 for(const [preset,width] of all.filter(([x])=>!process.env.SHR191_ONLY||x===process.env.SHR191_ONLY)){
  const [actor]=await makeActors("travel",[preset]);execFileSync("python",["qa/hero187_variant_seed.py",actor.id,"worn"],{stdio:"pipe"});execFileSync("python",["qa/hero188_seed.py",actor.id,"160_frost_ward"],{stdio:"pipe"});execFileSync("python",["qa/hero191_seed.py",actor.id,"bag"],{stdio:"pipe"});
  const a=await session(actor,width,folder);await a.page.locator(".home .map").waitFor();
  const expected=["ember_brand","bark_buckler"];
  const modal=a.page.getByRole("dialog",{name:"Сумка и снаряжение"});
  await a.page.locator(".home .bag").click();await modal.getByRole("button",{name:"Снаряжение",exact:true}).click();
  const rig=modal.locator('[data-hero-render="skeletal179d"]');await visual(rig,expected);await a.shot("old-wardrobe");
  for(let i=0;i<rows.length;i++){
   const [id,name,slot,base]=rows[i],before=key(await snap(a)),posts=a.posts.length;
   async function pick(){const all=modal.getByRole("button",{name:"Все вещи",exact:true});if(await all.count())await all.click();const tile=modal.getByRole("button",{name:name+" ×1",exact:true});if(await tile.getAttribute("aria-pressed")==="true")await tile.click();await tile.click();await modal.locator("[data-wardrobe-preview]").waitFor();}
   if(preset==="preset_m_wanderer_0"){
    const bad=async route=>route.fulfill({status:200,contentType:"image/webp",body:Buffer.from("invalid-webp")});
    const pattern="**/"+id+"_PROP.webp"; await a.page.route(pattern,bad);
    await pick();await visual(rig,[base,"bark_buckler"]);await a.shot("fallback-"+id);
    await modal.locator("[data-wardrobe-cancel]").click();await visual(rig,expected);await a.page.unroute(pattern,bad);
   }
   await pick();const next=expected.slice();next[0]=id;await visual(rig,next);await a.shot("preview-"+id);
   assert.equal(key(await snap(a)),before);assert.equal(a.posts.length,posts);
   await modal.locator("[data-wardrobe-cancel]").click();await visual(rig,expected);
   assert.equal(key(await snap(a)),before);assert.equal(a.posts.length,posts);
   await pick();const icon=modal.locator('img[src*="/191-items/'+id+'_ICON.webp"]').first();await icon.waitFor();assert(await icon.evaluate(async i=>{await i.decode();return i.naturalWidth===256}));
   await modal.locator("[data-wardrobe-equip]").click();await a.page.waitForTimeout(300);
   assert.equal((await snap(a)).me.inventory.find(x=>x.equipment160?.id===id)?.equipped_slot,slot);
   expected[0]=id;await visual(rig,expected);
  }
  await modal.locator("[data-wardrobe-zoom]").click();await visual(rig,expected);await a.shot("new-wardrobe");await a.page.locator("[data-wardrobe-zoom-close]").click();
  await modal.getByRole("button",{name:"Закрыть",exact:true}).click();await modal.waitFor({state:"detached"});await visual(localRig(a),expected);await a.shot("room");
  await a.page.locator(".home .map").first().click();const map=a.page.getByRole("dialog",{name:"Живая карта долины"});await map.locator('[data-area="overgrown_edge"].world093__point').click();await map.locator('[data-map-action="depart-side"]').first().click();
  await a.page.locator(".travel094").waitFor();await visual(travelRig(a),expected);await a.shot("travel");
  const kit=(await read(a)).travelKit182;
  assert.equal(kit.weapon.code,rows.at(-1)[3]);assert.equal(kit.weapon.visualVariant189,expected[0]);assert.equal(kit.shield.code,"bark_buckler");assert.equal(kit.shield.visualVariant189,undefined);
  const start=await a.proof();await a.page.evaluate(()=>window.__qa182.emit("deactivated"));await a.page.waitForTimeout(350);const hidden=await a.proof();assert.equal(hidden.liveBytes,0);assert.equal(hidden.canvas,0);assert.equal(hidden.created,hidden.closed);
  await a.page.evaluate(()=>window.__qa182.emit("activated"));await visual(travelRig(a),expected);
  await command(a,"home",()=>a.page.locator('[data-travel094-action="home"]').first().click());await a.page.locator(".home .map").waitFor();
  const close=a.page.locator(".return-actions").getByRole("button",{name:"Закрыть",exact:true});if(await close.count())await close.click();await visual(localRig(a),expected);
  const end=await a.proof();assert.equal(end.listeners,start.listeners);assert.equal(end.sockets,start.sockets);assert.deepEqual(a.errors,[]);assert.deepEqual(a.assets,[]);
  report.push({preset,width,start,hidden,end});writeFileSync(join(folder,"report.json"),JSON.stringify(report,null,2));await a.ctx.close();
 }
 console.log(JSON.stringify({passed:true,report}));
}catch(e){await failureShots(folder);throw e}finally{await closeAll()}
