/** Real signed independent Telegram sessions in a disposable local DB.
 * Verify physical navigation, shared unlock, actual crafting, chapter report,
 * mutual presence, re-entry and ten floor transitions on the current build.
 */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {join} from "node:path";
import {request,chromium} from "playwright-core";

const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58441),bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,"development");assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin}),folder=process.env.SHRON_RECORD_172;
if(folder)mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const actors=[],timings=[],animationCounts=[];
const read=async a=>{const r=await api.get("/v030/snapshot",{headers:a.headers});assert.ok(r.ok(),await r.text());return r.json();};
const snapshot=async a=>{const r=await api.get("/hut/snapshot",{headers:a.headers});assert.ok(r.ok(),await r.text());return r.json();};
const qty=(s,code)=>s.me.inventory.filter(x=>x.template_code===code).reduce((n,i)=>n+i.quantity,0);
const obj=(a,id)=>a.page.locator('[data-floor172-object="'+id+'"]');
const panel=(a,id)=>a.page.locator('[data-floor172-panel="'+id+'"]');
const ctl=(a,id)=>a.page.locator('[data-floor172-action="'+id+'"]');
const room=(a,id)=>a.page.locator('[data-room172="'+id+'"]');
const idle=async a=>{await a.page.locator("main[aria-busy=false]").waitFor();};
const close=async d=>{await d.getByRole("button",{name:"Закрыть",exact:true}).click();await d.waitFor({state:"detached"});};
const capture=async (a,name)=>{
  assert.equal(await a.page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  const bad=await a.page.locator(".floor172-window,.ui096-confirm[open],[data-floor-station172]").evaluateAll(es=>es.filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.scrollWidth,e.clientWidth]));
  assert.deepEqual(bad,[]);
  if(folder){await a.page.screenshot({path:join(folder,a.width+"-"+name+".png")});await a.page.waitForTimeout(100);}
};
async function perform(a,action,element){
 const [response]=await Promise.all([
  a.page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v030/command"&&r.request().postDataJSON().action===action),
  element.click()
 ]);
 assert.ok(response.ok(),await response.text());const v=await response.json();await idle(a);return v;
}
async function approach(a){
 await perform(a,"floor172:mark",obj(a,"rune_door172"));
 await panel(a,"gate").waitFor();
}
async function toFloor(a){
 await approach(a);
 const started=performance.now();const v=await perform(a,"down2",ctl(a,"down2"));timings.push({actor:a.width,action:"down2",ms:Math.round(performance.now()-started)});assert.equal(v.room,"butchery_2");
 await room(a,"butchery_2").waitFor();
 await room(a,"butchery_2").locator(".layer").evaluate(img=>img.decode());
 return v;
}
async function upstairs(a){
 const started=performance.now();const v=await perform(a,"up2",obj(a,"up2"));timings.push({actor:a.width,action:"up2",ms:Math.round(performance.now()-started)});assert.equal(v.room,"cellar_1");await room(a,"cellar_1").waitFor();return v;
}
async function craft(a,id,output,count,trophy=false){
 const dialog=a.page.locator("[data-floor-station172]");
 const select=dialog.getByRole("combobox",{name:"Способ приготовления"});
 await select.waitFor();await select.selectOption(id);
 const before=qty(await snapshot(a),output);
 const pending=a.page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname.includes("/crafting/")&&r.request().postDataJSON()?.recipe_id===id);
 await dialog.getByRole("button",{name:"Приготовить",exact:true}).click();
 if(trophy)await a.page.getByRole("dialog",{name:"Пустить трофей в дело?"}).getByRole("button",{name:"Приготовить",exact:true}).click();
 const response=await pending;assert.ok(response.ok(),await response.text());
 await dialog.getByText(/В рюкзаке:/).waitFor();
 assert.equal(qty(await snapshot(a),output),before+count);
 await dialog.getByRole("button",{name:"Закрыть",exact:true}).waitFor();
}
let recording;
try{
 for(const width of [320,390]){
  const tg=1720000000+randomInt(1,900000);
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:width===320?"Ива":"Яромир"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());
  const {snapshot,access_token}=await auth.json();actors.push({width,height:width===320?568:844,tg,init:init.toString(),id:snapshot.me.id,hut:snapshot.hut.id,headers:{Authorization:"Bearer "+access_token},errors:[],writes:[]});
 }
 const [a,b]=actors;execFileSync("python",["qa/floor172_seed.py",a.id,String(a.tg),b.id,String(b.tg)],{stdio:"pipe"});
 for(const x of actors)x.hut=(await snapshot(x)).hut.id;assert.equal(a.hut,b.hut);
 for(const x of actors){
  x.ctx=await browser.newContext({viewport:{width:x.width,height:x.height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  await x.ctx.route("**/*",route=>new URL(route.request().url()).origin===origin?route.continue():route.fulfill({body:""}));
  await x.ctx.addInitScript(data=>{
   const mini={initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};
   Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
   window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","21px")});
  },x.init);
  x.page=await x.ctx.newPage();x.wsOpened=0;x.page.on("websocket",()=>x.wsOpened++);x.page.setDefaultTimeout(20000);x.page.on("pageerror",e=>x.errors.push(e.message));
  x.page.on("request",r=>{if(r.method()==="POST"&&r.url().startsWith(origin)&&r.url().includes("/command"))x.writes.push(r.postDataJSON());});
  if(folder&&x.width===320){
   const cd=await x.ctx.newCDPSession(x.page),framesDir=join(folder,"frames");mkdirSync(framesDir,{recursive:true});
   const frames=[];
   cd.on("Page.screencastFrame",frame=>{
    const file="frame-"+String(frames.length).padStart(6,"0")+".jpg";writeFileSync(join(framesDir,file),Buffer.from(frame.data,"base64"));frames.push({file,at:frame.metadata.timestamp});
    void cd.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
   });
   recording=async()=>{await cd.send("Page.stopScreencast");writeFileSync(join(framesDir,"timestamps.json"),JSON.stringify(frames));};
   await cd.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:x.width,maxHeight:x.height,everyNthFrame:2});
  }
  await x.page.goto(origin,{waitUntil:"domcontentloaded"});
  await x.page.locator("[data-campaign171-panel]").waitFor();
  assert.equal((await read(x)).butchery172.eligible,true);
  await x.page.locator('button[data-resident124="elder"]').click();
  await panel(x,"elder").waitFor();await perform(x,"floor172:brief",ctl(x,"brief"));await capture(x,"00-brief");
  await close(panel(x,"elder"));
  await perform(x,"down",x.page.locator('[data-goal-fixture141="hatch_stand"]'));
  await room(x,"cellar_1").waitFor();await approach(x);await capture(x,"01-locked");
 }
 // Only one shared opening: the second resident already has personal mark
 // but lacks materials. UI learns of the successful peer action via WS.
 const quote=(await read(a)).butchery172;assert.ok(quote.canUnlock&&quote.quote);
 assert.equal(quote.cost.find(i=>i.code==="rusty_nails").needed,10);
 assert.equal(quote.cost.find(i=>i.code==="dry_branch").fromShared,5);
 assert.equal((await read(b)).butchery172.canUnlock,false);
 await ctl(a,"unlock").click();await a.page.getByRole("dialog",{name:"Восстановить крепления?"}).waitFor();await capture(a,"02-confirm");
 await perform(a,"floor172:unlock",a.page.getByRole("dialog",{name:"Восстановить крепления?"}).getByRole("button",{name:"Восстановить",exact:true}));
 await ctl(a,"down2").waitFor();await ctl(b,"down2").waitFor();
 assert.equal((await read(b)).butchery172.open,true);
 const paid=await snapshot(a);assert.equal(qty(paid,"dry_branch"),9);assert.equal(qty(paid,"bast"),8);assert.equal(qty(paid,"rusty_nails"),0);
 assert.equal(paid.hut.shared_storage.dry_branch,0);
 for(const x of [a,b]){
  const started=performance.now();const v=await perform(x,"down2",ctl(x,"down2"));timings.push({actor:x.width,action:"down2",ms:Math.round(performance.now()-started)});assert.equal(v.room,"butchery_2");await room(x,"butchery_2").waitFor();
 }
 // Separate the two sprites with a genuine movement to the known free
 // center of the pantry; don't simulate their positions in the renderer.
 const rect=await room(a,"butchery_2").boundingBox();
 const walked=await perform(a,"walk",{click:()=>room(a,"butchery_2").click({position:{x:rect.width*275/540,y:rect.height*820/960}})});
 assert.equal(walked.room,"butchery_2");assert.ok(Math.abs(walked.position[0]-275)<4&&Math.abs(walked.position[1]-820)<4);
 for(const x of actors){
  await room(x,"butchery_2").locator(".layer").evaluate(img=>img.decode());
  const peer=x===a?b:a;const peerHit=x.page.locator('[data-remote-character="'+peer.id+'"][data-remote-room="butchery_2"]');await peerHit.waitFor();
  await capture(x,"03-two-players");
  const actual=(await snapshot(x)).residents.find(r=>r.id===peer.id);assert.equal(actual.room_location,"butchery_2");assert.equal(actual.in_home,true);
 }
 // Independent reconnect in the same room.
 await b.page.reload({waitUntil:"domcontentloaded"});await room(b,"butchery_2").waitFor();
 await b.page.locator('[data-remote-character="'+a.id+'"][data-remote-room="butchery_2"]').waitFor();await capture(b,"04-reconnect");
 // Five meaningful existing operations, including the floor-specific trophy conversion.
 await perform(a,"floor172:station:table172",obj(a,"table172"));
 await craft(a,"sinew_wrap","field_wrap",1);await capture(a,"05-cut");await close(a.page.locator("[data-floor-station172]"));
 await perform(a,"floor172:station:vat172",obj(a,"vat172"));
 await craft(a,"floor172_tan_pelt","rawhide_strap",2,true);await craft(a,"washed_rag_wrap","field_wrap",1);await capture(a,"06-leather");await close(a.page.locator("[data-floor-station172]"));
 await perform(a,"floor172:station:drying172",obj(a,"drying172"));
 await craft(a,"hearth_game","trail_ration",1);await craft(a,"fish_on_chips","dried_catch",1);await capture(a,"07-drying");await close(a.page.locator("[data-floor-station172]"));
 // Actual existing larder and contribution; other resident sees the same stock.
 await perform(a,"floor172:chest",obj(a,"chest172"));
 const chest=a.page.getByRole("dialog",{name:"Общий ларь",exact:true});await chest.waitFor();await chest.getByRole("button",{name:"Рюкзак",exact:true}).click();
 await chest.getByRole("button",{name:/^Сухой сук ×/}).click();
 const deposited=a.page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/hut/community");
 await chest.getByRole("button",{name:"Внести в ларь · 1 шт.",exact:true}).click();const res=await deposited;assert.ok(res.ok(),await res.text());
 assert.equal((await snapshot(b)).hut.shared_storage.dry_branch,1);await capture(a,"08-chest");await close(chest);
 // Individual decisions differ; reading or choosing for one cannot affect partner.
 for(const [x,decision] of [[a,"preserve"],[b,"share"]]){
  await perform(x,"floor172:inspect",obj(x,"ledger172"));await panel(x,"ledger").waitFor();
  await perform(x,"floor172:read",ctl(x,"read"));await capture(x,"09-ledger");
  await perform(x,"floor172:decision:"+decision,ctl(x,decision));assert.equal((await read(x)).butchery172.decision,decision);
  await close(panel(x,"ledger"));
 }
 assert.equal((await read(a)).butchery172.decision,"preserve");assert.equal((await read(b)).butchery172.decision,"share");
 await upstairs(a);
 await a.page.locator('[data-remote-character="'+b.id+'"]').waitFor({state:"detached"});
 await b.page.locator('[data-remote-character="'+a.id+'"]').waitFor({state:"detached"});
 await upstairs(b);
 // Each of five in/out rounds uses the actual movement controls and server room.
 const socketCount=a.wsOpened;
 const sample=async()=>a.page.evaluate(()=>document.getAnimations().filter(animation=>animation.playState==="running").length);
 animationCounts.push(await sample());
 for(let round=0;round<4;round++){
  await toFloor(a);await room(a,"butchery_2").locator(".traveller:not(.neighbor) .foot-anchor").waitFor();
  await upstairs(a);animationCounts.push(await sample());
 }
 assert.equal(a.wsOpened,socketCount,"floor transitions must not create new sockets");
 assert.ok(animationCounts.at(-1)<=animationCounts[0]+2,JSON.stringify(animationCounts));
 await perform(a,"up",a.page.locator('[data-goal-fixture141="stairs"]'));
 await a.page.locator('button[data-resident124="elder"]').click();await panel(a,"elder").waitFor();
 await perform(a,"floor172:report",ctl(a,"report"));assert.equal((await read(a)).butchery172.reported,true);await capture(a,"10-report");await close(panel(a,"elder"));
 await a.page.locator("[data-campaign171-open]").click();
 const book=a.page.getByRole("dialog",{name:"Летопись"});await book.getByText(/Под половицами|Сделать|Книгу оставили/).first().waitFor();
 await capture(a,"11-book");await close(book);
 await perform(b,"up",b.page.locator('[data-goal-fixture141="stairs"]'));
 await b.page.locator('button[data-resident124="elder"]').click();
 await perform(b,"floor172:report",ctl(b,"report"));assert.equal((await read(b)).butchery172.reported,true);
 assert.equal((await read(b)).campaign171.complete,true); // old completed Ridge
 await capture(b,"12-old-complete");
 for(const x of actors)assert.deepEqual(x.errors,[]);
 if(recording)await recording();
 console.log(JSON.stringify({pass:true,widths:[320,390],transitions:10,mutualPresence:true,reconnect:true,operations:5,sharedChest:true,personalDecisions:2,oldRidgeComplete:true,timings:timings.filter(x=>x.actor===320),animationCounts,wsBefore:socketCount,wsAfter:a.wsOpened}));
}finally{await api.dispose();for(const x of actors)await x.ctx?.close();await browser.close();}
