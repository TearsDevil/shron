import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { chromium } from "playwright-core";
const chromiumBinary = process.env.CHROME ? {args:[], executablePath:()=>process.env.CHROME} : (await import("@sparticuz/chromium")).default;

const url = "http://127.0.0.1:58000";
const {revision} = JSON.parse(readFileSync(new URL("../RELEASE_MANIFEST.json",import.meta.url),"utf8"));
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
  const shot=async name=>{
    await page.waitForTimeout(200);
    await page.evaluate(()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>{}))));
    const overflow=await page.evaluate(()=>[document.documentElement,...document.querySelectorAll(".hearth,.story-panel,.oak-modal,.home")].filter(el=>el.scrollWidth>el.clientWidth+1).map(el=>el.className));
    assert.deepEqual(overflow,[]);
    await page.screenshot({timeout:30000,animations:"disabled",path:new URL("../docs/042/screens/"+process.argv[2]+"-"+name+".png",import.meta.url).pathname});
  };

  await page.addInitScript(()=>{
    document.addEventListener("DOMContentLoaded",()=>{for (const [key,value] of Object.entries({"safe-area-inset-top": "36px","content-safe-area-inset-top":"36px","safe-area-inset-bottom":"24px"}))
      document.documentElement.style.setProperty("--tg-"+key,value);});
  });

  page.setDefaultTimeout(8000);
  page.on("response", r=>{if(r.status()>=400 && r.url().includes("assets/"))errors.push(r.url())});
  await page.goto(url,{waitUntil:"domcontentloaded"});
  await page.getByRole("button",{name:"Женщина",exact:true}).click();
  await shot("create");
  for(let i=0;i<2;i++)await page.getByRole("button",{name:"Продолжить",exact:true}).click();
  await page.getByText("Начать историю").click();
  await page.getByText("«Где я?»").waitFor();await shot("story");await page.getByText("«Где я?»").click();
  await page.reload({waitUntil:"domcontentloaded"});
  await page.getByText(/Хорошо. Подойду/).waitFor();
  for(let i=0;i<35;i++){
    if(await page.locator(".home").count())break;
    if(await page.locator(".forest").count()){
      assert.ok(await page.locator(".woodland").evaluate(el=>getComputedStyle(el).backgroundImage.includes("forest.webp")));
      await shot("forest");
      await page.getByText(/Телега старосты/).first().click();
      await page.getByText(/Ловко вытянуть/).waitFor();
      await page.reload({waitUntil:"domcontentloaded"});
      await page.getByText(/Ловко вытянуть/).click();
      await page.locator(".loot .socket").first().waitFor();
      await page.getByText("Вернуться домой").click();
      await page.locator("footer").waitFor();
      i--;
      continue;
    }
    const button=page.locator(".story-panel button,footer button").first();
    await button.waitFor();
    const label=await button.innerText();
    console.log(label);
    if(label.includes("Поддерживать"))await shot("night");
    if(label.includes("Осмотреть верстак"))await shot("tools");
    if(label.includes("Искать ключ"))await shot("fire");
    await button.click();
    await page.waitForFunction(()=>!document.querySelector(".story-panel button:disabled,footer button:disabled"));
  }
  await page.locator(".home").waitFor();
  await shot("hut");
  await page.locator(".home .hut").click();
  await page.locator(".community").waitFor();
  await shot("council");
  await page.locator(".council button").nth(1).click();
  await shot("stock");
  assert.doesNotMatch(await page.locator(".community").innerText(),/[a-z]+_[a-z]+|rags/);
  await page.locator(".wax-close").click();
  await page.locator(".home .map").click();
  const world=page.getByRole("dialog",{name:"Живая карта долины"});
  await world.locator('[data-area="overgrown_edge"]').click();
  await world.locator('[data-area-sheet="overgrown_edge"]').waitFor();
  assert.equal(await page.locator(".prep").count(),0);
  await shot("prep");
  await world.locator('[data-map-action="depart-side"]').click();
  await world.waitFor({state:"detached"});
  await page.getByText(/Идти по следу/).click();
  await page.getByText("Отступить").waitFor();

  await shot("risk");
  const response=page.waitForResponse(r=>r.url().endsWith("/v030/snapshot"));
  await page.reload({waitUntil:"domcontentloaded"});
  const trip=(await (await response).json()).edge;
  await page.locator(".forest").waitFor();
  for(const [css,val] of [[".heart",trip.hp],[".energy",trip.energy]])
    assert.equal(Number(await page.locator(css).getAttribute("aria-valuenow")),val);
  await page.getByText("Отступить").click();
  await page.getByText(/Ты обошёл/).waitFor();
  await page.getByText("Вернуться домой").click();
  await page.locator(".home").waitFor();
  await page.locator(".home .bag").click();
  await page.locator(".oak-modal .goods").first().waitFor();
  await shot("bag");
  await page.locator(".wax-close").click();
  for(const selector of [".home .book",".fixture.chest",".fixture.stove",".fixture.door"]){
    await page.locator(selector).click();
    await page.locator(".oak-modal").waitFor();
    if(selector===".fixture.chest")await shot("chest");
    await page.locator(".wax-close").click();
  }
  await page.locator(".hatch_stand").click();
  await page.locator(".stairs").waitFor();
  await shot("cellar");
  assert.ok(await page.locator(".traveller:not(.neighbor)").evaluate(el=>el.offsetTop/el.parentElement.offsetHeight>.8));
  await page.reload({waitUntil:"domcontentloaded"});
  await page.locator(".workbench").click();
  await page.locator(".wb-grid").waitFor();
  await shot("bench");
  await page.locator(".wax-close").click();
  await page.locator(".stairs").click();
  await page.locator(".hatch_stand").waitFor();
  assert.equal(await page.locator("canvas").count(),0);
  assert.ok(await page.evaluate(() => window.fullscreenRequested > 0));
  assert.ok(frames.includes("HUT_SNAPSHOT"), JSON.stringify(frames));
  const legacy = await page.request.post(url + "/auth/telegram", { data: { init_data: initData(970001) } });
  assert.equal(legacy.status(), 200);
  const legacyPlayer = (await legacy.json()).snapshot.me;
  assert.equal(legacyPlayer.name, "Старый Игрок");
  assert.equal(legacyPlayer.hp, 63);
  assert.equal(legacyPlayer.onboarding_step, 2);
  const guest = await page.request.post(url + "/auth/telegram", { data: {} });
  assert.equal(guest.status(), 401);
  assert.equal((await (await page.request.get(url + "/ready")).json()).database_revision, revision);
  assert.deepEqual(errors, []);
  console.log("Mobile Chromium: single scene, fullscreen request, signed initData, WebSocket, stove; legacy character and migration verified");
} finally {
  await browser.close();
}
