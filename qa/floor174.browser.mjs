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

const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58444),bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,"development");assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin}),folder=process.env.SHRON_RECORD_174;
if(folder)mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const actors=[],timings=[],animationCounts=[];
const read=async a=>{const r=await api.get("/v030/snapshot",{headers:a.headers});assert.ok(r.ok(),await r.text());return r.json();};
const snapshot=async a=>{const r=await api.get("/hut/snapshot",{headers:a.headers});assert.ok(r.ok(),await r.text());return r.json();};
const qty=(s,code)=>s.me.inventory.filter(x=>x.template_code===code).reduce((n,i)=>n+i.quantity,0);
const obj=(a,id)=>a.page.locator('[data-floor174-object="'+id+'"]');
const panel=(a,id)=>a.page.locator('[data-floor174-panel="'+id+'"]');
const ctl=(a,id)=>a.page.locator('[data-floor174-action="'+id+'"]');
const room=(a,id)=>a.page.locator('[data-room174="'+id+'"]');
const idle=async a=>{await a.page.locator("main[aria-busy=false]").waitFor();};
const close=async d=>{await d.getByRole("button",{name:"Закрыть",exact:true}).click();await d.waitFor({state:"detached"});};
const capture=async (a,name)=>{
  assert.equal(await a.page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
  const bad=await a.page.locator(".floor174-window,.ui096-confirm[open],[data-floor-station174]").evaluateAll(es=>es.filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.scrollWidth,e.clientWidth]));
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
const station=a=>a.page.locator("[data-floor-station174]");
async function down2(a){
  await perform(a,"floor172:mark",a.page.locator('[data-floor172-object="rune_door172"]'));
  await perform(a,"down2",a.page.locator('[data-floor172-action="down2"]'));
  await room(a,"butchery_2").waitFor();
}
async function approach3(a){
  await perform(a,"floor174:inspect",obj(a,"lower_hatch174"));
  await panel(a,"gate").waitFor();
}
async function down3(a){
  const start=performance.now();
  const r=await perform(a,"down3",ctl(a,"down3"));assert.equal(r.room,"smeltery_3");
  await room(a,"smeltery_3").waitFor();await room(a,"smeltery_3").locator(".layer").evaluate(img=>img.decode());
  timings.push({actor:a.width,action:"down3",ms:Math.round(performance.now()-start)});
}
async function up3(a){
 const start=performance.now();const r=await perform(a,"up3",obj(a,"up3"));assert.equal(r.room,"butchery_2");
 await room(a,"butchery_2").waitFor();timings.push({actor:a.width,action:"up3",ms:Math.round(performance.now()-start)});
}
async function confirmAction(a,id,title,caption){
 await ctl(a,id).click();const confirm=a.page.getByRole("dialog",{name:title});await confirm.waitFor();
 await capture(a,"confirm-"+id);
 return perform(a,"floor174:"+id,confirm.getByRole("button",{name:caption,exact:true}));
}
async function forge(a,id,output,count){
 const d=station(a);await d.waitFor();const select=d.getByRole("combobox",{name:"Способ приготовления"});
 await select.waitFor();await select.selectOption(id);
 const before=qty(await snapshot(a),output);
 const pending=a.page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/crafting/provisions"&&r.request().postDataJSON()?.recipe_id===id);
 await d.getByRole("button",{name:"Обработать металл",exact:true}).click();
 const response=await pending;assert.ok(response.ok(),await response.text());await d.getByText(/В рюкзаке:/).waitFor();
 assert.equal(qty(await snapshot(a),output),before+count);
}
let recording;
try{
 for(const width of [320,390]){
  const tg=1740000000+randomInt(1,900000);
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:tg,first_name:width===320?"Ива":"Яромир"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());
  const {snapshot,access_token}=await auth.json();actors.push({width,height:width===320?568:844,tg,init:init.toString(),id:snapshot.me.id,hut:snapshot.hut.id,headers:{Authorization:"Bearer "+access_token},errors:[],writes:[]});
 }
 const [a,b]=actors;execFileSync("python",["qa/floor174_seed.py",a.id,String(a.tg),b.id,String(b.tg)],{stdio:"pipe"});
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
  if(folder&&x.width===390){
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
  const house=await snapshot(x),s=await read(x);
  assert.equal(house.hut.season_chapter,1);assert.equal(house.hut.short_mire_174,true);
  assert.equal(s.smeltery174.eligible,true);assert.equal(s.smeltery174.briefed,false);
  await x.page.locator('button[data-resident124="elder"]').click();await panel(x,"elder").waitFor();
  await perform(x,"floor174:brief",ctl(x,"brief"));await capture(x,"01-brief");await close(panel(x,"elder"));
  await perform(x,"down",x.page.locator('[data-goal-fixture141="hatch_stand"]'));
  await room(x,"cellar_1").waitFor();await down2(x);await approach3(x);
  await perform(x,"floor174:mark",ctl(x,"mark"));await capture(x,"02-mark");
 }
 // One accepted shared payment (both retain their own personal mark).
 const q=(await read(a)).smeltery174;assert.ok(q.canUnlock&&q.quote);
 assert.ok(!(await read(b)).smeltery174.canUnlock);
 const before=await snapshot(a);
 const sums=Object.fromEntries(q.cost.map(row=>[row.code,qty(before,row.code)-row.fromOwn]));
 await confirmAction(a,"unlock","Открыть нижний проход?","Открыть");
 await ctl(a,"down3").waitFor();await ctl(b,"down3").waitFor();
 const paid=await snapshot(a);
 for(const [code,n] of Object.entries(sums))assert.equal(qty(paid,code),n);
 assert.equal((await read(b)).smeltery174.open,true);
 for(const x of actors){await down3(x);assert.equal((await read(x)).smeltery174.visited,true);await capture(x,"03-cold");}
 // Use legal free point, remote residents actually walk and display their saved skins.
 const rect=await room(a,"smeltery_3").boundingBox();
 const moved=await perform(a,"walk",{click:()=>room(a,"smeltery_3").click({position:{x:rect.width*270/540,y:rect.height*668/960}})});
 assert.ok(Math.abs(moved.position[0]-270)<5&&Math.abs(moved.position[1]-668)<5);
 for(const x of actors){
  const peer=x===a?b:a;
  await room(x,"smeltery_3").locator(".traveller:not(.neighbor) .foot-anchor").waitFor();
  await x.page.locator('[data-remote-character="'+peer.id+'"][data-remote-room="smeltery_3"]').waitFor();
  await capture(x,"04-two-players");
 }
 // One shared forge refurbishment; the second actor personally confirms free.
 for(const x of actors){
  await perform(x,"floor174:station:forge174",obj(x,"forge174"));await panel(x,"forge").waitFor();
  await perform(x,"floor174:survey",ctl(x,"survey"));
 }
 const fuelBefore=qty(await snapshot(a),"dry_branch"),peerFuel=qty(await snapshot(b),"dry_branch");
 await confirmAction(a,"restore","Восстановить горн?","Восстановить");
 assert.equal(qty(await snapshot(a),"dry_branch"),fuelBefore-1);
 await b.page.locator('[data-room174=smeltery_3][data-forge174-lit=true]').waitFor();
 await confirmAction(b,"restore","Восстановить горн?","Восстановить");
 assert.equal(qty(await snapshot(b),"dry_branch"),peerFuel);
 for(const x of actors){
  await close(panel(x,"forge"));await room(x,"smeltery_3").locator('[data-floor174-object="forge174"] .forge174-hot[data-show=true]').evaluate(img=>img.decode());
  assert.ok((await read(x)).smeltery174.fired);await capture(x,"05-hot");
 }
 // Reconnect retains both position and shared heat.
 await b.page.reload({waitUntil:"domcontentloaded"});await room(b,"smeltery_3").waitFor();
 assert.ok((await read(b)).smeltery174.fired);
 await b.page.locator('[data-remote-character="'+a.id+'"][data-remote-room="smeltery_3"]').waitFor();
 await capture(b,"06-reconnect");
 // Real new production components (two operations on actor A, one on B).
 for(const x of actors){
  await perform(x,"floor174:station:forge174",obj(x,"forge174"));await panel(x,"forge").waitFor();
  await ctl(x,"forge-book").click();await forge(x,"floor174_smelt_iron","iron_strip",1);
  if(x===a)await forge(x,"floor174_forge_spike","forged_spike",1);
  await capture(x,"07-production");await close(station(x));
  assert.equal((await read(x)).smeltery174.produced,true);
 }
 // Individual physical investigation: anvil result and independent choice.
 for(const [x,choice] of [[a,"keep"],[b,"question"]]){
  await perform(x,"floor174:station:anvil174",obj(x,"anvil174").locator(".floor174-anvil-hit"));await panel(x,"anvil").waitFor();
  await perform(x,"floor174:clue",ctl(x,"clue"));await capture(x,"08-clue");
  await perform(x,"floor174:decision:"+choice,ctl(x,choice));assert.equal((await read(x)).smeltery174.decision,choice);
  await close(panel(x,"anvil"));
 }
 // Existing book and repair station are accessible and are not parallel craft APIs.
 await perform(a,"floor174:station:anvil174",obj(a,"anvil174").locator(".floor174-anvil-hit"));await ctl(a,"anvil-book").click();
 await station(a).locator(".practice").waitFor();await capture(a,"09-anvil-book");await close(station(a));
 await perform(a,"floor174:station:grind174",obj(a,"grind174"));await station(a).waitFor();
 await capture(a,"10-grind");await close(station(a));
 // Five round trips through F3 are genuine commands, then ascent through F2/F1.
 const socketCount=a.wsOpened;
 const sample=async()=>a.page.evaluate(()=>document.getAnimations().filter(animation=>animation.playState==="running").length);
 animationCounts.push(await sample());
 for(let round=0;round<4;round++){
  await up3(a);await approach3(a);await down3(a);animationCounts.push(await sample());
 }
 await up3(a);
 assert.equal(a.wsOpened,socketCount,"floor transitions must not create new sockets");
 assert.ok(animationCounts.at(-1)<=animationCounts[0]+2,JSON.stringify(animationCounts));
 assert.equal((await read(a)).smeltery174.decision,"keep");
 await a.page.locator('[data-remote-character="'+b.id+'"]').waitFor({state:"detached"});
 await up3(b);
 for(const x of actors){
  await perform(x,"up2",x.page.locator('[data-floor172-object="up2"]'));
  await perform(x,"up",x.page.locator('[data-goal-fixture141="stairs"]'));
  await x.page.locator('button[data-resident124="elder"]').click();await panel(x,"elder").waitFor();
  await perform(x,"floor174:report",ctl(x,"report"));assert.equal((await read(x)).smeltery174.reported,true);
  await capture(x,"11-report");await close(panel(x,"elder"));
  await x.page.locator("[data-campaign171-open]").click();
  const book=x.page.getByRole("dialog",{name:"Летопись"});await book.getByText(/Дым старого горна|Старая плавильня/).first().waitFor();
  await capture(x,"12-book");await close(book);
 }
 for(const x of actors)assert.deepEqual(x.errors,[]);
 if(recording)await recording();
 console.log(JSON.stringify({pass:true,widths:[320,390],transitions:timings.length+4,mutualPresence:true,reconnect:true,productionOperations:3,personalDecisions:2,timings,animationCounts,wsBefore:socketCount,wsAfter:a.wsOpened}));
}finally{await api.dispose();for(const x of actors)await x.ctx?.close();await browser.close();}
