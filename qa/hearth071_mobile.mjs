import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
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
 let returnFromCase=false;
 const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700641000+w,first_name:"Ива"})});
 const key=createHmac("sha256","WebAppData").update(bot).digest();
 data.set("hash",createHmac("sha256",key).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const signed=data.toString();
 const a=await api.post("/auth/telegram",{data:{init_data:signed}});
 assert.equal(a.status(),200,await a.text());
 const login=await a.json();
 execFileSync("python",["qa/mire064_technical_seed.py",login.snapshot.me.id,"--shelter-fixture","--hearth071-fire"],{stdio:"pipe"});
 const ctx=await browser.newContext({viewport:{width:w,height:h},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await ctx.addInitScript(initData=>{window.Telegram={WebApp:{initData,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed);
 const page=await ctx.newPage();
 page.setDefaultTimeout(16000);
 const problems=[];
 page.on("pageerror",e=>problems.push(e.message));
 const shot=async n=>{if(out)await page.screenshot({path:join(out,w+"-"+n+".png"),animations:"disabled"})};
 const start=performance.now();
 await page.goto(base);
 await page.locator(".hearth-scene.layered .traveller .poses").waitFor();
 await page.locator(".hearth-scene.layered .traveller .poses").evaluate(img=>img.decode());
 const openingMs=Math.round(performance.now()-start);
 await page.locator(".hearth-scene[data-fire=burning]").waitFor();
 const elder=page.getByRole("button",{name:"Борислав",exact:true});
 const chest=page.locator(".fixture.chest");
 await elder.waitFor();
 await shot("izba-closed-stove-burning");
 if(process.env.SHRON_EXPECT_071==="1")assert.equal(await page.locator(".stove-mouth img").count(),1);
 await elder.click();
 await page.getByRole("dialog").first().waitFor();
 await shot("borislav");
 await page.keyboard.press("Escape");
 if(await page.getByRole("dialog").count())await page.getByRole("button",{name:"Закрыть",exact:true}).first().click();
 if(process.env.SHRON_EXPECT_071==="1" && w===390 && out){
  const cdp=await ctx.newCDPSession(page);
  const frames=[];
  cdp.on("Page.screencastFrame", event=>{
   frames.push(event.data);
   void cdp.send("Page.screencastFrameAck",{sessionId:event.sessionId});
  });
  await cdp.send("Page.startScreencast",{format:"jpeg",quality:82,everyNthFrame:1});
  const scene=await page.locator(".hearth-scene.layered").boundingBox();
  for(const [x,y] of [[430,715],[389,820],[355,675]]){
   await page.mouse.click(scene.x+x/540*scene.width,scene.y+y/960*scene.height);
   await page.waitForFunction(()=>document.querySelector("main")?.getAttribute("aria-busy")==="false");
   await wait(250);
  }
  await cdp.send("Page.stopScreencast");
  const folder=join(out,"frames");mkdirSync(folder,{recursive:true});
  frames.forEach((frame,i)=>writeFileSync(join(folder,String(i).padStart(4,"0")+".jpg"),frame,"base64"));
  console.log("HEARTH071_FRAMES",frames.length);
  await shot("route-izba");
 }
 await chest.click();
 await page.locator(".coffer-tray").waitFor();
 if(process.env.SHRON_EXPECT_071==="1"){
  await page.locator(".fixture.chest[aria-expanded=true]").waitFor();
  await page.locator(".fixture.chest .lid-open[data-open=true]").waitFor();
 }
 await shot("chest-open");
 if(process.env.SHRON_EXPECT_071==="1" && out){
  // Inspector evidence of loaded room sprite, separate from unmodified game screenshots.
  const lid=await page.locator(".fixture.chest .lid-open").evaluate(img=>{
   const c=document.createElement("canvas");c.width=img.naturalWidth;c.height=img.naturalHeight;
   c.getContext("2d").drawImage(img,0,0);return c.toDataURL().split(",")[1];
  });
  writeFileSync(join(out,w+"-chest-open-sprite.png"),lid,"base64");
 }
 await page.getByRole("button",{name:"Закрыть",exact:true}).first().click();
 await wait(1450);
 if(process.env.SHRON_HEARTH_CHANGED_ONLY==="1"){
  await page.locator(".fixture.chest[aria-expanded=false]").waitFor();
  assert.deepEqual(problems,[]);
  console.log("HEARTH071_CHANGED",JSON.stringify({w,h,openingMs}));
  returnFromCase=true;
 }
 if(!returnFromCase){
 await page.locator(".fixture.bed").click();
 const bed=page.getByRole("dialog",{name:"Лежанка"});
 await bed.getByRole("button",{name:/Спать до полного выздоровления/i}).waitFor();
 await bed.getByRole("button",{name:/Вздремнуть/i}).waitFor();
 await shot("bed");
 await bed.getByRole("button",{name:"Закрыть"}).click();
 await wait(1450);
 await page.locator(".hatch_stand").click();
 await page.locator(".stairs").waitFor();
 await wait(1450);
 await shot("cellar");
 await page.locator(".workbench").click();
 const bench=page.getByRole("dialog",{name:/Верстак/});
 await bench.locator(".guild button").first().waitFor();
 await shot("bench");
 await bench.getByRole("button",{name:"Закрыть",exact:true}).click();
 await page.locator(".stairs").click();
 await page.locator(".hatch_stand").waitFor();
 assert.deepEqual(problems,[]);
 console.log("HEARTH071",JSON.stringify({w,h,openingMs}));
 }
}finally{await browser.close();await api.dispose()}
