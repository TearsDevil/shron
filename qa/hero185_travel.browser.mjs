/** signed native 182 travel: actual API and renderer; no mocked snapshot */
import assert from "node:assert/strict";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {makeActors,session,read,direct,command,ready,travelRig,localRig,noBoss,closeAll,failureShots,heights} from "./hero185_world.mjs";
const folder=process.env.SHR185_TRAVEL_PROOF||"/tmp/shr182-travel";mkdirSync(folder,{recursive:true});
const reports=[];
const travel=a=>a.page.locator(".travel094");
async function depart(a){
 await a.page.locator(".home .map").first().click();
 const map=a.page.getByRole("dialog",{name:"Живая карта долины"});
 await map.locator('[data-area="overgrown_edge"].world093__point').click();
 await map.locator('[data-map-action="depart-side"]').first().click();
 await travel(a).waitFor();await ready(a,travelRig(a));return read(a);
}
const act=(a,id)=>command(a,id,()=>travel(a).locator('[data-travel094-action="'+id+'"]').first().click());
async function returned(a){await a.page.locator(".home .map").waitFor();const close=a.page.locator(".return-actions").getByRole("button",{name:"Закрыть",exact:true});if(await close.count()){assert.equal(await localRig(a).count(),0,"covered room must not allocate a live rig");await close.click()}await ready(a,localRig(a))}
async function hidden(a,where){
 await a.page.evaluate(()=>window.__qa182.emit("deactivated"));
 await a.page.waitForFunction(()=>document.documentElement.hasAttribute("data-shron-background"));
 await a.page.waitForTimeout(150);const before=await a.proof();await a.page.waitForTimeout(350);const after=await a.proof();
 assert.equal(before.clears,after.clears,"background animation continued");
 assert.equal(await where.count(),0,"hidden world rig retained");assert.equal(after.liveBytes,0,"hidden scene retains decoded bitmaps");assert.equal(after.created,after.closed);assert.equal(after.canvas,0);assert.equal(after.backing,0);
 await a.page.evaluate(()=>window.__qa182.emit("activated"));await ready(a,where);
 return {before,after};
}
function exactKit(s){const k=s.travelKit182;assert.ok(k,"missing confirmed projection");assert.equal(k.weapon.code,"ember_brand");assert(k.visualAccessories.some(x=>x.code==="forest_snare"));assert(!JSON.stringify(k).includes("hunter_spear"));return k;}
try{
 const [hunter]=await makeActors("travel",["preset_f_craftsman_0"]);
 const a=await session(hunter,390,folder);await a.page.locator(".home .map").waitFor();await ready(a,localRig(a));await a.record("craftsman-travel");
 const start=performance.now();const first=await depart(a);exactKit(first);
 const openMs=Math.round(performance.now()-start);
 await a.shot("390-depart");
 if(process.env.SHR182_BASELINE_DIST){
  const [prior]=await makeActors("travel",[hunter.preset]);await direct(prior,"depart:overgrown_edge");const old=await session(prior,390,folder,false,true);await travel(old).waitFor();
  assert.equal(await old.page.locator(".hero179d-canvas").count(),0);
  await old.page.locator(".travel081-hero").waitFor();await old.shot("390-before-181");await old.ctx.close();
 }
 await a.page.evaluate(()=>window.__qa182.resetPoses());await act(a,"explore");
 await a.page.locator('[data-event-id="PROP_042_EVT_OE_01"]').waitFor();
 await ready(a,travelRig(a));await a.shot("390-event");
 await act(a,"c3");await a.page.locator('[data-travel094-mode="road"]').waitFor();
 await ready(a,travelRig(a));await a.page.waitForTimeout(600);
 // Slow shared runners can activate the real combat/world governor. Require a
 // normal gait OR an explicitly observed light-quality moving rig, never a
 // missing or unknown render; the full-motion native run is retained locally.
 const gaitProof=await a.proof();
 const gaitMode=await travelRig(a).getAttribute("data-hero-quality");
 assert.ok(gaitProof.poses.includes("world-walk")||gaitMode==="light"&&gaitProof.movingQuality.includes("light"),"confirmed route never animated world gait: "+JSON.stringify({gaitMode,gaitProof}));
 await a.shot("390-outcome");
 const widthProof=[];
 for(const w of [320,375,402,430,390]){
  await a.page.setViewportSize({width:w,height:heights[w]});await a.page.waitForTimeout(150);
  const info=await ready(a,travelRig(a));await a.shot(w+"-travel");widthProof.push({width:w,height:info.heroHeight});
 }
 const hid=await hidden(a,travelRig(a));
 const before=await read(a);await a.page.reload({waitUntil:"domcontentloaded"});await ready(a,travelRig(a));const after=await read(a);
 assert.equal(after.revision,before.revision,"reconnect changed route");assert.equal(after.edge.hp,before.edge.hp);
 await a.page.emulateMedia({reducedMotion:"reduce"});await a.page.waitForTimeout(400);const light1=await a.proof();await a.page.waitForTimeout(500);const light2=await a.proof();
 assert.equal(light1.clears,light2.clears,"reduced mode kept drawing");await a.shot("390-low");await a.page.emulateMedia({reducedMotion:"no-preference"});
 await act(a,"home");await returned(a);
 const home=await a.proof();assert.equal(await a.page.locator(".travel182-origin canvas").count(),0);
 await a.stopRecord();noBoss(a);assert.deepEqual(a.errors,[]);assert.deepEqual(a.assets,[]);
 reports.push({preset:a.preset,openMs,gaitMode,gaitProof,widthProof,hidden:hid,home,firstKit:exactKit(first),errors:a.errors,assetErrors:a.assets});
 await a.ctx.close();
 // Real guaranteed injury from original mire decision logic. Fixture has no
 // SEER/FOLKSY training; use actual "listen" decision, not a fake receipt.
 const [fisher]=await makeActors("travel",["preset_f_leatherworker_0"]);
 await direct(fisher,"mire:brief:cautious");await direct(fisher,"depart:mire");await direct(fisher,"mire:approach");
 const b=await session(fisher,402,folder);await ready(b,travelRig(b));await b.record("leatherworker-mire");
 const initial=await read(b);exactKit(initial);await b.shot("402-pile");await b.page.evaluate(()=>window.__qa182.resetPoses());
 const state=await act(b,"mire:listen");assert.ok(state.edge.hp<initial.edge.hp,"native action must damage");
 await ready(b,travelRig(b));await b.page.waitForTimeout(500);const injury=await b.proof();
 assert.ok(injury.poses.includes("world-hurt"),"confirmed injury never animated");
 await b.shot("402-injury");await b.stopRecord();
 await act(b,"mire:return");await returned(b);
 noBoss(b);assert.deepEqual(b.errors,[]);assert.deepEqual(b.assets,[]);
 reports.push({preset:b.preset,hurt:{before:initial.edge.hp,after:state.edge.hp,poses:injury.poses},home:await b.proof(),errors:b.errors,assetErrors:b.assets});
 await b.ctx.close();
 for(const [preset,w] of [["preset_m_wanderer_0",320],["preset_f_scout_0",375],["preset_m_hunter_0",390],["preset_f_fisher_0",402],["preset_f_herbalist_0",430],["preset_m_guardsman_0",375],["preset_m_fisherman_0",402]]){const [actor]=await makeActors("travel",[preset]);const x=await session(actor,w,folder);await x.page.locator(".home .map").waitFor();await ready(x,localRig(x));const state=await depart(x);exactKit(state);await x.shot(w+"-travel");await act(x,"home");await returned(x);noBoss(x);assert.deepEqual(x.errors,[]);assert.deepEqual(x.assets,[]);reports.push({preset,width:w,shortRoute:true,home:await x.proof()});await x.ctx.close();}
 writeFileSync(join(folder,"report.json"),JSON.stringify(reports,null,2));console.log(JSON.stringify({pass:true,reports}));
}catch(e){await failureShots(folder);writeFileSync(join(folder,"failure.json"),JSON.stringify({error:String(e),reports},null,2));throw e;}
finally{await closeAll();}
