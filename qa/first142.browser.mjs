import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin="http://127.0.0.1:58441";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.BOT_TOKEN,bot);
assert.ok(process.env.CHROME);
const api=await request.newContext({baseURL:origin});
const browser=await chromium.launch({executablePath:process.env.CHROME,args:[
 "--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader",
]});
const evidence=process.env.SHRON_RECORD_142;
if(evidence)mkdirSync(evidence,{recursive:true});
try {
 for(const [width,height,mode] of [[390,844,"guided"],[320,568,"skipped"],[402,874,"returning"]]){
  if(process.env.SHRON_MODE_142&&mode!==process.env.SHRON_MODE_142)continue;
  const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),
   user:JSON.stringify({id:1714200000+randomInt(1,900000),first_name:"Ива"})});
  const secret=createHmac("sha256","WebAppData").update(bot).digest();
  signed.set("hash",createHmac("sha256",secret).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:signed.toString()}});
  assert.equal(auth.status(),200,await auth.text());
  const login=await auth.json();
  if(mode==="returning")
   execFileSync("python",["qa/ridge067_seed.py",login.snapshot.me.id,"restore"],{stdio:"pipe"});
  const headers={Authorization:"Bearer "+login.access_token};
  const read=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  let recording;
  const commands=[];
  try {
   await ctx.route("**/*",route=>new URL(route.request().url()).origin===origin ? route.continue() : route.fulfill({body:""}));
   await ctx.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed.toString());
   const page=await ctx.newPage(),errors=[];
   if(evidence&&mode==="guided"){
    const cd=await ctx.newCDPSession(page);
    const folder=join(evidence,"frames");
    mkdirSync(folder,{recursive:true});
    const frames=[];
    cd.on("Page.screencastFrame",frame=>{
     const file=`frame-${String(frames.length).padStart(6,"0")}.jpg`;
     writeFileSync(join(folder,file),Buffer.from(frame.data,"base64"));
     frames.push({file,at:frame.metadata.timestamp});
     void cd.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
    });
    recording=async()=>{
     await cd.send("Page.stopScreencast");
     writeFileSync(join(folder,"timestamps.json"),JSON.stringify(frames));
    };
    await cd.send("Page.startScreencast",{format:"jpeg",quality:88,maxWidth:width,maxHeight:height,everyNthFrame:2});
   }
   page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).pathname==="/v030/command")commands.push(r.postDataJSON()?.action);});
   page.on("pageerror",error=>errors.push(error.message));
   page.setDefaultTimeout(14000);
   const button=(name)=>page.getByRole("button",{name,exact:true});
   const goal=page.locator("[data-goal141]:visible").first();
   const fixture=(id)=>page.locator('button[data-goal-fixture141="'+id+'"]:not([disabled])');
   const shot=async n=>{if(evidence)await page.screenshot({path:join(evidence,width+"-"+n+".png")});if(recording)await page.waitForTimeout(500);};
   const click=async (ctl,action)=>{
    const [ack]=await Promise.all([
     page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v030/command"&&r.request().postDataJSON().action===action),
     ctl.click()
    ]);
    assert.ok(ack.ok(),await ack.text());
    const reply=await ack.json();
    await page.locator('main[aria-busy="false"]').waitFor();
    return reply;
   };
   const start=Date.now();
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   if(mode==="returning"){
    await goal.waitFor();
    const before=await read();
    assert.equal(before.done,true);
    assert.equal(await button("Пропустить обучение").count(),0);
    await page.reload({waitUntil:"domcontentloaded"});await goal.waitFor();
    const after=await read();
    assert.equal(after.revision,before.revision);assert.deepEqual(after.flags,before.flags);
    assert.deepEqual(commands,[]);
    await shot("existing");
   }else{
    await button("Женщина").click();
    for(let i=0;i<2;i++)await button("Продолжить").click();
    await button("Начать историю").click();
    await fixture("stove").waitFor();
    const entry=await read();
    assert.equal(entry.opening142,true);
    assert.equal(await page.locator("[data-goal-dialogue141]:visible").count(),0);
    await shot("stove");
    if(mode==="skipped"){
     await button("Пропустить обучение").click();
     await page.reload({waitUntil:"domcontentloaded"});
     await button("Вернуть подсказки").waitFor();
     const same=await read();assert.equal(same.revision,entry.revision);assert.deepEqual(same.flags,entry.flags);
    }
    const moved=await click(fixture("stove"),"approach_stove142");
    const took=Date.now()-start;
    assert.ok(took<60000,`first physical action took ${took} ms`);
    assert.equal(moved.revision,entry.revision+1);
    assert.notDeepEqual(moved.position,entry.position);
    assert.ok(moved.route.length>1);
    assert.equal(moved.trust,entry.trust);
    assert.ok(!moved.flags.includes("player_moved_once"),"old builds must be able to resume this save");
    await click(button("«Где я?»"),"where_am_i");
    await click(page.getByText(/Хорошо. Подойду/),"go_stove");
    const fire=await click(button("Приняться за растопку печи"),"confirm_stove");
    assert.equal(fire.stage,2);
    assert.ok(fire.flags.includes("player_moved_once"));
    if(mode==="guided")await click(fixture("stove"),"stove_inspected");
    const tinder=await click(fixture("chest"),mode==="guided"?"tinder_collected":"skip_stove_inspection142");
    assert.ok(tinder.flags.includes("stove_inspected"));
    assert.equal(tinder.items["Лучина"],1);
    if(mode==="guided"){
     await button("Рюкзак").click();
     assert.ok((await page.getByRole("region",{name:"Сборы в избе"}).innerText()).includes("Лучина"));
     await shot("bag");
     await button("К делу").click();
    }
    if(mode==="skipped")await shot("wood");
   await click(fixture("south_east"),"firewood_collected");
    await click(fixture("stove"),"stove_lit");
    await click(page.locator("[data-goal-dialogue141] button").first(),"search_key");
    if(mode==="guided"){
     await fixture("door").click();
     const card=page.locator('[data-area-sheet="overgrown_edge"]');
     await card.waitFor();
     assert.ok(!(await read()).edge);
     await shot("map");
     await click(card.locator('[data-map-action="depart-first142"]'),"depart");
    }else{
     await click(fixture("door"),"depart");
    }
    await click(page.getByText(/Телега старосты/),"starosta_cart");
    if(mode==="guided"){
     await click(page.locator(".trail-choices button").filter({hasText:/Сразиться|Атаковать|Вступить|Ударить/}).first(),"fight_shishiga_for_key");
     await page.getByText(/Удар тратит 2 силы/).waitFor();
     await shot("combat");
     await click(page.locator('[data-journey-action="strike"]'),"strike");
     await click(page.locator('[data-journey-action="retreat"]'),"retreat");
    }else{
     await click(page.getByText(/Ловко вытянуть/),"snatch_key_and_slip");
    }
    let home=await click(button("Вернуться домой"),"home");
    assert.equal(home.action,"cellar_key_found");
    await click(fixture("hatch_stand"),"cellar_key_found");
    await click(fixture("hatch_stand"),"hatch_unlocked");
    await click(fixture("hatch_stand"),"descended_to_cellar_1");
    if(mode==="guided")await click(fixture("workbench"),"workbench_inspected");
    const craft=await click(fixture("workbench"),mode==="guided"?"first_weapon_crafted":"skip_bench_inspection142");
    assert.equal(craft.items["Суковатая дубина"],1);
    assert.ok(craft.flags.includes("workbench_inspected"));
    await button("Снаряжение").click();
    await shot("equipment");
    const equipped=await click(page.getByRole("region",{name:"Сборы в избе"}).getByRole("button",{name:"Взять дубину в руку",exact:true}),"first_weapon_equipped");
    assert.ok(equipped.flags.includes("first_weapon_equipped"));
    await page.reload({waitUntil:"domcontentloaded"});await goal.waitFor();
    assert.equal((await read()).revision,equipped.revision);
    console.log(mode,width,`first movement ${took} ms; key and equipped weapon persisted`);
   }
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
   assert.deepEqual(errors,[]);
  }catch(error){console.error(mode,width,commands);throw error;}
  finally{if(recording)await recording();await ctx.close();}
 }
}finally{await api.dispose();await browser.close();}
