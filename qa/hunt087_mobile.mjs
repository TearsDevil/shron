import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync,spawn} from "node:child_process";
import {mkdirSync} from "node:fs";
import {once} from "node:events";
import {setTimeout as delay} from "node:timers/promises";
import {chromium,request} from "playwright-core";

const restarting=process.argv[3]==="--restart-drain";
const port=restarting?58090:58087, origin="http://127.0.0.1:"+port, w=Number(process.argv[2]||390);
const h={320:568,390:844,402:874}[w];
const pg=new URL(process.env.DATABASE_URL);
assert.equal(pg.hostname,"127.0.0.1");
assert.equal(pg.pathname,"/shron_mire063_ridge067");
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
const region=w===390?"ridge":"mire";
const enemy={320:"bog_wraith",390:"slope_wolf",402:"mavka"}[w];
const path="/v087/hunt";
const trophyCode={320:"hunt_trophy_marsh_light",390:"hunt_trophy_wolf_pelt",402:"hunt_trophy_mavka_wreath"}[w];
let localServer, api, b, stopCapture;
const stopLocal=async()=>{
 if(!localServer||localServer.exitCode!==null||localServer.signalCode!==null)return;
 const child=localServer;
 const ended=once(child,"exit");
 child.kill("SIGTERM");
 const watchdog=setTimeout(()=>child.kill("SIGKILL"),8000);
 try{await ended;}finally{clearTimeout(watchdog);}
};
const startLocal=async accepting=>{
 assert.ok(restarting);
 localServer=spawn("python",["-m","uvicorn","hunt088_app:app","--host","127.0.0.1","--port",String(port)],
  {env:{...process.env,HUNT087_ACCEPT_NEW:String(accepting)},stdio:["ignore","ignore","inherit"]});
 for(let i=0;i<80;i++){
  if(localServer.exitCode!==null||localServer.signalCode!==null)break;
  try{
   const ready=await fetch(origin+"/ready",{signal:AbortSignal.timeout(1000)});
   if(ready.ok){
    const status=await fetch(origin+"/health",{signal:AbortSignal.timeout(1000)});
    if(status.ok&&(await status.json()).hunt087_accept_new===accepting)return;
   }
  }catch{}
  await delay(250);
 }
 throw Error("Isolated hunt process did not become ready in requested admission mode");
};
try{
if(restarting)await startLocal(true);
api=await request.newContext({baseURL:origin});
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700870000+w,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
assert.equal(auth.status(),200,await auth.text());
const {snapshot,access_token}=await auth.json();
const headers={Authorization:"Bearer "+access_token};
const read=async p=>{const r=await api.get(p,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
const order=async body=>api.post(path+"/command",{headers,data:body});
execFileSync("python",["qa/hunt087_seed.py",snapshot.me.id,String(w)],{stdio:"pipe"});
const initial=await read(path);
assert.equal(initial.acceptingNew,true);
assert.equal(initial.dailyCap,10);
assert.equal(initial.remaining,10);
const inventory=async()=>Object.fromEntries((await read("/hut/snapshot")).me.inventory.reduce((m,i)=>m.set(i.template_code,(m.get(i.template_code)||0)+i.quantity),new Map()));
const openingBag=await inventory();
assert.equal((await api.get(path)).status(),401);

b=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
 const page=await b.newPage({viewport:{width:w,height:h},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const where=process.env.SHRON_087_PROOF, frames=process.env.SHRON_087_RECORD;
 if(where)mkdirSync(where,{recursive:true});
 if(frames){
  mkdirSync(frames,{recursive:true});
  let timer,i=0,busy=Promise.resolve();
  timer=setInterval(()=>{
   if(timer.busy)return;timer.busy=true;
   busy=page.screenshot({path:frames+"/"+String(i++).padStart(4,"0")+".jpg",type:"jpeg",quality:78,timeout:4000})
    .catch(()=>{}).finally(()=>{timer.busy=false;});
  },125);
  stopCapture=async()=>{clearInterval(timer);await busy;};
 }
 const errors=[];page.on("pageerror",e=>errors.push(e.message));
 await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await page.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},init.toString());
 const shot=async n=>{if(where)await page.screenshot({path:where+"/"+w+"-"+n+".png",animations:"disabled"});if(frames)await page.waitForTimeout(900);};
 const scene=page.locator("[data-hunt087]");
 const phase=stage=>page.locator(`[data-hunt087=${stage}]`);
 const action=id=>scene.locator(`[data-hunt-action="${id}"]`).first();
 const act=async id=>{
  const [response]=await Promise.all([
   page.waitForResponse(r=>r.url().endsWith(path+"/command")&&r.request().method()==="POST"&&r.request().postDataJSON().action===id),
   action(id).click()
  ]);
  assert.equal(response.status(),200,await response.text());
  return response.json();
 };
 await page.goto(origin);
 await page.locator(".home .map").click();
 const map=page.getByRole("dialog",{name:"Живая карта долины"});
 await map.getByRole("button",{name:region==="ridge"?/Сухой Кряж/:/Гнилая Топь|Болотные земли/}).click();
 await map.locator(`[data-hunt-region=${region}]`).click();
 await phase("idle").waitFor();
 await scene.getByText("Охот сегодня осталось: 10 из 10", {exact:true}).waitFor();
 await scene.locator(`[data-hunt-enemy="${enemy}"]`).click();
 assert.match(await scene.locator("[data-hunt-equipped=MAIN_HAND]").innerText(),/Копьё межи/);
 await scene.getByRole("button",{name:/^Взять: .*повязка/i}).first().click();
 await shot("01-prep");
 let state=await act("start");assert.ok(state.revision>initial.revision);
 await phase("tracks").waitFor();
 assert.equal(await scene.locator("[data-hunt-action=cautious],[data-hunt-action=quick],[data-hunt-action=ambush],[data-hunt-action=abort]").count(),4);
 await shot("02-tracks");
 state=await act(w===402?"ambush":"cautious");
 await phase("active").waitFor();
 const revision=state.revision;
 if(restarting){
  await stopLocal();
  await startLocal(false);
 }
 await page.reload();
 await phase("active").waitFor();
 const resumed=await read(path);
 assert.equal(resumed.revision,revision);
 assert.equal(resumed.acceptingNew,!restarting);
 if(region==="ridge")assert.ok(await scene.locator("[data-player-087] img").evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
 const arena=await scene.locator(".hunt087-theater").boundingBox(), buttons=await scene.locator(".hunt088-combat-action").first().boundingBox();
 assert.ok(arena.height>=h*.31&&arena.width>=w-24,JSON.stringify(arena));
 assert.ok(buttons.height>=44,JSON.stringify(buttons));
 assert.ok(await scene.locator("progress").count()>=3);
 await shot("03-resume");
 let previous, id, turns=0;
 while(state.status==="active"){
  assert.ok(turns++<30,"The actual hunt did not reach a terminal state");
  id=undefined;
  const battle=(await read(path)).combat;
  const type=battle?.enemy?.intent?.id;
  const opening=battle?.opening||battle?.enemy?.opening;
  const special={bog_wraith:["heavy","dodge"],mavka:["heavy","guard"],slope_wolf:["pounce","dodge"]}[enemy];
  const defenses={pounce:"cover",circle:"flank",screech:"cover",dive:"guard",brace:"flank",thrust:"guard",freeze:"cover",feint:"flank"};
  const options=opening||type==="rest"||(type==="brace"&&region==="mire")?["heavy","attack","guard"]:
    type===special[0]?[special[1],"guard"]:region==="ridge"?[defenses[type],"guard","attack"]:["guard","attack"];
  for(const a of options){
   if(!a)continue;
   const b=action(a);
   if(await b.count()&&await b.isEnabled()&&await b.isVisible()){id=a;break;}
  }
  assert.ok(id,"No actual combat action was enabled");
  previous=await read(path);state=await act(id);
  if(turns===1&&state.status==="active")await shot("03b-first-reaction");
 }
 await phase("victory").waitFor();
 const rare=scene.locator(`[data-hunt-rare-trophy="${trophyCode}"]`);
 const rewardArt=rare.locator(".hunt088-trophy-mark img");
 const privateArt=w!==320&&process.env.SHRON_088_PRIVATE==="1";
 await rewardArt.scrollIntoViewIfNeeded();
 assert.ok(await rewardArt.evaluate(async e=>{await e.decode();return e.naturalWidth>0}));
 assert.equal((await rewardArt.getAttribute("src"))?.replace(/^\/assets\/by-content\/[0-9a-f]{24}/,""),privateArt?`/assets/hunt088-private/${trophyCode}.webp`:"/assets/055/crest.png");
 await shot("04-victory");
 assert.equal((await read(path)).trophyProgress.owned,1);
 await page.reload();await phase("victory").waitFor();
 await rare.waitFor();
 assert.ok(state.receipt?.loot?.some(i=>i.quantity>0),"There must be a factual server receipt");
 assert.ok(state.receipt.loot.every(i=>!["mire_gatekeeper_sign","ridge_cracked_clapper"].includes(i.code)));
 const paid=await inventory();
 const replay=await order({action:id,revision:previous.revision});
 assert.equal(replay.status(),200,await replay.text());assert.equal((await replay.json()).revision,state.revision);
 assert.deepEqual(await inventory(),paid);
 const book=(await read("/v084/bestiary")).entries.find(e=>e.id===enemy);
 assert.equal(book.hunt.encounters,1); assert.equal(book.hunt.wins,1); assert.equal(book.hunt.milestone,1);
 assert.equal(book.wins,0);
 assert.equal(book.huntTrophy.code,trophyCode);
 assert.equal(book.huntTrophy.owned,1);
 assert.equal(book.huntTrophy.misses,0);
 const link=scene.getByRole("button",{name:"Открыть бестиарий"});
 await link.click();
 const opened=page.getByRole("dialog",{name:"Бестиарий"});
 await opened.getByRole("heading",{name:book.title,exact:true}).waitFor();
 await opened.getByRole("region",{name:"Прогресс охоты"}).waitFor();
 const entry=opened.locator("[data-hunt-trophy=owned]");
 await entry.scrollIntoViewIfNeeded();
 assert.ok((await entry.innerText()).includes(book.huntTrophy.name));
 await shot("05-bestiary");
 await opened.getByRole("button",{name:"Закрыть бестиарий"}).click();
 for(const row of state.receipt.loot) assert.equal(paid[row.code],(openingBag[row.code]??0)+row.quantity);
 assert.equal(state.remaining,initial.remaining-1);
 await act("dismiss");
 await page.locator(".home .map").waitFor();
 await shot("06-home");
 if(restarting){
  const idle=await read(path);
  const refused=await order({action:"start",revision:idle.revision,enemyId:enemy});
  assert.equal(refused.status(),409);
  assert.equal((await read(path)).remaining,9);
  await page.locator(".home .map").click();
  await map.getByRole("button",{name:/Сухой Кряж/}).click();
  await map.locator("[data-hunt-region=ridge]").click();
  await phase("idle").waitFor();
  assert.ok(await action("start").isDisabled());
  assert.equal(await scene.getByRole("status").innerText(),idle.blocked);
  await scene.getByRole("button",{name:"Закрыть охоту"}).click();
  await page.locator(".home .map").waitFor();
 }
 await page.getByRole("button",{name:"Сумка",exact:true}).click();
 const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
 const item=bag.getByRole("button",{name:book.huntTrophy.name+" ×1"});
 await item.scrollIntoViewIfNeeded();
 assert.equal(await item.getAttribute("data-trophy"),"true");
 await shot("07-bag");
 await bag.getByRole("button",{name:"Закрыть",exact:true}).click();
 await page.locator(".fixture.chest").click();
 const chest=page.getByRole("navigation",{name:"Общий ларь"});
 await chest.getByRole("button",{name:"Рюкзак"}).click();
 const collection=page.getByRole("region",{name:"Личная коллекция"});
 await collection.scrollIntoViewIfNeeded();
 assert.ok((await collection.innerText()).includes(book.huntTrophy.name));
 assert.equal(await collection.getByRole("button").count(),0);
 await shot("08-chest");
 assert.deepEqual(errors,[]);
 console.log(w,h,region,enemy,turns,"map, prep, tracks, real battle, resume, receipt, replay, bestiary, return",restarting?"process restart to drain, new start denied":"normal admission");
}finally{await stopCapture?.();await b?.close();await api?.dispose();await stopLocal();}
