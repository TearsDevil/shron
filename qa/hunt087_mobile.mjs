import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {chromium,request} from "playwright-core";

const origin="http://127.0.0.1:58087", w=Number(process.argv[2]||390);
const h={320:568,390:844,402:874}[w];
const pg=new URL(process.env.DATABASE_URL);
assert.equal(pg.hostname,"127.0.0.1");
assert.equal(pg.pathname,"/shron_mire063_ridge067");
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
const region=w===390?"ridge":"mire";
const enemy={320:"bog_wraith",390:"slope_wolf",402:"mavka"}[w];
const path="/v087/hunt";
const api=await request.newContext({baseURL:origin});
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
const inventory=async()=>Object.fromEntries((await read("/hut/snapshot")).me.inventory.reduce((m,i)=>m.set(i.template_code,(m.get(i.template_code)||0)+i.quantity),new Map()));
const openingBag=await inventory();
assert.equal((await api.get(path)).status(),401);

const b=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
let stopCapture;
try{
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
 await page.reload();
 await phase("active").waitFor();
 assert.equal((await read(path)).revision,revision);
 if(region==="ridge")assert.ok(await scene.locator("[data-player-087] img").evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
 await shot("03-resume");
 let previous, id, turns=0;
 while(state.status==="active"){
  assert.ok(turns++<24,"The actual hunt did not reach a terminal state");
  const tactics=["heavy","attack","guard","cover","dodge","flank","strike"];
  id=undefined;
  const battle=(await read(path)).combat;
  const type=battle?.enemy?.intent?.id;
  const player=battle?.player??{};
  const suggested={brace:"flank",pounce:"cover",freeze:"cover",dive:"guard",thrust:"guard",feint:"flank",screech:"cover",heavy:"dodge"}[type];
  const options=Array.from(new Set([turns%3===0?suggested:undefined,(player.stamina??10)>=10?"heavy":"attack",...tactics].filter(Boolean)));
  for(const a of options){
   const b=action(a);
   if(await b.count()&&await b.isEnabled()&&await b.isVisible()){id=a;break;}
  }
  assert.ok(id,"No actual combat action was enabled");
  previous=await read(path);state=await act(id);
 }
 await phase("victory").waitFor();
 await shot("04-victory");
 assert.ok(state.receipt?.loot?.some(i=>i.quantity>0),"There must be a factual server receipt");
 assert.ok(state.receipt.loot.every(i=>!["mire_gatekeeper_sign","ridge_cracked_clapper"].includes(i.code)));
 const paid=await inventory();
 const replay=await order({action:id,revision:previous.revision});
 assert.equal(replay.status(),200,await replay.text());assert.equal((await replay.json()).revision,state.revision);
 assert.deepEqual(await inventory(),paid);
 const book=(await read("/v084/bestiary")).entries.find(e=>e.id===enemy);
 assert.equal(book.hunt.encounters,1); assert.equal(book.hunt.wins,1); assert.equal(book.hunt.milestone,1);
 assert.equal(book.wins,0);
 const link=scene.getByRole("button",{name:"Открыть бестиарий"});
 await link.click();
 const opened=page.getByRole("dialog",{name:"Бестиарий"});
 await opened.getByRole("heading",{name:book.title,exact:true}).waitFor();
 await opened.getByRole("region",{name:"Прогресс охоты"}).waitFor();
 await shot("05-bestiary");
 await opened.getByRole("button",{name:"Закрыть бестиарий"}).click();
 for(const row of state.receipt.loot) assert.equal(paid[row.code],(openingBag[row.code]??0)+row.quantity);
 assert.equal(state.remaining,initial.remaining-1);
 await act("dismiss");
 await page.locator(".home .map").waitFor();
 await shot("06-home");
 assert.deepEqual(errors,[]);
 console.log(w,h,region,enemy,turns,"map, prep, tracks, real battle, resume, receipt, replay, bestiary, return");
}finally{await stopCapture?.();await b.close();await api.dispose();}
