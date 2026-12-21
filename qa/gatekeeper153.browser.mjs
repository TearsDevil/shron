/** Real MireEntry and assets on mobile Chromium, using a local deterministic server projection. */
import assert from "node:assert/strict";
import {mkdirSync,readFileSync} from "node:fs";
import {resolve} from "node:path";
import {chromium} from "playwright-core";
import {createServer} from "../frontend/node_modules/vite/dist/node/index.js";

process.env.VITE_SHRON_VOICES072="1";
process.env.VITE_API_URL="/api";
const source=resolve("frontend/src/qa-gatekeeper153.js");
const probe=`
import React from "react";
import {createRoot} from "react-dom/client";
import {MireEntry} from "/src/mire063/MireEntry.tsx";
import "/src/ui/storyTravel094.css";
document.documentElement.style.setProperty("--tg-safe-area-inset-top","32px");
document.documentElement.style.setProperty("--tg-content-safe-area-inset-bottom","18px");
createRoot(document.querySelector("#root")).render(React.createElement(MireEntry,{token:"fixture",viewerId:"qa",forced:false,heroPreset:"preset_m_wanderer_0",onClose(){}}));
`;
const server=await createServer({root:resolve("frontend"),server:{host:"127.0.0.1",port:58954,strictPort:true,hmr:false},appType:"custom",
 plugins:[{name:"gatekeeper153-qa",resolveId(id){if(id==="/src/qa-gatekeeper153.js")return source;},load(id){if(id===source)return probe;}}]});
