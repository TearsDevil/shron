import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {chromium,request} from "playwright-core";

const origin="http://127.0.0.1:58084", w=Number(process.argv[2]||390), h={320:568,390:844,402:874}[w];
const pg=new URL(process.env.DATABASE_URL);
assert.equal(pg.hostname,"127.0.0.1");
assert.equal(pg.pathname,"/shron_mire063_ridge067");
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
const api=await request.newContext({baseURL:origin});
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700840000+w,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
assert.equal(auth.status(),200,await auth.text());
const {snapshot,access_token}=await auth.json();
execFileSync("python",["qa/ridge067_seed.py",snapshot.me.id,"restore"],{stdio:"pipe"});
const headers={Authorization:"Bearer "+access_token};
const read=async p=>{const r=await api.get(p,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
const order=async (action,rev)=>{const r=await api.post("/v067/ridge/command",{headers,data:{action,revision:rev}});assert.equal(r.status(),200,await r.text());return r.json();};
const heroBook=()=>read("/v084/bestiary");
const options={executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]};
const b=await chromium.launch(options);
let capture;
try{
 const page=await b.newPage({viewport:{width:w,height:h},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 const where=process.env.SHRON_084_PROOF, privacy=process.env.SHRON_084_PRIVATE==="1";
 if(where)mkdirSync(where,{recursive:true});
 const errors=[], requested=[]; page.on("pageerror",e=>errors.push(e.message));
 page.on("request",r=>requested.push(r.url()));
 await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await page.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},init.toString());
 const frames=process.env.SHRON_084_RECORD;
 if(frames){
  mkdirSync(frames,{recursive:true});
  let timer, i=0, busy=Promise.resolve();
  timer=setInterval(()=>{
   if(timer.busy)return; timer.busy=true;
   busy=page.screenshot({path:frames+"/"+String(i++).padStart(4,"0")+".jpg",type:"jpeg",quality:78,timeout:4000})
      .catch(()=>{}).finally(()=>{timer.busy=false;});
  },140);
  capture=async()=>{clearInterval(timer);await busy;};
 }
 const pause=()=>frames?page.waitForTimeout(1400):Promise.resolve();
 const shot=async n=>{if(where)await page.screenshot({path:where+"/"+w+"-"+n+".png",animations:"disabled"});await pause();};
 const snap=page.locator(".b084-entry");
 const chronicle=page.getByRole("dialog",{name:"Летопись"});
 const dialog=page.getByRole("dialog",{name:"Бестиарий"});
 const nav=page.locator(".b084-pages");
 const openBook=async ()=>{
  await page.getByRole("button",{name:"Летопись",exact:true}).click();
  await chronicle.getByRole("button",{name:"Бестиарий",exact:true}).click();
  await snap.waitFor();
  const view=await dialog.boundingBox();
  assert.ok(view && Math.abs(view.x)<=1 && Math.abs(view.y)<=1 && Math.abs(view.width-w)<=1 && Math.abs(view.height-h)<=1,JSON.stringify(view));
 };
 const decode=async locator=>assert.ok(await locator.evaluate(async img=>{await img.decode();return img.complete && img.naturalWidth>0 && img.naturalHeight>0;}));
 const closeBook=()=>dialog.getByRole("button",{name:"Закрыть бестиарий",exact:true}).click();
 assert.equal((await api.get("/v084/bestiary")).status(),401);
 assert.equal((await api.post("/v084/bestiary",{headers,data:{}})).status(),405);
 assert.ok((await heroBook()).entries.every(row=>!row.known));
 await page.goto(origin);
 await page.getByRole("button",{name:"Летопись",exact:true}).waitFor();
 assert.equal(requested.some(u=>/bestiary084-private|\/v084\/bestiary/.test(u)),false);
 await openBook();
 assert.equal(await snap.getAttribute("data-known"),"false");
 await snap.getByRole("heading",{name:"Неизвестный обитатель",exact:true}).waitFor();
 assert.equal(await snap.locator(".b084-portrait,.b097-habitat,.b097-annotation,.b084-trophy").count(),0);
 assert.equal(await page.locator(".b084-book").getAttribute("data-art"),privacy?"private":"public");
 await shot("01-closed-page");
 if(privacy) {
  await decode(snap.locator(".b084-private-shape[src$=\"/05_bestiary_unknown_silhouette.webp\"]"));
  assert.match((await api.get("/assets/bestiary084-private/05_bestiary_unknown_silhouette.webp")).headers()["content-type"],/image\/webp/);
 }
 assert.equal(requested.some(u=>/encounter_.*\.webp/.test(u)),false);
 await nav.getByRole("button",{name:"Следующая страница"}).click(); await pause();
 assert.match(await nav.locator("output").innerText(),/^2\s*\//);
 const cdp=await page.context().newCDPSession(page);
 const box=await snap.boundingBox(); assert.ok(box);
 const y=Math.floor(box.y+Math.min(65,box.height/2)),from=Math.floor(box.x+box.width*.82),to=Math.floor(box.x+box.width*.24);
 await cdp.send("Input.dispatchTouchEvent",{type:"touchStart",touchPoints:[{x:from,y}]});
 for(let i=1;i<=5;i++)await cdp.send("Input.dispatchTouchEvent",{type:"touchMove",touchPoints:[{x:Math.floor(from+(to-from)*i/5),y}]});
 await cdp.send("Input.dispatchTouchEvent",{type:"touchEnd",touchPoints:[]});
 assert.match(await nav.locator("output").innerText(),/^3\s*\//);
 await pause(); await dialog.getByRole("button",{name:"Вернуться в летопись",exact:true}).click();
 await chronicle.waitFor();
 await chronicle.getByRole("button",{name:"Закрыть",exact:true}).click();
 await page.reload(); await openBook();
 assert.match(await nav.locator("output").innerText(),/^3\s*\//);
 await closeBook();
 let ridge=await read("/v067/ridge");
 for(const id of ["talk","read_signal_track","depart","ridge_high","face"]){
  if(id==="face" && ridge.step==="ascent")ridge=await order("ridge_high",ridge.revision);
  ridge=await order(id,ridge.revision);
 }
 assert.equal(ridge.step,"battle");
 const foe=ridge.battle.enemy.id;
 const watched=(await heroBook()).entries.find(row=>row.id===foe);
 assert.equal(watched.encounters,1); assert.equal(watched.wins,0); assert.ok(!watched.lore);
 const resumed=await read("/v067/ridge");
 assert.equal(resumed.revision,ridge.revision);
 assert.equal(resumed.battle.enemy.id,foe);
 assert.equal((await heroBook()).entries.find(row=>row.id===foe).encounters,1);
 let turns=0;
 while(ridge.step==="battle" && turns++<12){
  const a=ridge.battle.player.stamina>=10?"heavy":"attack";
  if(ridge.battle.player.stamina<3)ridge=await order("cover",ridge.revision);
  else ridge=await order(a,ridge.revision);
 }
 assert.ok(turns<=12);
 const win=(await heroBook()).entries.find(row=>row.id===foe);
 assert.equal(win.encounters,1); assert.equal(win.wins,1);
 assert.ok(win.lore && win.guide && win.studied);
 assert.equal(win.guideAt,1); assert.equal(win.studyAt,1);
 const replay=await order("attack",ridge.revision-1);
 assert.equal(replay.applied,false);
 assert.equal((await heroBook()).entries.find(row=>row.id===foe).wins,1);
 // Server-driven test fight above, not a natural playthrough. Reopen live rendered outcome and follow its entry.
 await page.reload();
 const winPanel=page.locator("[data-outcome084=victory]").first();
 // Active trips normally auto-resume, but support the ordinary Borislav entry too.
 if(!await winPanel.waitFor({timeout:3800}).then(()=>true,()=>false)){
  await page.getByRole("button",{name:"Борислав",exact:true}).click();
  await page.getByRole("button",{name:"Дорога на Сухой Кряж",exact:true}).click();
 }
 await winPanel.waitFor({timeout:8000});
 if(privacy)await decode(winPanel.locator('img[src$="/outcome084-private/outcome_victory_ridge.webp"]'));
 await shot("02-fight-result");
 await winPanel.getByRole("button",{name:/бестиари/i}).click();
 await snap.getByRole("heading",{name:win.title,exact:true}).waitFor();
 assert.match(await snap.innerText(),/Встречи: 1 · Победы: 1/);
 assert.match(await snap.innerText(),/Изучен/);
 assert.equal(await snap.locator(".b097-habitat").innerText(),foe==="deaf_bellringer"?"⌖ Места обитания: Колокольня на Сухом Кряже":"⌖ Места обитания: Сухой Кряж");
 assert.equal(await snap.getByRole("region",{name:"История и повадки"}).locator("p").innerText(),win.lore);
 assert.equal(await snap.getByRole("region",{name:"Открытые сведения"}).locator("p").innerText(),win.guide);
 assert.equal(await snap.locator(".b084-trophy,.b084-sketch").count(),0);
 assert.ok(await nav.getByRole("button",{name:"Следующая страница"}).isVisible());
 if(privacy){
  assert.equal(foe,"slope_wolf","High Ridge checkpoint expected the wolf");
  await decode(snap.locator('.b084-portrait[src$="/bestiary084-private/encounter_ridge_foe_wolf.webp"]'));
  await decode(snap.locator('.b084-wax-art[src$="/bestiary084-private/06_bestiary_studied_wax_seal.webp"]'));
 }
 await shot("03-known-page");
 const close=dialog.getByRole("button",{name:"Закрыть бестиарий",exact:true});
 const touch=[await close.boundingBox(),await nav.getByRole("button",{name:"Следующая страница"}).boundingBox()];
 for(const rect of touch)assert.ok(rect&&rect.x>=-1&&rect.x+rect.width<=w+1&&rect.y>=-1&&rect.y+rect.height<=h+1&&rect.height>=41,JSON.stringify(rect));
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
 assert.deepEqual(errors,[]);
 console.log(w,h,privacy?"closed art":"stock build","unknown, swipe, reopen, true Ridge win, replay, outcome link, known page");
}finally{await capture?.();await b.close();await api.dispose();}
