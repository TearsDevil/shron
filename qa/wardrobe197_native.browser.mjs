/** Signed rare variant exactness; no direct state writes after local fixture. */
import assert from "node:assert/strict";
import {makeActors,session,read,command,localRig,travelRig,closeAll,failureShots,heights} from "./hero185_world.mjs";
import {writeFileSync,mkdirSync} from "node:fs";
import {join} from "node:path";
import {execFileSync} from "node:child_process";
const folder=process.env.SHR197_WARDROBE_PROOF||"/tmp/shr197-wardrobe";mkdirSync(folder,{recursive:true});
const all=[["preset_m_hunter_0",390],["preset_f_leatherworker_0",402],["preset_m_wanderer_0",320],["preset_f_scout_0",375],["preset_f_fisher_0",430],["preset_f_herbalist_0",390],["preset_m_guardsman_0",320],["preset_m_fisherman_0",375],["preset_f_craftsman_0",402]];
const report=[],coat="160_road_coat",shoe="160_firm_lapti",variants=["160_leech_spear","160_marsh_crusher","160_boundary_pike","160_watch_cleaver"],bases=["hunter_spear","marsh_crusher","polearm_pike","iron_cleaver"],names={[coat]:"Дорожный кожаный поддоспешник",[shoe]:"Двойные ходовые лапти","160_leech_spear":"Копьё болотного промысловика","160_marsh_crusher":"Костолом тлеющей гати","160_boundary_pike":"Рогатина каменной межи","160_watch_cleaver":"Последний караул"};
const key=s=>JSON.stringify(s.me.inventory.map(x=>[x.id,x.template_code,x.genetics,x.equipped_slot,x.durability,x.quantity]).sort());
const snap=a=>read(a,"/hut/snapshot");
function validateKit(k,weapon="ember_brand"){assert(k);assert.deepEqual(k.armor.map(p=>p.code).sort(),[shoe,coat].sort());assert.equal(k.weapon.code,bases[variants.indexOf(weapon)]??weapon);assert.equal(k.weapon.visualVariant189,weapon==="ember_brand"?undefined:weapon);assert.equal(k.shield.code,"bark_buckler");assert.equal(k.visualAccessories.length,5);}
async function rare(a,loc,expected=[coat,shoe],weapon){
 await loc.waitFor({state:"visible"});
 await a.page.waitForFunction(({preset,expected})=>[...document.querySelectorAll('[data-hero-render="skeletal179d"]')].some(e=>e.dataset.heroPreset===preset&&e.dataset.heroCoat===expected[0]&&e.dataset.heroShoes===expected[1]),{preset:a.preset,expected});
 assert.equal(await loc.getAttribute("data-hero-preset"),a.preset);
 await loc.evaluate(async(e,{expected,weapon})=>{const end=performance.now()+12000;while(performance.now()<end){if(e.dataset.heroCoat===expected[0]&&e.dataset.heroShoes===expected[1]&&(!weapon||(e.dataset.heroEquipment||"").split(",").includes(weapon)))return;await new Promise(r=>setTimeout(r,70));}throw Error("actual selected rig wrong: "+JSON.stringify(e.dataset));},{expected,weapon});
}
try{
 for(const [preset,width] of all.filter(([p])=>!process.env.SHR190_ROOMS_ONLY&&(!process.env.SHR190_ONLY||p===process.env.SHR190_ONLY))){
  const [actor]=await makeActors("travel",[preset]);execFileSync("python",["qa/hero190_variant_seed.py",actor.id,"bag"],{stdio:"pipe"});execFileSync("python",["qa/hero191_seed.py",actor.id,"bag"],{stdio:"pipe"});const weapon=variants[all.findIndex(([p])=>p===preset)%4];
  const a=await session(actor,width,folder);await a.page.locator(".home .map").waitFor();
  if(preset==="preset_m_hunter_0")await a.record("190-hunter");
  const modal=a.page.getByRole("dialog",{name:"Сумка и снаряжение"});
  await a.page.locator(".home .bag").click();await modal.getByRole("button",{name:"Снаряжение",exact:true}).click();
  const rig=modal.locator('[data-hero-render="skeletal179d"]');await rare(a,rig,["hide_coat","marsh_boots"]);await a.shot("old-wardrobe");
  async function pick(code){
   const all=modal.getByRole("button",{name:"Все вещи",exact:true});if(await all.count())await all.click();
   const tile=modal.getByRole("button",{name:names[code]+" ×1",exact:true});if(await tile.getAttribute("aria-pressed")==="true")await tile.click();await tile.click();await modal.locator("[data-wardrobe-preview]").waitFor();
  }
  for(const [code,expected] of [[coat,[coat,"marsh_boots"]],[shoe,[coat,shoe]]]){
   const before=key(await snap(a)),posts=a.posts.length;
   await pick(code);await rare(a,rig,expected);await a.shot("preview-"+code);
   assert.equal(key(await snap(a)),before);assert.equal(a.posts.length,posts);
   // The preview may be cancelled; old fitted layer must restore without server write.
   await modal.locator("[data-wardrobe-cancel]").click();await rare(a,rig,code===coat?["hide_coat","marsh_boots"]:[coat,"marsh_boots"]);
   assert.equal(key(await snap(a)),before);assert.equal(a.posts.length,posts);
   await pick(code);if(code===shoe){const icon=modal.locator('img[src*="/190-items/160_firm_lapti.webp"]').first();await icon.waitFor();assert(await icon.evaluate(async i=>{await i.decode();return i.naturalWidth===256}));}await modal.locator("[data-wardrobe-equip]").click();
   await a.page.waitForTimeout(300);
   assert.ok((await snap(a)).me.inventory.find(x=>x.equipment160?.id===code)?.equipped_slot);
   await rare(a,rig,expected);
  }
  const before=key(await snap(a)),posts=a.posts.length;
  await pick(weapon);await rare(a,rig,[coat,shoe],weapon);await a.shot("preview-"+weapon);
  assert.equal(key(await snap(a)),before);assert.equal(a.posts.length,posts);
  await modal.locator("[data-wardrobe-cancel]").click();await rare(a,rig,[coat,shoe],"ember_brand");
  assert.equal(key(await snap(a)),before);assert.equal(a.posts.length,posts);
  await pick(weapon);await modal.locator("[data-wardrobe-equip]").click();await a.page.waitForTimeout(300);
  assert.equal((await snap(a)).me.inventory.find(x=>x.equipment160?.id===weapon)?.equipped_slot,"MAIN_HAND");await rare(a,rig,[coat,shoe],weapon);
  await modal.locator("[data-wardrobe-zoom]").click();await rare(a,rig,[coat,shoe],weapon);await a.shot("rare-zoom");await a.page.locator("[data-wardrobe-zoom-close]").click();
  await modal.getByRole("button",{name:"Закрыть",exact:true}).click();await modal.waitFor({state:"detached"});
  await rare(a,localRig(a),[coat,shoe],weapon);await a.shot("rare-room");
  const packet=await read(a);assert.equal(packet.room,"izba");
  await a.page.locator(".home .map").first().click();const map=a.page.getByRole("dialog",{name:"Живая карта долины"});
  await map.locator('[data-area="overgrown_edge"].world093__point').click();await map.locator('[data-map-action="depart-side"]').first().click();
  await a.page.locator(".travel094").waitFor();await rare(a,travelRig(a),[coat,shoe],weapon);validateKit((await read(a)).travelKit182,weapon);await a.shot("rare-travel");
  const start=await a.proof();await a.page.evaluate(()=>window.__qa182.emit("deactivated"));await a.page.waitForTimeout(350);
  const hidden=await a.proof();assert.equal(hidden.liveBytes,0);assert.equal(hidden.canvas,0);assert.equal(hidden.created,hidden.closed);
  await a.page.evaluate(()=>window.__qa182.emit("activated"));await rare(a,travelRig(a),[coat,shoe],weapon);
  await command(a,"home",()=>a.page.locator('[data-travel094-action="home"]').first().click());await a.page.locator(".home .map").waitFor();
  const close=a.page.locator(".return-actions").getByRole("button",{name:"Закрыть",exact:true});if(await close.count())await close.click();
  await rare(a,localRig(a),[coat,shoe],weapon);const final=await a.proof();
  assert.equal(final.listeners,start.listeners);assert.equal(final.sockets,start.sockets);assert.deepEqual(a.errors,[]);assert.deepEqual(a.assets,[]);
  if(preset==="preset_m_hunter_0")await a.stopRecord();
  const row={preset,width,weapon,start,hidden,final,errors:a.errors,assetErrors:a.assets};report.push(row);writeFileSync(join(folder,"report.json"),JSON.stringify(report,null,2));await a.ctx.close();
 }
 // Shared interiors and peer DTO; no forced active scene or replay.
 if(!process.env.SHR190_ONLY){
  const pair=await makeActors("room",["preset_m_hunter_0","preset_f_leatherworker_0"]);
  for(const [i,a] of pair.entries()){execFileSync("python",["qa/hero190_variant_seed.py",a.id,"worn"],{stdio:"pipe"});execFileSync("python",["qa/hero191_seed.py",a.id,variants[i]],{stdio:"pipe"});}
  const [a,b]=[await session(pair[0],390,folder),await session(pair[1],320,folder)];
  for(const e of [a,b])await rare(e,localRig(e));
  for(const [observer,other] of [[a,b],[b,a]]){
   const peer=(await snap(observer)).residents.find(x=>x.id===other.id);
   assert(peer);validateKit(peer.visual182,variants[pair.findIndex(p=>p.id===other.id)]);assert(peer.visual182.armor.every(p=>p.condition===1));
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
