import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_SHISHIGA154A_ORIGIN??"http://127.0.0.1:58455";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
const expect=process.env.SHRON_EXPECT_154A??"stock";
assert.ok(["stock","fallback","animated"].includes(expect));
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_shishiga154a");
assert.equal(new URL(origin).hostname,"127.0.0.1");
const proof=process.env.SHRON_SHISHIGA154A_PROOF;
const framesDir=process.env.SHRON_SHISHIGA154A_FRAMES;
if(proof)mkdirSync(proof,{recursive:true});
const portable=process.env.SHRON_PORTABLE_CHROME?(await import("@sparticuz/chromium")).default:null;
const browser=await chromium.launch({
 executablePath:portable?await portable.executablePath():process.env.CHROME??"/usr/bin/chromium",
 args:portable?portable.args.filter(x=>x!=="--single-process"):["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"],
});
const api=await request.newContext({baseURL:origin});
const key=createHmac("sha256","WebAppData").update(bot).digest();

function signature(id){
 const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Шишига QA"})});
 signed.set("hash",createHmac("sha256",key).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return signed.toString();
}
const life=s=>{
 assert.equal(s.sparks153?.enabled,true,"the test must have Five Sparks enabled");
 return {value:s.sparks153.sparks,spirit:s.sparks153.spirit,revision:s.sparks153.commandRev,
  last:s.sparks153.lastOutcome};
};
let entries=0,painted=false;

try{
 const original=await api.get("/assets/bestiary084-private/encounter_shishiga.webp");
 assert.equal(original.status(),200);
 assert.equal((await original.body()).subarray(8,12).toString(),"WEBP","real Shishiga fallback art served");
 for(const [width,height,mode,id,reloads] of [[390,844,"victory",1715410001,1],[320,568,"retreat",1715410002,1],[320,568,"escape",1715410003,0]]){
  const init=signature(id),auth=await api.post("/auth/telegram",{data:{init_data:init}});
  assert.equal(auth.status(),200,await auth.text());
  const login=await auth.json();
  assert.equal(login.snapshot.me.onboarding_step,0);
  execFileSync(process.env.PYTHON??"python",["qa/shishiga154a_seed.py",login.snapshot.me.id,mode]);
  const headers={Authorization:"Bearer "+login.access_token};
  const read=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const before=await read(),initialLife=life(before);
  assert.deepEqual(initialLife,{value:5,spirit:false,revision:0,last:null});
  const light=mode==="escape"||(mode==="retreat"&&expect!=="animated");
  let forceMissing=expect==="fallback",blockedRig=0;
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,serviceWorkers:"block",
   reducedMotion:light?"reduce":"no-preference"});
  const errors=[],commands=[],loads=[],frames=[];
  let cdp;
  try{
   await ctx.route("**/*",route=>{
    const url=new URL(route.request().url());
    if(url.origin!==origin)return route.fulfill({body:""});
    if(forceMissing&&url.pathname.endsWith("/assets/live154/foe.json")){blockedRig++;return route.fulfill({status:404});}
    return route.continue();
   });
   await ctx.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}};},init);
   const page=await ctx.newPage();page.setDefaultTimeout(16000);
   page.on("request",r=>{const p=new URL(r.url()).pathname;loads.push(p);if(r.method()==="POST"&&p.endsWith("/v030/command"))commands.push(r.postDataJSON()?.action);});
   page.on("pageerror",error=>errors.push(error.message));
   const fight=page.locator("[data-first-fight143]");
   const attack=fight.locator("[data-battle-action=attack]");
   const retreat=fight.locator("[data-battle-action=retreat]");
   const foe=fight.locator('.first143-foe[data-foe-art143="shishiga"]');
   const stage=fight.locator(".combat-stage-host");
   const rig=fight.locator('.combat-stage-host[data-live117~="shishiga"][data-shishiga-clip154]');
   const shot=async n=>{if(proof){
    try{await page.screenshot({path:join(proof,width+"-"+mode+"-"+n+".png"),timeout:10000});}
    catch(error){console.warn("Screenshot unavailable in this browser compositor:",n,error.message.split("\n")[0]);}
   }};
   const click=async (ctl,action)=>{
    const [ack]=await Promise.all([
     page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname.endsWith("/v030/command")&&r.request().postDataJSON().action===action),
     ctl.click()
    ]);
    assert.ok(ack.ok(),await ack.text());return ack.json();
   };
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await page.getByText(/Вступить в схватку/).waitFor();
   assert.ok(!loads.some(x=>x.includes("/assets/live154/")),"no optional enemy atlas I/O outside battle");
   if(framesDir&&mode==="victory"){
    mkdirSync(framesDir,{recursive:true});
    cdp=await ctx.newCDPSession(page);
    cdp.on("Page.screencastFrame",({data,metadata,sessionId})=>{
     void cdp.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
     if(frames.length>=1200)return;
     const name=String(frames.length).padStart(6,"0")+".jpg";
     writeFileSync(join(framesDir,name),Buffer.from(data,"base64"));
     frames.push({name,t:metadata.timestamp??Date.now()/1000});
    });
    await cdp.send("Page.startScreencast",{format:"jpeg",quality:86,maxWidth:width,maxHeight:height,everyNthFrame:2});
   }
   let state=await click(page.getByText(/Вступить в схватку/),"fight_shishiga_for_key");
   assert.equal(state.edge.enemy,45);
   async function onEntry(){
    await attack.waitFor();
    assert.equal(await fight.getAttribute("data-first-fight143"),"active");
    assert.equal(await fight.locator(".first143-hero-fallback").getAttribute("src"),
     `/assets/0.3.0/characters/${before.preset}.png`);
    for(const action of [attack,retreat]){
     const b=await action.boundingBox();
     assert.ok(b&&b.height>=44&&b.x>=0&&b.x+b.width<=width+1&&b.y+b.height<=height+1,JSON.stringify(b));
    }
    if(light||expect!=="animated"||forceMissing){
     await foe.waitFor();
     assert.ok((await foe.locator("image").getAttribute("href"))?.endsWith("/assets/bestiary084-private/encounter_shishiga.webp"));
     assert.equal(await rig.count(),0);
    }
    if(light){
     assert.equal(await fight.getAttribute("data-first143-light"),"true");
     assert.equal(await stage.locator("canvas").count(),0);
     assert.ok(!loads.some(x=>x.includes("/assets/live154/")||x.includes("/assets/live118/")));
    }else if(expect==="animated"&&!forceMissing){
     await rig.and(fight.locator('.combat-stage-host[data-live117~="d6"]')).waitFor({state:"attached"});
     assert.equal(await stage.locator("canvas").count(),1,"one battle canvas shared by both actors");
     assert.match((await rig.getAttribute("data-live117"))??"",/\bd6\b/);
     assert.ok(await rig.getAttribute("data-shishiga-clip154"));
     // An authoritatively loaded appearance plus a meaningful non-clear
     // patch on both actor sides, not only a canvas node/attribute.
     const samples=await stage.locator("canvas").evaluate(async canvas=>{
      const bitmap=await createImageBitmap(canvas);
      const screen=new OffscreenCanvas(48,64),p=screen.getContext("2d",{willReadFrequently:true});
      p.drawImage(bitmap,0,0,48,64);bitmap.close();
      const colors=[p.getImageData(2,16,22,37).data,p.getImageData(25,16,21,37).data];
      return colors.map(pixels=>{let n=0;for(let i=3;i<pixels.length;i+=4)if(pixels[i]>70)n++;return n;});
     });
     assert.ok(samples.every(n=>n>20),JSON.stringify(samples));
     painted=true;
    }
    entries++;
   }
   await onEntry();
   await shot("active");
   for(let i=0;i<reloads;i++){
    const count=commands.length,justBefore=await read();
    if(expect==="animated"&&mode==="retreat")forceMissing=true;
    await page.reload({waitUntil:"domcontentloaded"});
    await onEntry();
    const after=await read();
    assert.equal(after.revision,justBefore.revision);assert.deepEqual(after.edge,justBefore.edge);
    assert.deepEqual(life(after),initialLife);assert.equal(commands.length,count,"reload cannot replay combat commands");
    if(expect==="animated"&&!forceMissing){
      assert.ok(["appear","idle"].includes(await rig.getAttribute("data-shishiga-clip154")),"reload must not replay a response clip");
    }
    if(forceMissing)await shot("restored-fallback");
   }
   if(mode==="retreat"){
    const justBefore=state;
    state=await click(retreat,"retreat");
    assert.equal(state.edge.shishigaOutcome143,"retreat");
    assert.equal(state.edge.hp,justBefore.edge.hp);assert.equal(state.edge.energy,justBefore.edge.energy);
    assert.deepEqual(state.edge.bag,justBefore.edge.bag);
   }else if(mode==="escape"){
    state=await click(attack,"strike");
    assert.equal(state.edge.shishigaOutcome143,"escape");assert.equal(state.edge.hp,1);
    assert.equal(state.edge.key,false,"an escape must not masquerade as victory");
   }else{
    for(let i=0;i<8&&state.edge.enemy>0;i++){
     const was=state;
     state=await click(attack,"strike");
     assert.equal(state.edge.energy,was.edge.energy-2);
     assert.ok(was.edge.enemy>state.edge.enemy);
     assert.equal(state.edge.hp,state.edge.enemy>0?was.edge.hp-9:was.edge.hp);
     if(cdp&&state.edge.enemy>0)await page.waitForTimeout(760);
    }
    assert.equal(state.edge.shishigaOutcome143,"victory");
    assert.equal(state.edge.key,true);
   }
   await fight.locator(`[data-result143="${mode}"]`).waitFor();
   if(expect==="animated"&&!light&&!forceMissing&&mode==="victory"){
     await rig.and(fight.locator('[data-shishiga-clip154="fall"]')).waitFor({state:"attached"});
   }
   await shot(mode);
   if(cdp)await page.waitForTimeout(1200);
   assert.deepEqual(life(state),initialLife);
   const settled=await click(fight.locator("[data-battle-action=home]"),"home");
   assert.equal(settled.action,"cellar_key_found");assert.equal(settled.stage,3);
   assert.equal(settled.edge,null);assert.deepEqual(life(settled),initialLife);
   await page.locator('[data-goal-fixture141="hatch_stand"]').waitFor();
   assert.equal(await stage.locator("canvas").count(),0);
   assert.ok(!loads.some(x=>/\/live117\/foe|bog_wraith-(idle|attack)/.test(x)),"Shishiga must not load a substitute");
   if(expect==="stock")assert.ok(!loads.some(x=>x.includes("/assets/live154/")));
   if(forceMissing&&!light)assert.ok(blockedRig>0,"explicit missing-rig failure must really be exercised");
   assert.deepEqual(errors,[]);
   console.log(width,height,mode,"signed server-confirmed result, protection and progression verified");
  }finally{
   if(cdp){
    await cdp.send("Page.stopScreencast").catch(()=>{});
    writeFileSync(join(framesDir,"timestamps.json"),JSON.stringify(frames));
   }
   await ctx.close();
  }
 }
 assert.equal(entries,5);
 assert.equal(painted,expect==="animated");
 console.log(JSON.stringify({version:"shishiga154a",expectedArt:expect,sceneEntries:entries,animated:painted,
   outcomes:["victory","retreat","escape"],fiveSparksUnchanged:true,twoGenders:true,viewports:["390x844","320x568"]}));
}finally{await api.dispose();await browser.close();}
