/** Real signed Telegram sessions on a disposable DB, at phone viewport sizes.
 * Prior chapters are old-save fixtures; no item or state grant during VII.
 * CDP recording contains actual browser frames. */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {mkdirSync,writeFileSync,readFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {join} from "node:path";
import {request,chromium} from "playwright-core";

const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58448),bot="123456:LOCAL_TEST_BOT",apiPath="/v178/shrine";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin}),folder=process.env.SHRON_RECORD_178;
if(folder)mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const results=[];
const catalogue=JSON.parse(readFileSync("game_data/shrine_178.json","utf8")),sceneById=new Map(catalogue.scenes.map(s=>[s.id,s]));
const risk=c=>(c.effects??[]).reduce((n,e)=>n+({injury:100,poison:75,bleed:25,curse:25,supply_loss:15,gear_damage:10,hp:Math.max(0,-(e.delta??0)),stamina:Math.max(0,-(e.delta??0)),delayed:Math.max(0,-(e.hp??0))+Math.max(0,-(e.stamina??0))}[e.type]??0),0);
function choose(view,width){
  let rows=(sceneById.get(view.step)?.choices??[]).filter(c=>view.choices.some(x=>x.id===c.id&&x.enabled!==false));
  assert.ok(rows.length,JSON.stringify(view).slice(0,1200));
  if(view.step==="hub"){
    let site=rows.filter(c=>c.exclude_flags?.some(x=>x.startsWith("FLAG_178_SITE_")));
    if(site.length)return (width===320?site[0]:site.at(-1)).id;
  }
  // Prefer one deterministic lower-risk authored path with real prerequisite
  // checks. Distinct hub traversal is exercised at 320 and 390 widths.
  return rows.sort((a,b)=>risk(a)-risk(b)||((b.clues??[]).length-(a.clues??[]).length))[0].id;
}
try{
 for(const [width,height] of [[320,568],[390,844],[402,874]].filter(([w])=>!process.env.SHRON_WIDTH_178||+process.env.SHRON_WIDTH_178===w)){
  const tg=1780000000+randomInt(1,900000);
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:width===320?"Ива":"Яромир"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const {snapshot:initial,access_token}=await auth.json();
  execFileSync("python",["qa/shrine178_seed.py",initial.me.id,String(tg),String(width)],{stdio:"pipe"});
  const headers={Authorization:"Bearer "+access_token};
  const get=async path=>{const r=await api.get(path,{headers});assert.ok(r.ok(),await r.text());return r.json();};
  const read=()=>get(apiPath),hut=()=>get("/hut/snapshot"),story=()=>get("/v030/snapshot");
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  let recording;const errors=[],requests=[],seen=[],siteOrder=[],memory=[];
  try{
   await ctx.route("**/*",route=>new URL(route.request().url()).origin===origin?route.continue():route.fulfill({body:""}));
   await ctx.addInitScript(data=>{
    const mini={initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
    Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
    window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","21px")});
   },init.toString());
   const page=await ctx.newPage();page.setDefaultTimeout(20000);
   const cdp=await ctx.newCDPSession(page);await cdp.send("Performance.enable");
   page.on("pageerror",e=>errors.push(e.message));
   page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).pathname===apiPath+"/command")requests.push(r.postDataJSON());});
   if(folder&&width===390){
    const frameDir=join(folder,"frames");mkdirSync(frameDir,{recursive:true});const frames=[];
    cdp.on("Page.screencastFrame",frame=>{const file="frame-"+String(frames.length).padStart(6,"0")+".jpg";writeFileSync(join(frameDir,file),Buffer.from(frame.data,"base64"));frames.push({file,at:frame.metadata.timestamp});void cdp.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});});
    recording=async()=>{await cdp.send("Page.stopScreencast");writeFileSync(join(frameDir,"timestamps.json"),JSON.stringify(frames));};
    await cdp.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:width,maxHeight:height,everyNthFrame:2});
   }
   const main=page.locator("main.grave173");
   const stage=id=>main.locator('[data-shrine178-action="'+id+'"]');
   const map=page.getByRole("dialog",{name:"Живая карта долины"});
   const book=page.getByRole("dialog",{name:"Летопись"});
   const qty=(s,code)=>s.me.inventory.filter(x=>x.template_code===code).reduce((n,i)=>n+i.quantity,0);
   const capture=async name=>{
     for(const img of await page.locator("main.grave173 .grave173-background,main.grave173 .memory175-elder").all())await img.evaluate(el=>el.decode());
     assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
     const bad=await page.locator(".grave173-rail,.story095-sheet[open],.decision163-reader[open]").evaluateAll(es=>es.filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.scrollWidth,e.clientWidth]));
     assert.deepEqual(bad,[]);
     if(folder){await page.screenshot({path:join(folder,width+"-"+name+".png")});if(recording)await page.waitForTimeout(100);}
   };
   const perform=async id=>{
    const target=stage(id);await target.waitFor();
    const [rsp]=await Promise.all([page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname===apiPath+"/command"&&r.request().postDataJSON().action===id),target.click()]);
    assert.ok(rsp.ok(),await rsp.text());const next=await rsp.json();
    await main.waitFor();await page.locator("main.grave173[aria-busy=false]").waitFor();
    await page.locator('main.grave173[data-shrine178-step="'+next.step+'"]').waitFor();seen.push(next.step);
    return next;
   };
   async function leave(){
    await main.getByRole("button",{name:"Вернуться к пути",exact:true}).click();
    await main.waitFor({state:"detached"});
    await page.locator("main.tma-shell").waitFor();
   }
   async function fromMap(){
    const expected=await story();
    assert.equal(expected.campaign171.goal.mapId,"REG_045_SHATTERED_IDOL_SHRINE");
    assert.ok(expected.roads.regions.find(x=>x.id==="REG_045_SHATTERED_IDOL_SHRINE").lock);
    const goal=page.locator('[data-goal141="'+expected.campaign171.goal.id+'"]');
    if(!await goal.isVisible()&&await page.locator(".campaign171-toggle").isVisible())await page.locator(".campaign171-toggle").click();
    await goal.waitFor();await goal.click();
    await map.locator('[data-area-sheet="REG_045_SHATTERED_IDOL_SHRINE"]').waitFor();
    await map.locator(".world079__map[data-render='private-art']").waitFor({timeout:20000});
    assert.ok(await map.locator('[data-goal-target141="REG_045_SHATTERED_IDOL_SHRINE"]').isVisible());
    assert.equal(await map.locator('[data-map-action="depart-road"]').count(),0,"ordinary road must still be locked");
    await capture("02-map");
    await map.locator('[data-map-action="open-shrine178"]').click();await main.waitFor();
   }
   async function metric(stage){
    await cdp.send("HeapProfiler.collectGarbage");
    const rows=(await cdp.send("Performance.getMetrics")).metrics;
    memory.push({stage,...Object.fromEntries(rows.filter(x=>["JSHeapUsedSize","Nodes","JSEventListeners","Documents"].includes(x.name)).map(x=>[x.name,x.value]))});
   }
   async function cluesPanel(){
    await main.locator('[data-story095-tool="clues"]').click();
    const p=page.getByRole("dialog",{name:"Улики и обряд"});await p.waitFor();
    assert.ok(await p.locator('[data-evidence175-kind="fact"]').count());
    await p.locator('[data-evidence175-kind="fact"]').last().scrollIntoViewIfNeeded();
    await capture("evidence");await p.getByRole("button",{name:"Закрыть сведения"}).click();
   }
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await page.locator('[data-campaign171-panel][data-chapter171="shrine"]').waitFor();
   const old=await story(),before=await hut(),beforeSparks=old.sparks153;
   assert.equal(old.campaign171.chapter.id,"shrine");
   await page.locator('button[data-resident124="elder"]').click();
   await page.locator('main[data-shrine178-step="intro"]').waitFor();seen.push("intro");await capture("01-entry");
   let view=await read(),fieldReload=false,returned=false,cluesShown=false,started=Date.now();
   for(let guard=0;guard<110&&view.step!=="complete";guard++){
     if(view.step==="depart"&&!view.away){
       if(await main.isVisible())await leave();await fromMap();view=await read();
     }
     if(view.away&&!fieldReload){
       const saved=view.revision,count=requests.length;
       await page.reload({waitUntil:"domcontentloaded"});
       await page.locator('main[data-shrine178-step="'+view.step+'"]').waitFor();
       view=await read();assert.equal(view.revision,saved);assert.equal(requests.length,count);fieldReload=true;
       await metric("first-field");
     }
     if(view.away&&view.step==="hub"&&view.clues.length>=2&&!returned&&siteOrder.length){
       const clues=view.clues;view=await perform("home");assert.equal(view.step,"paused");assert.deepEqual(view.clues,clues);
       await leave();
       await page.reload({waitUntil:"domcontentloaded"});
       view=await read();assert.equal(view.step,"paused");assert.deepEqual(view.clues,clues);
       await fromMap();view=await perform("resume");assert.equal(view.step,"hub");assert.deepEqual(view.clues,clues);
       await metric("reconnected-field");returned=true;await capture("return");
       if(width===402)break;
     }
     if(view.away&&view.step==="hub"&&siteOrder.length&&!cluesShown&&view.clues.length){
       await cluesPanel();cluesShown=true;
     }
     const id=choose(view,width);
     if(view.step==="hub"&&sceneById.get("hub").choices.find(c=>c.id===id)?.exclude_flags?.some(x=>x.startsWith("FLAG_178_SITE_"))){
       siteOrder.push(id);await capture("hub-"+siteOrder.length);
     }
     if(/ritual|riddle|puzzle|trap/i.test(view.step))await capture("scene-"+view.step);
     view=await perform(id);
   }
   assert.ok(fieldReload&&returned,"reload/retreat not exercised");
   if(width!==402){
    assert.equal(siteOrder.length,6);assert.equal(new Set(siteOrder).size,6);
    assert.equal(view.step,"complete");assert.equal(view.campaign171.complete,true);
    assert.equal(view.campaign171.progress.done,view.campaign171.progress.total);
    assert.ok(view.clues.length>=10);
    await capture("ending");await leave();await page.locator("[data-campaign171-open]").click();
    await book.locator(".campaign171-book[data-complete171=true]").waitFor();
    assert.ok(await book.locator('[data-evidence175-kind="fact"]').count());await capture("book");
    await book.getByRole("button",{name:"Закрыть",exact:true}).click();
   }
   const after=await hut();assert.equal(after.rooms.find(r=>r.room_code==="herbalist_4").is_unlocked,true);
   assert.equal(after.rooms.find(r=>r.room_code==="sanctum_5").is_unlocked,false);
   assert.equal(qty(after,"unfinished_blade"),qty(before,"unfinished_blade"));assert.equal(qty(after,"rune_key"),qty(before,"rune_key"));
   assert.deepEqual((await story()).sparks153?.sparks,beforeSparks?.sparks);
   await page.reload({waitUntil:"domcontentloaded"});
   await page.locator(width===402?'main[data-shrine178-step="hub"]':"[data-campaign171-panel]").waitFor();
   await metric("after-reload");
   assert.deepEqual(errors,[]);
   if(recording)await recording();
   results.push({width,height,steps:seen,siteOrder,clues:view.clues.length,final:view.step,elapsedMs:Date.now()-started,realCommands:requests.length,memory});
  }catch(error){
    if(folder){const pg=ctx.pages()[0];if(pg)await pg.screenshot({path:join(folder,width+"-failure.png")}).catch(()=>{});}
    if(recording)await recording().catch(()=>{});
    throw error;
  }finally{await ctx.close();}
 }
 console.log(JSON.stringify({pass:true,mobile:"Chromium, not physical iPhone",results}));
}finally{await api.dispose();await browser.close();}