await server.listen();
const uri="http://127.0.0.1:"+server.httpServer.address().port;
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
const proof=process.env.SHRON_GATEKEEPER153_PROOF;
if(proof)mkdirSync(proof,{recursive:true});
try{
 const catalog=JSON.parse(readFileSync("game_data/mire_story_063.json","utf8"));
 const episode=Object.values(catalog).map(v=>v?.sluice).find(Boolean);
 assert.ok(episode?.text);
 const exactBody=episode.text;
 const tail="Последняя строка истории шлюза остаётся доступной.";
 for(const [width,height] of [[320,568],[390,844],[402,874]]){
  const page=await browser.newPage({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce"});
  page.setDefaultTimeout(12000);
  const errors=[], commands=[];
  page.on("pageerror",e=>errors.push(e.message));
  const discovery={viewerId:"qa",revision:31,status:"investigation",episode:"sluice",atHut:false,bossDiscovered:true,
   episodeData:{title:episode.title,text:exactBody,scene:episode.scene},
   note:"Следы крови на настиле.", objective:episode.objective, choices:Object.entries(episode.choices).map(([id,c])=>({id,label:c.label})),
   visited:["tracks","patrol","backwater","order","sluice"],clues:[],optional:[],defeated:[],chronicle:[],rewardStatus:"unavailable"};
  await page.route(uri+"/_qa_gatekeeper",route=>route.fulfill({contentType:"text/html",body:`<!doctype html>
   <meta name="viewport" content="width=device-width, initial-scale=1"><div id="root"></div>
   <script type="module">import RefreshRuntime from "/@react-refresh";RefreshRuntime.injectIntoGlobalHook(window);
   window.$RefreshReg$=()=>{};window.$RefreshSig$=()=>type=>type;window.__vite_plugin_react_preamble_installed__=true;</script>
   <script type="module" src="/src/qa-gatekeeper153.js"></script>`}));
  await page.route(uri+"/api/v063/mire",r=>r.fulfill({json:discovery}));
  await page.route(uri+"/api/v072/voices",r=>r.fulfill({json:{revision:1,scenes:[{id:"gatekeeper_warning",status:"available",speaker:"Борислав",title:"Перед Гатейником",text:"Смотри на доски, не на воду.",choices:[]}]}}));
  await page.route(uri+"/api/v063/mire/command",async route=>{
   const body=route.request().postDataJSON();commands.push(body.action);
   if(body.action==="hail_keeper"){
    discovery.revision++;
    discovery.episodeData={...discovery.episodeData,text:exactBody+"\n\n"+Array(25).fill("Отражение повторяет старую историю переправы.").join("\n\n")+"\n\n"+tail};
    return route.fulfill({json:{...discovery,commandApplied:true}});
   }
   assert.equal(body.action,"prepare_boss");
   return route.fulfill({json:{...discovery,revision:discovery.revision+1,status:"prepare",activeEnemy:"gatekeeper",commandApplied:true,
    combat:{enemy:{id:"gatekeeper",name:"Гатейник"},player:{},actions:[],inventoryEnabled:false},choices:[{id:"fight",label:"Начать бой"}]}});
  });
  await page.goto(uri+"/_qa_gatekeeper");
  await page.getByRole("heading",{name:"У мёртвого шлюза",exact:true}).waitFor();
  const sprite=page.getByRole("img",{name:"Гатейник в полный рост"});
  const spriteSource=await sprite.evaluate(async img=>{await img.decode();return {src:new URL(img.src).pathname,w:img.naturalWidth,h:img.naturalHeight,fit:getComputedStyle(img).objectFit};});
  assert.deepEqual(spriteSource,{src:"/src/combat061/art/gatekeeper-idle.webp",w:512,h:512,fit:"contain"});
  const view=await page.locator("[data-story095-view]").boundingBox(), spriteBox=await sprite.boundingBox();
  assert.ok(spriteBox.height>=130&&spriteBox.y>=view.y&&spriteBox.y+spriteBox.height<=view.y+view.height);
  const prep=page.locator('button[data-choice="prepare_boss"]');
  const box=await prep.boundingBox();
  assert.ok(box.height>=44&&box.y+box.height<height);
  assert.equal(await prep.evaluate(el=>{const r=el.getBoundingClientRect();return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2));}),true);
  assert.equal(await page.locator('[data-voice-scene="gatekeeper_warning"]:visible').count(),0);
  if(proof)await page.screenshot({path:resolve(proof,width+"-sluice.png")});
  // Advance using a real rendered story choice; opening the reader never submits commands.
  await page.locator('button[data-choice="hail_keeper"]').click();
  await page.locator('.mire-shell[data-revision="32"]').waitFor();
  const read=page.getByRole("button",{name:"Читать сюжет полностью"});
  await read.click();
  const sheet=page.locator(".story095-sheet[open]");
  const content=sheet.getByRole("region",{name:"Текст и сведения"});
  assert.ok((await content.textContent()).includes(exactBody));
  assert.ok((await content.textContent()).includes(tail));
  const scroll=await content.evaluate(el=>{el.scrollTop=el.scrollHeight;return {offset:el.scrollTop,bottom:el.clientHeight+el.scrollTop,total:el.scrollHeight};});
  assert.ok(scroll.offset>0&&scroll.bottom>=scroll.total-1,JSON.stringify(scroll));
  await sheet.getByRole("button",{name:"Перед Гатейником"}).click();
  const voice=page.getByRole("dialog",{name:"Перед Гатейником"});
  await voice.getByText("Смотри на доски, не на воду.").waitFor();
  if(proof)await page.screenshot({path:resolve(proof,width+"-voice.png")});
  await voice.getByRole("button",{name:"Закрыть",exact:true}).click();
  await sheet.getByRole("button",{name:"Закрыть сведения"}).click();
  assert.equal(await read.evaluate(el=>document.activeElement===el),true);
  assert.deepEqual(commands,["hail_keeper"]);
  await prep.click();
  await page.getByRole("button",{name:"Начать бой"}).waitFor();
  const prepImage=page.locator('.prep-landmark[data-full-boss] img');
  assert.match(await prepImage.getAttribute("src"),/gatekeeper-warning\.webp/);
  const before=await prepImage.boundingBox(), header=await page.locator(".prep-landmark").boundingBox();
  assert.ok(before.y>=header.y&&before.y+before.height<=header.y+header.height);
  if(proof)await page.screenshot({path:resolve(proof,width+"-prepare.png")});
  assert.deepEqual(commands,["hail_keeper","prepare_boss"]);
  assert.deepEqual(errors,[]);
  console.log(`${width}×${height}: full sprite in scene and prep; text scroll; accessible voice; unhindered actions.`);
  await page.close();
 }
}finally{await browser.close();await server.close();}
