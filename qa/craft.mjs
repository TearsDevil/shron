import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { chromium } from "playwright-core";
const chromiumBinary = process.env.CHROME ? {args:[], executablePath:()=>process.env.CHROME} : (await import("@sparticuz/chromium")).default;

const url = "http://127.0.0.1:58000";
const {version, revision} = JSON.parse(readFileSync(new URL("../RELEASE_MANIFEST.json",import.meta.url),"utf8"));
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
// Manual rehearsal uses a disposable local stack. Never accept remote URLs,
 // production credentials or a real Telegram identity.
const rehearsal=process.argv.includes("--rehearse");
if(rehearsal){
  assert.equal(process.env.BOT_TOKEN,botToken);
  const db=new URL(process.env.DATABASE_URL||"");
  assert.equal(db.hostname,"127.0.0.1");
  assert.equal(db.pathname,"/shron_rehearsal");
  assert.ok(process.env.CHROME);
  assert.ok(!process.env.GITHUB_ACTIONS);
  delete process.env.TEST_OFFSET;
}
const browser = await chromium.launch({
  executablePath: await chromiumBinary.executablePath(), headless: !rehearsal,
  args: rehearsal?[]:[...chromiumBinary.args, "--no-sandbox", "--disable-dev-shm-usage", "--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({ viewport: { width: Number(process.argv[2]), height: process.argv[2]==="320"?568:process.argv[2]==="402"?874:844 }, isMobile: true, hasTouch: true });
  await page.emulateMedia({reducedMotion:process.argv[2]==="402"?"no-preference":"reduce"});
  const errors = [];
  const sounds=[];
  page.on("request",req=>{if(req.url().includes("/assets/046/"))sounds.push(req.url())});
  await page.addInitScript(()=>{
    const make=AudioContext.prototype.createDynamicsCompressor;
    AudioContext.prototype.createDynamicsCompressor=function(){
      const node=make.call(this);
      const probe=this.createAnalyser();
      node.connect(probe);
      window.outputLevel=()=>{
        const pcm=new Float32Array(probe.fftSize);
        probe.getFloatTimeDomainData(pcm);
        return pcm.reduce((n,v)=>Math.max(n,Math.abs(v)),0);
      };
      return node;
    };
    const Native=window.Audio;
    window.testVoices=[];
    window.Audio=class extends Native{constructor(){super();window.testVoices.push(this)}};
  });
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
  if(rehearsal){
    await page.route("**/*",route=>{
      if(new URL(route.request().url()).origin===url)return route.continue();
      return route.fulfill({body:""});
    });
    const closed=page.waitForEvent("close",{timeout:0});
    await page.goto(url,{waitUntil:"domcontentloaded"});
    console.log("Учебная изба · закройте окно для выхода");
    await closed;
    process.exitCode=0;
  } else {
  const metric=await page.context().newCDPSession(page);
  await metric.send("Performance.enable");
  const shot=async name=>{
    await page.waitForTimeout(200);
    await page.evaluate(()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>{}))));
    const overflow=await page.evaluate(()=>[document.documentElement,...document.querySelectorAll(".hearth,.story-panel,.oak-modal,.home")].filter(el=>el.scrollWidth>el.clientWidth+1).map(el=>el.className));
    assert.deepEqual(overflow,[]);
    if(["gate","hut","gear","prep","bench","road"].includes(name)){
      const stats=await page.evaluate(()=>{
        const imgs=[...new Map([...document.images].map(i=>[i.src,i])).values()];
        return [imgs.length, Math.round(imgs.reduce((sum,i)=>sum+i.naturalWidth*i.naturalHeight*4,0)/1024)];
      });
      const heap=(await metric.send("Performance.getMetrics")).metrics.find(m=>m.name==="JSHeapUsedSize");
      console.log("Scene metrics",process.argv[2],name,"img count / RGBA KiB / JS heap KiB",...stats,Math.round((heap?.value||0)/1024));
    }
    if(process.env.GITHUB_ACTIONS==="true"&&
      (process.argv[2]==="390"?["full","gear","stocked","compare"]:["full"]).includes(name)){
      // Small review thumbnails of the synthetic CI session, never a real player.
      const proof=await page.screenshot({type:"jpeg",quality:40,scale:"css"});
      console.log("D5-PREVIEW-"+process.argv[2]+"-"+name+" "+proof.toString("base64"));
    }
    await page.screenshot({timeout:30000,animations:"disabled",path:new URL("../docs/044/screens/"+process.argv[2]+"-"+name+".png",import.meta.url).pathname});
  };

  await page.addInitScript(()=>{
    document.addEventListener("DOMContentLoaded",()=>{for (const [key,value] of Object.entries({"safe-area-inset-top": "36px","content-safe-area-inset-top":"36px","safe-area-inset-bottom":"24px"}))
      document.documentElement.style.setProperty("--tg-"+key,value);});
  });

  page.setDefaultTimeout(8000);
  page.on("response", r=>{if(r.status()>=400 && r.url().includes("assets/"))errors.push(r.url())});
  let release;
  const gate=new Promise(resolve=>{release=resolve});
  await page.route("**/auth/telegram",async route=>{await gate;await route.continue()});
  await page.goto(url,{waitUntil:"domcontentloaded"});
  await page.locator(".night-gate [role=progressbar]").waitFor();
  await page.locator(".night-gate .brand img").evaluate(img=>img.decode());
  await page.evaluate(async()=>{
    for(const selector of [".gate-forest",".gate-forest span",".night-gate .mist",".threshold [role=progressbar]",".threshold i"]){
      const bg=getComputedStyle(document.querySelector(selector)).backgroundImage;
      const src=bg.match(/url\(["']?([^"')]+)/)?.[1];
      if(!src?.includes("/assets/055/"))throw Error(selector+" missing");
      const img=new Image();img.src=src;await img.decode();
    }
    const title=document.querySelector(".night-gate .brand").getBoundingClientRect();
    const status=document.querySelector(".threshold").getBoundingClientRect();
    if(title.bottom>status.top || status.bottom>innerHeight || status.left<0 || status.right>innerWidth) throw Error("gate overlap");
  });
  await shot("gate");
  if(process.argv[2]==="320"){
    await page.context().setOffline(true);
    await page.getByText("Нет сети",{exact:true}).waitFor();
    await page.context().setOffline(false);
    await page.locator(".night-gate [role=progressbar]").waitFor();
  }
  if(process.argv[2]==="320"){
    await metric.send("Network.enable");
    await metric.send("Network.emulateNetworkConditions",{offline:false,latency:220,downloadThroughput:192000,uploadThroughput:96000});
  }
  release();
  await page.getByRole("button",{name:"Женщина",exact:true}).waitFor();
  if(process.argv[2]==="320"){
    await metric.send("Network.emulateNetworkConditions",{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
    console.log("Offline gate and throttled sign-in passed");
  }
  await page.unroute("**/auth/telegram");
  assert.equal(sounds.length,0);
  await page.getByRole("button",{name:"Настроить звук"}).click();
  await page.waitForFunction(()=>window.testVoices.filter(v=>v.loop&&!v.paused&&v.currentTime>0).length===2);
  await page.waitForFunction(()=>window.outputLevel?.()>.0001);
  assert.equal(await page.getByRole("slider").count(),4);
  await page.getByRole("slider",{name:"Интерфейс"}).press("ArrowLeft");
  assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("shron.audio.v1")).ui),24);
  await page.getByRole("slider",{name:"Музыка"}).press("Home");
  await page.waitForFunction(()=>window.testVoices.filter(v=>v.loop&&!v.paused).length===1);
  await page.evaluate(()=>{
    Object.defineProperty(document,"hidden",{configurable:true,value:true});
    document.dispatchEvent(new Event("visibilitychange"));
  });
  assert.ok(await page.evaluate(()=>window.testVoices.every(v=>v.paused)));
  await page.evaluate(()=>{delete document.hidden;document.dispatchEvent(new Event("visibilitychange"))});
  await page.waitForFunction(()=>window.testVoices.some(v=>v.loop&&!v.paused));
  await page.evaluate(()=>{
    const track=window.testVoices.find(v=>v.loop&&!v.paused);
    track.currentTime=track.duration-.35;
  });
  await page.waitForFunction(()=>window.testVoices.some(v=>v.loop&&!v.paused&&v.currentTime>.35&&v.currentTime<4)&&window.outputLevel?.()>.00001);
  await page.getByText(`Клиент ${version} · Сервер ${version}`).waitFor();
  for(const path of ["/","/health","/assets/0513/stride.png"]){
    const res=await page.request.get(url+path);
    assert.equal(res.status(),200);
    assert.equal(res.headers()["cache-control"],path.startsWith("/assets")?"no-cache":"no-store");
  }
  await shot("versions");
  await page.route("**/health",r=>r.fulfill({json:{version:"9.9.9"}}));
  await page.evaluate(()=>document.dispatchEvent(new Event("visibilitychange")));
  await page.getByText("Перезагрузить игру",{exact:true}).waitFor();
  await page.unroute("**/health");
  await page.evaluate(()=>document.dispatchEvent(new Event("visibilitychange")));
  await page.getByText(`Клиент ${version} · Сервер ${version}`).waitFor();
  await page.getByRole("button",{name:"Готово",exact:true}).click();
  await page.getByRole("button",{name:"Женщина",exact:true}).click();
  // The former legacy craftsman is now an exact shared rig; keep the real onboarding route.
  await page.getByRole("button",{name:"Ремесленница",exact:true}).click();
  const savedHeroPortrait=await page.locator(".hero-preview .portrait").getAttribute("src");
  assert.ok(savedHeroPortrait?.includes("/portrait_f_"));
  await shot("create");
  for(let i=0;i<2;i++)await page.getByRole("button",{name:"Продолжить",exact:true}).click();
  await page.getByText("Начать историю").click();
  await page.locator('button[data-goal-fixture141="stove"]').click();
  await page.getByText("«Где я?»").waitFor();await shot("story");
  // Reload only after the server has acknowledged the choice.
  const answer=page.waitForResponse(r=>r.url().endsWith("/v030/command") && r.request().method()==="POST");
  await page.getByText("«Где я?»").click();
  assert.equal((await answer).status(),200);
  await page.getByText(/Хорошо. Подойду/).waitFor();
  await page.reload({waitUntil:"domcontentloaded"});
  await page.getByText(/Хорошо. Подойду/).waitFor();
  assert.equal(await page.evaluate(()=>JSON.parse(localStorage.getItem("shron.audio.v1")).music),0);
  assert.ok(sounds.some(url=>url.endsWith("09-prologue.mp3")));
  assert.ok(sounds.some(url=>url.endsWith("ui-click.mp3")));
  console.log("Production MP3 lifecycle passed",process.argv[2]);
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
    const firstMap=page.getByRole("dialog",{name:"Живая карта долины"});
    const departure=firstMap.locator('[data-map-action="depart-first142"]');
    if(await firstMap.isVisible()){
      await departure.click();
      await page.locator(".forest").waitFor();
      continue;
    }
    const button=page.locator("[data-goal-dialogue141] button,footer button.primary").first();
    await button.waitFor();
    const label=await button.innerText();
    console.log(label);
    if(label.includes("Поддерживать"))await shot("night");
    if(label.includes("Осмотреть верстак"))await shot("tools");
    if(label.includes("Искать ключ"))await shot("fire");
    await button.click();
    if(label.includes("Открыть карту")){await departure.click();await page.locator(".forest").waitFor();}
    await page.waitForFunction(()=>!document.querySelector(".story-panel button:disabled,footer button:disabled"));
  }
  await page.locator(".home").waitFor();
  await page.reload({waitUntil:"domcontentloaded"});
  await page.locator(".home").waitFor();
  assert.equal(await page.locator(".create").count(),0);
  const world=page.getByRole("dialog",{name:"Живая карта долины"});
  const travelMap=async entry=>{
    await entry.click();
    await world.waitFor();
    assert.equal(await page.locator(".prep").count(),0,"No second menu before the road");
  };
  const mapPlace=name=>world.getByRole("button",{name:new RegExp("^"+name+" · ")})
    .and(world.locator(name==="Заросшая опушка"?'[data-area="overgrown_edge"]':'[data-area^="REG_045_"]'));
  const mapAction=id=>world.locator(`[data-map-action="${id}"]`).first();
  const mapCard=world.locator("[data-area-sheet]");
  const closeCard=async()=>{
    await world.getByRole("button",{name:"Свернуть сведения",exact:true}).click();
    await mapCard.waitFor({state:"detached"});
  };
  const closeMap=async()=>{
    await world.getByRole("button",{name:"Закрыть карту",exact:true}).click();
    await world.waitFor({state:"detached"});
  };
  const choose=async name=>{
    const location=mapPlace(name);
    // The projected surface auto-zooms after selection; keyboard is the
    // accessible path when another marker is outside the zoomed viewport.
    await location.focus();
    await location.press("Enter");
    await mapCard.getByRole("heading",{name,exact:true}).waitFor();
    return location;
  };
  const firstRoad=page.locator('[data-goal141="forest"]');
  await firstRoad.waitFor();
  const reportPattern="**/v030/snapshot";
  const sampleJournal=async route=>{
    const response=await route.fetch();
    const snapshot=await response.json();
    snapshot.roads.last="Таинственные следы у убежища · Первая запись";
    snapshot.roads.hints=["Таинственные следы у убежища · Каменная межа",
      "Ложные воспоминания · Мёртвая деревня",
      "Предательство союзника · Затопленная мельница · ночью"];
    await route.fulfill({response,json:snapshot});
  };
  await page.route(reportPattern,sampleJournal);
  await page.reload({waitUntil:"domcontentloaded"});
  await page.locator(".home .book").click();
  const routeChronicle=page.getByRole("dialog",{name:"Летопись",exact:true});
  await routeChronicle.waitFor();
  await routeChronicle.getByRole("button",{name:"Нити судьбы",exact:true}).click();
  const travelNotes=routeChronicle.getByRole("group",{name:"Путевые записи"});
  const journalEntry=travelNotes.locator("details").filter({hasText:"Последняя запись"});
  const fate=travelNotes.locator("details").filter({hasText:"Нити судьбы"});
  await journalEntry.locator("summary").waitFor();
  assert.equal(await journalEntry.evaluate(el=>el.open),false);
  assert.match(await journalEntry.locator("summary").innerText(),/Таинственные следы/);
  assert.equal(await fate.evaluate(el=>el.open),false);
  assert.match(await fate.locator("summary").innerText(),/0\/12 · 3 след(?:а|\.)/);
  assert.equal(await fate.getByText(/Предательство союзника/).isVisible(),false);
  await fate.locator("summary").focus();
  await fate.locator("summary").press("Enter");
  await fate.getByText(/Предательство союзника/).waitFor();
  assert.equal(await fate.evaluate(el=>el.open),true);
  await fate.locator("summary").press("Enter");
  assert.equal(await fate.evaluate(el=>el.open),false);
  if(process.env.EXPEDITION_STYLE_SHOT)await shot("expedition-notes");
  await page.unroute(reportPattern,sampleJournal);
  await page.reload({waitUntil:"domcontentloaded"});
  await firstRoad.waitFor();
  const openingActions=[];
  const recordOpening=request=>{
    if(request.url().endsWith("/v030/command"))openingActions.push(request.postDataJSON().action);
  };
  page.on("request",recordOpening);
  await travelMap(page.locator(".home .map"));
  assert.equal(await mapCard.count(),0,"Do not preselect or depart through the first-road shortcut");
  const firstPlace=await choose("Чернолесье");
  assert.equal(await firstPlace.getAttribute("data-goal"),"true");
  assert.match(await mapCard.innerText(),/Чернолесье/);
  await mapAction("depart-road").waitFor();
  assert.ok(await mapAction("depart-road").isEnabled());
  assert.deepEqual(openingActions,[]);
  assert.equal(await page.locator(".forest").count(),0);
  page.off("request",recordOpening);
  await closeMap();
  await firstRoad.waitFor();
  if(process.env.FIRST_ROAD_SHOT)await shot("first-road");
  await page.locator(".layered .fixture .prop").first().waitFor();
  const hearthFixtures=page.locator(".layered .fixture");
  assert.equal(await hearthFixtures.count(),5);
  assert.equal(await page.locator(".layered .fixture:not(.chest) .prop").count(),4);
  const chestProps=page.locator(".layered .fixture.chest .prop");
  assert.equal(await chestProps.count(),2);
  assert.deepEqual(await chestProps.evaluateAll(images=>images.map(img=>[img.getAttribute("src")?.replace(/^\/assets\/by-content\/[0-9a-f]{24}/,""),getComputedStyle(img).opacity])),[
    ["/assets/071/e2-chest-closed.webp","1"],
    ["/assets/071/e2-chest-open.webp","0"],
  ]);
  assert.equal(await page.locator(".layered .fixture.chest").getAttribute("aria-expanded"),"false");
  await page.locator(".layered .prop,.layered > img.layer").evaluateAll(images=>Promise.all(images.map(i=>i.decode())));
  await page.locator(".layered img[src*='/assets/0511/']").evaluateAll(async imgs=>{
    if(imgs.length!==4)throw Error("D3 missing layers "+imgs.length);
    await Promise.all(imgs.map(i=>i.decode()));
  });
  for(const id of ["stove","door","chest","bed","hatch_stand"]){
    assert(await page.locator(".layered .fixture."+id).evaluate(el=>{
      const b=el.getBoundingClientRect();
      return el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
    }),"occlusion "+id);
  }
  const wallShelf=page.locator(".layered .wall-shelves");
  assert.ok(await wallShelf.evaluate(el=>{
    const shelf=el.getBoundingClientRect(), scene=el.parentElement.getBoundingClientRect();
    const relativeY=(shelf.top-scene.top)/scene.height;
    return Math.abs(relativeY-.44)<=.006 && shelf.left-scene.left<scene.width*.06;
  }),"shelf should be below hanging herbs and on the left wall");
  const fixtures=await page.locator(".layered .stove,.layered .woodpile,.layered .chest").evaluateAll(nodes=>
    Object.fromEntries(nodes.map(el=>[el.classList.contains("woodpile")?"logs":el.classList.contains("stove")?"stove":"chest",
      [parseFloat(el.style.left),parseFloat(el.style.top)]])));
  assert.ok(fixtures.logs[0]<fixtures.stove[0] && fixtures.stove[0]<fixtures.chest[0]);
  assert.ok(fixtures.chest[0]>60 && fixtures.chest[1]<65 && fixtures.logs[1]>65);
  assert.ok(await page.locator(".layered").evaluate(el=>{
    const stove=el.querySelector(".fixture.stove").getBoundingClientRect();
    const logs=el.querySelector(".woodpile").getBoundingClientRect();
    const bed=el.querySelector(".fixture.bed").getBoundingClientRect();
    // The stove PNG has a 16 px transparent left inset in its 224 px image.
    return logs.right<stove.left+stove.width*16/224 && bed.width/el.clientWidth>.44;
  }),"log pile must not intersect stove artwork, and bed is larger");
  const figure=page.locator(".traveller:not(.neighbor) [data-room-hero182]");
  const rig=figure.locator('[data-hero-render="skeletal179d"]');
  await rig.waitFor({state:"visible"});
  assert.equal(await rig.getAttribute("data-hero-preset"),"preset_f_craftsman_0");
  const canvas=rig.locator(".hero179d-canvas");
  assert.equal(await canvas.count(),1);
  assert.ok(await canvas.evaluate(c=>c.width>0&&c.height>0&&c.getContext('2d').getImageData(0,0,c.width,c.height).data.some((v,i)=>i%4===3&&v>128)));
  if(process.argv[2]==="402"){
    // Real governor may choose light under shared CI load. Full mode must animate;
    // static mode must still retain the exact artwork. Never assert D6 canvas
    // while an approved exact character is active.
    const mode=await rig.getAttribute("data-hero-quality");
    assert.ok(["full","light"].includes(mode));
    if(mode==="full"){
      const before=await canvas.evaluate(c=>c.toDataURL());
      await page.waitForFunction(data=>{const r=document.querySelector('.traveller:not(.neighbor) [data-hero-render="skeletal179d"]');return r?.dataset.heroQuality==="light"||r?.querySelector("canvas")?.toDataURL()!==data},before);
    }
    await page.emulateMedia({reducedMotion:"reduce"});
    await page.waitForFunction(()=>document.querySelector('.traveller:not(.neighbor) [data-hero-render="skeletal179d"]')?.dataset.heroQuality==="light");
    await page.waitForTimeout(200);const first=await canvas.evaluate(c=>c.toDataURL());
    await page.waitForTimeout(300);assert.equal(await canvas.evaluate(c=>c.toDataURL()),first);
    await page.emulateMedia({reducedMotion:"no-preference"});
    await rig.waitFor({state:"visible"});
    console.log("Exact craftsman, static light mode and resume OK");
  }else assert.equal(await rig.getAttribute("data-hero-quality"),"light");
  if(process.argv[2]==="390"){
    await page.evaluate(async names=>{
      for(const name of names){
        const i=new Image();i.src="/assets/0512/"+name+".webp";
        await i.decode();if(i.width!==464||i.height!==155)throw Error(name);
      }
    },["preset_m_hunter_0","preset_m_wanderer_0","preset_m_guardsman_0","preset_m_fisherman_0","preset_f_herbalist_0","preset_f_craftsman_0","preset_f_fisher_0","preset_f_scout_0"]);
    console.log("D6: all eight pose strips decoded");
  }
  await shot("hut");
  await page.locator(".talk-key").click();
  const chat=page.locator(".hut-talk");
  const line="У печи <img src=x onerror=alert()> "+process.argv[2];
  await chat.locator("input").fill(line);
  await chat.getByText("Послать").click();
  await chat.getByText(line,{exact:true}).waitFor();
  assert.equal(await chat.locator("img").count(),0);
  assert.ok(await chat.evaluate(el=>el.scrollWidth<=el.clientWidth+1));
  await chat.getByText("Свернуть").click();
  await page.reload({waitUntil:"domcontentloaded"});
  await page.locator(".talk-key").click();
  await chat.getByText(line,{exact:true}).waitFor();
  assert.equal(await chat.getByText(line,{exact:true}).count(),1);
  await chat.getByText("Свернуть").click();
  console.log("051: mobile chat text, reload and deduplication",process.argv[2]);
  const approach=page.waitForResponse(r=>r.url().endsWith("/v030/command"));
  await page.locator(".fixture.bed").click();
  const walk=await approach;
  assert.equal(walk.request().postDataJSON().action,"bed_open");
  assert.equal((await walk.json()).arrived,"bed_open");
  const bed=page.getByRole("dialog",{name:"Лежанка"});
  await bed.waitFor();
  assert.ok(await bed.locator("img").evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
  await shot("bed-rest");
  const resting=page.waitForResponse(r=>r.url().endsWith("/v030/command")&&r.request().postDataJSON().action==="rest");
  await bed.getByRole("button",{name:"Отдохнуть",exact:true}).click();
  assert.equal((await resting).status(),200);
  await bed.getByRole("status").waitFor();
  await bed.getByRole("button",{name:"Закрыть"}).click();
  await bed.waitFor({state:"detached"});
  await page.waitForFunction(()=>!document.querySelector("footer button:disabled"));
  const fire=await page.locator(".hearth-scene").getAttribute("data-fire");
  assert.ok(["cold","prepared","burning","dying","damaged"].includes(fire));
  assert.equal(await page.locator(".flames").count(),["burning","dying"].includes(fire)?1:0);
  await page.locator(".home .book").click();
  const personalChronicle=page.getByRole("dialog",{name:"Летопись",exact:true});
  await personalChronicle.waitFor();
  assert.ok(await personalChronicle.locator(".chronicle-cover img").evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
  assert.ok(await personalChronicle.locator(".chronicle-pages").evaluate(el=>el.scrollWidth<=el.clientWidth+1));
  assert.ok(await personalChronicle.locator(".chronicle-timeline li").count()>0);
  const event=personalChronicle.locator("details.chronicle-entry").first();
  if(await event.count()){
    await event.locator("summary").click();
    assert.ok(await event.locator("p").isVisible());
    await event.locator("summary").click();
    assert.equal(await event.locator("p").isVisible(),false);
  }
  await personalChronicle.getByRole("button",{name:"Характер"}).click();
  await personalChronicle.getByText("Ведун",{exact:true}).waitFor();
  await personalChronicle.getByRole("button",{name:"Чертежи"}).click();
  await personalChronicle.getByRole("region",{name:"Чертежи"}).waitFor();
  await personalChronicle.getByRole("button",{name:"Записи"}).click();
  await shot("chronicle");
  await personalChronicle.getByRole("button",{name:"Закрыть"}).click();
  await personalChronicle.waitFor({state:"detached"});
  await page.locator(".home .hut").click();
  await page.locator(".community").waitFor();
  await page.getByText("Летопись избы",{exact:true}).click();
  assert.equal(await page.locator(".chronicle-hut").evaluate(el=>el.open),true);
  assert.ok(await page.locator(".chronicle-hut summary img").first().evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
  await page.getByText("Летопись избы",{exact:true}).click();
  assert.ok(await page.getByRole('heading',{name:/Общая лавка/}).isVisible());
  await page.locator(".kin button").first().click();
  await page.locator(".kin-detail").waitFor();
  await page.locator(".kin img").evaluateAll(list=>Promise.all(list.map(i=>i.decode())));
  await shot("council");
  await page.locator(".council button").nth(1).click();
  await page.getByText(/Получить сухой сук/).click();
  await page.getByText(/По одному в день/).waitFor();
  await page.getByText("Последние операции").click();
  await shot("stock");
  assert.doesNotMatch(await page.locator(".community").innerText(),/[a-z]+_[a-z]+|rags/);
  await page.locator(".wax-close").click();

  // Local fixture matches the broken-door night screen regardless of wall-clock phase.
  // The actual duty mutation still goes through /night/duty and is restored below.
  const councilPatterns=["**/hut/snapshot","**/auth/telegram","**/night/duty"];
  let previewNight=true;
  const nightHut=snapshot=>{ snapshot.hut.phase="NIGHT"; snapshot.hut.door_hp=0; };
  await page.routeWebSocket("**/ws/hut/**",ws=>{
    const server=ws.connectToServer();
    server.onMessage(message=>{
      if(previewNight){
        const frame=JSON.parse(String(message));
        if(frame.type==="HUT_SNAPSHOT"){nightHut(frame.payload);ws.send(JSON.stringify(frame));return;}
      }
      ws.send(message);
    });
  });
  const nightPreview=async route=>{
    const response=await route.fetch();
    const json=await response.json();
    const snapshot=json.snapshot??json;
    nightHut(snapshot);
    await route.fulfill({response,json});
  };
  for(const pattern of councilPatterns)await page.route(pattern,nightPreview);
  await page.reload({waitUntil:"domcontentloaded"});
  await page.locator(".home .hut").click();
  const projects=page.locator(".hut-projects");
  await projects.getByRole("heading",{name:"Дверь выбита"}).waitFor();
  assert.match(await projects.innerText(),/Нужно сучьев · 17/);
  const doorFold=projects.locator(".hut-fold").filter({hasText:"О двери"});
  assert.equal(await doorFold.evaluate(el=>el.open),false);
  await doorFold.locator("summary").click();
  assert.ok(await doorFold.getByText(/Твой вклад за всё время/).isVisible());
  await doorFold.locator("summary").click();
  assert.equal(await doorFold.evaluate(el=>el.open),false);
  assert.ok(await projects.getByRole("heading",{name:"Общая лавка"}).isVisible());
  if(process.env.HUT_COMMUNITY_SHOTS)await shot("community-cards");
  await page.locator(".council button").nth(2).click();
  const board=page.getByRole("group",{name:"Дежурство"});
  await board.waitFor();
  assert.equal(await board.getByRole("button").count(),4);
  assert.equal(await page.locator(".community select").count(),0);
  assert.equal(await board.locator('[aria-pressed="true"]').count(),1);
  const original=await board.locator('[aria-pressed="true"]').getAttribute("data-duty");
  const target=original==="WATCH_GUARD"?"HEARTH_MEDIC":"WATCH_GUARD";
  const setDuty=async (duty,key=false)=>{
    const choice=board.locator('[data-duty="'+duty+'"]');
    const changed=page.waitForResponse(r=>r.url().endsWith("/night/duty"));
    if(key)await choice.press("Enter");
    else await choice.click();
    const saved=await changed;
    assert.equal(saved.status(),200);
    assert.deepEqual(saved.request().postDataJSON(),{duty});
    assert.equal((await saved.json()).result.night_duty,duty);
    await board.locator('[data-duty="'+duty+'"][aria-pressed="true"]:enabled').waitFor();
    assert.equal(await board.locator('[aria-pressed="true"]').count(),1);
  };
  await setDuty(target);
  if(process.env.HUT_COMMUNITY_SHOTS)await shot("community-duty");
  await setDuty(original,true);
  await page.locator(".community summary").filter({hasText:"Подкоп"}).click();
  assert.ok(await page.getByRole("button",{name:"Ослабить следующую волну"}).isVisible());
  await page.locator(".community summary").filter({hasText:"Рейд"}).click();
  assert.ok(await page.getByRole("button",{name:/Готов к рейду/}).isVisible());
  previewNight=false;
  for(const pattern of councilPatterns)await page.unroute(pattern,nightPreview);
  await page.reload({waitUntil:"domcontentloaded"});
  openingActions.length=0;
  page.on("request",recordOpening);
  await travelMap(page.locator(".home .map"));
  const regions=["Чернолесье","Гнилая топь","Заброшенный погост","Мёртвая деревня",
    "Каменная межа","Затопленная мельница","Капище расколотого Идола","Разлом под корнями"];
  const regularPoints=world.locator('.world093__point[data-area^="REG_045_"]');
  assert.equal(await regularPoints.count(),8);
  assert.equal(await world.locator('.world093__point[data-area^="REG_045_"][data-side="true"]').count(),3);
  assert.equal(await world.getByRole("group",{name:"Путевые записи"}).count(),0,"Long journal content belongs in the Chronicle");
  assert.equal(await world.getByRole("button",{name:"Ближние тропы",exact:true}).count(),0,"Do not open legacy route list");
  for(const name of regions){
    const place=await choose(name);
    assert.equal(await place.getAttribute("aria-pressed"),"true");
    assert.equal(await world.locator('.world093__point[aria-pressed="true"]').count(),1);
    assert.match(await mapCard.locator(".world093__badge").innerText(),/Опасность/);
    const art=mapCard.locator("img").first();
    assert.ok(await art.evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
    await closeCard();
  }
  await choose("Капище расколотого Идола");
  assert.match(await mapCard.locator(".world093__lock").innerText(),/закрыт|маршрут|поход|след/i);
  const checklist=mapCard.getByRole("region",{name:"Условия маршрута"});
  await checklist.waitFor();
  assert.match(await checklist.innerText(),/0 из 3[\s\S]*след Хранителей/i);
  assert.match(await checklist.innerText(),/исправная броня/i);
  assert.equal(await checklist.getByRole("checkbox",{name:/след Хранителей/i}).getAttribute("aria-checked"),"false");
  assert.equal(await mapAction("depart-road").count(),0);
  if(process.env.MAP_SHOTS)await shot("map-locked");
  await closeCard();
  await choose("Чернолесье");
  await mapCard.locator(".world093__loot").waitFor();
  assert.ok(await mapCard.locator(".world093__loot").evaluate(el=>
    [el.textContent,...[...el.querySelectorAll("[aria-label],[title],img[alt]")].flatMap(n=>[n.getAttribute("aria-label"),n.title,n.alt])]
      .filter(Boolean).join(" ").includes("Сухой сук")));
  assert.ok(await mapAction("depart-road").isEnabled());
  assert.ok(await mapAction("depart-road").evaluate(el=>{
    const a=el.getBoundingClientRect();
    const sheet=el.closest("[data-area-sheet]").getBoundingClientRect();
    return a.top>=sheet.top && a.bottom<=sheet.bottom&&a.bottom<=innerHeight+1;
  }),"Primary CTA must be visible without scrolling");
  if(process.env.MAP_SHOTS)await shot("map-finds");
  await closeCard();
  await shot("prep");
  await choose("Заросшая опушка");
  assert.deepEqual(openingActions,[],"Map browsing is read-only, even for an open trail");
  const departTrail=page.waitForRequest(r=>r.method()==="POST"&&r.url().endsWith("/v030/command")&&r.postDataJSON()?.action==="depart:overgrown_edge");
  await mapAction("depart-side").click();
  await departTrail;
  assert.deepEqual(openingActions,["depart:overgrown_edge"],"Exactly one explicit trail command");
  page.off("request",recordOpening);
  await page.getByText(/Идти по следу/).click();
  await page.getByRole("button",{name:"Отступить",exact:true}).waitFor();

  await shot("risk");
  const response=page.waitForResponse(r=>r.url().endsWith("/v030/snapshot"));
  await page.reload({waitUntil:"domcontentloaded"});
  const trip=(await (await response).json()).edge;
  await page.locator(".forest").waitFor();
  for(const [css,val] of [[".heart",trip.hp],[".energy",trip.energy]])
    assert.equal(Number(await page.locator(css).getAttribute("aria-valuenow")),val);
  await page.getByRole("button",{name:"Отступить",exact:true}).click();
  await page.getByText(/Ты обошёл/).waitFor();
  await page.getByRole("button",{name:"Вернуться домой",exact:true}).click();
  const returnDialog=page.getByRole("dialog",{name:"Вернулся в схрон"});
  await returnDialog.waitFor();
  await returnDialog.getByText("Ничего не принесено.").waitFor();
  assert.ok(await returnDialog.evaluate(dialog=>{
    const d=dialog.getBoundingClientRect();
    const h=dialog.querySelector("h2").getBoundingClientRect();
    const a=dialog.querySelector(".return-actions").getBoundingClientRect();
    return d.top>=0 && d.bottom<=innerHeight+1 && h.bottom<a.top
      && [...dialog.querySelectorAll("button")].every(button=>button.getBoundingClientRect().height>=44);
  }));

  await shot("return-empty");
  await returnDialog.getByRole("button",{name:"Закрыть",exact:true}).click();
  await returnDialog.waitFor({state:"detached"});
  await page.locator(".home").waitFor();
  await travelMap(page.locator(".home .map"));
  await choose("Чернолесье");
  await mapAction("depart-road").click();
  await page.locator('.travel094 [data-journey-action="path"]').filter({hasText:"Чернолесье"}).click();
  await page.getByRole("button",{name:"Отступить",exact:true}).waitFor();
  await page.locator(".trip-progress").waitFor();
  const tripGear=page.getByRole("dialog",{name:"Снаряжение и припасы",exact:true});
  await tripGear.waitFor({state:"hidden"});
  await page.getByRole("button",{name:"Снаряжение и припасы",exact:true}).click();
  await tripGear.waitFor();
  await tripGear.getByRole("button",{name:"Закрыть снаряжение",exact:true}).click();
  await tripGear.waitFor({state:"hidden"});
  assert.ok(await page.getByRole("button",{name:"Отступить",exact:true}).isVisible());
  if(process.env.EXPEDITION_STYLE_SHOT)await shot("expedition-event");
  await shot("road");
  const resumed=page.waitForResponse(r=>r.url().endsWith("/v030/snapshot"));
  await page.reload({waitUntil:"domcontentloaded"});
  assert.equal((await (await resumed).json()).edge.road,true);
  await page.locator(".forest").waitFor();
  assert.equal(await firstRoad.count(),0);
  await page.getByRole("button",{name:"Отступить",exact:true}).click();
  const retreatReceipt=page.locator("[data-decision-result163]");
  await retreatReceipt.locator(".story220-prose > p").filter({hasText:/Ты оставил опасное место позади/}).waitFor();
  assert.equal(await retreatReceipt.getByRole("button",{name:"Прочитать итог полностью"}).count(),0);
  const retreatDelta=retreatReceipt.locator(".decision163-effects button").first();
  if(await retreatDelta.count()){
    await retreatDelta.click();
    const retreatChoice=page.getByRole("dialog",{name:"Изменения после решения"}).locator(".decision163-choice");
    await retreatChoice.waitFor();assert.equal((await retreatChoice.textContent()).trim(),"Отступить");
    await page.getByRole("button",{name:"Закрыть итог решения"}).click();
  }
  await page.getByRole("button",{name:"Вернуться домой",exact:true}).click();
  await returnDialog.waitFor();
  await returnDialog.getByRole("button",{name:"Открыть рюкзак",exact:true}).click();
  await returnDialog.waitFor({state:"detached"});
  await page.locator(".pack-art").waitFor();
  await page.locator(".wax-close").click();
  await firstRoad.waitFor(); // Retreat did not qualify; the next goal survives reload.
  const snapshotPattern="**/v030/snapshot";
  const progressed=async route=>{
    const response=await route.fetch();
    const snapshot=await response.json();
    assert.equal(snapshot.roads.completed,0);
    // The existing server settlement tests cover actual credit. Here verify the
    // real client switches its goal upon receiving the credited projection.
    snapshot.roads.completed=1;
    snapshot.chronicleBook.objective="mire_talk";
    // The main-campaign projection is now authoritative; simulate the
    // matching confirmed story update rather than only the legacy caption.
    if(snapshot.campaign171) snapshot.campaign171.goal={id:"mire_talk",where:"Изба · Борислав",action:"Поговорить о старой гати",why:"Узнать, что искать в Топи.",kind:"elder"};
    await route.fulfill({response,json:snapshot});
  };
  await page.route(snapshotPattern,progressed);
  await page.reload({waitUntil:"domcontentloaded"});
  await page.getByRole("button",{name:"Вылазка",exact:true}).waitFor();
  await page.locator('[data-goal141="mire_talk"]').waitFor();
  assert.equal(await firstRoad.count(),0);
  await page.unroute(snapshotPattern,progressed);
  await page.reload({waitUntil:"domcontentloaded"});
  await firstRoad.waitFor();
  if(process.env.GITHUB_ACTIONS==="true"&&process.env.SHRON_TREASURES_RECORD==="1"&&process.argv[2]==="390"){
    try{
      const fs=await import("node:fs");
      const dir=fs.mkdtempSync(process.env.RUNNER_TEMP+"/shron-treasures-");
      const frames=[];
      let last=0, accepting=true;
      metric.on("Page.screencastFrame",({data,sessionId,metadata})=>{
        void metric.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
        const t=metadata.timestamp||Date.now()/1000;
        if(!accepting||frames.length>=400||t-last<0.11)return;
        last=t;
        const path=dir+"/"+frames.length+".jpg";
        fs.writeFileSync(path,Buffer.from(data,"base64"));
        frames.push({path,t});
      });
      await metric.send("Page.startScreencast",{format:"jpeg",quality:65,maxWidth:390,maxHeight:844,everyNthFrame:2});
      page.treasuresRecorder={fs,dir,frames,stop:()=>{accepting=false}};
    }catch(e){console.warn("Optional recording unavailable:",e.message)}
  }
  await page.locator(".home .bag").click();
  const bagDialog=page.getByRole("dialog",{name:"Сумка и снаряжение"});
  await bagDialog.locator(".pack-grid .pack-tile").first().waitFor();
  await page.locator(".pack-art img").evaluate(img=>img.decode());
  const bagTabs=page.locator(".carry-tabs button");
  assert.equal(await bagTabs.count(),2);
  assert.equal(await bagTabs.locator("img").count(),2);
  for(const tab of await bagTabs.all())assert.ok(await tab.evaluate(el=>el.clientHeight>=44&&el.scrollWidth<=el.clientWidth+1));

  await bagDialog.getByRole("button",{name:"Порядок предметов"}).click();
  const sort074=page.getByLabel("Сортировка");
  await sort074.selectOption("quantity");
  const quantities074=await page.locator(".pack-grid .pack-tile > b").allTextContents();
  assert.ok(quantities074.map(s=>Number(s.slice(1))).every((n,i,a)=>i===0||n<=a[i-1]));
  await sort074.selectOption("original");
  await bagDialog.getByRole("button",{name:"Порядок предметов"}).click();
  const cat074=page.getByRole("navigation",{name:"Категория предметов"});
  const allCount074=await bagDialog.locator(".pack-grid .pack-tile").count();
  const resources074=cat074.getByRole("button",{name:"Сырьё"});
  await resources074.click();
  assert.equal(await resources074.getAttribute("aria-pressed"),"true");
  const resourceCount074=await bagDialog.locator(".pack-grid .pack-tile").count();
  assert.ok(resourceCount074>0&&resourceCount074<allCount074);
  await cat074.getByRole("button",{name:"Все вещи"}).click();
  assert.equal(await bagDialog.locator(".pack-grid .pack-tile").count(),allCount074);
  await shot("bag");
  await page.locator(".pack-tile").first().click();
  await page.locator(".inspect-item").waitFor();
  assert.ok(await page.getByRole("button",{name:"Свернуть описание"}).locator("svg").isVisible());

  await shot("inspect");
  await page.locator(".carry-tabs button").last().click();
  assert.equal(await page.locator(".kit button[data-slot]").count(),9);
  assert.ok(await page.locator('.kit button[data-slot="CLOAK"]').isVisible());
  const dressed=page.locator('.kit [data-hero-render="skeletal179d"]');
  await dressed.waitFor({state:"visible"});
  assert.equal(await dressed.getAttribute("data-hero-preset"),"preset_f_craftsman_0");
  assert.equal(await dressed.locator("canvas").count(),1);
  assert.ok(savedHeroPortrait?.includes("/hero185/portrait_f_craftsman.webp"));
  assert.equal(await page.locator(".kit-silhouette").count(),0);
  await shot("gear");
  await page.locator(".kit button[data-slot]").first().click();
  assert.equal(await page.locator(".kit button[data-slot][aria-pressed=true]").count(),1);
  await page.locator(".wax-close").click();
  if(process.env.SHRON_COMBINED_QA==="1"){
    const {execFileSync}=await import("node:child_process");
    const {fileURLToPath}=await import("node:url");
    execFileSync("python",[fileURLToPath(new URL("./combined060_seed.py",import.meta.url)),process.argv[2]]);
    await page.reload({waitUntil:"domcontentloaded"});
    await firstRoad.waitFor();
  }
  for(const selector of [".fixture.chest",".fixture.stove"]){
    const testLate=selector===".fixture.chest" && process.env.SHRON_COMBINED_QA==="1";
    const hutPattern="**/hut/snapshot";
    let releaseLate, captureLate, stale;
    const holdLate=new Promise(resolve=>{releaseLate=resolve});
    const capturedLate=new Promise(resolve=>{captureLate=resolve});
    const delayLate=async route=>{
      if(stale)return route.continue();
      const response=await route.fetch();
      stale=await response.json();
      captureLate();
      await holdLate;
      await route.fulfill({response,headers:{...response.headers(),"x-shron-qa":"old-snapshot"}});
    };
    if(testLate)await page.route(hutPattern,delayLate);
    await page.locator(selector).click();
    await page.locator(".oak-modal").waitFor();
    if(selector===".fixture.chest"){await page.locator('.chest img[src$="/open.png"], .chest img.lid-open[data-open=true]').waitFor({state:"attached"});await page.locator(".coffer-art").evaluate(img=>img.decode());
      const layeredLid=page.locator(".layered .fixture.chest .lid-open");
      if(await layeredLid.count()){
        assert.equal(await layeredLid.evaluate(img=>getComputedStyle(img).opacity),"1");
        assert.equal(await page.locator(".layered .fixture.chest .prop:not(.lid-open)").evaluate(img=>getComputedStyle(img).opacity),"0");
        assert.equal(await page.locator(".layered .fixture.chest").getAttribute("aria-expanded"),"true");
      }
      const stock=page.locator(".coffer-tray .stock");
      await stock.waitFor();
      if(testLate){
        try {
          await Promise.race([capturedLate,new Promise((_,reject)=>setTimeout(()=>reject(new Error("no background hut snapshot")),3000))]);
          assert.equal(await page.locator("main.hearth").getAttribute("aria-busy"),"false");
          await page.getByRole("button",{name:"Рюкзак",exact:true}).click();
          const selectable=stock.getByRole("button",{name:"Зола ×1",exact:true});
          await selectable.waitFor();
          const codeBefore=(await selectable.getAttribute("aria-label")).replace(/ ×\d+$/,"");
          await selectable.click();
          const request=page.waitForResponse(r=>r.url().endsWith("/hut/community")&&r.request().method()==="POST");
          await page.getByRole("button",{name:"Внести в ларь · 1 шт.",exact:true}).click();
          const response=await request;
          assert.equal(response.status(),200);
          const key=response.request().postDataJSON().code;
          assert.equal(key,"ash_dust");
          const live=(await response.json()).snapshot;
          const count=s=>s.me.inventory.filter(i=>i.template_code===key).reduce((n,i)=>n+i.quantity,0);
          assert.equal(count(live),count(stale)-1);
          assert.equal(live.hut.shared_storage[key],(stale.hut.shared_storage[key]||0)+1);
          const rendered=()=>stock.locator("button").evaluateAll(items=>items.map(el=>el.getAttribute("aria-label")));
          const expected=count(live)?codeBefore+" ×"+count(live):null;
          const applied=()=>page.waitForFunction(([label,qty])=>{
            const values=[...document.querySelectorAll(".coffer-tray .stock button")].map(el=>el.getAttribute("aria-label"));
            return qty ? values.includes(qty) : !values.some(value=>value?.startsWith(label+" ×"));
          },[codeBefore,expected],{timeout:1500});
          await applied();
          const arrived=page.waitForResponse(r=>r.url().endsWith("/hut/snapshot")&&r.headers()["x-shron-qa"]==="old-snapshot",{timeout:2500});
          releaseLate();
          await (await arrived).finished();
          await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
          const after=await rendered();
          assert.equal(after.includes(codeBefore+" ×"+count(stale)),false,"late server snapshot rolled back the deposited item");
          if(expected)assert.ok(after.includes(expected));
          await shot("late-snapshot");
          await page.getByRole("button",{name:"Ларь",exact:true}).click();
          console.log("Combined late /hut/snapshot arrived after real item transfer without rolling it back",process.argv[2]);
        } finally {
          releaseLate();
          await page.unroute(hutPattern,delayLate);
        }
      }
      assert.ok(await stock.evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(" ").length>=4&&el.scrollWidth<=el.clientWidth+1));
      assert.doesNotMatch(await stock.innerText(),/×0\b|Дверь/);
      assert.equal(await page.locator(".coffer-tray .socket img[hidden]").count(),0);
      await shot("chest");
      await page.locator(".chest-tabs button").nth(1).click();
      await page.locator(".transfer-details").waitFor();
      await shot("receive");
      await page.locator(".chest-tabs button").nth(2).click();
      if(await stock.locator("button").count()){
        await stock.locator("button").first().click();
        await page.getByText("Внести в ларь · 1 шт.").waitFor();
      }
      await shot("deposit");}
    await page.locator(".wax-close").click();
    if(selector===".fixture.stove"){
      const foreground=await page.locator(".layered").evaluate(scene=>{
        const hero=scene.querySelector(".traveller:not(.neighbor)"), stove=scene.querySelector(".fixture.stove");
        return {foot:Math.round(parseFloat(hero.style.top)*9.6), order:Number(getComputedStyle(hero).zIndex),
          plinth:Number(getComputedStyle(stove).zIndex), anchor:Math.round(parseFloat(stove.style.top)*9.6)};
      });
      assert.equal(foreground.foot,651);
      assert.ok(foreground.order>foreground.plinth && foreground.plinth<foreground.anchor,
        "hero in front of stove must not be hidden by art padding: "+JSON.stringify(foreground));
      await shot("stove-front");
    }
  }
  const spritePreset=await figure.getAttribute("data-room-hero182");
  const doorCall=page.waitForResponse(r=>r.url().endsWith("/v030/command")&&r.request().postDataJSON().action==="door");
  await travelMap(page.locator(".fixture.door"));
  const walked=await doorCall;
  assert.equal(walked.status(),200);
  assert.equal((await walked.json()).arrived,"door");
  assert.equal(await figure.getAttribute("data-room-hero182"),spritePreset);
  // Authoritative route-facing element is the traveller root for both the legacy strip and the shared rig; fallback may be nested during acquisition.
  if(process.argv[2]==="402")assert.equal(await page.locator(".traveller:not(.neighbor) > .facing").getAttribute("data-face"),"right");
  await choose("Чернолесье");
  await mapAction("depart-road").waitFor();
  await closeMap();
  let unblockVault,vaultRequest;
  if(process.argv[2]==="390"){
    const vaultGate=new Promise(resolve=>{unblockVault=resolve});
    await page.route("**/assets/056/vault.jpg",async route=>{await vaultGate;await route.continue()});
    await page.reload({waitUntil:"domcontentloaded"});
    await page.locator(".hatch_stand").waitFor();
    assert.equal(await page.locator(".workshop").count(),0);
    vaultRequest=page.waitForRequest("**/assets/056/vault.jpg");
  }
  const prefetch=process.argv[2]==="390" ? page.waitForRequest(r=>r.url().endsWith("/crafting/book")) : undefined;
  await page.locator(".hatch_stand").click();
  if(prefetch)await prefetch; // workbench book begins loading before it is opened
  await page.locator(".stairs").waitFor();
  if(unblockVault){
    await vaultRequest;
    assert.equal(await page.locator(".cellar-passage").count(),0);
    for(const id of ["stairs","workbench"]){
      const button=page.locator(".workshop .fixture."+id);
      assert(await button.evaluate(el=>{
        const b=el.getBoundingClientRect();
        return b.width>=44 && b.height>=44 && el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
      }),id+" blocked by an unfinished image");
    }
    unblockVault();
    console.log("Cellar controls remain usable while the backdrop is still loading");
  }
  // Verify all four original cellar art layers independently of the new door marker.
  const workshop=page.locator(".workshop img[src*='/assets/056/']:not(.floor172-fixture img)");
  assert.equal(await workshop.count(),4);
  await workshop.evaluateAll(list=>Promise.all(list.map(img=>img.decode())));
  for(const id of ["stairs","workbench"]){
    const button=page.locator(".workshop .fixture."+id);
    assert(await button.evaluate(el=>{
      const b=el.getBoundingClientRect();
      return b.width>=44 && b.height>=44 && el.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2));
    }),id+" blocked");
  }
  await shot("cellar");
  assert.ok(await page.locator(".traveller:not(.neighbor)").evaluate(el=>el.offsetTop/el.parentElement.offsetHeight>.8));
  const modal=page.getByRole("dialog",{name:/Верстак/});
  if(process.argv[2]==="390"){
    let releaseBook,requests=0;
    const delayedBook=new Promise(resolve=>{releaseBook=resolve});
    const firstRead=page.waitForRequest(r=>r.url().endsWith("/crafting/book"));
    const holdBook=async route=>{requests++;await delayedBook;await route.continue()};
    await page.route("**/crafting/book",holdBook);
    try{
      await page.reload({waitUntil:"domcontentloaded"});
      await firstRead;
      const started=performance.now();
      await page.locator(".workshop button.workbench").click();
      await modal.getByRole("status").getByText("Открываем книгу рецептов…").waitFor();
      assert.equal(requests,1,"physical bench opening shares the prefetch already in flight");
      console.log("Workbench shows while its first recipe request is held:",Math.round(performance.now()-started),"ms");
    }finally{
      releaseBook();
      await page.unroute("**/crafting/book",holdBook);
    }
  }else{
    await page.reload({waitUntil:"domcontentloaded"});
    await page.locator(".workbench").click();
  }
  await modal.locator(".workshop160-hotspot[data-station=book]").click();
  await modal.locator(".workshop161-recipe-filter>summary").filter({hasText:"Ремесло ·"}).click();
  await page.locator(".guild button").first().waitFor();
  await modal.getByText("Ручная сборка",{exact:true}).click();
  await modal.locator(".wb-grid").waitFor();
  await modal.getByText("Ручная сборка",{exact:true}).click();
  assert.equal(await page.locator(".guild button").count(),7);
  await modal.locator(".workshop160-hotspot[data-station=grindstone]").click();
  const repair=modal.getByRole("region",{name:"Ремонт снаряжения"});
  await repair.waitFor();
  assert.equal(await modal.locator(".wb-grid").count(),0);
  if(await repair.locator(".inv080-repair-pick button").count()){
    await repair.locator(".inv080-repair-pick button").first().click();
    await repair.getByText(/^Прочность · \d+ → \d+$/).waitFor();
    await repair.getByRole("heading",{name:"Материалы для починки"}).waitFor();
  }else await repair.getByText("Нет вещей для починки.",{exact:true}).waitFor();
  await shot("repair");
  await modal.locator(".workshop160-hotspot[data-station=book]").click();
  await modal.locator(".workshop161-recipe-filter>summary").filter({hasText:"Ремесло ·"}).click();
  await page.locator('.guild button[aria-label="Знахарь"]').click();
  await modal.locator(".workshop161-recipe-picker>summary").click();
  await page.locator(".patterns button").last().click();
  await page.locator(".bench-plan .ingredients .goods").first().waitFor();
  assert.equal(await page.locator(".patterns button[aria-pressed=true]").count(),1);
  await modal.locator(".workshop161-recipe-filter>summary").filter({hasText:"Ремесло ·"}).evaluate(el=>el.scrollIntoView({block:"start"}));
  await page.evaluate(()=>Promise.all([...document.querySelectorAll(".practice img")].filter(img=>img.getClientRects().length).map(img=>img.decode())));
  await page.locator(".bench-plan .ingredients li small").filter({hasText:/^(Не хватает · )?\d+\s*\/\s*\d+$/}).first().waitFor();
  await shot("bench");
  await modal.locator(".workshop161-recipe-filter>summary").filter({hasText:"Ремесло ·"}).click();
  await page.locator('.guild button[aria-label="Плотник"]').click();
  await modal.locator(".workshop161-recipe-picker>summary").click();
  assert.ok(await page.locator(".patterns button").filter({hasText:"Основа ·"}).count()>=3);
  await shot("variants");
  await page.locator(".patterns button").first().click();
  const club=modal.getByRole("region",{name:"Выбранный рецепт"});
  assert.ok(await modal.locator(".bench-product img").evaluate(async img=>{await img.decode();return img.naturalWidth>0}));
  await club.getByText(/Прогноз качества/).waitFor();
  const craft=modal.locator(".inv081-craft-dock").getByRole("button",{name:"Смастерить предмет",exact:true});
  assert.ok(await craft.isEnabled(),await club.innerText());
  assert.ok(await craft.evaluate(button=>{const r=button.getBoundingClientRect();return r.top>=0&&r.bottom<=innerHeight+1&&r.height>=44;}),"craft action stays visible within the phone viewport");
  const result=page.waitForResponse(r=>r.url().endsWith("/crafting/craft"));
  await craft.click();
  const crafted=await result;
  assert.equal(crafted.status(),200);
  const payload=await crafted.json();
  assert.equal(payload.result.item.template_code,"knotted_cudgel");
  assert.ok(payload.snapshot.me.inventory.some(i=>i.id===payload.result.item.id),"server snapshot contains the new club");
  const stale=await page.request.fetch(crafted.request());
  assert.equal(stale.status(),409,"stale inventory version must not produce another item");
  const receipt=modal.locator(".bench-receipt");
  await receipt.getByText("Готово · в рюкзаке").waitFor();
  await shot("bench-made");
  if(page.treasuresRecorder){
    const {fs,dir,frames,stop}=page.treasuresRecorder;
    stop();
    try{
      await metric.send("Page.stopScreencast");
      if(frames.length>4){
        const durations=frames.map(({path,t},i)=>"file '"+path+"'\nduration "+Math.min(.7,Math.max(.05,(frames[i+1]?.t??(t+1))-t))+"\n").join("")+"file '"+frames.at(-1).path+"'\n";
        fs.writeFileSync(dir+"/frames.txt",durations);
        const {execFileSync}=await import("node:child_process");
        execFileSync("ffmpeg",["-y","-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",dir+"/frames.txt","-vf","scale=390:844,format=yuv420p","-r","24","-movflags","+faststart",new URL("../docs/044/screens/treasures074-recording-390.mp4",import.meta.url).pathname],{timeout:30000});
      }
    }catch(e){console.warn("Optional recording export unavailable:",e.message)}
    finally{fs.rmSync(dir,{recursive:true,force:true})}
  }
  // 0.8.10 keeps the same action, with the compact visible label "В рюкзак".
  await receipt.getByRole("button",{name:/^(Открыть рюкзак|В рюкзак)$/}).click();
  await page.locator(".pack-grid").waitFor();
  await page.locator(".wax-close").click();
  await page.locator(".stairs").click();
  await page.locator(".hatch_stand").waitFor();
  if(process.argv[2]==="390"){
    await page.evaluate(()=>{
      window.seenRoomMask=false;
      new MutationObserver(()=>{if(document.querySelector(".cellar-passage"))window.seenRoomMask=true})
        .observe(document.body,{childList:true,subtree:true});
    });
    await page.locator(".hatch_stand").click();
    await page.locator(".stairs").waitFor();
    assert.equal(await page.evaluate(()=>window.seenRoomMask),false,"warm return must not show loading mask");
    await page.locator(".stairs").click();
    await page.locator(".hatch_stand").waitFor();
  }
  assert.equal(await page.locator("canvas:not(.stride):not(.hero179d-canvas)").count(),0);
  assert.ok(await page.locator(".hero179d-canvas").count()<=1);
  assert.ok(await page.evaluate(() => window.fullscreenRequested > 0));
  assert.ok(frames.includes("HUT_SNAPSHOT"), JSON.stringify(frames));
  const guest = await page.request.post(url + "/auth/telegram", { data: {} });
  assert.equal(guest.status(), 401);
  assert.equal((await (await page.request.get(url + "/ready")).json()).database_revision, revision);
  if(process.argv[2]==="390" && process.env.GITHUB_ACTIONS==="true"){
    const {execFileSync}=await import("node:child_process");
    const {fileURLToPath}=await import("node:url");
    const ids=execFileSync("python",["../qa/peers051.py"],{
      cwd:fileURLToPath(new URL("../backend/",import.meta.url)),
      env:{...process.env,PYTHONPATH:"."},encoding:"utf8"
    }).trim().split("\n").pop().split(" ").map(Number);
    async function openPeer(id){
      const peer=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true});
      peer.setDefaultTimeout(12000);
      peer.on("pageerror",error=>errors.push(error.message));
      await peer.route("https://telegram.org/**",route=>route.fulfill({contentType:"application/javascript",body:""}));
      await peer.route("https://fonts.googleapis.com/**",route=>route.fulfill({body:""}));
      await peer.addInitScript(initData=>{window.Telegram={WebApp:{initData,platform:"ios",ready(){},expand(){},
        isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},
        disableVerticalSwipes(){},requestFullscreen(){}}}},initData(id));
      await peer.goto(url,{waitUntil:"domcontentloaded"});
      await peer.locator(".home").waitFor();
      return peer;
    }
    const a=await openPeer(ids[0]),b=await openPeer(ids[1]);
    await b.locator(".neighbor small").filter({hasText:"Родан"}).waitFor();
    await a.locator(".fixture.stove").click();
    await b.waitForFunction(()=>{
      const rod=[...document.querySelectorAll(".neighbor")].find(el=>el.querySelector("small")?.textContent?.split(" · ",1)[0]==="Родан");
      return rod && Math.abs(parseFloat(rod.style.left)-187/5.4)<.1 && Math.abs(parseFloat(rod.style.top)-651/9.6)<.1;
    });
    await a.getByText(/Уложить растопку/).click();
    await a.getByText("Высечь искру").click();
    await b.locator(".hearth-scene[data-fire=burning]").waitFor();
    await a.locator(".wax-close").click();
    await a.locator(".hatch_stand").click();
    await a.locator(".stairs").waitFor();
    await b.locator(".neighbor").waitFor({state:"detached"});
    for(const p of [a,b])await p.locator(".talk-key").click();
    for(const [from,to,line] of [[a,b,"Печь горит"],[b,a,"Несу дрова"]]){
      await from.locator(".hut-talk input").fill(line);
      await from.getByText("Послать").click();
      await to.getByText(line,{exact:true}).waitFor();
    }
    await a.reload({waitUntil:"domcontentloaded"});
    await a.locator(".talk-key").click();
    await a.getByText("Несу дрова",{exact:true}).waitFor();
    assert.equal(await a.getByText("Печь горит",{exact:true}).count(),1);
    assert.equal(ids.length,10);
    const clients=[];
    for(const id of ids.slice(2)){
      const res=await fetch(url+"/auth/telegram",{method:"POST",headers:{"content-type":"application/json"},body:JSON.stringify({init_data:initData(id)})});
      assert.equal(res.status,200);
      const {snapshot,access_token}=await res.json();
      const connect=()=>new Promise((resolve,reject)=>{
        const socket=new WebSocket("ws://127.0.0.1:58000/ws/hut/"+snapshot.hut.id,["shron",access_token]);
        const timer=setTimeout(()=>reject(Error("missing snapshot")),10000);
        socket.onerror=()=>reject(Error("peer connection"));
        socket.onmessage=event=>{
          if(JSON.parse(event.data).type==="HUT_SNAPSHOT"){
            clearTimeout(timer);
            resolve(socket);
          }
        };
      });
      clients.push({connect,socket:await connect()});
    }
    const count=async n=>b.waitForFunction(n=>document.querySelectorAll(".neighbor").length===n,n);
    // A is in the cellar. B should see the eight remaining residents.
    await count(8);
    assert.equal(await b.locator(".neighbor .poses").count(),8);
    await b.locator(".neighbor .poses").evaluateAll(list=>Promise.all(list.map(i=>i.decode())));
    await b.getByText("Свернуть",{exact:true}).click();
    await b.locator(".home .hut").click();
    await b.waitForFunction(()=>document.querySelectorAll(".kin button").length===10);
    assert.equal(await b.locator(".kin-face[data-online=true]").count(),10);
    await b.locator(".kin button").first().click();
    await b.locator(".kin-detail").waitFor();
    await b.screenshot({path:new URL("../docs/044/screens/390-kin.png",import.meta.url).pathname});
    await b.locator(".wax-close").click();
    const names=await b.locator(".neighbor small").allTextContents();
    assert.equal(new Set(names).size,8);
    clients[0].socket.close();
    await count(7);
    clients[0].socket=await clients[0].connect();
    await count(8);
    assert.deepEqual((await b.locator(".neighbor small").allTextContents()).sort(),names.sort());
    for(const {socket} of clients)socket.close();
    await count(0);
    console.log("TEN authenticated clients: cellar separation, leave, rejoin and cleanup passed");
    console.log("051 TWO PLAYERS: signed sessions, movement, fire, cellar, two-way chat, reconnect");
  }
  await inventoryFixtures(page,shot);
  assert.deepEqual(errors, []);
  console.log("Mobile Chromium: single scene, fullscreen request, signed initData, WebSocket, stove; storage revision verified");
  }
} finally {
  await browser.close();
}

