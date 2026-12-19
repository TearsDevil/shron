import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_CHAPTER094_ORIGIN??"http://127.0.0.1:58077";
const base=new URL(origin),db=new URL(process.env.DATABASE_URL);
assert.equal(base.hostname,"127.0.0.1");
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
const api=await request.newContext({baseURL:base.href});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
const out=process.env.SHRON_MIRE094_SHOTS;
if(out)mkdirSync(out,{recursive:true});
try{
 for(const [w,h] of [[320,568],[390,844],[402,874]]){
  const initData=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700949300+w,first_name:"Ива"})});
  const secret=createHmac("sha256","WebAppData").update(bot).digest();
  initData.set("hash",createHmac("sha256",secret).update([...initData].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:initData.toString()}});
  assert.equal(auth.status(),200,await auth.text());
  const {snapshot,access_token}=await auth.json();
  execFileSync("python",["qa/ridge067_seed.py",snapshot.me.id,"restore","mire"],{stdio:"pipe"});
  const page=await browser.newPage({viewport:{width:w,height:h},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  page.setDefaultTimeout(16000);
  const errors=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("response",r=>{if(r.status()>=400&&/\.(webp|png|jpg|svg)(?:\?|$)/i.test(r.url()))errors.push(r.url());});
  await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));
  await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
  await page.addInitScript(s=>{
   window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
   window.addEventListener("DOMContentLoaded",()=>{
    document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");
    document.documentElement.style.setProperty("--tg-content-safe-area-inset-top","20px");
    document.documentElement.style.setProperty("--tg-safe-area-inset-bottom","24px");
   });
  },initData.toString());
  try{
   await page.goto(base.href);
   await page.getByRole("button",{name:"Борислав",exact:true}).click();
   await page.getByRole("button",{name:/Хозяин мёртвой гати/i}).click();
   const shell=page.locator(".mire-shell");
   await shell.locator('[data-choice="investigate"]').waitFor();
   const play=async id=>{
    const pending=page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/v063/mire/command")&&r.request().postDataJSON().action===id);
    await shell.locator(`[data-choice="${id}"]`).click();
    const res=await pending;assert.equal(res.status(),200,await res.text());return res.json();
   };
   await play("investigate");
   const trail=await play("follow");
   assert.equal(trail.atHut,false);
   await shell.locator(".story094-vitals").getByRole("progressbar",{name:"Здоровье"}).waitFor();
   assert.equal(Number(await shell.locator(".story094-vitals").getByRole("progressbar",{name:"Здоровье"}).getAttribute("value")),trail.vitals.hp);
   assert.equal(Number(await shell.locator(".story094-vitals").getByRole("progressbar",{name:"Силы"}).getAttribute("value")),trail.vitals.stamina);
   assert.equal(trail.vitals.hp,47);
   assert.equal(trail.vitals.stamina,63);
   const img=shell.locator(".travel081-bg");
   await img.waitFor({state:"attached"});
   await img.evaluate(i=>i.decode());
   assert.equal(await shell.evaluate(el=>el.scrollWidth<=el.clientWidth+1),true);
   if(process.env.SHRON_095_STORY_BASELINE!=="1"){
    assert.ok((await shell.getByRole("heading",{name:"Гнилая Топь",exact:true}).boundingBox()).y>=52);
    assert.equal(await shell.locator(".story094-stepper").count(),0);
    const map=shell.getByRole("button",{name:"Тропа старой гати"});
    assert.ok((await map.boundingBox()).height>=44);
    await map.click();
    const sheet=shell.getByRole("dialog",{name:"Тропа старой гати"});
    await sheet.locator(".story094-stepper").waitFor();
    await sheet.getByRole("button",{name:"Закрыть сведения"}).click();
    assert.equal(await shell.locator(".story094-stepper").count(),0);
    assert.equal(await map.evaluate(el=>document.activeElement===el),true);
    const scene=await shell.locator("[data-story095-view]").boundingBox();
    const usable=h-52-24; // simulated Telegram viewport consumed by OS chrome.
    const insetFree=scene.height/usable;
    console.log(w,"Mire unobstructed center",Math.round(scene.height/h*100)+"% of viewport, "+Math.round(insetFree*100)+"% inside simulated safe area",await shell.locator("[data-story095-stage]").evaluate(e=>[...e.children].slice(0,3).map(n=>n.getBoundingClientRect().height)));
    if(out)await page.screenshot({path:`${out}/${w}-mire-trail.png`,animations:"disabled"});
    assert.ok(insetFree>=.65,"simulated Telegram HUD cannot consume the center of the image");
   }else assert.ok((await shell.locator(".combat-mast").getByText("СХРОН").boundingBox()).y>=52);
   if(out)await page.screenshot({path:`${out}/${w}-mire-trail.png`,animations:"disabled"});
   await page.reload({waitUntil:"domcontentloaded"});
   await shell.locator('[data-choice="read_tracks"]').waitFor();
   const read=await api.get("/v063/mire",{headers:{Authorization:`Bearer ${access_token}`}});
   assert.equal(read.status(),200,await read.text());
   const saved=await read.json();assert.equal(saved.episode,trail.episode);assert.equal(saved.revision,trail.revision);
   await play("read_tracks");const arrived=await play("home");
   assert.equal(arrived.atHut,true);
   assert.deepEqual(errors,[]);
   console.log(`${w}×${h}: signed Mire, art decoded, safe-area HUD, authoritative vitals, reload, home`);
  }finally{await page.close();}
 }
}finally{await browser.close();await api.dispose();}
