import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

// Instrumented mobile smoke on an isolated, seeded, signed local save.
const base=process.env.SHRON_RELEASE_ORIGIN||"http://127.0.0.1:58650";
const db=new URL(process.env.DATABASE_URL??"");
const bot="123456:LOCAL_TEST_BOT", local=process.env.BOT_TOKEN;
assert.equal(new URL(base).hostname,"127.0.0.1");
assert.equal(db.hostname,"127.0.0.1");
assert.match(db.pathname,/^\/shron_release064_tech_[a-z0-9_]+$/);
assert.equal(process.env.APP_ENV,"production");
assert.equal(local,bot);
const wait=ms=>new Promise(r=>setTimeout(r,ms));
const w=+(process.env.SHRON_MOBILE_WIDTH??390);
assert.ok([320,390,402].includes(w));
const out=process.env.SHRON_MOBILE_EVIDENCE;
if(out)mkdirSync(out,{recursive:true});
const h={320:568,390:844,402:874}[w];
const api=await request.newContext({baseURL:base});
const browser=await chromium.launch({executablePath:process.env.CHROME||"/usr/bin/chromium",args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
try {
 const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700641000+w,first_name:"Ива"})});
 const key=createHmac("sha256","WebAppData").update(bot).digest();
 data.set("hash",createHmac("sha256",key).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const signed=data.toString();
 const a=await api.post("/auth/telegram",{data:{init_data:signed}});
 assert.equal(a.status(),200,await a.text());
 const login=await a.json();
 execFileSync("python",["qa/mire064_technical_seed.py",login.snapshot.me.id,"--shelter-fixture"],{stdio:"pipe"});
 const ctx=await browser.newContext({viewport:{width:w,height:h},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await ctx.addInitScript(initData=>{window.Telegram={WebApp:{initData,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed);
 const page=await ctx.newPage();
 page.setDefaultTimeout(16000);
 const problems=[];
 page.on("pageerror",e=>problems.push(e.message));
 const net={craft:[],story:[]};
 let firstPhase="load";
 await page.route("**/crafting/book",async r=>{net.craft.push(firstPhase);await wait(450);await r.continue()});
 await page.route("**/v063/mire",async r=>{net.story.push(firstPhase);await wait(450);await r.continue()});
 const shot=async n=>{if(out)await page.screenshot({path:join(out,w+"-"+n+".png"),animations:"disabled"})};
 await page.goto(base);
 await page.locator(".home").waitFor();
 const elder=page.getByRole("button",{name:"Борислав",exact:true});
 await elder.waitFor();
 if(process.env.SHRON_EXPECT_CANDIDATE==="1"){
  const located=await elder.evaluate(el=>Boolean(el.closest(".hearth-scene")));
  assert.equal(located,true,"Борислав не должен быть угловой кнопкой вне избы");
 }
 await shot("изба");
 await page.locator(".fixture.bed").click();
 const bed=page.getByRole("dialog",{name:"Лежанка"});
 if(process.env.SHRON_EXPECT_CANDIDATE==="1"){
  await bed.getByRole("button",{name:/Спать до полного выздоровления/i}).waitFor();
  await bed.getByRole("button",{name:/Вздремнуть/i}).waitFor();
 }
 await shot("лежанка");
 await bed.getByRole("button",{name:"Закрыть"}).click();
 await wait(1450); // arrival is authoritative even when the modal can already open
 await page.locator(".hatch_stand").click();
 await page.locator(".stairs").waitFor();
 await wait(1000); // same time to approach the workbench on both builds
 firstPhase="benchClick";
 const b=performance.now();
 await page.locator(".workbench").click();
 await page.getByRole("dialog",{name:/Верстак/}).locator(".guild button").first().waitFor();
 const benchMs=Math.round(performance.now()-b);
 await shot("верстак");
 await page.getByRole("dialog",{name:/Верстак/}).getByRole("button",{name:"Закрыть",exact:true}).click();
 await page.locator(".stairs").click();
 await page.locator(".hatch_stand").waitFor();
 await wait(1450);
 await page.locator(".home .map").click();
 const storyButton=page.getByRole("button",{name:/Хозяин( мёртвой гати| Гнилой Топи)/i});
 await storyButton.waitFor();
 firstPhase="storyClick";
 const s=performance.now();
 await storyButton.click();
 await page.locator(".mire-shell [data-choice='investigate']").waitFor();
 const storyMs=Math.round(performance.now()-s);
 await shot("тревога");
 assert.deepEqual(problems,[]);
 console.log("COLD065",JSON.stringify({w,h,benchMs,storyMs,net,apiDelayMs:450}));
}finally{await browser.close();await api.dispose()}
