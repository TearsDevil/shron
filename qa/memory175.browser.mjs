/** Signed real chapter route from genuine previous-chapter save fixtures.
 * No grants or state editing after entering the native 12-scene story. */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {join} from "node:path";
import {request,chromium} from "playwright-core";

const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58445),bot="123456:LOCAL_TEST_BOT",apiPath="/v175/memory";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin}),folder=process.env.SHRON_RECORD_175;
if(folder)mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const results=[];
try{
 for(const [width,height] of [[320,568],[390,844]].filter(([w])=>!process.env.SHRON_WIDTH_175||+process.env.SHRON_WIDTH_175===w)){
  const tg=1750000000+randomInt(1,900000);
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:width===320?"Ива":"Яромир"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const {snapshot:initial,access_token}=await auth.json();
  execFileSync("python",["qa/memory175_seed.py",initial.me.id,String(tg),String(width)],{stdio:"pipe"});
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
   const stage=id=>main.locator('[data-memory175-action="'+id+'"]');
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
    if(next.step!=="battle"){await page.locator('main.grave173[data-memory175-step="'+next.step+'"]').waitFor();seen.push(next.step);}
    return next;
   };
   async function leave(){
    await main.getByRole("button",{name:"Вернуться к пути",exact:true}).click();
    await main.waitFor({state:"detached"});
    await page.locator(".home .map").waitFor();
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
    await map.locator('[data-map-action="open-memory175"]').click();await main.waitFor();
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
    assert.equal(view.step,"s12");await capture("08-victory");return view;
   }


   async function goalOpen(step){
    const expected=await story(),sel='[data-goal141="'+expected.campaign171.goal.id+'"]';
    const goal=page.locator(sel);
    if(!await goal.isVisible()&&await page.locator(".campaign171-toggle").isVisible())await page.locator(".campaign171-toggle").click();
    await goal.waitFor();await goal.click();
    await page.locator('main[data-memory175-step="'+step+'"]').waitFor();seen.push(step);
   }
   async function transit(){
    await main.locator("[data-memory175-transit]").click();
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
    const p=page.getByRole("dialog",{name:"Улики и воспоминания"});await p.waitFor();
    assert.ok(await p.locator('[data-evidence175-kind="fact"]').count());
    assert.ok(await p.locator('[data-evidence175-kind="memory"]').count());
    if(name==="evidence"){assert.ok(await p.locator('[data-refuted175="true"]').count());}
    await p.locator('[data-evidence175-kind="memory"]').first().scrollIntoViewIfNeeded();
    await capture(name);
    if(name==="evidence"){await p.locator('[data-refuted175="true"]').first().scrollIntoViewIfNeeded();await capture("evidence-refuted");}
    await p.getByRole("button",{name:"Закрыть сведения"}).click();
   }
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await page.locator('[data-campaign171-panel][data-chapter171="memory"]').waitFor();
   const old=await story();assert.equal(old.campaign171.chapter.id,"memory");
   const before=await hut(),beforeSparks=old.sparks153;
   await page.locator('button[data-resident124="elder"]').click();
   await page.locator('main[data-memory175-step="s01"]').waitFor();seen.push("s01");await capture("01-entry");
   await perform("ask_mark");await transit();
   await roomAction("down",'[data-goal-fixture141="hatch_stand"]');await room("cellar_1");
   await goalOpen("s02");await perform("read_roster");await transit();
   await roomAction("floor172:mark",'[data-floor172-object="rune_door172"]');
   await roomAction("down2",'[data-floor172-action="down2"]');await room("butchery_2");
   await goalOpen("s03");await perform("check_ledger");await transit();
   await roomAction("floor174:inspect",'[data-floor174-object="lower_hatch174"]');
   await roomAction("down3",'[data-floor174-action="down3"]');await room("smeltery_3");
   await goalOpen("s04");await capture("02-blade");await perform("inspect_blade");
   await perform(width===320?"find_fold":"read_blade");await cluesPanel("03-memory");
   await transit();
   await roomAction("up3",'[data-floor174-object="up3"]');await room("butchery_2");
   await roomAction("up2",'[data-floor172-object="up2"]');await room("cellar_1");
   await roomAction("up",'[data-goal-fixture141="stairs"]');
   await page.locator('button[data-resident124="elder"]').click();await main.waitFor();
   await capture("04-borislav");await perform("trust_borislav");
   await leave();await fromMap();await perform("depart");await capture("05-field");
   const saved=await read(), count=requests.length;
   await page.reload({waitUntil:"domcontentloaded"});await page.locator('main[data-memory175-step="s08"]').waitFor();
   assert.equal((await read()).revision,saved.revision);assert.equal(requests.length,count);
   await perform("read_stones");await perform("compare_roster");await cluesPanel("evidence");
   await perform(width===320?"choose_quiet":"force_passage");
   let battleOutcome="avoided";
   if(width===320){assert.ok(await stage("avoid_guard").isVisible());await perform("avoid_guard");}
   else{
    await capture("06-warning");await perform("fight_guard");
    await page.locator(".battle098").waitFor();assert.equal((await read()).battle.enemy.id,"boundary_guard");
    await page.waitForFunction(()=>!!document.querySelector('[data-live-hero173]')||Array.from(document.querySelectorAll('img[data-grave173-hero]')).some(i=>i.complete&&i.naturalWidth>0));
    assert.equal(await page.locator('.grave173 img[src*="hero-neutral"]').count(),0);
    await capture("07-battle");const victory=await fightToWin();battleOutcome=victory.outcome.kind;
   }
   await perform("read_herbalist");await perform("return_home");await capture("09-report");
   await perform(width===320?"keep_relic":"question_origin");
   const finished=await perform(width===320?"report_keep":"report_question");
   assert.equal(finished.step,"complete");assert.equal(finished.campaign171.complete,true);assert.equal(finished.campaign171.progress.done,15);
   await capture("10-ending");await leave();await page.locator("[data-campaign171-open]").click();
   await book.locator(".campaign171-book[data-complete171=true]").waitFor();
   for(const kind of ["fact","memory","hypothesis"])assert.ok(await book.locator('[data-evidence175-kind="'+kind+'"]').count());
   assert.ok(await book.locator('[data-refuted175="true"]').count());assert.ok(await book.locator("[data-memory175-relic]").count());
   await capture("11-book");await book.getByRole("button",{name:"Закрыть",exact:true}).click();
   const after=await hut();assert.equal(after.rooms.find(r=>r.room_code==="herbalist_4").is_unlocked,false);
   assert.equal(after.rooms.find(r=>r.room_code==="smeltery_3").is_unlocked,true);
   assert.equal(qty(after,"unfinished_blade"),qty(before,"unfinished_blade"));
   assert.deepEqual((await story()).sparks153?.sparks,beforeSparks?.sparks);
   await page.reload({waitUntil:"domcontentloaded"});await page.locator("[data-campaign171-panel]").waitFor();
   assert.equal((await story()).campaign171.complete,true);assert.deepEqual(errors,[]);
   if(recording)await recording();
   results.push({width,height,steps:seen,clues:finished.clues.length,ending:width===320?"keep":"question",battle:battleOutcome,realCommands:requests.length});
  }finally{await ctx.close();}
 }
 console.log(JSON.stringify({pass:true,results}));
}finally{await api.dispose();await browser.close();}
