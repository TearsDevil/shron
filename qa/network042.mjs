import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { chromium } from "playwright-core";
const chromiumBinary = process.env.CHROME ? {args:[], executablePath:()=>process.env.CHROME} : (await import("@sparticuz/chromium")).default;

const url = "http://127.0.0.1:58000";
const botToken = "123456:LOCAL_TEST_BOT";
function initData(id) {
  const parts = new URLSearchParams({ auth_date: Math.floor(Date.now()/1000).toString(),
    user: JSON.stringify({ id, first_name: "Ратибор" }) });
  const secret = createHmac("sha256", "WebAppData").update(botToken).digest();
  parts.set("hash", createHmac("sha256", secret).update(
    Array.from(parts.entries()).sort().map(([key, value]) => `${key}=${value}`).join("\n")
  ).digest("hex"));
  return parts.toString();
}
const browser = await chromium.launch({
  executablePath: await chromiumBinary.executablePath(), headless: true,
  args: [...chromiumBinary.args, "--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({ viewport: { width: Number(process.argv[2]), height: process.argv[2]==="320"?568:process.argv[2]==="402"?874:844 }, isMobile: true, hasTouch: true });
  await page.emulateMedia({reducedMotion:process.argv[2]==="402"?"no-preference":"reduce"});
  const errors = [];
  const frames = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("websocket", (ws) => ws.on("framereceived", ({ payload }) => frames.push(JSON.parse(payload).type)));
  await page.route("https://telegram.org/**", (route) => route.fulfill({
    contentType: "application/javascript", body: "/* initData seeded by the test */",
  }));
  await page.route("https://fonts.googleapis.com/**", (route) => route.fulfill({ body: "" }));
  await page.addInitScript((initData) => {
    window.fullscreenRequested = 0;
    window.Telegram = { WebApp: {
      initData, platform: "ios", ready() {}, expand() {}, isVersionAtLeast() { return true; },
      setHeaderColor() {}, setBackgroundColor() {}, setBottomBarColor() {}, disableVerticalSwipes() {},
      requestFullscreen() { window.fullscreenRequested++; },
    } };
  }, initData(Number(process.argv[2]) + Number(process.env.TEST_OFFSET || 980000)));
  const old=process.env.BASELINE;
  if(old){
    await page.route(url+'/',route=>route.fulfill({path:old+'/index.html'}));
    await page.route('**/assets/index-*',route=>route.fulfill({path:old+new URL(route.request().url()).pathname}));
  }
  page.setDefaultTimeout(9000);
  if(process.env.CHECK_HUD){
    // Reproduce the two competing readings without mutating the player's save.
    await page.route("**/auth/telegram",async route=>{
      const response=await route.fetch();
      const data=await response.json();
      Object.assign(data.snapshot.me,{hp:96,stamina:45});
      await route.fulfill({response,json:data});
    });
    await page.route("**/v030/snapshot",async route=>{
      const response=await route.fetch();
      const data=await response.json();
      data.edge={title:"Заросшая опушка",area:"overgrown_edge",hp:84,energy:5,
        visited:[],bag:{bast:{name:"Лыко",qty:4},rusty_nails:{name:"Гвозди",qty:2}},
        event:{title:"Гнилой сруб у колодца",description:"На мокрой доске свежие царапины.",
        choices:[{id:"c1",label:"Опустить крюк",stamina_cost:8},{id:"c2",label:"Обойти",stamina_cost:2}]}};
      await route.fulfill({response,json:data});
    });
    await page.goto(url);
    await page.locator(".forest").waitFor();
    assert.equal(await page.locator(".heart").getAttribute("aria-valuenow"),"84");
    assert.equal(await page.locator(".energy").getAttribute("aria-valuenow"),"5");
    assert.ok(await page.getByRole("button",{name:/Не хватает сил/}).isDisabled());
    assert.ok(await page.getByRole("button",{name:/Обойти/}).isEnabled());
    await page.screenshot({path:"/tmp/fixture042.png",animations:"disabled"});
    assert.deepEqual(errors,[]);
    console.log("HUD conflict fixture 96/45 vs 84/5, disabled action OK");
  }else{
  await page.goto(url);
  await page.locator('.home').waitFor();
  const hero=page.locator('.traveller:not(.neighbor)');
  const sample=()=>hero.evaluate(el=>({
    images:el.querySelectorAll('img').length,
    motions:el.getAnimations().length,
    walking:!!el.querySelector('.stride,[data-walking="true"]'),
    x:el.offsetLeft
  }));
  const start=await sample();
  const delay=ms=>new Promise(r=>setTimeout(r,ms));
  let count=0;
  await page.route('**/v030/command',async route=>{
    count++;
    await delay(450);
    await route.continue();
  });
  await page.route('**/hut/snapshot',async route=>{await delay(2800);await route.continue().catch(()=>{})});
  await page.locator('.fixture.door').evaluate(el=>{el.click();el.click()});
  await delay(2150);
  const stopped=await sample();
  console.log({start,stopped,count});
  if(!old){
    assert.equal(count,1);
    assert.equal(stopped.images,1);
    assert.equal(stopped.walking,false);
    assert.ok(stopped.x>start.x);
    await page.locator('.wax-close').click();
    await page.locator('.fixture.stove').click();
    await page.waitForFunction(()=>document.querySelector('.traveller').getAnimations().length>0);
    await hero.evaluate(el=>el.getAnimations().forEach(a=>a.cancel()));
    await page.locator('.wax-close').click();
    assert.equal((await sample()).walking,false);
    await page.route('**/v030/command',async route=>{await route.fetch();await route.abort()},{times:1});
    await page.locator('.fixture.chest').click();
    await page.waitForFunction(()=>Math.abs(document.querySelector('.traveller').offsetLeft/window.innerWidth-245/540)<.01);
    await page.context().setOffline(true);
    await page.locator('.fixture.stove').click();
    await delay(800);
    await page.context().setOffline(false);
    await page.evaluate(()=>window.dispatchEvent(new Event("online")));
    await page.waitForFunction(()=>!document.querySelector(".story-error"));
    await page.locator('.fixture.stove').click();
    await page.locator('.wax-close').waitFor();
    assert.deepEqual(errors,[]);
    console.log('slow link, duplicate taps, cancellation, lost reply, reconnect OK');
  }
  }
} finally { await browser.close() }
