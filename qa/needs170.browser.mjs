/** Two independent signed sessions in a disposable game database. Native event lifecycle. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {execFileSync} from "node:child_process";
import {request,chromium} from "playwright-core";
const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT||58678),bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL), clock=process.env.SHR170_QA_CLOCK;
assert.equal(db.hostname,"127.0.0.1");assert.ok(['/shron_ui096','/shron_mire063_ridge067'].includes(db.pathname));assert.equal(db.search,"");
assert.equal(process.env.BOT_TOKEN,bot);assert.equal(process.env.APP_ENV,"development");assert.ok(clock);
// Day parity from the existing Moscow calendar (epoch 8 Dec 2026).
const day=Math.floor(Date.now()/86400000),epoch=Date.UTC(2026,11,8)/86400000;
const base=(day+((day-epoch)%2!==0?1:0))*86400+12*3600;
const setTime=stamp=>writeFileSync(clock,String(stamp));setTime(base);
const api=await request.newContext({baseURL:origin}),folder=process.env.SHRON_UI096_PROOF;
if(folder)mkdirSync(folder,{recursive:true});
let browser;
const players=[];
const ui=x=>x.page.getByRole("region",{name:"Общие потребности",exact:true});
const row=(x,code)=>ui(x).locator('[data-needs170-code="'+code+'"]');
const contribURL="/hut/needs170/contribute";
const need=async x=>{const r=await api.get("/hut/needs170",{headers:x.headers});assert.ok(r.ok(),await r.text());return (await r.json()).event;};
const snapshot=async x=>{const r=await api.get("/hut/snapshot",{headers:x.headers});assert.ok(r.ok(),await r.text());return r.json();};
const advance=async (hut,stamp)=>{setTime(stamp);const r=await api.post('/__qa/needs170/advance/'+hut);assert.ok(r.ok(),await r.text());await r.json();};
const capture=async (x,name)=>{const invalid=await x.page.locator(".needs170,.needs170-detail,.world163-material-card[open],.ui096-confirm[open]").evaluateAll(es=>es.filter(e=>e.scrollWidth>e.clientWidth+2).map(e=>[e.className,e.scrollWidth,e.clientWidth]));assert.deepEqual(invalid,[]);assert.equal(await x.page.evaluate(()=>document.documentElement.scrollWidth),x.width);if(folder){await x.page.screenshot({path:`${folder}/${x.width}-${name}.png`,animations:"disabled"});if(process.env.SHR170_RECORD==="1")await x.page.waitForTimeout(500);}};
async function open(x){await x.page.locator(".home .hut").waitFor();await x.page.locator(".home .hut").click();await ui(x).locator(".needs170-summary").click();await ui(x).locator(".needs170-detail:not([aria-busy=true])").waitFor();}
async function send(x,code,label,confirm=false){
 const count=x.writes.length;
 const response=x.page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith(contribURL));
 await row(x,code).getByRole("button",{name:label,exact:true}).click();
 if(confirm){await x.page.getByRole("dialog",{name:"Передать общине?"}).waitFor();await capture(x,"payment-confirm");await x.page.getByRole("dialog",{name:"Передать общине?"}).getByRole("button",{name:"Передать",exact:true}).click();}
 const responseValue=await response;assert.ok(responseValue.ok(),await responseValue.text());assert.equal(x.writes.length,count+1);
 await ui(x).locator(".needs170-detail:not([aria-busy=true])").waitFor();
 return responseValue.json();
}
try{
 for(const width of [320,390]){
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701700000+width,first_name:width===320?"Ива":"Яромир"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const {snapshot,access_token}=await auth.json();players.push({width,height:width===320?568:844,init:init.toString(),id:snapshot.me.id,hut:snapshot.hut.id,headers:{Authorization:"Bearer "+access_token},errors:[],writes:[]});
 }
 const [a,b]=players;assert.equal(a.hut,b.hut);execFileSync("python",["qa/needs170_seed.py",a.id,b.id,String(base)],{stdio:"inherit"});
 browser=await chromium.launch({executablePath:process.env.CHROME||"/usr/bin/chromium",args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 for(const x of players){
  x.ctx=await browser.newContext({viewport:{width:x.width,height:x.height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce",...(folder&&process.env.SHR170_RECORD==="1"?{recordVideo:{dir:folder,size:{width:x.width,height:x.height}}}:{})});
  await x.ctx.route("https://telegram.org/**",route=>route.fulfill({body:"",contentType:"application/javascript"}));
  await x.ctx.addInitScript(data=>{const mini={initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}};Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});window.addEventListener("DOMContentLoaded",()=>{document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","12px");document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","21px")});},x.init);
  x.page=await x.ctx.newPage();x.page.setDefaultTimeout(25000);x.page.on("pageerror",e=>x.errors.push(e.message));x.page.on("request",r=>{if(r.method()==="POST"&&r.url().startsWith(origin)&&r.url().endsWith(contribURL))x.writes.push(r.postDataJSON());});
  await x.page.goto(origin,{waitUntil:"domcontentloaded"});await open(x);await ui(x).getByText(/Поселение отдыхает/).waitFor();
 }
 // Both genuine sockets are connected before the test-only clock turns.
 for(const x of players){const snap=await snapshot(x);assert.equal(snap.residents.filter(r=>r.is_online).length,2);}
 await advance(a.hut,base+3601);
 for(const x of players){await ui(x).getByText("Амбар в дыму",{exact:true}).waitFor();await ui(x).getByText("Цель рассчитана на 2 активных участников.",{exact:true}).waitFor();await capture(x,"01-start");await ui(x).locator(".needs170-story summary").click();await ui(x).getByText(/Ещё вчера здесь сушили припасы/).waitFor();await capture(x,"01b-story");await ui(x).locator(".needs170-story summary").click();}
 const first=await need(a);assert.equal(first.status,"active");assert.equal(first.activeCount,2);
 const item=first.needs[0];await row(a,item.code).getByRole("button",{name:`Где добыть: ${item.name}`,exact:true}).click();await a.page.getByRole("dialog",{name:/^Материал:/}).getByText("Где добыть?",{exact:true}).waitFor();await capture(a,"02-source");await a.page.getByRole("button",{name:"Назад к общине",exact:true}).click();
 await ui(a).getByRole("button",{name:"Отслеживать материалы",exact:true}).click();await ui(a).getByRole("button",{name:"Не отслеживать",exact:true}).waitFor();
 await send(a,item.code,"Передать 1");
 await row(b,item.code).getByText(`Собрано 1/${item.target} · осталось ${item.target-1}`,{exact:true}).waitFor();await capture(b,"03-peer-progress");
 const replay=await api.post(contribURL,{headers:a.headers,data:a.writes[0]});assert.ok(replay.ok()||replay.status()===409);assert.equal((await need(b)).needs[0].collected,1);
 let result=await send(a,item.code,"Передать 1");assert.ok(result.state.event.myContribution>=2);
 await row(b,item.code).getByText(`Собрано 2/${item.target} · осталось ${item.target-2}`,{exact:true}).waitFor();
 for(const n of (await need(b)).needs){const remain=n.target-n.collected;if(remain>0)await send(b,n.code,`Передать необходимое количество: ${remain}`,remain>1);}
 await ui(a).getByText("Справились",{exact:true}).waitFor();await ui(b).getByText("Справились",{exact:true}).waitFor();for(const x of players){await ui(x).locator('[data-needs170-effect]').waitFor();await capture(x,"04-success");}
 const success=await need(a);assert.equal(success.status,"success");assert.ok(success.effect);
 await ui(a).getByRole("button",{name:"Получить благодарность",exact:true}).click();await ui(a).getByText("Благодарность получена.",{exact:true}).waitFor();assert.equal((await need(a)).reward.claimed,true);await capture(a,"05-reward");
 // Actual ordinary nap command from the legitimate bed waypoint. Confirm increased gain.
 await b.page.getByRole("dialog",{name:"Община",exact:true}).getByRole("button",{name:"Закрыть",exact:true}).click();
 await b.page.getByRole("button",{name:"Лежанка",exact:true}).click();
 const bed=b.page.getByRole("dialog",{name:"Лежанка",exact:true});await bed.waitFor();
 const before=(await snapshot(b)).me;
 const rest=b.page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/v030/command")&&r.request().postDataJSON().action==="bed_nap");
 await bed.getByRole("button",{name:"Вздремнуть",exact:true}).click();const restResponse=await rest;assert.ok(restResponse.ok(),await restResponse.text());await bed.getByRole("status").waitFor();const after=(await snapshot(b)).me;await capture(b,"05b-real-benefit");
 await bed.getByRole("button",{name:"Закрыть",exact:true}).click();await open(b);
 assert.ok(after.stamina-before.stamina>=30,`${before.stamina} -> ${after.stamina}`);
 // The existing illustrated book contains real ledger entries from both events.
 await a.page.getByRole("dialog",{name:"Община",exact:true}).getByRole("button",{name:"Летопись общины",exact:true}).click();
 await a.page.getByRole("dialog",{name:"Летопись общины",exact:true}).getByText(/Амбар укрыт/).waitFor();await capture(a,"06-chronicle");
 await a.page.getByRole("dialog",{name:"Летопись общины",exact:true}).getByRole("button",{name:"Закрыть летопись общины",exact:true}).click();await open(a);
 // Native lifecycle partial and failed: advance to next daytime then deadline.
 const next=base+3601+48*3600+10;await advance(a.hut,next);const nextNative=await need(a);assert.equal(nextNative.code,"wolves",JSON.stringify(nextNative));await ui(a).getByText("Волчьи следы у частокола",{exact:true}).waitFor();
 const second=await need(a);for(const n of second.needs){if(n.target>=2){await send(a,n.code,"Передать 1");await send(a,n.code,"Передать 1");break;}}
 const partialStamp=second.deadline+1;await advance(a.hut,partialStamp);assert.equal((await need(a)).status,"partial");await ui(a).getByText("Справились не полностью",{exact:true}).waitFor();assert.equal((await need(a)).status,"partial");await capture(a,"07-partial");
 const thirdStamp=partialStamp+48*3600+1;await advance(a.hut,thirdStamp);assert.equal((await need(a)).code,"disease");await ui(a).getByText("Кашель у очага",{exact:true}).waitFor();const third=await need(a);await advance(a.hut,third.deadline+1);assert.equal((await need(a)).status,"failed");await ui(a).getByText("Не успели",{exact:true}).waitFor();assert.equal((await need(a)).status,"failed");await capture(a,"08-failed");
 for(const x of players){assert.deepEqual(x.errors,[]);await x.ctx.close();}
 console.log(JSON.stringify({pass:true,widths:[320,390],actors:first.activeCount,event:first.title,success:success.status,partial:"partial",failure:"failed",stamina:[before.stamina,after.stamina],peerUpdate:true,chronicle:true,replay:true}));
}finally{await api.dispose();if(browser)await browser.close();}
