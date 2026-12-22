/** Signed end-to-end live API. Seed only test history (and optional separate encounter shot). */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {chromium,request} from "playwright-core";

const width=Number(process.argv[2]||390), height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHRON_163_PORT||58494);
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
 const seed=mode=>execFileSync("python",["qa/map163_seed.py",snapshot.me.id,String(width),mode],{stdio:"pipe"});
 seed("home");
 const read=async pathname=>{const r=await api.get(pathname,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
 const story=()=>read("/v030/snapshot");
 const branches=async()=> (await read("/hut/snapshot")).me.inventory.filter(item=>item.template_code==="dry_branch").reduce((n,item)=>n+item.quantity,0);
 const startInventory=await branches();
 assert.equal((await story()).edge,null);

 const out=process.env.SHRON_163_PROOF, frames=width===390&&process.env.SHRON_094_FRAMES;
 if(out)mkdirSync(out,{recursive:true});
 if(frames)mkdirSync(frames,{recursive:true});
 browser=await chromium.launch({executablePath:process.env.CHROME||await (await import("@sparticuz/chromium")).default.executablePath(),args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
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

 const shot=async n=>{if(out) await page.screenshot({path:out+"/"+width+"-"+n+".png",animations:"disabled",timeout:10000});};
 const checkLayout=async loc=>{const b=await loc.boundingBox();assert.ok(b&&b.x>=-1&&b.x+b.width<=width+1,JSON.stringify(b));assert.ok(await loc.evaluate(e=>e.scrollWidth<=e.clientWidth+2),"horizontal overflow: "+await loc.getAttribute("class"));};
 const getSnapshot=()=>read("/hut/snapshot");
 const mutations=[];
 page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).origin===origin)mutations.push(r.url())});
 const same=async (before,n)=>{const after=await story(); assert.equal(after.revision,before.revision); assert.deepEqual(after.edge,before.edge); assert.equal(after.sparks153?.sparks,before.sparks153?.sparks);assert.equal(mutations.length,n,"read-only visit issued a server mutation");};
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 await page.locator(".home .map").first().click();
 const map=page.getByRole("dialog",{name:"Живая карта долины"});
 await map.locator('[data-area="overgrown_edge"].world093__point').click();
 const location=map.locator('[data-area-sheet="overgrown_edge"]');
 await location.waitFor();
 if(process.env.SHRON_163_PRODUCTION_ART)await map.locator('.world079__map[data-render="private-art"]').waitFor({timeout:20000});
 const before=await story(),n=mutations.length, inventory=(await getSnapshot()).me.inventory;
 const icons=location.locator("[data-map-resource163]");
 const iconCount=await icons.count(); assert.ok(iconCount>0,"visible possible find icons");
 const proofs=[];
 for(let i=0;i<iconCount;i++){
   const icon=icons.nth(i),code=await icon.getAttribute("data-map-resource163");
   await icon.scrollIntoViewIfNeeded();
   const b=await icon.boundingBox();assert.ok(b&&b.height>=44&&b.width>=44,JSON.stringify(b));
   await icon.click();
   const card=page.locator("[data-map-resource-card163]");
   await card.waitFor();
   assert.equal(await card.getAttribute("data-map-resource-card163"),code);
   const qty=inventory.filter(x=>x.template_code===code&&!x.equipped_slot).reduce((a,b)=>a+b.quantity,0);
   assert.equal(Number(await card.locator("[data-map-resource-amount163]").innerText()),qty);
   assert.ok((await card.locator("[data-map-resource-rarity163]").innerText()).length>4);
   await card.getByRole("heading",{name:"Где пригодится"}).waitFor();
   await card.getByText("Листаем книгу рецептов…").waitFor({state:"hidden"});
   await checkLayout(card);
   if(code==="dry_branch"){assert.equal(qty,3);assert.match(await card.locator("[data-map-resource-rarity163]").innerText(),/обычн/i);assert.ok(await card.locator(".world163-material-use li").count()>0,"known recipe examples for owned material");await shot("material");}
   proofs.push({code,qty});
   await card.getByRole("button",{name:"Закрыть сведения о материале"}).click();
   await card.waitFor({state:"hidden"});
   await location.waitFor();
 }
 await same(before,n);
 await shot("main-map");
 await map.locator('[data-map-action="depart-side"]').first().click();
 const travel=page.locator(".travel094");
 await travel.waitFor();
 const mapKey=travel.getByRole("button",{name:"Карта текущего пути",exact:true});
 const pathDialog=page.getByRole("dialog",{name:"Карта текущего пути",exact:true});
 const checkMap=async (tag,visited)=>{
   const start=await story(),count=mutations.length;
   await mapKey.click();
   await pathDialog.waitFor();
   if(process.env.SHRON_163_PRODUCTION_ART)await pathDialog.locator('.world079__map[data-render="private-art"]').waitFor({timeout:20000});
   assert.equal(await pathDialog.getAttribute("data-world-readonly163"),"true");
   assert.equal(await pathDialog.locator("[data-current163]").count(),1);
   await pathDialog.locator("[data-journey-location163]").waitFor();
   const sheet=pathDialog.locator("[data-area-sheet]");
   await checkLayout(sheet);
   assert.equal(await pathDialog.locator("[data-map-action]").count(),0);
   const known=pathDialog.locator("[data-journey-visited163]");
   assert.equal(await known.count(),visited);
   if(!visited)await pathDialog.getByText("Путь только начался",{exact:false}).waitFor();
   else {
     const notes=await known.allTextContents();
     assert.ok(notes.some(s=>s.trim().length>4));
   }
   await shot(tag);
   await pathDialog.getByRole("button",{name:"Закрыть карту пути"}).click();
   await pathDialog.waitFor({state:"hidden"});
   await travel.waitFor();
   assert.ok(await mapKey.evaluate(e=>document.activeElement===e),"closing returns focus to travel map control");
   await same(start,count);
 };
 await checkMap("journey-zero",0);
 await travel.locator('[data-travel094-action="explore"]').first().click();
 const e=travel.locator('[data-event-id="PROP_042_EVT_OE_01"]'); await e.waitFor();
 await travel.locator('[data-travel094-action="c3"]').first().click();
 await page.waitForFunction(()=>document.querySelector('[data-travel094-mode="road"]'));
 const mid=await story();
 assert.ok(mid.edge.visited.length>0,JSON.stringify(mid.edge));
 await checkMap("journey-mid",mid.edge.visited.length);
 await checkMap("journey-repeat",mid.edge.visited.length);
 assert.deepEqual(systemErrors,[]);
 console.log(JSON.stringify({width,icons:proofs,visited:mid.edge.visited,shots:out,systemErrors}));
} finally {await browser?.close();await api.dispose();}
