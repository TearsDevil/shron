/** Signed exact neck variant fitting; no direct state writes after local fixture. */
import assert from "node:assert/strict";
import {makeActors,session,read,command,localRig,travelRig,closeAll,failureShots,heights} from "./hero185_world.mjs";
import {writeFileSync,mkdirSync} from "node:fs";
import {join} from "node:path";
import {execFileSync} from "node:child_process";
const folder=process.env.SHR188_PROOF||"/tmp/shr188-native";mkdirSync(folder,{recursive:true});
const all=[["preset_m_hunter_0",390],["preset_f_leatherworker_0",402],["preset_m_wanderer_0",320],["preset_f_scout_0",375],["preset_f_fisher_0",430],["preset_f_herbalist_0",390],["preset_m_guardsman_0",320],["preset_m_fisherman_0",375],["preset_f_craftsman_0",402]];
const report=[],coat="160_wolf_coat",shoe="160_raven_boots",codes=["bark_sign","160_bark_ward","160_frost_ward"],names={bark_sign:"Берестяной знак", "160_bark_ward":"Берестяной знак очага", "160_frost_ward":"Оберег последней оттепели"};
let expectedWard="amber_ward_talisman";
const key=s=>JSON.stringify(s.me.inventory.map(x=>[x.id,x.template_code,x.genetics,x.equipped_slot,x.durability,x.quantity]).sort());
const snap=a=>read(a,"/hut/snapshot");
function validateKit(k){assert(k);assert.deepEqual(k.armor.map(p=>p.code).sort(),[shoe,coat].sort());assert.equal(k.weapon.code,"ember_brand");assert.equal(k.shield.code,"bark_buckler");assert.equal(k.visualAccessories.length,5);assert.equal(k.visualAccessories.find(x=>x.slot==="NECK").code,expectedWard);}
async function rare(a,loc,expected=[coat,shoe]){
 await loc.waitFor({state:"visible"});
 await a.page.waitForFunction(({preset,expected,ward})=>[...document.querySelectorAll('[data-hero-render="skeletal179d"]')].some(e=>e.dataset.heroPreset===preset&&e.dataset.heroCoat===expected[0]&&e.dataset.heroShoes===expected[1]&&(e.dataset.heroAccessories||"").split(",").includes(ward)),{preset:a.preset,expected,ward:expectedWard});
 assert.equal(await loc.getAttribute("data-hero-preset"),a.preset);
 await loc.evaluate(async(e,{expected,ward})=>{const end=performance.now()+12000;while(performance.now()<end){if(e.dataset.heroCoat===expected[0]&&e.dataset.heroShoes===expected[1]&&(e.dataset.heroAccessories||"").split(",").includes(ward))return;await new Promise(r=>setTimeout(r,70));}throw Error("actual selected rig wrong: "+JSON.stringify(e.dataset));},{expected,ward:expectedWard});
}
try{
 for(const [preset,width] of all.filter(([p])=>!process.env.SHR188_ROOMS_ONLY&&(!process.env.SHR188_ONLY||p===process.env.SHR188_ONLY))){
  const [actor]=await makeActors("travel",[preset]);execFileSync("python",["qa/hero187_variant_seed.py",actor.id,"worn"],{stdio:"pipe"});execFileSync("python",["qa/hero188_seed.py",actor.id,"bag"],{stdio:"pipe"});expectedWard="amber_ward_talisman";
  const a=await session(actor,width,folder);await a.page.locator(".home .map").waitFor();
  if(preset==="preset_m_hunter_0")await a.record("188-hunter");
  const modal=a.page.getByRole("dialog",{name:"Сумка и снаряжение"});
  await a.page.locator(".home .bag").click();await modal.getByRole("button",{name:"Снаряжение",exact:true}).click();
  const rig=modal.locator('[data-hero-render="skeletal179d"]');await rare(a,rig);await a.shot("old-wardrobe");
  async function pick(code){
   const all=modal.getByRole("button",{name:"Все вещи",exact:true});if(await all.count())await all.click();
   const tile=modal.getByRole("button",{name:names[code]+" ×1",exact:true});if(await tile.getAttribute("aria-pressed")==="true")await tile.click();await tile.click();await modal.locator("[data-wardrobe-preview]").waitFor();
  }
  const index=all.findIndex(([p])=>p===preset)%3,order=[...codes.slice(index),...codes.slice(0,index)];
  for(const code of order){
   const before=key(await snap(a)),posts=a.posts.length,prior=expectedWard;
   await pick(code);expectedWard=code;await rare(a,rig);await a.shot("preview-"+code);
   assert.equal(key(await snap(a)),before);assert.equal(a.posts.length,posts);
   await modal.locator("[data-wardrobe-cancel]").click();expectedWard=prior;await rare(a,rig);
   assert.equal(key(await snap(a)),before);assert.equal(a.posts.length,posts);
   await pick(code);const icon=modal.locator('img[src*="/188-items/'+code+'.webp"]').first();await icon.waitFor();assert(await icon.evaluate(async i=>{await i.decode();return i.naturalWidth===256}));
   await modal.locator("[data-wardrobe-equip]").click();await a.page.waitForTimeout(300);
   assert.ok((await snap(a)).me.inventory.find(x=>(x.equipment160?.id??x.template_code)===code)?.equipped_slot==="NECK");expectedWard=code;await rare(a,rig);await a.shot("worn-"+code);
  }
  await modal.locator("[data-wardrobe-zoom]").click();await rare(a,rig);await a.shot("rare-zoom");await a.page.locator("[data-wardrobe-zoom-close]").click();
  await modal.getByRole("button",{name:"Закрыть",exact:true}).click();await modal.waitFor({state:"detached"});
  await rare(a,localRig(a));await a.shot("rare-room");
  const packet=await read(a);assert.equal(packet.room,"izba");
  await a.page.locator(".home .map").first().click();const map=a.page.getByRole("dialog",{name:"Живая карта долины"});
  await map.locator('[data-area="overgrown_edge"].world093__point').click();await map.locator('[data-map-action="depart-side"]').first().click();
  await a.page.locator(".travel094").waitFor();await rare(a,travelRig(a));validateKit((await read(a)).travelKit182);await a.shot("rare-travel");
  const start=await a.proof();await a.page.evaluate(()=>window.__qa182.emit("deactivated"));await a.page.waitForTimeout(350);
  const hidden=await a.proof();assert.equal(hidden.liveBytes,0);assert.equal(hidden.canvas,0);assert.equal(hidden.created,hidden.closed);
  await a.page.evaluate(()=>window.__qa182.emit("activated"));await rare(a,travelRig(a));
  await command(a,"home",()=>a.page.locator('[data-travel094-action="home"]').first().click());await a.page.locator(".home .map").waitFor();
  const close=a.page.locator(".return-actions").getByRole("button",{name:"Закрыть",exact:true});if(await close.count())await close.click();
  await rare(a,localRig(a));const final=await a.proof();
  assert.equal(final.listeners,start.listeners);assert.equal(final.sockets,start.sockets);assert.deepEqual(a.errors,[]);assert.deepEqual(a.assets,[]);
  if(preset==="preset_m_hunter_0")await a.stopRecord();
  const row={preset,width,start,hidden,final,errors:a.errors,assetErrors:a.assets};report.push(row);writeFileSync(join(folder,"report.json"),JSON.stringify(report,null,2));await a.ctx.close();
 }
 // Shared interiors and peer DTO; no forced active scene or replay.
 if(!process.env.SHR188_ONLY){
  const pair=await makeActors("room",["preset_m_hunter_0","preset_f_leatherworker_0"]);
  for(let i=0;i<pair.length;i++){execFileSync("python",["qa/hero187_variant_seed.py",pair[i].id,"worn"],{stdio:"pipe"});execFileSync("python",["qa/hero188_seed.py",pair[i].id,"160_frost_ward"],{stdio:"pipe"});}expectedWard="160_frost_ward";
  const [a,b]=[await session(pair[0],390,folder),await session(pair[1],320,folder)];
  for(const e of [a,b])await rare(e,localRig(e));
  for(const [observer,other] of [[a,b],[b,a]]){
   const peer=(await snap(observer)).residents.find(x=>x.id===other.id);
   assert(peer);validateKit(peer.visual182);assert(peer.visual182.armor.every(p=>p.condition===1));assert(peer.visual182.visualAccessories.find(x=>x.slot==="NECK").condition===1);
  }
  await a.shot("rare-two-peers");
  await command(a,"down",()=>a.page.locator('[data-goal-fixture141="hatch_stand"]').click());
  await a.page.locator('[data-room174="cellar_1"]').waitFor();await rare(a,localRig(a));await a.shot("rare-cellar");
  await command(a,"floor172:mark",()=>a.page.locator('[data-floor172-object="rune_door172"]').click());
  await command(a,"down2",()=>a.page.locator('[data-floor172-action="down2"]').click());
  await a.page.locator('[data-room174="butchery_2"]').waitFor();await rare(a,localRig(a));await a.shot("rare-butchery");
  const loops=[];for(let i=0;i<2;i++){
   await command(a,"up2",()=>a.page.locator("footer.home .floor172-footer-up").click());
   await a.page.locator('[data-room174="cellar_1"]').waitFor();await rare(a,localRig(a));
   // Marking is already persisted. The native object offers the new down command.
   await a.page.locator('[data-floor172-object="rune_door172"]').click();
   await command(a,"down2",()=>a.page.locator('[data-floor172-action="down2"]').click());
   await a.page.locator('[data-room174="butchery_2"]').waitFor();await rare(a,localRig(a));loops.push(await a.proof());
  }
  await a.page.evaluate(()=>window.__qa182.emit("deactivated"));await a.page.waitForTimeout(350);const hidden=await a.proof();assert.equal(hidden.liveBytes,0);assert.equal(hidden.canvas,0);assert.equal(hidden.created,hidden.closed);
  assert.deepEqual(a.errors,[]);assert.deepEqual(a.assets,[]);assert.deepEqual(b.errors,[]);assert.deepEqual(b.assets,[]);
  report.push({rooms:["izba","cellar_1","butchery_2"],peers:2,loops,hidden});
  await a.ctx.close();await b.ctx.close();writeFileSync(join(folder,"report.json"),JSON.stringify(report,null,2));
 }
 console.log(JSON.stringify({passed:true,report}));
}catch(e){await failureShots(folder);writeFileSync(join(folder,"failure.json"),JSON.stringify({error:String(e),report},null,2));throw e}finally{await closeAll()}
