import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createHmac } from "node:crypto";
import { chromium } from "playwright-core";
const bin=process.env.CHROME ? {args:[],executablePath:()=>process.env.CHROME} : (await import("@sparticuz/chromium")).default;
const url=process.env.SHRON_HERO_BASE_URL || "http://127.0.0.1:58000";
const width=Number(process.argv[2]||390);
const e7=(process.env.SHRON_EXPECT_E7 ?? String(Number(JSON.parse(readFileSync(new URL("../frontend/src/art/origin-portraits/approved.json",import.meta.url),"utf8")).length>0)))==="1";
const base=new URL(url);
assert.equal(base.hostname,"127.0.0.1","Synthetic signed saves may only be written locally");
const botToken="123456:LOCAL_TEST_BOT";
const userBase=Number(process.env.TEST_OFFSET||99700000);
function initData(id) {
  const p=new URLSearchParams({auth_date:Math.floor(Date.now()/1000).toString(),
    user:JSON.stringify({id,first_name:"Ратибор"})});
  const secret=createHmac("sha256","WebAppData").update(botToken).digest();
  p.set("hash",createHmac("sha256",secret).update([...p].sort().map(([k,v])=>`${k}=${v}`).join("\n")).digest("hex"));
  return p.toString();
}
const browser=await chromium.launch({executablePath:await bin.executablePath(),args:[...bin.args,"--no-sandbox","--enable-unsafe-swiftshader"]});
try{
  const page=await browser.newPage({viewport:{width,height:width===320?568:width===402?874:844},isMobile:true,hasTouch:true});
  const portraitResource=/\/(?:art\/origin-portraits\/)?(?:hunter|rogue_guardsman|herbalist|craftsman|wanderer|fisherman)-[MF](?:-[^/?.]+)?\.webp(\?|$)/;
  const e7Requests=[];page.on("request",r=>{if(portraitResource.test(r.url()))e7Requests.push(r.url())});
  const errors=[];page.on("pageerror",e=>errors.push(e.message));
  await page.route("https://telegram.org/**",route=>route.fulfill({contentType:"application/javascript",body:"/* test shim */"}));
  await page.route("https://fonts.googleapis.com/**",route=>route.fulfill({body:""}));
  await page.addInitScript((initData)=>{
    window.Telegram={WebApp:{initData,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
      setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
  },initData(userBase+width));
  await page.goto(url,{waitUntil:"domcontentloaded"});
  const picker=page.locator(".hero-creation");
  await picker.waitFor();
  let writes=0;
  let releaseCommit,markStarted;
  const started=new Promise(resolve=>{markStarted=resolve;});
  const holdCommit=new Promise(resolve=>{releaseCommit=resolve;});
  await page.route("**/v030/command",async route=>{
    if(route.request().method()==="POST"){writes++;markStarted();await holdCommit;}
    await route.continue();
  });
  const button=(name)=>picker.getByRole("button",{name,exact:true});
  const next=button("Продолжить");
  const name=picker.getByRole("textbox",{name:"Имя"});
  await page.evaluate(()=>{
    document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");
    document.documentElement.style.setProperty("--tg-safe-area-inset-bottom","24px");
  });
  async function checkCta(locator,expectedHeight){
    const bounds=await locator.boundingBox();
    assert(bounds && bounds.height>=44 && bounds.y>=0 && bounds.y+bounds.height<=expectedHeight-24+1);
    assert(await picker.evaluate(e=>e.scrollWidth<=e.clientWidth));
  }
  async function shot(step){
    if(process.env.SCREEN_DIR)await page.screenshot({path:`${process.env.SCREEN_DIR}/hero-${width}-${step}.png`,animations:"disabled"});
  }
  const height=width===320?568:width===402?874:844;
  assert.equal(await page.getByRole("button",{name:"Летопись",exact:true}).count(),0);
  assert.equal(await page.getByText("Пробуждение",{exact:true}).count(),0);
  await button("Настроить звук").click();
  assert.equal(await picker.getByRole("slider").count(),4);
  await button("Готово").click();
  assert.equal(await picker.getByRole("slider").count(),0);
  await name.fill("    ");assert(await next.isDisabled());
  await name.fill("");await name.focus();
  // Chromium CDP emulates the screen-keyboard VisualViewport shrink, not an actual iOS keyboard.
  await page.evaluate(()=>{
    const vv=window.visualViewport;
    Object.defineProperty(vv,"height",{configurable:true,value:294});
    vv.dispatchEvent(new Event("resize"));
  });
  await page.waitForFunction(()=>document.querySelector(".hero-creation").getBoundingClientRect().height<=295);
  await checkCta(next,294);
  await page.keyboard.insertText("Я".repeat(60));
  assert.equal((await name.inputValue()).length,32);
  await name.fill("Ива");
  await shot("keyboard");
  await page.evaluate(()=>{
    const vv=window.visualViewport;delete vv.height;vv.dispatchEvent(new Event("resize"));
  });
  await page.waitForFunction(()=>document.querySelector(".hero-creation").getBoundingClientRect().height>500);
  const maleLooks=picker.getByRole("group",{name:"Внешность",exact:true});
  assert.equal(await maleLooks.getByRole("button").count(),4);
  await button("Рыбак").click();
  assert.match(await picker.locator("img.portrait").getAttribute("src"),/hero184\/portrait_m_fisherman\.webp/);
  await picker.locator("img.portrait").evaluate(img=>img.decode());
  await button("Дружинник").click();
  assert.match(await picker.locator("img.portrait").getAttribute("src"),/hero184\/portrait_m_guardsman\.webp/);
  await picker.locator("img.portrait").evaluate(img=>img.decode());
  await button("В меховой шапке").click();
  await button("Женщина").click();
  const looks=picker.getByRole("group",{name:"Внешность",exact:true});
  assert.equal(await looks.getByRole("button").count(),5);
  await button("Ремесленница").click();
  const portrait=picker.locator("img.portrait");
  assert.match(await portrait.getAttribute("src"),/portrait_f_craftsman/);
  const rect=await portrait.boundingBox();
  assert(rect && rect.width>=117 && Math.abs(rect.width-rect.height)<1);
  await checkCta(next,height);await shot("appearance");
  assert.equal(e7Requests.length,0,"origin art never fetched on the appearance step");
  await next.click();
  const backgrounds=picker.getByRole("group",{name:"Происхождение",exact:true});
  assert.equal(await backgrounds.getByRole("button").count(),6);
  const salmon=JSON.parse(readFileSync(new URL("../frontend/src/art/origin-portraits/approved.json",import.meta.url),"utf8"));
  const fishermen=e7&&salmon.includes("fisherman-M")&&salmon.includes("fisherman-F")?["fisherman"]:[];
  const originArt=picker.locator(".hero-origin-art img");
  async function checkArt(origin,sex) {
    await originArt.waitFor();
    assert.match(await originArt.getAttribute("src"),new RegExp(`/${origin}-${sex}(?:-|\\.webp)`));
    await originArt.evaluate(img=>img.decode());
  }
  if(e7){
    await checkArt("hunter","F");
    assert.equal(e7Requests.length,1,"only the active portrait is fetched on entering origin step");
    await shot("origin-hunter-f");
    for(const id of ["rogue_guardsman","herbalist","craftsman","wanderer",...fishermen]){
      await backgrounds.locator(`[data-origin=${id}]`).click();
      await checkArt(id,"F");
    }
    await button("Назад").click();
    await button("Мужчина").click();
    await next.click();
    for(const id of ["hunter","rogue_guardsman","herbalist","craftsman","wanderer",...fishermen]){
      await backgrounds.locator(`[data-origin=${id}]`).click();
      await checkArt(id,"M");
    }
    await backgrounds.locator("[data-origin=hunter]").click();
    await checkArt("hunter","M");
    await shot("origin-hunter-m");
    await button("Назад").click();
    await button("Женщина").click();
    await button("Ремесленница").click();
    await next.click();
    assert.equal(new Set(e7Requests.map(u=>u.split("?")[0])).size,10+fishermen.length*2);
  } else {
    assert.equal(await originArt.count(),0);
    await shot("origin-hunter-f");
    await button("Назад").click();await button("Мужчина").click();await next.click();
    await shot("origin-hunter-m");
    await button("Назад").click();await button("Женщина").click();
    await button("Ремесленница").click();await next.click();
  }
  await backgrounds.locator("[data-origin=fisherman]").click();
  await picker.getByText(/Семейная лодка/).waitFor();
  if(fishermen.length)await checkArt("fisherman","F");
  else assert.equal(await originArt.count(),0,"No other origin or sex is substituted for fisherman");
  await checkCta(next,height);await shot("origin");
  await next.click();
  await button("Защитить общину").click();
  await button("Назад").click();
  assert.equal(await backgrounds.locator("[data-origin=fisherman]").getAttribute("aria-pressed"),"true");
  await button("Назад").click();
  assert.equal(await name.inputValue(),"Ива");
  assert.equal(await button("Ремесленница").getAttribute("aria-pressed"),"true");
  await next.click();await next.click();
  assert.equal(await button("Защитить общину").getAttribute("aria-pressed"),"true");
  await checkCta(button("Начать историю"),height);await shot("confirm");
  assert.equal(writes,0);
  const command=page.waitForResponse(r=>r.url().endsWith("/v030/command")&&r.request().method()==="POST");
  await picker.getByRole("button",{name:"Начать историю"}).click();
  await started;
  // Try a second gesture while the first creation is deliberately held.
  await picker.getByRole("button",{name:"Начать историю"}).evaluate(el=>el.click());
  assert.equal(writes,1);
  releaseCommit();
  const commit=await command;
  assert.equal(commit.status(),200);
  assert.equal(writes,1);
  assert.equal(commit.request().postDataJSON().action,"preset_f_craftsman_0");
  assert.equal(commit.request().postDataJSON().origin,"fisherman");
  assert.equal(commit.request().postDataJSON().name,"Ива");
  assert.equal(commit.request().postDataJSON().motive,"Защитить общину");
  await page.getByText("«Где я?»").waitFor();
  await page.reload({waitUntil:"domcontentloaded"});
  await page.getByText("«Где я?»").waitFor();
  assert.equal(await picker.count(),0);
  // Historical exact guard ID remains accepted by the public save protocol.
  const legacyName="Старый стражник";
  const auth=await page.request.post(url+"/auth/telegram",{data:{init_data:initData(userBase+width+1000)}});
  assert.equal(auth.status(),200);
  const headers={Authorization:"Bearer "+(await auth.json()).access_token};
  const story=await page.request.get(url+"/v030/snapshot",{headers});
  assert.equal(story.status(),200);
  const before=await story.json();
  assert.equal(before.presets.length,9);
  const save=await page.request.post(url+"/v030/command",{headers,data:{revision:before.revision,
    action:"preset_m_guardsman_0",name:legacyName,origin:"rogue_guardsman","motive":"Вернуть близких"}});
  assert.equal(save.status(),200);
  const persisted=await (await page.request.get(url+"/v030/snapshot",{headers})).json();
  assert.equal(persisted.name,legacyName);
  assert.equal(persisted.preset,"preset_m_guardsman_0");
  assert(!("presets" in persisted));
  const restored=await browser.newPage({viewport:{width,height:width===320?568:width===402?874:844},isMobile:true,hasTouch:true});
  restored.on("pageerror",e=>errors.push(e.message));
  await restored.route("https://telegram.org/**",route=>route.fulfill({contentType:"application/javascript",body:"/* test shim */"}));
  await restored.route("https://fonts.googleapis.com/**",route=>route.fulfill({body:""}));
  await restored.addInitScript((initData)=>{
    window.Telegram={WebApp:{initData,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
      setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
  },initData(userBase+width+1000));
  const legacyArtRequests=[];restored.on("request",r=>{if(portraitResource.test(r.url()))legacyArtRequests.push(r.url())});
  const restoredStory=restored.waitForResponse(r=>r.url().endsWith("/v030/snapshot")&&r.ok());
  await restored.goto(url,{waitUntil:"domcontentloaded"});
  const reopened=await (await restoredStory).json();
  assert.equal(reopened.preset,persisted.preset);
  assert.equal(reopened.name,legacyName);
  await restored.getByText("«Где я?»").waitFor();
  assert.equal(await restored.locator(".hero-creation").count(),0);
  assert.deepEqual(legacyArtRequests,[],"Existing character launches do not download E7");
  await restored.close();
  assert.deepEqual(errors,[]);
  console.log(width,"hero selections independent, all origin IDs remain, tutorial reload and historical ID verified");
}finally{await browser.close()}
