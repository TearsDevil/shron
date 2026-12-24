/** Natural tracked hunt, no forced roll or grants after the genuine departure. */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";
const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT??58482),bot="123456:LOCAL_TEST_BOT",path="/v087/hunt";
const db=new URL(process.env.DATABASE_URL);assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
const folder=process.env.SHRON_RECORD_186_HUNT;if(folder)mkdirSync(folder,{recursive:true});
const api=await request.newContext({baseURL:origin}),browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const cases=[[320,568,"preset_f_herbalist_0","bog_wraith"],[390,844,"preset_m_guardsman_0","mavka"],[402,874,"preset_f_leatherworker_0","pilot_leech"],[430,932,"preset_m_fisherman_0","pilot_marsh_hunter"]],results=[];
try{
 for(const [width,height,preset,foe] of cases){
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1860000000+randomInt(1,999999),first_name:"Следопыт"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const login=await auth.json();
  execFileSync("python",["qa/hero186_stage_seed.py",login.snapshot.me.id,preset,"hunt"]);
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  try{
   await ctx.route("**/*",r=>new URL(r.request().url()).origin===origin?r.continue():r.fulfill({body:""}));
   await ctx.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(){},offEvent(){}}}},init.toString());
   const page=await ctx.newPage(),errors=[];page.on("pageerror",e=>errors.push(e.message));page.setDefaultTimeout(24000);
   const state=val=>page.locator(`[data-hunt087="${val}"]`),scene=page.locator("[data-hunt087]"),action=id=>scene.locator(`[data-hunt-action="${id}"]`).first();
   const open=async()=>{await page.locator(".home .map").click();const map=page.getByRole("dialog",{name:"Живая карта долины"});await map.getByRole("button",{name:/Гнилая Топь|Болотные земли/}).click();await map.locator("[data-hunt-region=mire]").click();await state("idle").waitFor();};
   const send=async id=>{const [r]=await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname===path+"/command"&&r.request().method()==="POST"&&r.request().postDataJSON().action===id),action(id).click()]);assert.ok(r.ok(),await r.text());return r.json();};
   await page.goto(origin,{waitUntil:"domcontentloaded"});await open();
   let result,attempts=0;
   for(;attempts<7;attempts++){
    await scene.locator(`[data-hunt-enemy="${foe}"]`).click();await send("start");await state("tracks").waitFor();result=await send("cautious");
    if(result.status==="active")break;
    assert.ok(["lost","found"].includes(result.status));await send("dismiss");await open();
   }
   assert.equal(result?.status,"active");assert.equal(result.combat.hero.preset,preset);assert.equal(result.combat.heroKit186.weapon.code,"knotted_cudgel");
   const rig=page.locator('.combat-stage [data-hero-render="skeletal179d"][data-hero-preset="'+preset+'"]');await rig.waitFor();
   await page.waitForFunction(p=>document.querySelector('.combat-stage [data-hero-preset="'+p+'"]')?.getAttribute('data-hero-equipment')?.includes('knotted_cudgel'),preset);
   const clip={bog_wraith:"bolotnik",mavka:"mavka",pilot_leech:"piyavochnik",pilot_marsh_hunter:"lovchiy"}[foe];
   await page.locator('.combat-stage-host[data-live117~="'+clip+'"]').waitFor();
   if(folder)await page.screenshot({path:join(folder,foe+".png")});
   result=await send("attack");await page.waitForTimeout(650);if(result.status==="active")result=await send("retreat");
   await rig.waitFor({state:"detached"});assert.deepEqual(errors,[]);
   results.push({preset,foe,width,height,attempts:attempts+1,status:result.status});console.log(JSON.stringify(results.at(-1)));
  }finally{await ctx.close();}
 }
 if(folder)writeFileSync(join(folder,"report.json"),JSON.stringify(results,null,2));
}finally{await api.dispose();await browser.close();}
