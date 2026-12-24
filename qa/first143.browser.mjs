import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT??58441);
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.BOT_TOKEN,bot);
assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const evidence=process.env.SHRON_RECORD_143;
const sizeCases=[[390,844,"victory"],[320,568,"retreat"],[402,874,"light"]];
if(evidence)mkdirSync(evidence,{recursive:true});
try {
 for(const [width,height,mode] of sizeCases){
  if(process.env.SHRON_MODE_143&&process.env.SHRON_MODE_143!==mode)continue;
  const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),
   user:JSON.stringify({id:1714300000+randomInt(1,900000),first_name:"Ива"})});
  const secret=createHmac("sha256","WebAppData").update(bot).digest();
  signed.set("hash",createHmac("sha256",secret).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:signed.toString()}});
  assert.equal(auth.status(),200,await auth.text());
  const login=await auth.json();
  assert.equal(login.snapshot.me.onboarding_step,0);
  const headers={Authorization:"Bearer "+login.access_token};
  const read=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,
   reducedMotion:mode==="light"?"reduce":"no-preference"});
  const errors=[],commands=[],loads=[];
  let recording;
  try {
   await ctx.route("**/*",route=>new URL(route.request().url()).origin===origin ? route.continue() : route.fulfill({body:""}));
   await ctx.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed.toString());
   const page=await ctx.newPage();
   page.on("request",r=>{const p=new URL(r.url()).pathname;loads.push(p);if(r.method()==="POST"&&p==="/v030/command")commands.push(r.postDataJSON()?.action);});
   page.on("pageerror",error=>errors.push(error.message));
   page.setDefaultTimeout(16000);
   const button=(name)=>page.getByRole("button",{name,exact:true});
   const fixture=(id)=>page.locator('button[data-goal-fixture141="'+id+'"]:not([disabled])');
   const fight=page.locator("[data-first-fight143]");
   const attack=fight.locator("[data-battle-action=attack]");
   const retreat=fight.locator("[data-battle-action=retreat]");
   const d6=page.locator('.combat-stage [data-hero-render="skeletal179d"]');
   const shot=async n=>{if(evidence)await page.screenshot({path:join(evidence,width+"-"+n+".png")});};
   const click=async (ctl,action)=>{
    const [ack]=await Promise.all([
     page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v030/command"&&r.request().postDataJSON().action===action),
     ctl.click()
    ]);
    assert.ok(ack.ok(),await ack.text());return ack.json();
   };
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   await button("Мужчина").click();
   for(let i=0;i<2;i++)await button("Продолжить").click();
   await button("Начать историю").click();
   await click(fixture("stove"),"approach_stove142");
   await click(button("«Где я?»"),"where_am_i");
   await click(page.getByText(/Хорошо. Подойду/),"go_stove");
   await click(button("Приняться за растопку печи"),"confirm_stove");
   await click(fixture("stove"),"stove_inspected");
   await click(fixture("chest"),"tinder_collected");
   await click(mode==="retreat"?page.locator("footer button.primary"):fixture("south_east"),"firewood_collected");
   await click(fixture("stove"),"stove_lit");
   await click(page.locator("[data-goal-dialogue141] button").first(),"search_key");
   await fixture("door").click();
   await click(page.locator('[data-map-action="depart-first142"]'),"depart");
   await click(page.getByText(/Телега старосты/),"starosta_cart");
   if(evidence&&mode==="victory"){
    const cd=await ctx.newCDPSession(page),folder=join(evidence,"frames"),frames=[];
    mkdirSync(folder,{recursive:true});
    cd.on("Page.screencastFrame",frame=>{
     const file=`frame-${String(frames.length).padStart(6,"0")}.jpg`;
     writeFileSync(join(folder,file),Buffer.from(frame.data,"base64"));
     frames.push({file,at:frame.metadata.timestamp});
     void cd.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
    });
    recording=async()=>{await cd.send("Page.stopScreencast");writeFileSync(join(folder,"timestamps.json"),JSON.stringify(frames));};
    await cd.send("Page.startScreencast",{format:"jpeg",quality:84,maxWidth:width,maxHeight:height,everyNthFrame:2});
   }
   let state=await click(page.getByText(/Вступить в схватку/),"fight_shishiga_for_key");
   await attack.waitFor();
   assert.equal(state.edge.enemy,45);
   await page.locator('[data-foe-art143="shishiga"]').waitFor({state:'attached'});
   assert.match(await page.locator("[data-foe-art143] image").getAttribute("href")??"",/\/assets\/bestiary084-private\/encounter_shishiga\.webp$/);
   for(const action of [attack,retreat]){
    const b=await action.boundingBox();
    assert.ok(b&&b.height>=44&&b.x>=0&&b.x+b.width<=width+1&&b.y+b.height<=height+1,JSON.stringify(b));
   }
   if(mode==="victory"){
    await d6.waitFor({state:"attached",timeout:14000});
    const canvas=page.locator(".combat-stage-host canvas");
    assert.equal(await canvas.count(),1);
    const scene=await canvas.boundingBox();
    assert.ok(scene&&scene.height>=height-2&&scene.width>=width-2,JSON.stringify(scene));
    assert.equal(await canvas.evaluate(c=>c.height),height);
    assert.ok(!(await read()).edge.shishigaOutcome143);
    if(evidence){await shot("duel");await page.waitForTimeout(500);}
    for(let i=0;i<8&&state.edge.enemy>0;i++){
     const was=state;
     state=await click(attack,"strike");
     assert.equal(state.edge.energy,was.edge.energy-2);
     assert.ok(was.edge.enemy>state.edge.enemy);
     if(state.edge.enemy>0)assert.equal(state.edge.hp,was.edge.hp-9);
     else assert.equal(state.edge.hp,was.edge.hp);
     if(evidence)await page.waitForTimeout(i===0?900:650);
    }
    assert.equal(state.edge.shishigaOutcome143,"victory");
    assert.equal(state.edge.key,true);
    await fight.locator('[data-result143="victory"]').waitFor();
    await shot("victory");
    if(evidence)await page.waitForTimeout(1250);
   }else{
    if(mode==="light"){
     assert.equal(await fight.getAttribute("data-first143-light"),"true");
     assert.equal(await fight.locator(".combat-stage-host canvas").count(),0);
     await d6.waitFor();assert.equal(await d6.getAttribute("data-hero-quality"),"light");
     assert.ok(!loads.some(x=>x.includes("/assets/live118/")));
    }
    const before=state;
    state=await click(retreat,"retreat");
    assert.equal(state.edge.shishigaOutcome143,"retreat");
    assert.equal(state.edge.hp,before.edge.hp);assert.equal(state.edge.energy,before.edge.energy);
    assert.deepEqual(state.edge.bag,before.edge.bag);
    await fight.locator('[data-result143="retreat"]').waitFor();
    await shot("retreat");
   }
   const count=commands.length;
   if(mode==="retreat"){
    await page.reload({waitUntil:"domcontentloaded"});
    await fight.locator('[data-result143="retreat"]').waitFor();
    assert.equal(commands.length,count,"reload cannot replay the retreat");
    assert.equal((await read()).revision,state.revision);
    await fight.locator("[data-battle-action=trail]").click();
    assert.equal(commands.length,count,"trail button should only reveal route controls");
    await page.locator(".forest").waitFor();
   }
   const home=await click(mode==="retreat"?button("Вернуться домой"):fight.locator("[data-battle-action=home]"),"home");
   assert.equal(home.action,"cellar_key_found");
   assert.equal(home.stage,3);
   await fixture("hatch_stand").waitFor();
   assert.equal(await page.locator(".combat-stage-host canvas").count(),0);
   assert.ok(!loads.some(x=>/\/live117\/foe|bog_wraith-(idle|attack)/.test(x)),"Shishiga must not load a substitute");
   assert.deepEqual(errors,[]);
   console.log(width,height,mode,"verified exact combat cost, return and key");
  }catch(error){console.error(mode,width,commands);throw error;}
  finally{if(recording)await recording();await ctx.close();}
 }
}finally{await api.dispose();await browser.close();}
