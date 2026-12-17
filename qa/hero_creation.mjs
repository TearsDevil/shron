import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { chromium } from "playwright-core";
const bin=process.env.CHROME ? {args:[],executablePath:()=>process.env.CHROME} : (await import("@sparticuz/chromium")).default;
const url=process.env.SHRON_HERO_BASE_URL || "http://127.0.0.1:58000";
const width=Number(process.argv[2]||390);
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
  assert.equal(await picker.getByRole("group",{name:"Внешность",exact:true}).count(),0);
  await picker.getByRole("combobox",{name:"Происхождение"}).selectOption("fisherman");
  await picker.getByText(/Семейная лодка/).waitFor();
  await picker.getByRole("button",{name:"Женщина",exact:true}).click();
  const looks=picker.getByRole("group",{name:"Внешность",exact:true});
  assert.equal(await looks.getByRole("button").count(),2);
  await looks.getByRole("button",{name:"С косой"}).click();
  assert.match(await picker.locator("img.portrait").getAttribute("src"),/portrait_f_craftsman/);
  assert.equal(await picker.getByRole("combobox",{name:"Происхождение"}).inputValue(),"fisherman");
  assert.equal(await picker.getByRole("combobox",{name:"Происхождение"}).locator("option").count(),6);
  await picker.getByRole("combobox",{name:"Цель"}).selectOption("Защитить общину");
  await picker.getByRole("textbox",{name:"Имя"}).fill("Ива");
  assert(await picker.evaluate(e=>e.scrollWidth<=e.clientWidth));
  if(process.env.SCREEN_DIR){
    await picker.evaluate(e=>e.scrollTop=0);
    await page.locator("img.portrait").evaluate(e=>e.decode());
    await page.screenshot({path:`${process.env.SCREEN_DIR}/hero-${width}.png`,animations:"disabled"});
    const portrait=await picker.locator("img.portrait").boundingBox();
    assert(portrait && portrait.width>70 && portrait.width===portrait.height);
    await picker.evaluate(e=>e.scrollTop=e.scrollHeight);
    await page.screenshot({path:`${process.env.SCREEN_DIR}/hero-${width}-finish.png`,animations:"disabled"});
  }
  const command=page.waitForResponse(r=>r.url().endsWith("/v030/command")&&r.request().method()==="POST");
  await picker.getByRole("button",{name:"Начать историю"}).click();
  const commit=await command;
  assert.equal(commit.status(),200);
  assert.equal(commit.request().postDataJSON().action,"preset_f_craftsman_0");
  assert.equal(commit.request().postDataJSON().origin,"fisherman");
  assert.equal(commit.request().postDataJSON().name,"Ива");
  assert.equal(commit.request().postDataJSON().motive,"Защитить общину");
  await page.getByText("«Где я?»").waitFor();
  await page.reload({waitUntil:"domcontentloaded"});
  await page.getByText("«Где я?»").waitFor();
  assert.equal(await picker.count(),0);
  // A portrait hidden by the new picker is still accepted by the public save protocol.
  const legacyName="Старый стражник";
  const auth=await page.request.post(url+"/auth/telegram",{data:{init_data:initData(userBase+width+1000)}});
  assert.equal(auth.status(),200);
  const headers={Authorization:"Bearer "+(await auth.json()).access_token};
  const story=await page.request.get(url+"/v030/snapshot",{headers});
  assert.equal(story.status(),200);
  const before=await story.json();
  assert.equal(before.presets.length,8);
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
  const restoredStory=restored.waitForResponse(r=>r.url().endsWith("/v030/snapshot")&&r.ok());
  await restored.goto(url,{waitUntil:"domcontentloaded"});
  const reopened=await (await restoredStory).json();
  assert.equal(reopened.preset,persisted.preset);
  assert.equal(reopened.name,legacyName);
  await restored.getByText("«Где я?»").waitFor();
  assert.equal(await restored.locator(".hero-creation").count(),0);
  await restored.close();
  assert.deepEqual(errors,[]);
  console.log(width,"hero selections independent, all origin IDs remain, tutorial reload and historical ID verified");
}finally{await browser.close()}
