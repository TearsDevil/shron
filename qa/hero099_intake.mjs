/** Synthetic mobile Chromium coverage. No repository art or player state; no service requests. */
import assert from "node:assert/strict";
import {fileURLToPath,pathToFileURL} from "node:url";
import {resolve} from "node:path";
import {build} from "../frontend/node_modules/esbuild/lib/main.js";
const {chromium}=await import(process.env.PLAYWRIGHT_CORE
 ?pathToFileURL(resolve(process.env.PLAYWRIGHT_CORE)).href:"playwright-core");
const workspace=fileURLToPath(new URL("../frontend/",import.meta.url));
const {outputFiles:[compiled]}=await build({stdin:{resolveDir:workspace,loader:"tsx",contents:`
 import React from "react"; import {createRoot} from "react-dom/client";
 import {Intake099} from "./src/hero099/Intake099";
 const root=createRoot(document.getElementById("root"));
 window.intakeUnmount=()=>root.unmount();
 root.render(<Intake099 onAccepted={value=>{window.intakeValue=value;}}/>);
`},write:false,bundle:true,jsx:"automatic",format:"iife",outdir:"/unused",loader:{".css":"empty"},define:{"import.meta.env":"{}"}});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage"]});
try{
 const page=await browser.newPage({viewport:{width:320,height:568},isMobile:true,hasTouch:true});
 const outgoing=[],errors=[];
 page.on("pageerror",error=>errors.push(error.message));
 page.on("request",request=>{if(/^https?:/.test(request.url()))outgoing.push(request.url());});
 await page.setContent('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><div id="root"></div>');
 await page.addScriptTag({content:compiled.text});
 const fixture=await page.evaluate(()=>{
  function png(color,opaque=false,w=384,h=592){
   const el=document.createElement("canvas");el.width=w;el.height=h;
   const ctx=el.getContext("2d");ctx.fillStyle=color;
   if(opaque)ctx.fillRect(0,0,w,h);
   else ctx.fillRect(98,145,145,432);
   return el.toDataURL("image/png").split(",")[1];
  }
  return {body:png("#503828"),clothes:png("#9d6f46"),opaque:png("#9d6f46",true),narrow:png("#61482c",false,383),empty:(()=>{
   const el=document.createElement("canvas");el.width=384;el.height=592;
   return el.toDataURL("image/png").split(",")[1];
  })()};
 });
 const fromPng=(key,name)=>({name,mimeType:"image/png",buffer:Buffer.from(fixture[key],"base64")});
 const body=fromPng("body","body.png"),clothes=fromPng("clothes","clothes.png");
 const config={version:1,preset:"preset_m_hunter_0",gender:"MALE",canvas:[384,592],facing:"right",
  poses:{idle:{anchors:{ground:[192,576],leftFoot:[150,575],rightFoot:[220,575],
    mainGrip:[220,300],offGrip:[105,300],head:[185,150],neck:[187,220],fx:[220,310]},
   layers:[{role:"body",file:"body.png",size:[384,592]},{role:"clothes",file:"clothes.png",size:[384,592]}]}}};
 const json=value=>({name:"hero.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(value))});
 const input=page.locator("input[type=file]");
 async function select(png=body,manifest=config){
  await input.setInputFiles([json(manifest),png,clothes]);
 }
 async function status(match){
  await page.getByRole("status").filter({hasText:match}).waitFor();
 }
 const photoStatus=url=>page.evaluate(async url=>{
  const image=new Image();image.src=url;
  return image.decode().then(()=>true,()=>false);
 },url);

 await select();
 await status(/Пиксельные проверки пройдены/);
 const first=await page.evaluate(()=>window.intakeValue);
 assert.equal(first.rig.preset,"preset_m_hunter_0");
 assert.match(first.urls["body.png"],/^blob:/);
 assert.ok(await photoStatus(first.urls["body.png"]));

 await select({name:"body.png",mimeType:"image/png",buffer:Buffer.from("not PNG")});
 await status(/PNG\/IHDR/);
 assert.equal(await page.evaluate(()=>window.intakeValue),undefined);
 assert.equal(await photoStatus(first.urls["body.png"]),false,"cleared blob after replacement");

 // Supply the browser's real unmodified PNGs; RGB/format headers are checked separately.
 await select(fromPng("opaque","body.png"));
 await status(/прозрачн|RGBA/);
 await select(fromPng("empty","body.png"));
 await status(/непрозрачных пикселей/);
 await select(fromPng("narrow","body.png"));
 await status(/383×592.*384×592/);
 const bad=structuredClone(config);bad.poses.idle.anchors.mainGrip=[300,300];
 await select(body,bad);
 await status(/хват ведущей руки.*не совпадает/);
 assert.equal(await page.evaluate(()=>window.intakeValue),undefined);

 await select();
 await status(/Пиксельные проверки пройдены/);
 const second=await page.evaluate(()=>window.intakeValue.urls["body.png"]);
 await page.getByRole("button",{name:"Очистить",exact:true}).click();
 assert.equal(await photoStatus(second),false,"cleared blob after explicit reset");
 await select();
 await status(/Пиксельные проверки пройдены/);
 const third=await page.evaluate(()=>window.intakeValue.urls["body.png"]);
 await page.evaluate(()=>window.intakeUnmount());
 await page.getByRole("region",{name:"Локальная приёмка слоёв героя"}).waitFor({state:"detached"});
 assert.equal(await photoStatus(third),false,"cleared blob after unmount");
 assert.deepEqual(outgoing,[]);
 assert.deepEqual(errors,[]);
 console.log("RGBA package, invalid bytes, opaque/empty layers, mismatch size/grip, reset/unmount revocation and no HTTP: passed (320×568).");
}finally{await browser.close();}
