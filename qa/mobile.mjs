import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { chromium } from "playwright-core";
import chromiumBinary from "@sparticuz/chromium";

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
  const page = await browser.newPage({ viewport: { width: Number(process.argv[2]), height: process.argv[2]==="320"?568:844 }, isMobile: true, hasTouch: true });
  await page.emulateMedia({reducedMotion:"reduce"});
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
  }, initData(Number(process.argv[2]) + 980000));
  await page.goto(url, { waitUntil: "domcontentloaded" });
  page.setDefaultTimeout(8000);
  page.on("response", r=>{if(r.status()>=400 && r.url().includes("assets/"))errors.push(r.url())});
  await page.getByRole("button",{name:"Травница"}).click();
  await page.getByText("Начать историю").click();
  await page.getByText("«Где я?»").click();
  await page.reload({waitUntil:"domcontentloaded"});
  await page.getByText(/Хорошо. Подойду/).waitFor();
  for(let i=0;i<35;i++){
    if(await page.locator(".home").count())break;
    if(await page.locator(".forest").count()){
      await page.getByText(/Телега старосты/).first().click();
      await page.getByText(/Ловко вытянуть/).waitFor();
      await page.reload({waitUntil:"domcontentloaded"});
      await page.getByText(/Ловко вытянуть/).click();
      await page.getByText(/Ключ старосты ·/).waitFor();
      await page.getByText("Вернуться домой").click();
      await page.locator("footer").waitFor();
      i--;
      continue;
    }
    const button=page.locator(".story-panel button,footer button").first();
    await button.waitFor();
    console.log(await button.innerText());
    await button.click();
    await page.waitForFunction(()=>!document.querySelector(".story-panel button:disabled,footer button:disabled"));
  }
  await page.locator(".home").waitFor();
  await page.locator(".hatch_stand").click();
  await page.locator(".stairs").waitFor();
  await page.reload({waitUntil:"domcontentloaded"});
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
  assert.equal((await (await page.request.get(url + "/ready")).json()).database_revision, "0003_last_hearth");
  assert.deepEqual(errors, []);
  console.log("Mobile Chromium: single scene, fullscreen request, signed initData, WebSocket, stove; legacy character and migration verified");
} finally {
  await browser.close();
}