async function inventoryFixtures(page,shot){
  // At the end of the real route, render synthetic edge cases on loopback only.
  assert.equal(new URL(page.url()).hostname,"127.0.0.1");
  let inventory=[];
  await page.routeWebSocket("**/ws/**",()=>{});
  for(const path of ["**/auth/telegram","**/hut/snapshot"]){
    await page.route(path,async route=>{
      const response=await route.fetch(),json=await response.json();
      const snap=json.snapshot||json;
      snap.me.inventory=inventory;
      // A legacy save without a recorded preset retains its neutral fallback.
      snap.me.appearance={};
      snap.hut.shared_storage={dry_branch:2,bast:12,wolf_sinew:3,bog_amber:4,rawhide_strap:5,wolf_fang:6,rusty_nail:7,marsh_bone:8,ash_dust:2,rags:3,marsh_slime:4,bog_oak:0};
      snap.hut.allowance={available:0,reserve:2,reason:"Весь запас в резерве"};
      await route.fulfill({response,json});
    });
  }
  const open=async()=>{
    await page.reload({waitUntil:"domcontentloaded"});
    await page.locator(".home .bag").click();
    await page.locator(".pack-art").waitFor();
  };
  await open();
  await page.getByText("В мешке пусто").waitFor();
  await shot("empty");
  const club={name:"Суковатая дубина",template_code:"knotted_cudgel",category:"WEAPON",quantity:1,
    durability:15,max_durability:35,quality_score:35,rarity:"COMMON",genetics:{stats:{dmg_max:8}}};
  const long="Старинная перевязь хранителя последнего очага из затопленного поселения";
  const codes=["smith_hammer","field_wrap","antivenom","tonic","hide_coat","iron_cleaver","hunter_spear",
    "whetstone_strap","dried_catch","wild_game","bone_hook","wolf_sinew","bog_amber","raw_firewood","dry_branch","bast","ash_dust","rags","marsh_slime","marsh_crusher","ember_brand","riddle_night_ward"];
  inventory=[
    {...club,id:"a",equipped_slot:"MAIN_HAND"},
    {...club,id:"b",quality_score:58,durability:30,genetics:{stats:{dmg_max:12}}},
    {...club,id:"c",durability:0},
    ...["unknown_055",...codes,...codes].map((code,i)=>({id:"m"+i,category:"RESOURCE",template_code:code,name:i?code:long,
      quantity:i+1,durability:0,max_durability:0,quality_score:0,rarity:"COMMON",genetics:{}})),
    {...club,id:"zero",quantity:0}
  ];
  await open();
  const cells=page.locator(".pack-grid .pack-tile");
  assert.equal(await cells.count(),inventory.length-1);
  assert.equal(await cells.locator("meter").count(),3);
  assert.ok(await cells.evaluateAll(list=>{
    const first=list[0].getBoundingClientRect();
    return list.every(el=>{const r=el.getBoundingClientRect();return r.width>=44&&Math.abs(r.width-first.width)<1&&Math.abs(r.height-first.height)<1});
  }));
  const sprite=await page.request.get(url+"/assets/0515/d5.png");
  assert.equal(sprite.status(),200);
  const {createHash}=await import("node:crypto");
  const {readFileSync}=await import("node:fs");
  const manifest=JSON.parse(readFileSync(new URL("./atlas0515.json",import.meta.url)));
  assert.equal(createHash("sha256").update(await sprite.body()).digest("hex"),manifest.sha256);
  for(const [path,maxBytes] of [["/assets/0515/d5.webp",45000],["/assets/057/pack-097.webp",10000]]){
    const optimized=await page.request.get(url+path);
    assert.ok(optimized.ok());
    assert.match(optimized.headers()["content-type"],/^image\/webp(?:;|$)/);
    assert.ok((await optimized.body()).length<maxBytes);
  }
  assert.match(await page.locator(".atlas-cell img").first().getAttribute("src"),/\/assets\/0515\/d5\.webp$/);
  assert.ok(await page.locator(".atlas-cell img").first().evaluate(async img=>{
    await img.decode();
    const canvas=document.createElement("canvas");canvas.width=320;canvas.height=400;
    const ctx=canvas.getContext("2d");ctx.drawImage(img,0,0);
    for(let y=0;y<400;y+=80)for(let x=0;x<320;x+=80){
      const px=ctx.getImageData(x,y,80,80).data;
      let opaque=0;
      for(let i=0;i<6400;i++){
        if(px[4*i+3]<32)continue;
        if(i%80<2||i%80>=78||i<160||i>=6240)return false;
        opaque++;
      }
      if(opaque<100)return false;
    }
    return true;
  }));

  await shot("full");
  await cells.nth(3).click();
  await page.locator(".inspect-item").getByText(long,{exact:true}).waitFor();
  await shot("fallback");
  await cells.nth(1).click();
  const compare=page.locator(".compare-gear");
  await compare.waitFor();
  for(const v of ["+23","+15","+4"])assert.ok((await compare.innerText()).includes(v));
  await shot("compare");
  const scaleCheck=await page.locator(".inspect-item .iron-btn").first().evaluate(button=>{
    const probe=button.cloneNode(false);
    probe.textContent="Проверить прочность и сравнить с надетым снаряжением";
    button.after(probe);
    try {
      const style=getComputedStyle(probe);
      return style.borderImageSource.includes("/055/button.png") &&
        style.borderImageRepeat.includes("round") && style.borderImageWidth.includes("14px") &&
        probe.clientHeight>=44 && probe.scrollWidth<=probe.clientWidth+1 &&
        probe.scrollHeight<=probe.clientHeight+1 &&
        getComputedStyle(button.closest(".oak-modal")).backgroundColor==="rgb(32, 21, 15)";
    } finally {probe.remove()}
  });
  assert.ok(scaleCheck,"D1 dark surface and long button must fit with fixed edges");
  await cells.nth(2).click();
  await compare.getByText(/Сломанные вещи/).waitFor();
  await shot("broken");
  await page.locator(".carry-tabs button").last().click();
  assert.equal(await page.locator(".kit button>.atlas-cell").count(),7);
  assert.equal(await page.locator(".kit-hero097").count(),0);
  assert.ok(await page.locator(".kit-silhouette").evaluate(el=>{
    const size=el.getBoundingClientRect();
    return size.width>50&&size.height>=135&&getComputedStyle(el).clipPath.startsWith("polygon(");
  }));
  await shot("slots");
  await page.locator(".wax-close").click();
  await page.locator(".fixture.chest").click();
  assert.equal(await page.locator(".coffer-tray .stock").evaluate(el=>getComputedStyle(el).display),"grid");
  const tiles=page.locator(".coffer-tray .stock button");
  await tiles.first().waitFor();
  assert.equal(await tiles.count(),11);
  const tabs=page.locator(".chest-tabs button");
  assert.deepEqual(await tabs.allTextContents(),["Ларь","Получить","Рюкзак"]);
  assert.equal(await tabs.locator('svg[aria-hidden="true"]').count(),3);
  assert.ok(await tabs.evaluateAll(items=>{
    const rect=items[0].getBoundingClientRect();
    return items.every(el=>{const r=el.getBoundingClientRect();return r.height>=44 && Math.abs(r.width-rect.width)<1 &&
      el.scrollWidth<=el.clientWidth+1;});
  }));
  assert.equal(await tabs.nth(0).getAttribute("aria-pressed"),"true");
  assert.notEqual(await tabs.nth(0).evaluate(el=>getComputedStyle(el).backgroundImage),
    await tabs.nth(1).evaluate(el=>getComputedStyle(el).backgroundImage));
  for (const [label,code] of [["Зола","ash_dust"],["Ветошь","rags"],["Болотная слизь","marsh_slime"]]){
    const cell=tiles.filter({has:page.locator('[title="'+label+'"]')});
    const icon=cell.locator("img");
    assert.equal((await icon.getAttribute("src"))?.replace(/^\/assets\/by-content\/[0-9a-f]{24}/,""),code==="ash_dust"?"/assets/0520/ash_dust.webp":"/assets/0519/"+code+".svg");
    assert.ok(await icon.evaluate(async img=>{await img.decode();return img.naturalWidth>0 && !img.hidden}));
  }
  await tiles.first().click();
  assert.equal(await page.locator(".transfer-details button").count(),0);
  await shot("stocked");
  await page.locator(".chest-tabs button").nth(1).click();
  await page.getByText("Весь запас в резерве").waitFor();
  assert.equal(await tabs.nth(1).getAttribute("aria-pressed"),"true");
  assert.equal(await tabs.nth(0).getAttribute("aria-pressed"),"false");
  assert.equal(await page.locator(".transfer-details button").count(),0);
  await shot("reserved");
  await tabs.nth(2).click();
  assert.equal(await tabs.nth(2).getAttribute("aria-pressed"),"true");
  await page.getByText("Выбери материал из своей сумки").waitFor();
  await shot("chest-contribute");
  console.log("D5 passed",process.argv[2],"empty, full, duplicates, wear, fallback, comparison and slots");
}
