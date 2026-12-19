/** Signed end-to-end live API. Seed only test history (and optional separate encounter shot). */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {chromium,request} from "playwright-core";

const width=Number(process.argv[2]||390), height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHRON_094_PORT||58494);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port,bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700940000+width,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
 const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
 assert.equal(auth.status(),200,await auth.text());
 const {snapshot,access_token}=await auth.json();
 const headers={Authorization:"Bearer "+access_token};
 const seed=mode=>execFileSync("python",["qa/journey094_seed.py",snapshot.me.id,String(width),mode],{stdio:"pipe"});
 seed("home");
 const read=async pathname=>{const r=await api.get(pathname,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
 const story=()=>read("/v030/snapshot");
 const branches=async()=> (await read("/hut/snapshot")).me.inventory.filter(item=>item.template_code==="dry_branch").reduce((n,item)=>n+item.quantity,0);
 const startInventory=await branches();
 assert.equal((await story()).edge,null);

 const out=process.env.SHRON_094_PROOF, frames=width===390&&process.env.SHRON_094_FRAMES;
 if(out)mkdirSync(out,{recursive:true});
 if(frames)mkdirSync(frames,{recursive:true});
 browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:width===320?"reduce":"no-preference"});
 const page=await ctx.newPage(), requests=[], systemErrors=[], captured=[];
 page.setDefaultTimeout(15000);
 page.on("pageerror",error=>systemErrors.push(error.message));
 page.on("response",response=>{if(new URL(response.url()).origin===origin&&response.status()>=400&&(/webp(?:\?|$)/.test(response.url())||response.status()>=500))systemErrors.push(response.status()+" "+response.url());});
 page.on("request",r=>requests.push(r.url()));
 await page.route(/https?:\/\/(?!127\.0\.0\.1(:|\/)).+/,r=>r.fulfill({body:""}));
 await page.addInitScript(({data,width})=>{
   window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
   if(width===320)Object.defineProperty(navigator,"connection",{value:{saveData:true,effectiveType:"2g"}});
   window.addEventListener("DOMContentLoaded",()=>{
     const style=document.documentElement.style;
     style.setProperty("--tg-safe-area-inset-top","32px");style.setProperty("--tg-content-safe-area-inset-top","12px");style.setProperty("--tg-safe-area-inset-bottom","21px");
   });
 },{data:init.toString(),width});
 const desktop=await ctx.newCDPSession(page);
 const capture=async (name,hold=700)=>{
   if(out)await page.screenshot({path:out+"/"+width+"-"+name+".png",animations:"disabled",timeout:10000});
   if(frames)await page.waitForTimeout(hold);
 };
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 const travel=page.locator(".travel094"), map=page.getByRole("dialog",{name:"Живая карта долины"});
 const launch=page.locator(".home .map").first();
 await launch.waitFor();
 assert.equal(requests.filter(url=>url.includes("/travel081-private/")).length,0,"travel art is lazy at home");
 if(frames){
   desktop.on("Page.screencastFrame",frame=>{
     const name=String(captured.length).padStart(6,"0")+".jpg";
     writeFileSync(frames+"/"+name,Buffer.from(frame.data,"base64"));
     captured.push([name,frame.metadata.timestamp??Date.now()/1000]);
     desktop.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
   });
   await desktop.send("Page.startScreencast",{format:"jpeg",quality:75,everyNthFrame:2});
 }
 const action=id=>travel.locator(`[data-travel094-action="${id}"]`).first();
 const mapKey=travel.getByRole("button",{name:"Карта текущего пути",exact:true});
 const key=travel.getByRole("button",{name:"Снаряжение и припасы",exact:true});
 const dialogue=page.getByRole("dialog",{name:"Вернулся в схрон"});
 const bounds=async control=>{
   const box=await control.boundingBox();
   assert.ok(box&&box.height>=44&&box.y>=44&&box.y+box.height<=height-21+1,JSON.stringify(box));
 };
 const art=async locator=>{
   await locator.waitFor({state:"attached"});
   await locator.evaluate(async img=>{await img.decode();if(!img.naturalWidth)throw Error("image decode");});
 };
 const enter=async (target,tag)=>{
   await launch.click();
   await map.locator(`[data-area="${target}"]`).and(map.locator(".world093__point")).click();
   await map.locator(`[data-map-action="${tag}"]`).first().waitFor();
 };
 await capture("izba",1500);
 await enter("overgrown_edge","depart-side");
 await capture("map",2400);
 const mark=performance.now();
 await map.locator('[data-map-action="depart-side"]').first().click();
 await travel.waitFor();
 await art(page.locator(".travel081-bg"));
 const firstMs=Math.round(performance.now()-mark);
 assert.equal(await travel.getAttribute("data-travel094-mode"),"road");
 const screen=await travel.boundingBox();
 assert.deepEqual(screen,{x:0,y:0,width,height});
 assert.equal(await page.locator(".travel081-stage").getAttribute("data-animate"),width===320?"false":"true");
 await bounds(action("explore"));
 await bounds(key);
 await bounds(mapKey);
 const clear=(await travel.locator(".travel094-view").boundingBox()).height/(height-44-21);
 assert.ok(clear>=.65,"the scenic corridor occupies "+Math.round(clear*100)+"% of the safe viewport");
 await capture("road",2700);
 const begin=await story();
 const pathDialog=page.getByRole("dialog",{name:"Карта текущего пути",exact:true});
 await pathDialog.waitFor({state:"hidden"});
 await mapKey.click();
 await pathDialog.waitFor();
 await capture("route-tool",1600);
 await pathDialog.getByRole("button",{name:"Закрыть карту пути"}).click();
 await pathDialog.waitFor({state:"hidden"});
 assert.equal((await story()).revision,begin.revision,"opening the route diagram is read-only");
 await action("explore").click();
 const event=travel.locator('[data-event-id="PROP_042_EVT_OE_01"]');
 await event.waitFor();
 await art(event.locator("figure img"));
 await bounds(action("c3"));
 const title=await event.getByRole("heading").boundingBox(), paragraph=await event.locator("p").first().boundingBox(), stage=await travel.locator(".travel094-view").boundingBox();
 assert.ok(title&&paragraph&&stage&&title.y>=stage.y&&paragraph.y+paragraph.height<=stage.y+stage.height+1,"event description must be readable before making a choice: "+JSON.stringify({title,paragraph,stage}));
 assert.doesNotMatch(await travel.innerText(),/риск|Возможно поражение|до −\d+/i);
 assert.equal(await travel.locator('[data-travel094-action="c2"]').isDisabled(),(begin.edge.stock.dry_branch??0)<1);
 await capture("event",3200);
 const old=await story();
 const storyDetails=page.getByRole("dialog",{name:/^Описание:/});
 await storyDetails.waitFor({state:"hidden"});
 const note=event.getByRole("button",{name:"Прочитать описание события"});
 await bounds(note);
 await note.click();
 await storyDetails.getByText("Сруб колодца", {exact:false}).waitFor();
 await storyDetails.getByRole("button",{name:"Закрыть описание"}).click();
 assert.equal((await story()).revision,old.revision,"reading scene details is not an action");
 await page.reload({waitUntil:"domcontentloaded"});
 await event.waitFor();
 const resumed=await story();
 assert.deepEqual(resumed,old,"reload should not advance journey or redraw the choice");
 await action("c3").click();
 await page.waitForFunction(()=>document.querySelector('[data-travel094-mode="road"]'));
 const resolved=await story();
 assert.equal(resolved.edge.bag.dry_branch.qty,1);
 await travel.getByLabel("Находки на тропе").getByText("Сухой сук",{exact:true}).waitFor({state:"attached"});
 await capture("loot",1400);
 assert.equal(await branches(),startInventory);
 await key.click();
 const kit=page.getByRole("dialog",{name:"Снаряжение и припасы",exact:true});
 await kit.getByText("Походная добыча").waitFor();
 await kit.getByText("Сухой сук",{exact:true}).last().waitFor({state:"attached"});
 await capture("loot-and-kit",2400);
 await kit.getByRole("button",{name:"Закрыть снаряжение"}).click();
 await bounds(action("home"));
 await action("home").click();
 await dialogue.waitFor();
 await art(dialogue.locator("img.return-landscape"));
 const finished=await story();
 assert.equal(finished.edge,null);
 assert.equal(finished.returnSummary.journey.visited,1);
 assert.equal(finished.returnSummary.journey.hpLost,0);
 assert.equal(finished.returnSummary.journey.staminaSpent,begin.edge.energy-resolved.edge.energy);
 assert.ok(finished.returnSummary.loot.some(item=>item.code==="dry_branch"&&item.quantity===1));
 assert.equal(await branches(),startInventory+1);
 const replay=await api.post("/v030/command",{headers,data:{action:"home",revision:resolved.revision}});
 assert.equal((await replay.json()).returnSummary.revision,finished.returnSummary.revision);
 assert.equal(await branches(),startInventory+1);
 await bounds(dialogue.getByRole("button",{name:"Открыть рюкзак"}));
 await capture("return",3500);
 await dialogue.getByRole("button",{name:"Закрыть",exact:true}).click();
 await launch.waitFor();
 await capture("back-in-izba",1600);
 if(frames){
   await desktop.send("Page.stopScreencast");
   writeFileSync(frames+"/frames.json",JSON.stringify(captured));
 }
 await page.reload({waitUntil:"domcontentloaded"});
 await launch.waitFor();
 assert.equal(await dialogue.count(),0,"receipt must not replay");
 assert.equal(await branches(),startInventory+1);

 if(width===402){
   await enter("REG_045_ROTTEN_MIRE","depart-road");
   await map.locator('[data-map-action="depart-road"]').first().click();
   await travel.waitFor();
   seed("enemy");await page.reload({waitUntil:"domcontentloaded"});
   await travel.locator('[data-travel094-action="strike"]').waitFor();
   await art(travel.locator(".travel094-encounter img"));
   await bounds(action("strike"));
   await capture("encounter-checkpoint");
 }
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 assert.deepEqual(systemErrors,[]);
 console.log(width+"×"+height+": confirmed route, event, supplies, restored snapshot, exact loot receipt and rejected replay; scene corridor "+Math.round(clear*100)+"%; click→scene loaded "+firstMs+" ms");
} finally {await api.dispose();if(browser)await browser.close();}
