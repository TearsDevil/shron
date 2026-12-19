/** Check an owner-provided local pack with the existing browser intake. Never serve pack files. */
import assert from "node:assert/strict";
import {resolve,join} from "node:path";
import {fileURLToPath} from "node:url";
import {mkdirSync,realpathSync} from "node:fs";
import {createServer} from "../frontend/node_modules/vite/dist/node/index.js";
import {chromium} from "playwright-core";

assert.ok(process.argv[2],"Usage: node qa/hero103_intake.mjs /private/SHR-DEV-103 [screenshot output directory]");
const pack=realpathSync(resolve(process.argv[2]));
const front=fileURLToPath(new URL("../frontend",import.meta.url));
assert.ok(!pack.startsWith(resolve(front,"..")+"/"),"Keep all candidate images outside the repository");
const out=process.argv[3]&&resolve(process.argv[3]);
if(out)mkdirSync(out,{recursive:true});
const server=await createServer({root:front,server:{host:"127.0.0.1",port:45803,strictPort:true}});
let browser;
try{
 await server.listen();
 browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
 for(const [width,height] of [[320,568],[390,844],[402,874]]){
  const page=await browser.newPage({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  const unexpected=[],errors=[];
  page.on("pageerror",err=>errors.push(err.message));
  page.on("request",r=>{if(/^https?:/.test(r.url())&&(!r.url().startsWith("http://127.0.0.1:45803/")||r.method()!=="GET"||r.url().includes("preset_m_wanderer_0")||r.url().includes("preset_f_scout_0")||r.url().includes("rig.json")))unexpected.push(r.url());});
  await page.goto("http://127.0.0.1:45803/hero099.html");
  for(const preset of ["preset_m_wanderer_0","preset_f_scout_0"]){
   const f=join(pack,preset);
   await page.locator("input[type=file]").setInputFiles([join(f,"rig.json"),join(f,preset+"_body.png"),join(f,preset+"_clothes.png")]);
   await page.getByRole("status").filter({hasText:"Пиксельные проверки пройдены"}).waitFor({timeout:8000});
   const rig=page.getByRole("img",{name:"Локальный неутверждённый пакет"});
   await rig.waitFor();
   assert.equal(await page.locator(".hero099-legend code").textContent(),preset);
   assert.equal(await rig.getAttribute("data-rig099"),"idle");
   const layers=rig.locator("image[data-rig099-layer]");
   assert.equal(await layers.count(),2);
   assert.deepEqual(await layers.evaluateAll(nodes=>nodes.map(e=>e.getAttribute("data-rig099-layer"))),["body","clothes"]);
   assert.ok(await layers.evaluateAll(nodes=>nodes.every(e=>e.getAttribute("href")?.startsWith("blob:"))));
   assert.equal(await page.getByRole("button",{name:"Малахай",exact:true}).count(),0);
   if(out&&width===390)await page.screenshot({path:join(out,preset+"_099-stand.png"),fullPage:true});
   await page.getByRole("button",{name:"Экипировка",exact:true}).click();
   await page.getByRole("button",{name:"Снять всё",exact:true}).click();
   assert.equal(await layers.count(),2,"No gear advertised or added to the body/clothes-only package");
   await page.getByRole("button",{name:"Арена",exact:true}).click();
  }
  assert.deepEqual(unexpected,[]);
  assert.deepEqual(errors,[]);
  await page.close();
  console.log(`PASS ${width}×${height}: оба частных пакета, два слоя, blob-only, без заявленных предметов`);
 }
}finally{await browser?.close();await server.close();}
