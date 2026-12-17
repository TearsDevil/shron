import assert from "node:assert/strict";
import {mkdirSync} from "node:fs";
import {chromium} from "playwright-core";

const origin="http://127.0.0.1:5173";
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:await binary.executablePath(),headless:true,
  args:[...binary.args,"--no-sandbox","--disable-dev-shm-usage"]});
const sizes=[[320,568],[390,844],[402,874]];
const output=process.env.SHRON_MOBILE_SCREENSHOTS;
if(output)mkdirSync(output,{recursive:true});
try {
 for(const [width,height] of sizes){
   const page=await browser.newPage({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
   page.setDefaultTimeout(14000);
   const failures=[];
   page.on("pageerror",err=>failures.push(err.message));
   page.on("response",r=>{if(r.status()>=400&&r.url().includes("/combat061/art/"))failures.push(r.url())});
   await page.goto(origin+"/combat061.html");
   const start=page.locator(".combat-start");
   const action=(id)=>page.locator(`[data-action="${id}"]`);
   await start.waitFor();
   await start.click();
   await page.locator(".combat-intent strong").waitFor();
   assert.match(await page.locator(".combat-enemy h1").textContent(),/Гатейник/);
   assert.equal(await page.locator(".combat-action").count(),6);
   await page.waitForFunction(()=>document.querySelector(".combat-stage")?.dataset.render==="pixi" ||
     Array.from(document.querySelectorAll(".combat-stage img")).some(img=>img.complete&&img.naturalWidth>0));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   assert.ok(await action("tonic").isDisabled());
   await action("attack").click();
   await page.getByText("Раунд 2").waitFor();
   assert.ok(await action("dodge").isEnabled());
   if(output)await page.screenshot({path:`${output}/${width}-battle.png`});
   let dropped=false;
   await page.route("**/v061/combat/command",async route=>{
     if(route.request().postDataJSON().action!=="dodge")return route.continue();
     const saved=await route.fetch();
     assert.equal(saved.status(),200);
     dropped=true;await route.abort("connectionreset");
   });
   await action("dodge").click();
   await page.getByRole("button",{name:"Сверить бой"}).waitFor();
   assert.ok(dropped);
   await page.getByRole("button",{name:"Сверить бой"}).click();
   await page.getByText("Раунд 3").waitFor();
   await page.reload({waitUntil:"domcontentloaded"});
   await page.getByText("Раунд 3").waitFor();
   await action("retreat").click();
   await page.getByRole("heading",{name:"Ты отошёл"}).waitFor();
   if(width===390){
     await page.unroute("**/v061/combat/command");
     await start.click();
     await page.locator(".combat-intent strong").waitFor();
     for(let turn=0;turn<14;turn++){
       const intent=await page.locator(".combat-intent").getAttribute("data-intent");
       await page.waitForFunction(()=>!document.querySelector('[data-action="retreat"]')?.disabled);
       const preferred=intent==="heavy"?"dodge":intent==="brace"?"heavy":"attack";
       const move=await action(preferred).isEnabled()?preferred:"guard";
       const [response]=await Promise.all([
         page.waitForResponse(r=>r.url().endsWith("/v061/combat/command") &&
           r.request().postDataJSON().action===move),
         action(move).click(),
       ]);
       const state=await response.json();
       if(state.status!=="active"){
         assert.equal(state.status,"victory");
         break;
       }
       await page.getByText(`Раунд ${state.round}`,{exact:true}).waitFor();
     }
     await page.getByRole("heading",{name:"Победа"}).waitFor();
     await page.getByText("Знак учебного боя ×1",{exact:true}).waitFor();
     await page.reload({waitUntil:"domcontentloaded"});
     await page.getByRole("heading",{name:"Победа"}).waitFor();
     await page.getByText("Знак учебного боя ×1",{exact:true}).waitFor();
   }
   assert.deepEqual(failures,[]);
   console.log(width,height,"intent, six actions, lost reply, reload and retreat OK");
   await page.close();
 }
} finally { await browser.close(); }
