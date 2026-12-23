/** Mount the exact journey UI in a local Vite browser, without altering any saves. */
import assert from "node:assert/strict";
import {resolve} from "node:path";
import {chromium} from "playwright-core";
import {createServer} from "../frontend/node_modules/vite/dist/node/index.js";

const fixture=`
 import React from "react";
 import {createRoot} from "react-dom/client";
 import {Journey094} from "/src/ui/Journey094.tsx";
 const root=createRoot(document.querySelector("#root"));
 const long=(v)=>Array.from({length:20},(_,i)=>v+" — абзац "+(i+1)+".").join("\\n\\n");
 const descriptions=["Реплика первого проводника","Рассказ второго проводника","Легенда третьей встречи"];
 const choice={id:"proceed",label:"Идти дальше",stamina_cost:0};
 let index=0, revision=20, scene=true;
 function move(){ if(!scene)index++; scene=!scene; revision++; draw(); }
 function draw(){
  const event=scene?{id:"EVT_QA_"+index,title:descriptions[index],description:long(descriptions[index]),choices:[choice]}:undefined;
  const edge={road:true,regionId:"QA",title:"Тестовая тропа",hp:90,energy:50,enemy:0,key:false,
    bag:index===0&&scene?{}:{dry_branch:{name:"Сухой сук",qty:1}},
    visited:descriptions.slice(0,index+1),notice:scene?"":long("Последствие встречи "+(index+1)),
    event,paths:scene?[]:[{id:"path:1",name:"Следующая тропа"}]};
  root.render(React.createElement(Journey094,{edge,revision,maxHP:100,maxEnergy:100,busy:false,send:move}));
 }
 draw();
 `;
const id=resolve("frontend/src/qa-journey153.js");
const server=await createServer({root:resolve("frontend"),server:{host:"127.0.0.1",port:58953,strictPort:true,hmr:false},appType:"custom",
 plugins:[{name:"journey153-qa",resolveId(source){if(source==="/src/qa-journey153.js")return id;},load(source){if(source===id)return fixture;}}]});
await server.listen();
const uri="http://127.0.0.1:"+server.httpServer.address().port;
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
try{
 const page=await browser.newPage({viewport:{width:320,height:568},isMobile:true,hasTouch:true});
 const errors=[];
 page.on("pageerror",e=>errors.push(e.message));
 page.setDefaultTimeout(10000);
 page.on("console",m=>{if(m.type()==="error")console.error(m.text());});
 await page.route(uri+"/_qa_journey_notes",route=>route.fulfill({contentType:"text/html",body:`<!doctype html>
 <meta name="viewport" content="width=device-width, initial-scale=1">
 <div class="hearth" id="root"></div><script type="module">
 import RefreshRuntime from "/@react-refresh";
 RefreshRuntime.injectIntoGlobalHook(window);
 window.$RefreshReg$=()=>{}; window.$RefreshSig$=()=>type=>type;
 window.__vite_plugin_react_preamble_installed__=true;
 </script>
 <script type="module" src="/src/qa-journey153.js"></script>`}));
 await page.goto(uri+"/_qa_journey_notes");
 const travel=page.locator(".travel094");
 const full=page.getByRole("region",{name:"Полный текст события"});
 const visibleResults=page.locator(".travel094-notice");
 for(const [i,title] of ["Реплика первого проводника","Рассказ второго проводника","Легенда третьей встречи"].entries()){
  const event=travel.getByRole("region",{name:title});
  await event.waitFor();
  assert.equal(await visibleResults.count(),0,"previous textual and numeric results must not follow to the next scene");
  assert.equal(await travel.getByLabel("Находки на тропе").count(),0,"previous loot notification must disappear");
  const opener=event.getByRole("button",{name:"Прочитать описание события"});
  await opener.click();
  const dialog=page.getByRole("dialog",{name:"Описание: "+title});
  await dialog.waitFor();
  const metrics=await full.evaluate(node=>{
   node.scrollTop=node.scrollHeight;
   return {vh:window.innerHeight,h:node.clientHeight,sh:node.scrollHeight,max:getComputedStyle(node).maxHeight,overflow:getComputedStyle(node).overflowY,scroll:node.scrollTop, end:node.textContent.endsWith("абзац 20."), lines:getComputedStyle(node.querySelector("p")).whiteSpace};
  });
  assert.ok(metrics.scroll>0&&metrics.end&&metrics.lines==="pre-wrap",JSON.stringify(metrics));
  await dialog.getByRole("button",{name:"Закрыть описание"}).click();
  assert.equal(await opener.evaluate(el=>el===document.activeElement),true);
  await event.waitFor();
  await travel.getByRole("button",{name:"Идти дальше"}).click();
  const result=travel.getByRole("button",{name:"Прочитать итог полностью"});
  await result.click();
  const outcome=page.getByRole("dialog",{name:"Полный итог события"});
  await outcome.getByText("Последствие встречи "+(i+1)+" — абзац 20.",{exact:false}).waitFor();
  await outcome.getByRole("button",{name:"Закрыть итог"}).click();
  if(i<2)await travel.locator('[data-travel094-action="path:1"]').filter({hasText:"Следующая тропа"}).click();
 }
 assert.deepEqual(errors,[]);
 console.log("320×568: 3 scenes, exact descriptions and outcomes, full scroll, focus restoration, no old loot or prose.");
}finally{await browser.close();await server.close();}
