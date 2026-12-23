import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {chromium,request} from "playwright-core";
const base=process.env.SHRON_VOICES_ORIGIN??"http://127.0.0.1:58672";
const origin=new URL(base);
assert.ok(origin.protocol==="http:" && origin.hostname==="127.0.0.1" && origin.port && !origin.search && !origin.hash && !origin.username && !origin.password && origin.pathname==="/");
const bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.ok(db.protocol==="postgresql+asyncpg:" && db.hostname==="127.0.0.1" && !db.search && !db.hash &&
  db.pathname==="/shron_mire063_ridge067");
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.ENABLE_VOICES072,"true");
assert.equal(process.env.BOT_TOKEN,bot);
const folder=process.env.SHRON_VOICES_SHOTS??"/tmp/shron072-voice-shots";
mkdirSync(folder,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME||"/usr/bin/chromium",args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const api=await request.newContext({baseURL:base});
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const dataFor=id=>{
 const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Тест"})});
 data.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return data.toString();
};
try{
 for(const [w,h,mode] of [[320,568,"home"],[390,844,"home"],[402,874,"home"],[390,844,"warning"],[390,844,"return"],[390,844,"witness"]]){
  if(process.env.SHRON_VOICES_SCENARIO && mode!==process.env.SHRON_VOICES_SCENARIO)continue;
  const init=dataFor(1720721000+w+(mode==="warning"?1000:mode==="return"?2000:0)+10000*Math.floor(Math.random()*10**5));
  const auth=await api.post("/auth/telegram",{data:{init_data:init}});
  assert.equal(auth.status(),200,await auth.text());
  const login=await auth.json();
  execFileSync("python",[fileURLToPath(new URL("./voices072_seed.py",import.meta.url)),login.snapshot.me.id,...(mode==="home"?[]:[mode])],{stdio:"inherit"});
  const ctx=await browser.newContext({viewport:{width:w,height:h},deviceScaleFactor:1,isMobile:true,hasTouch:true,reducedMotion:"reduce"});
  await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
  await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
  let posts=0, movement=0, lastVoiceBody;
  pageCommandWatch();
  function pageCommandWatch(){ctx.on("request",r=>{if(r.method()==="POST" && r.url().endsWith("/v030/command"))movement++;});}
  await ctx.route("**/v072/voices",async r=>{
   if(r.request().method()==="POST"){posts++;lastVoiceBody=r.request().postDataJSON();await sleep(650);}
   await r.continue();
  });
  await ctx.addInitScript(initData=>{window.Telegram={WebApp:{initData,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},init);
  const page=await ctx.newPage();page.setDefaultTimeout(9500);
  const errs=[];page.on("pageerror",e=>errs.push(e.message));
  const dialog=page.locator(".voices072-dialog:modal");
  const elder=page.getByRole("button",{name:"Борислав",exact:true});
  const enter=async scene=>await page.locator(`[data-voice-scene="${scene}"]`).click();
  const advanced=async()=>{const next=dialog.getByRole("button",{name:"Дальше",exact:true});if(await next.count())await next.click();};
  const scene=mode==="warning"?"gatekeeper_warning":mode==="return"?"gatekeeper_return":mode==="witness"?"ridge_witness_note":"meet_borislav";
  const go=async()=>{
   if(mode==="witness"){
    await page.locator(".home .map").click();
    await page.getByRole("button",{name:"Дорога на Сухой Кряж",exact:true}).click();
   }else if(mode!=="warning") await elder.click();
   await enter(scene);
  };
  await page.goto(base);
  if(process.env.SHRON_INTEGRATED075==="1" && mode==="home"){
   const chest=page.locator(".fixture.chest");
   await chest.locator('.prop[src$="e2-chest-closed.webp"]').waitFor();
   await page.screenshot({path:folder+"/"+w+"-integrated-hearth.png"});
   await chest.click();
   const coffer=page.locator(".coffer-tray");
   await coffer.waitFor();
   const lid=chest.locator(".lid-open[data-open=true]");
   // The open prop stays in the scene behind the modal.
   await lid.waitFor({state:"attached"});
   await coffer.locator(".stock").waitFor();
   assert.ok(await coffer.locator(".stock").evaluate(el=>el.scrollWidth<=el.clientWidth+1&&getComputedStyle(el).gridTemplateColumns.split(" ").length>=4));
   await page.screenshot({path:folder+"/"+w+"-integrated-chest.png"});
   await page.locator(".oak-modal .wax-close").click();
   await coffer.waitFor({state:"hidden"});
   await lid.waitFor({state:"detached"});
  }
  await go();
  await dialog.waitFor();
  if(mode==="warning"){
   assert.match(await dialog.innerText(),/Чужак на моей гати/);
   const bossPortrait=dialog.locator('[data-voice-portrait="gatekeeper"]');
   await bossPortrait.waitFor();
   assert.ok(await bossPortrait.evaluate(async img=>{await img.decode();return img.naturalWidth>0&&img.getAttribute("src")?.includes("gatekeeper-idle")}));
   const game=await api.get("/v063/mire",{headers:{Authorization:"Bearer "+login.access_token}});
   assert.equal(game.status(),200,await game.text());
   const prep=await game.json();
   assert.equal(prep.status,"prepare");
   assert.equal(prep.activeEnemy,"story_gatekeeper");
   assert.equal(prep.combat.enemy.id,"gatekeeper");
   assert.ok(await page.locator('.mire-preparing[data-voice-suspended="true"]').evaluate(el=>getComputedStyle(el).display==="none"));
  }
  assert.equal(await dialog.evaluate(el=>el.matches(":modal")),true);
  const rect=await dialog.boundingBox();
  assert.ok(rect.x>=0 && rect.x+rect.width<=w+1 && rect.y>=0 && rect.y+rect.height<=h+1);
  if(mode==="home"){
   const prev=movement;
   await page.mouse.click(w/2,52);
   await sleep(150);
   assert.equal(movement,prev,"click through portrait triggered world movement");
  }
  await page.screenshot({path:folder+"/"+w+"-"+mode+"-opening.png"});
  if(mode==="home"){
   await page.keyboard.press("Escape");
   await dialog.waitFor({state:"hidden"});
   assert.equal(await elder.count(),1);
   assert.equal(posts,0);
   await enter("meet_borislav");
  }
  let frames=[],cdp;
  if(process.env.SHRON_VOICES_RECORD==="1"&&w===390&&mode==="home"){
   cdp=await ctx.newCDPSession(page);
   cdp.on("Page.screencastFrame",e=>{frames.push(e.data);void cdp.send("Page.screencastFrameAck",{sessionId:e.sessionId})});
   await cdp.send("Page.startScreencast",{format:"jpeg",quality:85});
  }
  await advanced();
  await dialog.locator('[data-speaker="Борислав"] [data-voice-portrait="npc"]').waitFor();
  assert.equal(await page.locator("dialog:modal").count(),1);
  await page.screenshot({path:folder+"/"+w+"-"+mode+"-response-options.png"});
  await dialog.locator(mode==="home"?'[data-voice-choice="watch_note"]':mode==="witness"?'[data-voice-choice="keep_private"]':'[data-voice-choice="listen"]').click();
  assert.equal(await dialog.getAttribute("aria-busy"),"true");
  await dialog.getByRole("button",{name:"Вернуться в игру"}).waitFor();
  assert.equal(posts,1);
  assert.equal(await dialog.getByRole("button",{name:"Закрыть"}).count(),0);
  await page.screenshot({path:folder+"/"+w+"-"+mode+"-confirmed.png"});
  if(cdp){await cdp.send("Page.stopScreencast");mkdirSync(folder+"/frames",{recursive:true});frames.forEach((b,i)=>writeFileSync(folder+"/frames/"+String(i).padStart(4,"0")+".jpg",b,"base64"));}
  await page.reload();
  await go();
  await dialog.getByRole("button",{name:"Вернуться в игру"}).waitFor();
  assert.equal(posts,1);
  if(mode==="witness"){
   const replay=await api.post("/v072/voices",{data:lastVoiceBody,headers:{Authorization:"Bearer "+login.access_token}});
   const state=await replay.json();
   assert.equal(replay.status(),200);
   assert.equal(state.applied,false);
   assert.equal(state.scenes.find(s=>s.id===scene).selected,"keep_private");
  }
  await dialog.getByRole("button",{name:"Вернуться в игру"}).click();
  if(mode==="warning"){
   await page.locator('.mire-shell[data-status="prepare"] .mire-preparing').waitFor();
   await page.screenshot({path:folder+"/390-gatekeeper-preparation.png"});
   await page.locator("button[data-choice=fight]").click();
   await page.locator('.mire-shell[data-view="battle"] .battle098 h1').waitFor();
   assert.match(await page.locator(".battle098 h1").innerText(),/Гатейник/i);
   await page.screenshot({path:folder+"/390-gatekeeper-active.png"});
  }
  if(mode==="home"&&w===390){
   await page.getByRole("dialog",{name:"Борислав"}).getByRole("button",{name:"Закрыть"}).click();
   await page.locator(".fixture.hatch_stand").click();
   await page.locator(".fixture.workbench").click();
   await enter("first_workbench");await advanced();await dialog.locator('[data-voice-choice="listen"]').click();
   await dialog.getByRole("button",{name:"Вернуться в игру"}).waitFor();
   await page.screenshot({path:folder+"/390-workbench-confirmed.png"});
   await dialog.getByRole("button",{name:"Вернуться в игру"}).click();
   await page.getByRole("dialog",{name:/Верстак/}).getByRole("button",{name:"Закрыть"}).click();
   await page.locator(".fixture.stairs").click();
   await page.locator(".home .map").click();await enter("first_expedition");await advanced();
   await dialog.locator('[data-voice-choice="listen"]').click();
   await dialog.getByRole("button",{name:"Вернуться в игру"}).waitFor();
   await page.screenshot({path:folder+"/390-depart-confirmed.png"});
   const snapshot=await api.get("/v072/voices",{headers:{Authorization:"Bearer "+login.access_token}});
   const state=await snapshot.json();assert.equal(state.quest.status,"completed");
  }
  assert.deepEqual(errs,[]);
  console.log("VOICES_UI_PASS",w,h,mode,posts);
  await ctx.close();
 }
}finally{await browser.close();await api.dispose();}
