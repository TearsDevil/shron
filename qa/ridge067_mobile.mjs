import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_CHAPTER094_ORIGIN??"http://127.0.0.1:58077",w=Number(process.argv[2]||390),h={320:568,390:844,402:874}[w];
assert.equal(new URL(origin).hostname,"127.0.0.1");
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
const api=await request.newContext({baseURL:origin});
const initData=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700671000+w,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(bot).digest();
initData.set("hash",createHmac("sha256",secret).update([...initData].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const auth=await api.post("/auth/telegram",{data:{init_data:initData.toString()}});
assert.equal(auth.status(),200,await auth.text());
const {snapshot}=await auth.json();
const decision={320:"restore",390:"burn",402:"secret"}[w];
execFileSync("python",["qa/ridge067_seed.py",snapshot.me.id,decision],{stdio:"pipe"});
const b=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
try{
 const page=await b.newPage({viewport:{width:w,height:h},isMobile:true,hasTouch:true});
 const errors=[];page.on("pageerror",e=>errors.push(e.message));
 await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await page.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},initData.toString());
 await page.goto(origin);
 await page.getByRole("button",{name:"Борислав",exact:true}).click();
 const openedAt=performance.now();
 await page.getByRole("button",{name:"Дорога на Сухой Кряж",exact:true}).click();
 const pane=page.locator(".ridge-journey");
 await pane.waitFor();
 const wholeCard=async selector=>{
  const target=pane.locator(selector);
  await target.waitFor();
  assert.equal(await target.evaluate(el=>{
   const view=el.getBoundingClientRect(), frame=el.closest(".ridge-frame").getBoundingClientRect();
   return view.bottom<=frame.bottom+1&&view.top>=frame.top-1;
  }),true,`${w}×${h}: ${selector} must be inside the full card (outer panel may scroll)`);
 };
 const out=process.env.SHRON_RIDGE_SHOTS;
 if(out)mkdirSync(out,{recursive:true});
 const shot=async n=>{
  if(!out)return;
  await page.evaluate(()=>Promise.all(Array.from(document.images).filter(i=>i.loading!=="lazy").map(i=>i.decode().catch(()=>{}))));
  await page.screenshot({path:`${out}/${w}-${n}.png`,animations:"disabled"});
 };
 const act=async id=>{
  const response=page.waitForResponse(r=>r.url().endsWith("/v067/ridge/command")&&r.request().method()==="POST");
  await pane.locator(`[data-ridge-action=${id}]`).click();
  const r=await response;assert.equal(r.status(),200,await r.text());return r.json();
 };
 await pane.getByRole("button",{name:/Сверить список|Взять зарисовку|Запомнить интервалы/}).waitFor();await wholeCard(".ridge-map");
 console.log(w, "signed first interactive Ridge view (local CI, not iPhone)", Math.round(performance.now()-openedAt), "ms");
 await shot("briefing");
 await act("talk");await act("read_signal_track");const left=await act("depart");
 await pane.locator(".ridge-weather").waitFor();await wholeCard(".ridge-map");
 if(left.vitals){
  const meter=pane.locator(".story094-vitals").getByRole("progressbar",{name:"Здоровье"});
  assert.equal(Number(await meter.getAttribute("value")),left.vitals.hp);
  assert.equal(left.encounter,null);
 }
 await shot("ascent");
 const encounter=decision==="restore"?await act("ridge_high"):
  await act("ridge_low").then(()=>act("ridge_low"));
 if(left.vitals){
  const kind={slope_wolf:"wolf",bell_raven:"raven",boundary_guard:"foe",frost_wanderer:"foe",lost_watchman:"foe"}[encounter.encounter?.id];
  assert.ok(kind&&encounter.choices.some(c=>c.id==="face"));
  await pane.getByRole("heading",{name:encounter.encounter.name,exact:true}).waitFor();
  await pane.locator(".ridge-art .ridge-sprite-"+kind).evaluate(i=>i.decode());
  await shot("encounter");
 }
 await act("avoid");await act("check_marks");await act("avoid");await act("trace_tracks");await act("avoid");await act("read_ledger");await act("avoid");await act("inspect_tower");
 await act("prepare_boss");
 const combat=await pane.getAttribute("data-combat"); assert.equal(combat,"true");
 await pane.getByText("Глухой Звонарь",{exact:true}).waitFor();await wholeCard(".ridge-intent");await shot("boss");
 const state=page.waitForResponse(r=>r.url().endsWith("/v067/ridge")&&r.ok());
 await page.reload({waitUntil:"domcontentloaded"});
 assert.equal((await (await state).json()).step,"battle");
 await pane.locator("[data-ridge-action=retreat]").waitFor();
 await act("retreat");await act("home");
 await pane.getByText("Передышка в избе",{exact:true}).waitFor();await shot("returned");
 assert(await pane.evaluate(e=>e.scrollWidth<=e.clientWidth));
 assert.deepEqual(errors,[]);
 console.log(w,decision,"signed Ridge entry, path selection, evidence, combat reconnect, safe return");
}finally{await b.close();await api.dispose();}
