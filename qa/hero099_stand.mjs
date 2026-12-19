import assert from "node:assert/strict";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";
const {chromium}=await import(process.env.PLAYWRIGHT_CORE?pathToFileURL(resolve(process.env.PLAYWRIGHT_CORE)).href:"playwright-core");
const target=new URL(process.env.HERO099_URL??"http://127.0.0.1:5189/hero099.html");
assert.equal(target.hostname,"127.0.0.1");
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
try{
 for(const [width,height] of [[320,568],[390,844],[402,874]]){
  const page=await browser.newPage({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  const errors=[],remote=[],failures=[];
  page.on("pageerror",error=>errors.push(error.message));
  page.on("request",r=>{if(/^https?:/.test(r.url())&&new URL(r.url()).origin!==target.origin)remote.push(r.url())});
  page.on("response",r=>{if(r.status()>=400)failures.push(r.url())});
  await page.goto(target.href);
  const scene=page.locator(".hero099-scene"),hero=scene.getByRole("img",{name:/^Схематический персонаж/});
  await hero.waitFor();
  const button=n=>page.getByRole("button",{name:n,exact:true});
  assert.equal(await scene.locator("[data-anchor]").count(),8);
  assert.equal(await scene.locator('[data-rig099-layer="weapon"]').getAttribute("data-item"),"knotted_cudgel");
  const point=await scene.locator('[data-anchor="ground"] circle').evaluate(c=>[c.getAttribute("cx"),c.getAttribute("cy")]);
  assert.deepEqual(point,["192","576"]);
  await button("Женский").click();
  assert.match(await scene.locator("code").innerText(),/preset_f_scout_0/);
  await button("Копьё").click();
  assert.equal(await scene.locator('[data-rig099-layer="weapon"]').getAttribute("data-item"),"hunter_spear");
  const before=await scene.locator('[data-rig099-layer="weapon"]').getAttribute("transform");
  await page.getByLabel("Поза",{exact:true}).selectOption("strike");
  assert.notEqual(await scene.locator('[data-rig099-layer="weapon"]').getAttribute("transform"),before);
  assert.match(await scene.locator('[data-rig099-layer="weapon"]').getAttribute("transform"),/^translate\(278 290\)/);
  await button("Экипировка").click();
  assert.equal(await hero.getAttribute("data-rig099"),"idle");
  await button("Малахай").click();
  assert.equal(await scene.locator('[data-rig099-layer="headwear"]').count(),1);
  await button("Эффект").click();
  assert.equal(await scene.locator('[data-rig099-layer="fx"]').count(),1);
  await button("Снять всё").click();
  assert.deepEqual(await scene.locator("[data-rig099-layer]").evaluateAll(els=>els.map(el=>el.getAttribute("data-rig099-layer"))),["body","clothes"]);
  await button("Опорные точки").click();
  assert.equal(await scene.locator("[data-anchor]").count(),0);
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
  assert.deepEqual(errors,[]);assert.deepEqual(remote,[]);assert.deepEqual(failures,[]);
  console.log(`${width}×${height}: exact preview, anchor, alternate pose, equipment, remove, no remote requests`);
  await page.close();
 }
}finally{await browser.close();}
