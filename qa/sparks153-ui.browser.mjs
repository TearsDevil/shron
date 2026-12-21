/** Local frontend-only smoke, with explicit fixture responses (not a server E2E). */
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {spawn} from "node:child_process";
import {setTimeout as delay} from "node:timers/promises";
const require=createRequire(import.meta.url);
const {chromium}=require(process.env.PLAYWRIGHT153||"playwright-core");
const origin="http://127.0.0.1:53153";
const vite=spawn(process.execPath,["./node_modules/vite/bin/vite.js","--host","127.0.0.1","--port","53153","--strictPort"],{cwd:new URL("../frontend",import.meta.url),stdio:"ignore"});
const now=1830000000;
const baseSparks={enabled:true,version:1,maxSparks:5,now,returnAt:null,regenAt:null,actions:[],rituals:[]};
let browser;
try{
 for(let i=0;i<60;i++){
  if(await fetch(origin).then(r=>r.ok).catch(()=>false))break;
  if(i===59)throw new Error("local Vite did not start");
  await delay(350);
 }
 browser=await chromium.launch({executablePath:process.env.CHROME||"/usr/bin/chromium",args:["--no-sandbox","--disable-dev-shm-usage"]});
 for(const [width,height] of [[320,568],[390,844],[402,874]]){
  const page=await browser.newPage({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  let spirit=width!==320, enabled=width!==402;
  let tasks=0, resurrected=0;
  const actions=[["hearth","Поддержать очаг"],["gather","Собрать духовную энергию"],["help","Помочь общине"],["prepare","Подготовить обряд"]].map(([id,label])=>({id,label,hours:3,done:false}));
  const sparks=()=>({...baseSparks,enabled,commandRev:tasks+resurrected,sparks:spirit?0:1,spirit:spirit,returnAt:spirit?(tasks===0?now+3600:now):null,
    actions:spirit?actions.map(task=>({...task,done:task.id==="hearth"&&tasks>0})):[]});
  const snapshot=()=>({me:{id:"hero153",name:"Ива",hp:42,max_hp:100,stamina:60,max_stamina:100,appearance:{preset:"preset_f_herbalist_0"},
   gender:"FEMALE",room_location:"izba",inventory:[],onboarding_step:5,status:"IDLE",sparks153:sparks()},
   residents:[],rooms:[],hut:{id:"hut153",phase:"DAY",name:"Общий сруб",door_hp:10,hearth:{state:"burning"},
    shared_storage:{},world_flags:{},max_players:7}});
  const story=()=>({revision:11,stage:9,title:"Общий сруб",done:true,recover:0,poison:0,room:"izba",preset:"preset_f_herbalist_0",
    flags:[],position:[185,765],name:"Ива",journal:[],items:{},sparks153:sparks()});
  await page.routeWebSocket("**/ws/hut/*",ws=>{ws.onMessage(()=>ws.send(JSON.stringify({type:"PONG"})));});
  await page.route(origin+"/api/**",async route=>{
   const path=new URL(route.request().url()).pathname;
   let json={};
   if(process.env.DEBUG_SPARKS153)console.log(path);
   if(path==="/api/auth/telegram")json={access_token:"fixture",snapshot:snapshot()};
   else if(path==="/api/hut/snapshot")json=snapshot();
   else if(path==="/api/v030/snapshot")json=story();
   else if(path==="/api/v087/hunt")json={revision:0,status:"idle",regions:{mire:false,ridge:false},enemies:[],supplies:[]};
   else if(path==="/api/sparks153/action"){
    const {action:input,revision}=route.request().postDataJSON();
    assert.equal(revision,tasks+resurrected);
    if(input==="hearth"){assert.equal(tasks++,0);}
    else if(input==="resurrect"){assert.equal(resurrected++,0);spirit=false;}
    else throw new Error("unexpected sparks command");
    json={snapshot:snapshot(),applied:true};
   }
   await route.fulfill({json});
  });
  const errors=[];page.on("pageerror",error=>errors.push(String(error)));
  await page.goto(origin,{waitUntil:"domcontentloaded"});
  await page.locator(".hearth-scene").waitFor({timeout:8000}).catch(async cause=>{
   throw new Error(await page.locator("body").innerText()+" "+JSON.stringify(errors),{cause});
  });
  if(!enabled){
   assert.equal(await page.locator("[data-sparks153]").count(),0);
   assert.equal(await page.locator("[data-spirit153]").count(),0);
  }else{
   const hud=page.getByRole("button",{name:/Искры жизни/});
   await hud.waitFor();
   assert.equal(await hud.locator("img").count(),5);
   const bounds=await hud.boundingBox();
   assert.ok(bounds.height>=43&&bounds.x>=0&&bounds.x+bounds.width<=width);
   if(width===390&&process.env.SPARKS153_IMAGE_DIR)await page.screenshot({path:process.env.SPARKS153_IMAGE_DIR+"/sparks153-spirit.png"});
   await hud.click();
   const dialog=page.getByRole("dialog",{name:"Пять искр"});
   await dialog.waitFor();
   if(width===390){
    if(process.env.SPARKS153_IMAGE_DIR)await page.screenshot({path:process.env.SPARKS153_IMAGE_DIR+"/sparks153-spirit-controls.png",animations:"disabled"});
    assert.equal(await page.locator(".player153-spirit").count(),1);
    assert.ok(await dialog.getByRole("button",{name:"Вернуться у очага"}).isDisabled());
    await dialog.getByRole("button",{name:/Поддержать очаг/}).click();
    await dialog.getByRole("button",{name:"Вернуться у очага"}).click();
    await page.locator(".player153-spirit").waitFor({state:"detached",timeout:5000});
    assert.equal(resurrected,1);
   }else assert.equal(await dialog.getByText("Последняя искра.").count(),1);
   const p=await dialog.boundingBox();
   assert.ok(p.x>=0&&p.x+p.width<=width+1&&p.y>=0&&p.y+p.height<=height);
   await dialog.getByRole("button",{name:"Закрыть"}).click();
   await dialog.waitFor({state:"hidden"});
  }
  assert.deepEqual(errors,[]);
  console.log(`Five Sparks local fixture: ${width}×${height} passed`);
  if(process.env.SPARKS153_IMAGE_DIR)await page.screenshot({path:process.env.SPARKS153_IMAGE_DIR+"/sparks153-"+width+".png"});
  await page.close();
 }
}finally{await browser?.close();vite.kill();}
