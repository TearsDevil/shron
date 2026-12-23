/** Signed real chapter route from genuine previous-chapter save fixtures.
 * No grants or state editing after entering the native 17-scene story. */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {join} from "node:path";
import {request,chromium} from "playwright-core";

const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58447),bot="123456:LOCAL_TEST_BOT",apiPath="/v177/starosta";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin}),folder=process.env.SHRON_RECORD_177;
if(folder)mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const results=[];
try{
 for(const [width,height] of [[320,568],[390,844]].filter(([w])=>!process.env.SHRON_WIDTH_177||+process.env.SHRON_WIDTH_177===w)){
  const tg=1770000000+randomInt(1,900000);
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:width===320?"Ива":"Яромир"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const {snapshot:initial,access_token}=await auth.json();
  execFileSync("python",["qa/starosta177_seed.py",initial.me.id,String(tg),String(width)],{stdio:"pipe"});
  const headers={Authorization:"Bearer "+access_token};
  const get=async path=>{const r=await api.get(path,{headers});assert.ok(r.ok(),await r.text());return r.json();};
  const read=()=>get(apiPath),hut=()=>get("/hut/snapshot"),story=()=>get("/v030/snapshot");
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  let recording;const errors=[],requests=[],seen=[];
  try{
   await ctx.route("**/*",route=>new URL(route.request().url()).origin===origin?route.continue():route.fulfill({body:""}));
   await ctx.addInitScript(data=>{
    const mini={initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
    Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
    window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","21px")});
   },init.toString());
   const page=await ctx.newPage();page.setDefaultTimeout(20000);
   page.on("pageerror",e=>errors.push(e.message));
   page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).pathname===apiPath+"/command")requests.push(r.postDataJSON());});
   if(folder&&width===390){
    const cd=await ctx.newCDPSession(page),frameDir=join(folder,"frames");mkdirSync(frameDir,{recursive:true});
    const frames=[];
    cd.on("Page.screencastFrame",frame=>{const file="frame-"+String(frames.length).padStart(6,"0")+".jpg";writeFileSync(join(frameDir,file),Buffer.from(frame.data,"base64"));frames.push({file,at:frame.metadata.timestamp});void cd.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});});
    recording=async()=>{await cd.send("Page.stopScreencast");writeFileSync(join(frameDir,"timestamps.json"),JSON.stringify(frames));};
    await cd.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:width,maxHeight:height,everyNthFrame:2});
   }
   const main=page.locator("main.grave173");
   const stage=id=>main.locator('[data-starosta177-action="'+id+'"]');
   const fight=id=>main.locator('[data-action="'+id+'"]');
   const map=page.getByRole("dialog",{name:"Живая карта долины"});
   const book=page.getByRole("dialog",{name:"Летопись"});
   const qty=(s,code)=>s.me.inventory.filter(x=>x.template_code===code).reduce((n,i)=>n+i.quantity,0);
   const capture=async name=>{
     // Screenshots only after the actual published scene has decoded.
     const arts=page.locator("main.grave173 .grave173-background,main.grave173 .memory175-elder");
     for(const img of await arts.all())await img.evaluate(el=>el.decode());
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
     const bad=await page.locator(".grave173-rail,.story095-sheet[open],.decision163-reader[open]").evaluateAll(es=>es.filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.scrollWidth,e.clientWidth]));
     assert.deepEqual(bad,[]);
     if(folder){await page.screenshot({path:join(folder,width+"-"+name+".png")});if(recording)await page.waitForTimeout(100);}
   };
   const perform=async(id,battle=false)=>{
    const target=battle?fight(id):stage(id);await target.waitFor();
    const [rsp]=await Promise.all([page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname===apiPath+"/command"&&r.request().postDataJSON().action===id),target.click()]);
    assert.ok(rsp.ok(),await rsp.text());const next=await rsp.json();
    await main.waitFor();await page.locator("main.grave173[aria-busy=false]").waitFor();
    if(next.step!=="battle"){await page.locator('main.grave173[data-starosta177-step="'+next.step+'"]').waitFor();seen.push(next.step);}
    return next;
   };
   async function leave(){
    await main.getByRole("button",{name:"Вернуться к пути",exact:true}).click();
    await main.waitFor({state:"detached"});
    await page.locator("main.tma-shell").waitFor();
   }
   async function fromMap(){
    const expected=await story();
    const goal=page.locator('[data-goal141="'+expected.campaign171.goal.id+'"]');
    await goal.waitFor();await goal.click();
    await map.locator('[data-area-sheet="REG_045_STONE_MEZHA"]').waitFor();
    await map.locator(".world079__map[data-render='private-art']").waitFor({timeout:20000});
    assert.ok(await map.locator('[data-goal-target141="REG_045_STONE_MEZHA"]').isVisible());
    assert.ok(await map.locator('[data-map-action="depart-road"]').isVisible(),"ordinary road remains available");
    await capture("02-map");
    await map.locator('[data-map-action="open-starosta177"]').click();await main.waitFor();
   }
   async function fightToWin(){
    let view=await read();
    for(let i=0;i<30&&view.step==="battle";i++){
     const b=view.battle;const available=id=>b.actions.some(x=>x.id===id&&x.enabled!==false);
     let act=b.opening&&available("heavy")?"heavy":b.enemy.intent.id==="brace"?"flank":b.enemy.intent.id==="thrust"?"guard":b.enemy.intent.id==="rest"&&available("heavy")?"heavy":"attack";
     if(b.player.hp<45&&available("field_wrap"))act="field_wrap";
     if(!available(act))act=available("attack")?"attack":"guard";
     view=await perform(act,true);
    }
    assert.equal(view.outcome?.kind,"victory",JSON.stringify(view).slice(0,800));
    await capture("08-victory");return view;
   }


   async function goalOpen(step){
    const expected=await story(),sel='[data-goal141="'+expected.campaign171.goal.id+'"]';
    const goal=page.locator(sel);
    if(!await goal.isVisible()&&await page.locator(".campaign171-toggle").isVisible())await page.locator(".campaign171-toggle").click();
    await goal.waitFor();await goal.click();
    await page.locator('main[data-starosta177-step="'+step+'"]').waitFor();seen.push(step);
   }
   async function transit(){
    await main.locator("[data-starosta177-transit]").click();
    await main.waitFor({state:"detached"});
   }
   async function roomAction(action,sel){
    const [rsp]=await Promise.all([page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v030/command"&&r.request().postDataJSON().action===action),page.locator(sel).click()]);
    assert.ok(rsp.ok(),await rsp.text());return rsp.json();
   }
   async function room(code){
    await page.locator('[data-room174="'+code+'"]').waitFor();
   }
   async function cluesPanel(name){
    await main.locator('[data-story095-tool="clues"]').click();
    const p=page.getByRole("dialog",{name:"Улики и показания"});await p.waitFor();
    assert.ok(await p.locator('[data-evidence175-kind="fact"]').count());
    await p.locator('[data-evidence175-kind="fact"]').last().scrollIntoViewIfNeeded();
    await capture(name);
    if(await p.locator('[data-refuted175="true"]').count()){
      await p.locator('[data-refuted175="true"]').first().scrollIntoViewIfNeeded();await capture(name+"-refuted");
    }
    await p.getByRole("button",{name:"Закрыть сведения"}).click();
   }
   const rooms=["izba","cellar_1","butchery_2","smeltery_3","herbalist_4"];
   async function moveRoom(wanted){
    let current=(await story()).room;
    const steps=(direction)=>direction>0?{
      izba:["down","[data-goal-fixture141=hatch_stand]","cellar_1"],
      cellar_1:["floor172:mark","[data-floor172-object=rune_door172]","butchery_2","down2"],
      butchery_2:["floor174:inspect","[data-floor174-object=lower_hatch174]","smeltery_3","down3"],
      smeltery_3:["floor176:inspect","[data-floor176-object=lower_hatch176] .floor176-hit","herbalist_4","down4"],
    }:{
      herbalist_4:["up4","footer .floor172-footer-up","smeltery_3"],
      smeltery_3:["up3","footer .floor172-footer-up","butchery_2"],
      butchery_2:["up2","footer .floor172-footer-up","cellar_1"],
      cellar_1:["up","[data-goal-fixture141=stairs]","izba"],
    };
    for(let i=0;i<5&&current!==wanted;i++){
      const direction=Math.sign(rooms.indexOf(wanted)-rooms.indexOf(current));
      const [action,selector,destination,gate]=steps(direction)[current];
      await roomAction(action,selector);
      if(gate)await roomAction(gate,"[data-floor"+({down2:172,down3:174,down4:176}[gate])+"-action="+gate+"]");
      await room(destination);current=(await story()).room;
    }
    assert.equal(current,wanted,"physical room transit");
   }
   async function reopen(view){
     if(await main.isVisible())await transit();
     await moveRoom(view.location);
     if(view.step==="s08"){await fromMap();}else await goalOpen(view.step);
   }
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await page.locator('[data-campaign171-panel][data-chapter171="starosta"]').waitFor();
   const old=await story();assert.equal(old.campaign171.chapter.id,"starosta");
   const before=await hut(),beforeSparks=old.sparks153;
   await page.locator('button[data-resident124="elder"]').click();
   await page.locator('main[data-starosta177-step="s01"]').waitFor();seen.push("s01");await capture("01-entry");
   let view=await read();let battleOutcome="avoided",puzzleSeen=false,puzzleFailed=false,fieldReload=false;
   const path=width===320?{
    s01:"ask_trusted",s02:"follow_ring",s03:"recall_ledger",s04:"hidden_stamp",s05:"compare_patient_note",
    s06:"follow_locks",s07:"present_lock",s08:"depart",s09:"locks_track",s10:"open_hidden_cache",
    s11:"puzzle_smoke_lock_return",s12:"verify_hint",s13:"avoid_guard",s14:"copy_order",
    s15:"return_home",s16:"guard_records",s17:"report_guard",
   }:{
    s01:"follow_archives",s02:"read_lock",s03:"recall_ledger",s04:"show_old_mark",s05:"compare_patient_note",
    s06:"follow_witnesses",s07:"understand_reasons",s08:"depart",s09:"witness_track",s10:"recall_guard_path",
    s11:"puzzle_lock_return_smoke",s12:"prepare_direct",s13:"fight_guard",s14:"keep_order",
    s15:"return_home",s16:"independent_inquiry",s17:"report_inquiry",
   };
   // The paths deliberately test explicit choices of two legitimate routes;
   // path entries are populated by the authored graph, not by server-side edits.
   for(let guard=0;guard<45&&view.step!=="complete";guard++){
     if(view.step==="battle"){
       await page.locator(".battle098").waitFor();
       assert.equal(view.battle.enemy.id,"boundary_guard");
       await page.waitForFunction(()=>!!document.querySelector('[data-live-hero173]')||Array.from(document.querySelectorAll('img[data-grave173-hero]')).some(i=>i.complete&&i.naturalWidth>0));
       assert.equal(await page.locator('.grave173 img[src*="hero-neutral"]').count(),0);
       await capture("07-battle");view=await fightToWin();battleOutcome=view.outcome.kind;continue;
     }
     if(!view.away&&view.location!==view.currentRoom){await reopen(view);view=await read();}
     if(view.step==="s08"&&!view.away){
       if(await main.isVisible())await leave();
       await fromMap();view=await read();
     }
     if(view.away&&!fieldReload){
       const saved=view.revision,count=requests.length;
       await page.reload({waitUntil:"domcontentloaded"});
       await page.locator('main[data-starosta177-step="'+view.step+'"]').waitFor();
       view=await read();assert.equal(view.revision,saved);assert.equal(requests.length,count);fieldReload=true;
     }
     const id=path[view.step];
     assert.ok(id,"missing browser path action for "+view.step);
     assert.ok(view.choices.some(c=>c.id===id&&c.enabled!==false),"choice unavailable: "+view.step+"/"+id+" "+JSON.stringify(view.choices));
     if(view.step==="s06"||view.step==="s07")await capture("06-"+view.step);
     if(view.step==="s10"||view.step==="s11"||view.step==="s12")await capture("puzzle-"+view.step);
     if(view.step==="s11"){
       puzzleSeen=true;const answers=view.choices.filter(c=>c.id.startsWith("puzzle_"));assert.equal(answers.length,3);
       assert.equal(new Set(answers.map(c=>c.warning??"")).size,1,"puzzle warnings must not reveal the correct choice");
     }
     if(view.step==="s16"||view.step==="s17")await capture("09-report-"+view.step);
     const previous=view;
     view=await perform(id);
     if(previous.step==="s11"&&width===320){
       assert.equal(view.vitals.stamina,previous.vitals.stamina-3);puzzleFailed=true;
       assert.ok(view.clues.some(c=>c.id==="wrong_smoke"));
     }
     if(previous.step==="s12"&&width===320){
       assert.ok(view.clues.some(c=>c.id==="wrong_smoke"&&c.refutedBy));
       await cluesPanel("corrected-puzzle");
     }
     if(previous.step==="s10")await cluesPanel("evidence-"+view.step);
   }
   assert.equal(view.step,"complete");assert.equal(view.campaign171.complete,true);
   assert.equal(view.campaign171.progress.done,view.campaign171.progress.total);
   assert.ok(view.clues.length>=10);
   assert.ok(puzzleSeen&&fieldReload);assert.equal(puzzleFailed,width===320);
   assert.equal(view.campaign171.progress.total,17);
   assert.equal(view.clues.some(c=>c.id==="hidden_stamp"),width===320);
   assert.equal(view.clues.some(c=>c.id==="hidden_cache"),width===320);
   assert.equal(battleOutcome,width===320?"avoided":"victory");
   await capture("10-ending");await leave();await page.locator("[data-campaign171-open]").click();
   await book.locator(".campaign171-book[data-complete171=true]").waitFor();
   assert.ok(await book.locator('[data-evidence175-kind="fact"]').count());
   assert.ok(await book.locator('[data-refuted175="true"]').count());
   assert.ok(await book.locator("[data-memory175-relic]").count());
   await capture("11-book");await book.getByRole("button",{name:"Закрыть",exact:true}).click();
   const after=await hut();assert.equal(after.rooms.find(r=>r.room_code==="herbalist_4").is_unlocked,true);
   assert.equal(after.rooms.find(r=>r.room_code==="sanctum_5").is_unlocked,false);
   assert.equal(qty(after,"unfinished_blade"),qty(before,"unfinished_blade"));assert.equal(qty(after,"rune_key"),qty(before,"rune_key"));
   assert.deepEqual((await story()).sparks153?.sparks,beforeSparks?.sparks);
   await page.reload({waitUntil:"domcontentloaded"});await page.locator("[data-campaign171-panel]").waitFor();
   assert.equal((await story()).campaign171.complete,true);assert.deepEqual(errors,[]);
   if(recording)await recording();
   results.push({width,height,steps:seen,clues:view.clues.length,ending:view.campaign171.decisions.at(-1),battle:battleOutcome,realCommands:requests.length});
     }catch(error){
    if(folder){const pg=ctx.pages()[0];if(pg)await pg.screenshot({path:join(folder,width+"-failure.png")}).catch(()=>{});}
    if(recording)await recording().catch(()=>{});
    throw error;
  }finally{await ctx.close();}
 }
 console.log(JSON.stringify({pass:true,results}));
}finally{await api.dispose();await browser.close();}
