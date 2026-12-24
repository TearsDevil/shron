/** Signed real chapter route from genuine previous-chapter save fixtures.
 * No grants or state editing after entering the native 12-scene story. */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {join} from "node:path";
import {request,chromium} from "playwright-core";

const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58443),bot="123456:LOCAL_TEST_BOT",apiPath="/v173/graveyard";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin}),folder=process.env.SHRON_RECORD_173;
if(folder)mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const results=[];
try{
 for(const [width,height,preset,seedWidth] of [
  [320,568,"preset_f_scout_0",320],[375,812,"preset_m_wanderer_0",390],
  [390,844,"preset_m_hunter_0",390],[402,874,"preset_f_fisher_0",320],
  [430,932,"preset_f_herbalist_0",320],[320,568,"preset_m_guardsman_0",390],
  [375,812,"preset_m_fisherman_0",390],[390,844,"preset_f_craftsman_0",320],
  [402,874,"preset_f_leatherworker_0",320]].filter(([w,h,p])=>!process.env.SHR186_ONLY||p===process.env.SHR186_ONLY)){
  const tg=1730000000+randomInt(1,900000);
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:seedWidth===320?"Ива":"Яромир"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const {snapshot:initial,access_token}=await auth.json();
  execFileSync("python",["qa/grave173_seed.py",initial.me.id,String(tg),String(seedWidth)],{stdio:"pipe"});
  execFileSync("python",["qa/hero186_grave_seed.py",initial.me.id,preset],{stdio:"pipe"});
  if(process.env.SHR190_VARIANT==="1")execFileSync("python",["qa/hero190_variant_seed.py",initial.me.id,"worn"],{stdio:"pipe"});
  if(process.env.SHR189_PROPS)execFileSync("python",["qa/hero189_seed.py",initial.me.id,process.env.SHR189_PROPS==="cleaver"?"cleaver":"worn"],{stdio:"pipe"});
  if(process.env.SHR191_PROP)execFileSync("python",["qa/hero191_seed.py",initial.me.id,process.env.SHR191_PROP],{stdio:"pipe"});
  const ward=process.env.SHR188_WARD==="cycle"?["bark_sign","160_bark_ward","160_frost_ward"][["preset_m_hunter_0","preset_f_leatherworker_0","preset_m_wanderer_0","preset_f_scout_0","preset_f_fisher_0","preset_f_herbalist_0","preset_m_guardsman_0","preset_m_fisherman_0","preset_f_craftsman_0"].indexOf(preset)%3]:process.env.SHR188_WARD;
  if(ward)execFileSync("python",["qa/hero188_seed.py",initial.me.id,ward],{stdio:"pipe"});
  const headers={Authorization:"Bearer "+access_token};
  const get=async path=>{const r=await api.get(path,{headers});assert.ok(r.ok(),await r.text());return r.json();};
  const read=()=>get(apiPath),hut=()=>get("/hut/snapshot"),story=()=>get("/v030/snapshot");
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  let recording;const errors=[],requests=[],seen=[];
  try{
   await ctx.route("**/*",route=>new URL(route.request().url()).origin===origin?route.continue():route.fulfill({body:""}));
   await ctx.addInitScript(data=>{
    const handlers=new Map(),bits=new Set(),sockets=[],contacts=[],poses=new Set();let opens=0,closes=0,draws=0;
    const native=window.createImageBitmap?.bind(window),close=window.ImageBitmap?.prototype.close,clear=CanvasRenderingContext2D.prototype.clearRect;
    if(native){window.createImageBitmap=async(...a)=>{const b=await native(...a);bits.add(b);opens++;return b;};window.ImageBitmap.prototype.close=function(){if(bits.delete(this))closes++;return close.call(this)};}
    CanvasRenderingContext2D.prototype.clearRect=function(...a){if(this.canvas.matches?.(".hero179d-canvas"))draws++;return Reflect.apply(clear,this,a)};
    const WS=window.WebSocket;window.WebSocket=class extends WS{constructor(...a){super(...a);if(new URL(a[0],location.href).pathname.startsWith("/ws/hut/"))sockets.push(this)}};
    const mini={initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(n,f){if(!handlers.has(n))handlers.set(n,new Set());handlers.get(n).add(f)},offEvent(n,f){handlers.get(n)?.delete(f)}};
    window.__warriors186={poses,contacts,emit(n){mini.isActive=n!=="deactivated";for(const f of handlers.get(n)??[])f()},metrics(){return {liveBitmaps:bits.size,decodedBytes:[...bits].reduce((n,b)=>n+b.width*b.height*4,0),opens,closes,draws,canvases:document.querySelectorAll(".hero179d-canvas").length,backingBytes:[...document.querySelectorAll(".hero179d-canvas")].reduce((n,c)=>n+c.width*c.height*4,0),listeners:[...handlers.values()].reduce((n,a)=>n+a.size,0),openSocketCount:sockets.filter(s=>s.readyState===1).length}}};
    window.addEventListener("DOMContentLoaded",()=>new MutationObserver(rows=>{for(const r of rows){const e=r.target;if(!e.matches?.(".hero179d-canvas"))continue;if(e.dataset.heroPose)poses.add(e.dataset.heroPose);if(e.dataset.heroContactMark==="true"&&e.dataset.heroContactError)contacts.push(Number(e.dataset.heroContactError))}}).observe(document.documentElement,{subtree:true,attributes:true,attributeFilter:["data-hero-contact-mark","data-hero-pose"]}));
    Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
    window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","21px")});
   },init.toString());
   const page=await ctx.newPage();page.setDefaultTimeout(20000);
   page.on("pageerror",e=>errors.push(e.message));
   page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).pathname===apiPath+"/command")requests.push(r.postDataJSON());});
   if(folder&&preset==="preset_m_hunter_0"){
    const cd=await ctx.newCDPSession(page),frameDir=join(folder,"frames");mkdirSync(frameDir,{recursive:true});
    const frames=[];
    cd.on("Page.screencastFrame",frame=>{const file="frame-"+String(frames.length).padStart(6,"0")+".jpg";writeFileSync(join(frameDir,file),Buffer.from(frame.data,"base64"));frames.push({file,at:frame.metadata.timestamp});void cd.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});});
    recording=async()=>{await cd.send("Page.stopScreencast");writeFileSync(join(frameDir,"timestamps.json"),JSON.stringify(frames));};
    await cd.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:width,maxHeight:height,everyNthFrame:2});
   }
   const main=page.locator("main.grave173");
   const stage=id=>main.locator('[data-grave173-action="'+id+'"]');
   const fight=id=>main.locator('[data-action="'+id+'"]');
   const map=page.getByRole("dialog",{name:"Живая карта долины"});
   const book=page.getByRole("dialog",{name:"Летопись"});
   const qty=(s,code)=>s.me.inventory.filter(x=>x.template_code===code).reduce((n,i)=>n+i.quantity,0);
   const capture=async name=>{
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
     const bad=await page.locator(".grave173-rail,.story095-sheet[open],.decision163-reader[open]").evaluateAll(es=>es.filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.scrollWidth,e.clientWidth]));
     assert.deepEqual(bad,[]);
     if(folder){await page.screenshot({path:join(folder,preset+"-"+name+".png")});if(recording)await page.waitForTimeout(100);}
   };
   const perform=async(id,battle=false)=>{
    const target=battle?fight(id):stage(id);await target.waitFor();
    const [rsp]=await Promise.all([page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname===apiPath+"/command"&&r.request().postDataJSON().action===id),target.click()]);
    assert.ok(rsp.ok(),await rsp.text());const next=await rsp.json();
    await main.waitFor();await page.locator("main.grave173[aria-busy=false]").waitFor();
    if(next.step!=="battle"){await page.locator('main.grave173[data-grave173-step="'+next.step+'"]').waitFor();seen.push(next.step);}
    return next;
   };
   async function leave(){
    await main.getByRole("button",{name:"В избу",exact:true}).click();
    await main.waitFor({state:"detached"});
    await page.locator(".home .map").waitFor();
   }
   async function fromMap(){
    const expected=await story();
    const goal=page.locator('[data-goal141="'+expected.campaign171.goal.id+'"]');
    await goal.waitFor();await goal.click();
    await map.locator('[data-area-sheet="REG_045_ABANDONED_GRAVEYARD"]').waitFor();
    await map.locator(".world079__map[data-render='private-art']").waitFor({timeout:20000});
    assert.ok(await map.locator('[data-goal-target141="REG_045_ABANDONED_GRAVEYARD"]').isVisible());
    assert.ok(await map.locator('[data-map-action="depart-road"]').isVisible(),"ordinary road remains available");
    await capture("02-map");
    await map.locator('[data-map-action="open-grave173"]').click();await main.waitFor();
   }
   async function fightToWin(){
    let view=await read();
    for(let i=0;i<30&&view.step==="battle";i++){
     const b=view.battle;const available=id=>b.actions.some(x=>x.id===id&&x.enabled!==false);
     let act=b.opening&&available("heavy")?"heavy":b.enemy.intent.id==="brace"?"flank":b.enemy.intent.id==="thrust"?"guard":b.enemy.intent.id==="rest"&&available("heavy")?"heavy":"attack";
     if(b.player.hp<45&&available("field_wrap"))act="field_wrap";
     if(!available(act))act=available("attack")?"attack":"guard";
     view=await perform(act,true);
     if(view.step==="battle"){await page.waitForTimeout(700);if(i<2)await capture("fight-"+i+"-"+act);}
    }
    assert.equal(view.outcome?.kind,"victory",JSON.stringify(view).slice(0,800));
    assert.equal(view.step,"s10");await capture("08-victory");return view;
   }

   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await page.locator('[data-campaign171-panel][data-chapter171="graveyard"]').waitFor();
   const old=await story();assert.equal(old.campaign171.chapter.id,"graveyard");
   await page.locator('button[data-resident124="elder"]').click();
   await page.locator('main.grave173[data-grave173-step="s01"]').waitFor();seen.push("s01");
   await capture("01-entry");
   const before=await hut(), beforeSparks=old.sparks153;
   await perform(seedWidth===320?"check_impression":"copy_signature");
   await leave();await fromMap();
   await perform("depart");await capture("03-grave");
   // Reopen a real field checkpoint; never re-send the entry command.
   const saved=await read(), count=requests.length;
   await page.reload({waitUntil:"domcontentloaded"});await page.locator('main.grave173[data-grave173-step="s03"]').waitFor();
   assert.equal((await read()).revision,saved.revision);assert.equal(requests.length,count);
   await perform(seedWidth===320?"smith_search":"ask_caretaker");
   if(seedWidth===320){
    assert.ok(await stage("inspect_cavity").isVisible());await perform("inspect_cavity");
   }else{
    assert.equal(await stage("inspect_cavity").count(),0);
    await perform("preserve_grave");
    // Home and resume preserve the scheduled consequence; it applies at its next relevant scene.
    await perform("home");await leave();await fromMap();await perform("resume");
    assert.equal((await read()).step,"s05");
   }
   await capture("04-grave-choice");
   await perform(seedWidth===320?"challenge_claim":"follow_claim");await capture("05-night");
   await perform(seedWidth===320?"smith_stamp":"compare_stamp");
   await perform(seedWidth===320?"public_evidence":"keep_witness_private");
   await perform("read_brace");
   await main.locator('[data-story095-tool="clues"]').click();
   const clues=page.getByRole("dialog",{name:"Собранные улики"});await clues.waitFor();assert.ok(await clues.locator("[data-grave173-clue]").count()>=5);
   await capture("06-clues");await clues.getByRole("button",{name:"Закрыть сведения"}).click();
   const preFight=await stage("fight_guard").innerText();
   assert.ok(!/искр|опасност|риск|вероятност|наград/i.test(preFight),"pre-choice outcome hint: "+preFight);
   assert.equal(await stage("fight_guard").getAttribute("data-danger173"),null);
   assert.ok(!(await read()).choices.find(c=>c.id==="fight_guard")?.warning);
   await capture("07-neutral-choice");
   await perform("fight_guard");
   await page.locator(".battle098").waitFor();assert.equal((await read()).battle.enemy.id,"boundary_guard");assert.equal((await read()).battle.enemy.maxHp,54);
   const expected=[ward??"amber_ward_talisman","forest_snare","rawhide_satchel","ridge_wind_cloak","smith_hammer"].sort();
   const installed=await read();assert.equal(installed.battle.hero.preset,preset);
   const kit=installed.battle.heroKit186;assert.ok(kit);if(process.env.SHR190_VARIANT==="1"){assert.deepEqual(kit.armor.map(x=>x.code).sort(),["160_firm_lapti","160_road_coat"]);}assert.deepEqual(kit.visualAccessories.map(x=>x.code).sort(),expected);
   const rig=page.locator('[data-hero-preset="'+preset+'"][data-hero-render="skeletal179d"]');
   const waitRig=async()=>{await rig.waitFor({state:"visible"});await page.waitForFunction(({preset,expected,coat,shoe})=>{const e=document.querySelector('[data-hero-preset="'+preset+'"][data-hero-render="skeletal179d"]');return e?.dataset.heroCoat===coat&&e.dataset.heroShoes===shoe&&JSON.stringify(e.dataset.heroAccessories?.split(",").sort())===JSON.stringify(expected)},{preset,expected,coat:process.env.SHR190_VARIANT==="1"?"160_road_coat":"hide_coat",shoe:process.env.SHR190_VARIANT==="1"?"160_firm_lapti":"marsh_boots"});assert.equal(await page.locator(".hero179d-canvas").count(),1)};
   await waitRig();
   if(process.env.SHR189_PROPS){
    const cleaver=process.env.SHR189_PROPS==="cleaver";
    assert.equal(kit.weapon.code,cleaver?"iron_cleaver":"knotted_cudgel");assert.equal(kit.weapon.visualVariant189,cleaver?undefined:"160_grip_club");assert.equal(kit.shield.visualVariant189,"160_hunter_buckler");
    await rig.evaluate(async(e,expected)=>{const end=performance.now()+15000;while(performance.now()<end){if(expected.every(x=>(e.dataset.heroEquipment||"").split(",").includes(x)))return;await new Promise(r=>setTimeout(r,100));}throw Error("189 combat props missing "+JSON.stringify(e.dataset));},[cleaver?"iron_cleaver":"160_grip_club","160_hunter_buckler"]);
    const grip=await rig.evaluate(async(e,which)=>{const end=performance.now()+12000;while(performance.now()<end){const c=e.querySelector("canvas");if(c?.dataset.heroGrip189===which)return which;if(e.dataset.heroQuality==="light")return "light-fallback";await new Promise(r=>setTimeout(r,80));}throw Error("189 grip failed in full renderer "+JSON.stringify(e.dataset));},cleaver?"cleaver":"club");
    if(folder)writeFileSync(join(folder,"grip-"+(cleaver?"cleaver":"club")+".json"),JSON.stringify({preset,grip,actualWeapon:kit.weapon.code},null,2));
    console.log("189 actual signed grip",grip,kit.weapon.code);
   }
   if(process.env.SHR191_PROP){
    const bases={"160_leech_spear":"hunter_spear","160_marsh_crusher":"marsh_crusher","160_boundary_pike":"polearm_pike","160_watch_cleaver":"iron_cleaver"},variant=process.env.SHR191_PROP;
    assert.equal(kit.weapon.code,bases[variant]);assert.equal(kit.weapon.visualVariant189,variant);
    await rig.evaluate(async(e,variant)=>{const end=performance.now()+15000;while(performance.now()<end){if((e.dataset.heroEquipment||"").split(",").includes(variant))return;await new Promise(r=>setTimeout(r,100));}throw Error("191 combat prop not drawn");},variant);
   }
   if(preset==="preset_m_hunter_0"){
     // The exact same signed read-only battle/revision, with only the new DTO omitted.
     const change=async route=>{const r=await route.fetch();const j=await r.json();if(j.battle)delete j.battle.heroKit186;await route.fulfill({response:r,json:j});};
     await page.route("**"+apiPath,change);await page.reload({waitUntil:"domcontentloaded"});await main.locator(".battle098").waitFor();
     await page.waitForFunction(()=>Array.from(document.querySelectorAll('img[data-grave173-hero]')).some(i=>i.complete&&i.naturalWidth>0)||!!document.querySelector('[data-live-hero173]'));
     await page.locator("canvas[data-live-guard]").waitFor({timeout:12000}).catch(()=>{});
     await capture("07-battle-before");assert.equal((await read()).revision,installed.revision);
     await page.unroute("**"+apiPath,change);await page.reload({waitUntil:"domcontentloaded"});await waitRig();
   }
   assert.equal(await page.locator('.grave173 img[src*="hero-neutral"]').count(),0,"no silhouette hero");
   await page.locator("canvas[data-live-guard]").waitFor({timeout:12000}).catch(()=>{});
   await capture("07-battle");
   const combatStart=await page.evaluate(()=>window.__warriors186.metrics());
   await page.evaluate(()=>window.__warriors186.emit("deactivated"));await page.waitForFunction(()=>document.documentElement.hasAttribute("data-shron-background"));
   const frozen=await page.evaluate(()=>window.__warriors186.metrics().draws);await page.waitForTimeout(450);
   assert.equal(await page.evaluate(()=>window.__warriors186.metrics().draws),frozen,"hidden combat still paints");
   await page.evaluate(()=>window.__warriors186.emit("activated"));await page.waitForFunction(()=>!document.documentElement.hasAttribute("data-shron-background"));
   if(seedWidth===390){
    await perform("retreat",true);const escaped=await read();assert.equal(escaped.step,"paused");assert.equal(escaped.outcome?.kind,"retreat");
    assert.deepEqual((await story()).sparks153?.sparks,beforeSparks?.sparks);
    await leave();await fromMap();await perform("resume");await perform("fight_guard");await waitRig();
   }
   const victory=await fightToWin();const combatEnd=await page.evaluate(()=>window.__warriors186.metrics());
   const observed=await page.evaluate(()=>({poses:[...window.__warriors186.poses],contacts:window.__warriors186.contacts}));
   assert.equal(combatEnd.canvases,0);assert.equal(combatEnd.backingBytes,0);
   assert.ok(observed.poses.some(p=>["attack","heavy","guard","shieldGuard","dodge","victory"].includes(p)),JSON.stringify(observed));
   await perform(seedWidth===320?"open_record":"seal_record");await perform("return_home");await capture("09-report");
   const finished=await perform(seedWidth===320?"report_open":"report_sealed");assert.equal(finished.step,"complete");
   assert.equal(finished.complete,true);assert.equal(finished.campaign171.chapter.id,"smeltery");
   assert.equal(finished.campaign171.steps.filter(x=>/^4:s[0-9]+$/.test(x.id)&&x.done).length,12);
   await capture("10-secret");
   await leave();await page.locator("[data-campaign171-open]").click();await book.locator('.campaign171-book[data-campaign171-chapter="smeltery"]').waitFor();
   await capture("11-book");await book.getByRole("button",{name:"Закрыть",exact:true}).click();
   const after=await hut();assert.equal(after.rooms.find(r=>r.room_code==="smeltery_3").is_unlocked,false,"secret is not a physical floor yet");
   assert.equal(qty(after,"iron_strip"),qty(before,"iron_strip")+(seedWidth===320?0:1));
   assert.equal(qty(after,"scrap_metal"),qty(before,"scrap_metal")+(seedWidth===320?2:1));
   assert.equal(qty(after,"eternal_ember"),qty(before,"eternal_ember")+(seedWidth===320?1:0));
   await page.reload({waitUntil:"domcontentloaded"});await page.locator("[data-campaign171-panel]").waitFor();assert.equal((await read()).complete,true);assert.equal((await story()).campaign171.chapter.id,"smeltery");
   assert.deepEqual(errors,[]);
   // The released world hero can legitimately mount after return/reload.
   // Combat canvas must be absent (measured separately above); assert actual
   // confirmation of the complete kit in the home scene for 188.
   await page.locator("main.grave173 .hero179d-canvas").waitFor({state:"detached"});
   if(ward){
    const home=page.locator('.hearth-scene > .traveller:not(.neighbor) [data-hero-render="skeletal179d"]');
    await home.waitFor({state:"visible"});
    await home.evaluate(async(e,expected)=>{const end=performance.now()+12000;while(performance.now()<end){if(e.dataset.heroCoat==="160_road_coat"&&e.dataset.heroShoes==="160_firm_lapti"&&(e.dataset.heroAccessories||"").split(",").includes(expected))return;await new Promise(r=>setTimeout(r,80));}throw Error("home outfit wrong: "+JSON.stringify(e.dataset))},ward);
   }
   if(recording)await recording();
   results.push({preset,width,height,combatStart,combatEnd,observed,steps:seen,clues:finished.clues.length,ending:seedWidth===320?"open":"sealed",battle:victory.outcome.kind,realCommands:requests.length});
  }finally{await ctx.close();}
 }
 if(folder)writeFileSync(join(folder,"report.json"),JSON.stringify({pass:true,results},null,2));
 console.log(JSON.stringify({pass:true,results}));
}finally{await api.dispose();await browser.close();}
