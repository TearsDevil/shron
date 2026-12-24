/** Real local/peer signed room acceptance with pre-existing open floors. */
import assert from "node:assert/strict";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {makeActors,session,read,command,ready,localRig,noBoss,closeAll,failureShots,heights} from "./hero185_world.mjs";
const folder=process.env.SHR185_ROOM_PROOF||"/tmp/shr182-room";mkdirSync(folder,{recursive:true});
const reports=[];
const room=(a,id)=>a.page.locator('[data-room174="'+id+'"]');
const remote=(a,id)=>a.page.locator(' .neighbor').filter({has:a.page.locator('[data-remote-character="'+id+'"]')});
const act=(a,id,selector)=>command(a,id,()=>a.page.locator(selector).click());
async function inRoom(a,id){
 await room(a,id).waitFor();const rig=await ready(a,localRig(a));
 // Physical world x/y are still owned by existing fixture foot anchor.
 const relation=await localRig(a).evaluate(e=>{const p=e.closest(".traveller"),s=e.closest(".hearth-scene"),canvas=e.querySelector("canvas"),r=p.getBoundingClientRect(),c=canvas.getBoundingClientRect();return {room:s.dataset.room174,heroH:Number(e.dataset.heroHeight),travellerH:r.height,hostHeight:e.closest(".room182-facing").clientHeight,anchor:p.style.left,depth:p.style.zIndex,canvasH:c.height}});
 assert.equal(relation.room,id);assert.ok(Math.abs(relation.heroH-relation.hostHeight)<2,JSON.stringify(relation));return relation;
}
async function down(a,from,to){
 if(to==="cellar_1")await act(a,"down",'[data-goal-fixture141="hatch_stand"]');
 if(to==="butchery_2"){await act(a,"floor172:mark",'[data-floor172-object="rune_door172"]');await act(a,"down2",'[data-floor172-action="down2"]')}
 if(to==="smeltery_3"){await act(a,"floor174:inspect",'[data-floor174-object="lower_hatch174"]');await act(a,"down3",'[data-floor174-action="down3"]')}
 if(to==="herbalist_4"){await act(a,"floor176:inspect",'[data-floor176-object="lower_hatch176"] .floor176-hit');await act(a,"down4",'[data-floor176-action="down4"]')}
 return inRoom(a,to);
}
async function up(a,from,to){
 if(from==="herbalist_4")await act(a,"up4",'footer.home .floor172-footer-up');
 if(from==="smeltery_3")await act(a,"up3",'footer.home .floor172-footer-up');
 if(from==="butchery_2")await act(a,"up2",'footer.home .floor172-footer-up');
 if(from==="cellar_1")await act(a,"up",'[data-goal-fixture141="stairs"]');
 return inRoom(a,to);
}
try{
 const people=await makeActors("room",[process.env.SHR185_ROOM_PRIMARY||"preset_f_craftsman_0",process.env.SHR185_ROOM_PEER||"preset_f_leatherworker_0"]);
 const a=await session(people[0],390,folder);await inRoom(a,"izba");
 const b=await session(people[1],320,folder);await inRoom(b,"izba");
 // Verify two actual authorized peers before creating the third software-browser
 // context. If the real performance governor sheds animations, its observable
 // light policy MUST retain the exact legacy sprite, and the canonical server
 // metadata must still be correct. Never allow arbitrary missing remote art.
 const peerA=remote(a,b.id),peerB=remote(b,a.id);
 async function checkRemote(viewer,other,peer){
  await peer.waitFor();const packet=(await read(viewer,"/hut/snapshot")).residents.find(x=>x.id===other.id);
  assert.equal(packet.appearance.preset,other.preset);assert.equal(packet.avatar_variant,3);assert.equal(packet.visual182.weapon.code,"ember_brand");
  assert.equal(packet.visual182.weapon.condition,1);assert.equal(packet.visual182.shield.code,"bark_buckler");
  assert.deepEqual(packet.visual182.visualAccessories.map(x=>x.code).sort(),["amber_ward_talisman","forest_snare","rawhide_satchel","ridge_wind_cloak","smith_hammer"]);
  const mode=await viewer.page.waitForFunction(({id,preset})=>{
   const scene=document.querySelector(".hearth-scene"),hit=scene?.querySelector('[data-remote-character="'+id+'"]'),outer=hit?.closest(".neighbor");
   if(!outer||hit.getAttribute("data-remote-preset")!==preset)return false;
   if(scene.dataset.room182Budget==="light"&&!outer.querySelector(".hero179d-canvas")){
    const fallback=preset==="preset_f_leatherworker_0"?outer.querySelector(".room182-facing > img"):outer.querySelector("img.poses");
    const suffix=preset==="preset_f_leatherworker_0"?"/assets/0.3.0/characters/"+preset+".png":"/assets/0512/"+preset+".webp";
    if(fallback?.complete&&fallback.naturalWidth>0&&new URL(fallback.src,location.href).pathname.endsWith(suffix))return "light-exact-fallback";
   }
   const e=outer.querySelector('[data-room-hero-remote182="true"] [data-hero-render="skeletal179d"]');
   const codes=(e?.dataset.heroAccessories||"").split(",");
   if(e?.dataset.heroPreset===preset&&e.dataset.heroCoat==="hide_coat"&&e.dataset.heroShoes==="marsh_boots"&&(e.dataset.heroEquipment||"").includes("ember_brand")&&(e.dataset.heroEquipment||"").includes("bark_buckler")&&["smith_hammer","amber_ward_talisman","forest_snare","rawhide_satchel","ridge_wind_cloak"].every(c=>codes.includes(c)))return "exact";
   return false;
  },{id:other.id,preset:other.preset},{timeout:30000});
  const observed=await mode.jsonValue();assert.ok((await viewer.proof()).canvas<=2);return observed;
 }
 const remoteModes=[await checkRemote(a,b,peerA),await checkRemote(b,a,peerB)];
 const communityPortraits=[];
 for(const [viewer,other] of [[a,b],[b,a]]){
  const packet=(await read(viewer,"/hut/snapshot")).residents.find(x=>x.id===other.id);assert(packet);
  await viewer.page.locator("footer.home .hut").click();
  const modal=viewer.page.getByRole("dialog",{name:"Община"});await modal.waitFor();
  const face=modal.locator(".kin button").filter({hasText:packet.name}).locator(".kin-face img");
  const art=await face.evaluate(async i=>{await i.decode();return {src:i.src,w:i.naturalWidth,h:i.naturalHeight}});
  assert.ok(art.src.includes("/assets/hero185/portrait_"+other.preset.slice(7,-2)+".webp"),JSON.stringify(art));
  communityPortraits.push({preset:other.preset,...art});
  await viewer.shot("community");
  await modal.getByRole("button",{name:"Закрыть",exact:true}).click();await modal.waitFor({state:"detached"});await inRoom(viewer,"izba");
 }

 for(const x of [a,b]){const m=(await read(x,"/hut/snapshot")).me;assert.equal(m.appearance.preset,x.preset);assert.equal(m.avatar_variant,3);}
 await a.shot("390-two-peers");await b.shot("320-two-peers");await a.record("rooms");
 if(process.env.SHR182_BASELINE_DIST){
  const [baselineActor]=await makeActors("room",[people[0].preset]);const prior=await session(baselineActor,390,folder,false,true);await room(prior,"izba").waitFor();await prior.page.locator(".traveller:not(.neighbor) .foot-anchor").waitFor();await prior.page.waitForTimeout(350);await prior.shot("390-before-182");await prior.page.locator(".home .bag").click();const bag=prior.page.getByRole("dialog",{name:"Сумка и снаряжение"});await bag.getByRole("button",{name:"Снаряжение",exact:true}).click();await bag.locator(".kit").waitFor();await prior.shot("390-before-182-wardrobe");await prior.ctx.close();
 }
 await a.page.evaluate(()=>window.__qa182.resetPoses());
 const box=await room(a,"izba").boundingBox();const moved=await command(a,"walk",()=>a.page.mouse.click(box.x+box.width*390/540,box.y+box.height*820/960));assert.ok(moved.route.length>=2);
 await a.page.waitForTimeout(1200);const gait=(await a.proof()).poses.includes("world-walk");const gaitBudget=await room(a,"izba").getAttribute("data-room182-budget");assert.ok(gait||gaitBudget==="light","normal-mode room path never animated gait");
 await a.shot("390-walk");const floorRelations=[];
 for(const [from,to] of [["izba","cellar_1"],["cellar_1","butchery_2"],["butchery_2","smeltery_3"],["smeltery_3","herbalist_4"]]){
  const start=performance.now();floorRelations.push({...await down(a,from,to),ms:Math.round(performance.now()-start)});
  await a.shot("390-"+to);await peerA.waitFor({state:"detached"});await peerB.waitFor({state:"detached"});
 }
 const start=await a.proof(),loops=[];
 for(let i=0;i<5;i++){await up(a,"herbalist_4","smeltery_3");await down(a,"smeltery_3","herbalist_4");const m=await a.proof();assert.ok(m.canvas<=1);assert.equal(m.sockets,1);assert.equal(m.listeners,start.listeners);assert.equal(m.wsOpened,start.wsOpened);assert.ok(m.liveBytes<=Math.max(start.liveBytes,24000000),"repeat floor transition retained decoded bitmaps");assert.ok(m.created-m.closed<=10);assert.ok(m.backing<=Math.max(start.backing,300000));loops.push(m);}
 await a.page.reload({waitUntil:"domcontentloaded"});await inRoom(a,"herbalist_4");assert.equal((await read(a)).room,"herbalist_4");const old=(await read(a,"/hut/snapshot")).me;assert.equal(old.appearance.preset,a.preset);assert.equal(old.avatar_variant,3);assert.equal(await a.page.locator(".hero-creation").count(),0);
 for(const [from,to] of [["herbalist_4","smeltery_3"],["smeltery_3","butchery_2"],["butchery_2","cellar_1"],["cellar_1","izba"]])await up(a,from,to);
 // Peer presence was verified above. Remove the second signed context first so
 // network-driven static repaint events cannot be confused with local animation.
 await b.ctx.close();await peerA.waitFor({state:"detached",timeout:30000});
 // Reduced and hidden worlds must retain fallback/stop the live motion.
 await a.page.emulateMedia({reducedMotion:"reduce"});await a.page.waitForTimeout(1000);const lite=await a.proof();await a.page.waitForTimeout(400);const lite2=await a.proof();
 assert.equal(lite.clears,lite2.clears);assert.ok(lite2.canvas<=1);
 await a.page.evaluate(()=>window.__qa182.emit("deactivated"));await a.page.waitForTimeout(300);const h1=await a.proof();await a.page.waitForTimeout(400);const h2=await a.proof();assert.equal(h1.clears,h2.clears);assert.equal(h2.canvas,0);assert.equal(h2.liveBytes,0);assert.equal(h2.created,h2.closed);assert.equal(h2.backing,0);
 await a.page.evaluate(()=>window.__qa182.emit("activated"));await a.page.emulateMedia({reducedMotion:"no-preference"});await inRoom(a,"izba");
 await a.stopRecord();for(const x of [a,b]){noBoss(x);assert.deepEqual(x.errors,[]);assert.deepEqual(x.assets,[]);}
 reports.push({exact:[a.preset,b.preset],remote:true,remoteModes,communityPortraits,gait,gaitBudget,floorRelations,loops,start,hidden:h2,light:lite2,final:await a.proof(),errors:a.errors,assetErrors:a.assets});
 writeFileSync(join(folder,"report.json"),JSON.stringify(reports,null,2));console.log(JSON.stringify({pass:true,reports}));
}catch(e){await failureShots(folder);writeFileSync(join(folder,"failure.json"),JSON.stringify({error:String(e),reports},null,2));throw e;}
finally{await closeAll();}
