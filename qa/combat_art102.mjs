// Local synthetic render of the real component. No production API or assets touched.
import assert from "node:assert/strict";
import {existsSync,mkdirSync} from "node:fs";
import {createRequire} from "node:module";
import {join} from "node:path";
import {fileURLToPath} from "node:url";
import {createServer} from "../frontend/node_modules/vite/dist/node/index.js";

const requireFromRoot=createRequire(import.meta.url);
const requireFromClient=createRequire(new URL("../frontend/package.json",import.meta.url));
let chromium;
try { ({chromium}=requireFromRoot("playwright-core")); }
catch { ({chromium}=requireFromClient("playwright-core")); }
const artDir=process.env.ART102_EFFECT_DIR;
const output=process.env.ART102_SCREEN_DIR;
if(output)mkdirSync(output,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox"]});
const mapped={poisoned:"02_poison",cursed:"09_curse",exposed:"11_vulnerability"};
const unmapped=["covered","opening","bleeding","burning","stun","reinforced_armor","constructor"];
const labels={poisoned:"Отравление",cursed:"Морок: восстановление сил снижено",exposed:"Открыт под следующий удар",covered:"Прикрыт на следующий ход"};
const rendered=["poisoned","cursed","exposed",...unmapped].map((id,i)=>({id,label:Object.hasOwn(labels,id)?labels[id]:id,turnsRemaining:i%3+1}));
const html=`<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><div id="root"></div><script type="module" src="/__art102_fixture.js"></script>`;
const fixture=`
 import React from "react";
 import {createRoot} from "react-dom/client";
 import {Battle098} from "/src/combat061/Battle098.tsx";
 const hero={hp:40,maxHp:65,stamina:60,maxStamina:100};
 const enemy={name:"Пиявочник",hp:31,maxHp:51,intent:{label:"Бросок",id:"heavy"}};
 window.renderEffects=(effects)=>window.renderRoot.render(React.createElement(Battle098,{backdrop:null,region:"Гнилая Топь",player:hero,enemy,actions:[{id:"attack",label:"Удар"}],onAction(){},effects}));
 window.renderRoot=createRoot(document.getElementById("root"));
 window.renderEffects(${JSON.stringify(rendered)});
`;
const fixtureId="/src/__art102_fixture.js";
let port=45502;
try {
 for(const enabled of [false,true]){
  const server=await createServer({root:fileURLToPath(new URL("../frontend",import.meta.url)),
   define:{"import.meta.env.VITE_SHRON_ART102":JSON.stringify(enabled?"1":"0")},
   plugins:[{name:"shron-102-fixture",resolveId(id){if(id==="/__art102_fixture.js")return fixtureId},load(id){if(id===fixtureId)return fixture}}],
   optimizeDeps:{include:["react","react-dom/client"]},
   server:{host:"127.0.0.1",port:port++,strictPort:true}});
  try {
   await server.listen();
   const base=server.resolvedUrls.local[0].replace(/\/$/,"");
   const page=await browser.newPage({viewport:{width:320,height:568},isMobile:true,hasTouch:true});
   const requests=[];
   let shouldBreak=false;
   await page.route(base+"/__art102_test",async route=>route.fulfill({contentType:"text/html",body:await server.transformIndexHtml("/__art102_test",html)}));
   await page.route("**/assets/102-private/combat/*.webp",async route=>{
    const file=new URL(route.request().url()).pathname.split("/").pop();
    requests.push(file);
    if(shouldBreak)return route.fulfill({status:404});
    const path=artDir&&join(artDir,file);
    if(path&&existsSync(path))return route.fulfill({path,contentType:"image/webp"});
    // Generic 1px image for network/load-state tests without private art.
    return route.fulfill({contentType:"image/gif",body:Buffer.from("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7","base64")});
   });
   await page.goto(base+"/__art102_test");
   const badges=page.locator(".battle098-effects > span");
   await badges.first().waitFor();
   assert.deepEqual(await badges.allTextContents(), rendered.map(e=>e.label+" · "+e.turnsRemaining));
   if(!enabled){
    assert.equal(await badges.locator("img").count(),0);
    assert.deepEqual(requests,[]);
   }else{
    for(const [id,stem] of Object.entries(mapped)){
     const image=badges.filter({has:page.locator('img[src$="/'+stem+'.webp"]')}).locator("img");
     await image.waitFor({state:"visible"});
     assert.equal(await image.locator("..").getAttribute("data-effect"),id);
     assert.deepEqual([(await image.boundingBox()).width,(await image.boundingBox()).height],[24,24]);
    }
    assert.equal(await badges.locator("img").count(),3);
    assert.deepEqual([...requests].sort(),Object.values(mapped).map(x=>x+".webp").sort());
    if(output&&artDir){
     await page.evaluate(effects=>window.renderEffects(effects),rendered.slice(0,3));
     for(const [width,height] of [[320,568],[390,844],[402,874]]){
      await page.setViewportSize({width,height});
      await page.screenshot({path:join(output,`combat-art102-${width}x${height}.png`)});
     }
    }
    shouldBreak=true;
    const failed=page.waitForResponse(r=>r.url().endsWith("/02_poison.webp")&&r.status()===404);
    await page.reload();
    await failed;
    await badges.locator('[src$="/02_poison.webp"]').waitFor({state:"hidden"});
    assert.equal(await badges.first().isVisible(),true);
    assert.equal(await badges.first().textContent(),"Отравление · 1");
   }
   await page.close();
   console.log(`ART-047: opt-in ${enabled?"on":"off"} passed`);
  } finally { await server.close(); }
 }
} finally { await browser.close(); }
