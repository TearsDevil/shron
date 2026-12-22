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
const evidence=process.env.SHRON_RECORD_171;
if(evidence)mkdirSync(evidence,{recursive:true});
try {
 for(const [width,height] of [[320,568],[390,844]].filter(([w])=>!process.env.SHRON_WIDTH_171||+process.env.SHRON_WIDTH_171===w))
 for(const phase of ["fresh","forest","before_keeper","after_keeper","ridge","after_bell","complete"].filter(p=>!process.env.SHRON_PHASE_171||process.env.SHRON_PHASE_171===p)){
  const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),
   user:JSON.stringify({id:1717100000+randomInt(1,900000),first_name:"Ива"})});
  const secret=createHmac("sha256","WebAppData").update(bot).digest();
  signed.set("hash",createHmac("sha256",secret).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:signed.toString()}});
  assert.equal(auth.status(),200,await auth.text());
  const login=await auth.json();
  if(phase!=="fresh")execFileSync("python",["qa/campaign171_seed.py",login.snapshot.me.id,phase],{stdio:"pipe"});
  const headers={Authorization:"Bearer "+login.access_token};
  const read=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  let recording;
  try {
   await ctx.route("**/*",route=>new URL(route.request().url()).origin===origin ? route.continue() : route.fulfill({body:""}));
   await ctx.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed.toString());
   const page=await ctx.newPage(),errors=[],commands=[];
   page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).pathname.includes("/command"))commands.push(r.postDataJSON()?.action);});
   page.on("pageerror",error=>errors.push(error.message));
   page.setDefaultTimeout(15000);
   const button=name=>page.getByRole("button",{name,exact:true});
   const fixture=id=>page.locator('button[data-goal-fixture141="'+id+'"]:not([disabled])');
   const campaign=page.locator("[data-campaign171-panel]:visible").first();
   const goal=page.locator("[data-goal141]:visible").first();
   const book=page.getByRole("dialog",{name:"Летопись"});
   const world=page.getByRole("dialog",{name:"Живая карта долины"});
   const shot=async n=>{
    if(n==="map"||n==="first-map"){
      await world.locator(".world079__map[data-render='private-art']").waitFor({timeout:20000});
      assert.ok(await world.locator(".world079__ground").evaluate(img=>img.complete&&img.naturalWidth>0));
    }
    if(n==="cellar-panel")await page.locator(".tactile-toast").waitFor({state:"hidden",timeout:10000});
    if(evidence)await page.screenshot({path:join(evidence,width+"-"+phase+"-"+n+".png")});if(recording)await page.waitForTimeout(300);};
   if(evidence&&phase==="fresh"&&width===390){
    const cd=await ctx.newCDPSession(page),folder=join(evidence,"frames");
    mkdirSync(folder,{recursive:true}); const frames=[];
    cd.on("Page.screencastFrame",frame=>{
     const file="frame-"+String(frames.length).padStart(6,"0")+".jpg";
     writeFileSync(join(folder,file),Buffer.from(frame.data,"base64"));
     frames.push({file,at:frame.metadata.timestamp});
     void cd.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
    });
    recording=async()=>{await cd.send("Page.stopScreencast");writeFileSync(join(folder,"timestamps.json"),JSON.stringify(frames));};
    await cd.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:width,maxHeight:height,everyNthFrame:2});
   }
   const click=async (ctl,action)=>{
    const [ack]=await Promise.all([
     page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v030/command"&&r.request().postDataJSON().action===action),
     ctl.click()
    ]);
    assert.ok(ack.ok(),await ack.text());
    const reply=await ack.json(); await page.locator('main[aria-busy="false"]').waitFor();return reply;
   };
   const checkBook=async (stage,label)=>{
    await campaign.waitFor();const before=commands.length;
    const c=stage.campaign171;assert.ok(c&&c.chapter&&c.progress,JSON.stringify(stage).slice(0,500));
    assert.equal(await campaign.getAttribute("data-chapter171"),c.chapter.id);
    const bounds=await campaign.boundingBox();
    assert.ok(bounds&&bounds.x>=0&&bounds.y>=0&&bounds.x+bounds.width<=width+1&&bounds.y+bounds.height<=height+1,JSON.stringify(bounds));
    await shot(label+"-panel");
    await campaign.locator("[data-campaign171-open]").click();
    await book.locator(".campaign171-book").waitFor();
    assert.equal(await book.locator(".campaign171-book").getAttribute("data-campaign171-chapter"),c.chapter.id);
    assert.ok((await book.innerText()).includes(c.chapter.title));
    if(c.goal)assert.ok((await book.innerText()).includes(c.goal.action));
    if(c.complete)assert.ok((await book.innerText()).includes("Доступная история завершена"));
    assert.equal(await book.evaluate(el=>el.scrollWidth>el.clientWidth+1),false);
    await shot(label+"-book");
    await book.getByRole("button",{name:"Закрыть",exact:true}).click();
    assert.equal(commands.length,before,"opening book must not mutate progress");
    assert.equal((await read()).revision,stage.revision);
   };
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   if(phase==="fresh"){
    await button("Женщина").click();
    for(let i=0;i<2;i++)await button("Продолжить").click();
    await button("Начать историю").click();
    await fixture("stove").waitFor();
    await checkBook(await read(),"new");
    await click(fixture("stove"),"approach_stove142");
    await click(button("«Где я?»"),"where_am_i");
    await click(page.getByText(/Хорошо. Подойду/),"go_stove");
    await click(button("Приняться за растопку печи"),"confirm_stove");
    await click(fixture("stove"),"stove_inspected");
    await click(fixture("chest"),"tinder_collected");
    await click(fixture("south_east"),"firewood_collected");
    await click(fixture("stove"),"stove_lit");
    await click(page.locator("[data-goal-dialogue141] button").first(),"search_key");
    await goal.waitFor();
    const before=await read(), count=commands.length;
    await goal.click();
    await world.locator('[data-area-sheet="overgrown_edge"]').waitFor();
    assert.equal(commands.length,count);
    assert.equal((await read()).revision,before.revision);
    await shot("first-map");
    await click(world.locator('[data-map-action="depart-first142"]'),"depart");
    await click(page.getByText(/Телега старосты/),"starosta_cart");
    await click(page.getByText(/Ловко вытянуть/),"snatch_key_and_slip");
    await click(button("Вернуться домой"),"home");
    await click(fixture("hatch_stand"),"cellar_key_found");
    await click(fixture("hatch_stand"),"hatch_unlocked");
    await click(fixture("hatch_stand"),"descended_to_cellar_1");
    const cellar=await read();assert.equal(cellar.room,"cellar_1");
    await checkBook(cellar,"cellar");
   }else{
    const before=await read();
    await checkBook(before,phase);
    if(before.campaign171.goal){
      await campaign.locator("button[aria-label='Свернуть сюжетную цель']").click();
      assert.equal(await campaign.locator("[data-goal141]").count(),0);
      await campaign.locator("button[aria-label='Развернуть сюжетную цель']").click();
      await goal.waitFor();
    }
    await page.reload({waitUntil:"domcontentloaded"});await campaign.waitFor();
    const after=await read();assert.equal(after.revision,before.revision);
    assert.deepEqual(after.campaign171,before.campaign171);
    assert.deepEqual(after.flags,before.flags);
    if(phase==="before_keeper"||phase==="after_bell"){
      const count=commands.length;
      await goal.click();
      if(after.campaign171.goal?.kind==="map"){
        await world.locator("[data-goal-target141]:visible").first().waitFor();
        await world.locator(".world093__sheet-actions button").filter({hasText:/Открыть поход|Продолжить поход/}).first().click();
      }
      const native=page.locator(phase==="before_keeper"?".mire-shell":".ridge-journey");
      await native.waitFor();
      const details=native.locator(".campaign171-native-book").first();
      await details.locator("summary").click();
      await details.locator(".campaign171-book").waitFor();
      assert.equal(await details.locator(".campaign171-book").getAttribute("data-campaign171-chapter"),after.campaign171.chapter.id);
      await shot("native-book");
      assert.equal(commands.length,count,"native book read must not send a command");
      await details.locator("summary").click();
      if(phase==="after_bell"){
        const [response]=await Promise.all([
          page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v067/ridge/command"&&r.request().postDataJSON().action==="report"),
          native.locator('[data-ridge-action="report"]').click()
        ]);
        assert.ok(response.ok(),await response.text());const reported=await response.json();
        assert.equal(reported.campaign171.complete,true);
        await native.locator(".campaign171-native-book summary").click();
        await native.locator(".campaign171-book[data-complete171=true]").waitFor();
        await shot("native-report-complete");
        assert.ok((await read()).campaign171.complete);
      }
    }
    if(phase==="forest"){
     const count=commands.length;
     await goal.click();
     const target=world.locator("[data-goal-target141]:visible").first();await target.waitFor();
     assert.equal(await target.locator(".campaign171-map-sigil").count(),1);
     await shot("map");
     assert.equal(commands.length,count);
     await world.getByRole("button",{name:"Закрыть карту",exact:true}).click();
     // A real optional road departure with an old save; the view cannot
     // replace the canonical objective with the temporary trail objective.
     const r=await api.post("/v030/command",{headers,data:{revision:after.revision,action:"depart:overgrown_edge"}});
     assert.equal(r.status(),200,await r.text());const trip=await r.json();assert.ok(trip.edge);
     await page.reload({waitUntil:"domcontentloaded"});
     await page.getByRole("button",{name:"Найденные записи",exact:true}).click();
     await book.getByRole("region",{name:"Записи",exact:true}).waitFor();
     await book.getByRole("button",{name:"Последний очаг",exact:true}).click();
     await book.locator(".campaign171-book").waitFor();
     assert.ok((await book.innerText()).includes(before.campaign171.goal.action));
     await shot("travel-book");
     await book.getByRole("button",{name:"Закрыть",exact:true}).click();
     const persisted=await read();assert.equal(persisted.revision,trip.revision);
     assert.deepEqual(persisted.campaign171.goal,before.campaign171.goal);
     const home=await api.post("/v030/command",{headers,data:{revision:persisted.revision,action:"home"}});
     assert.equal(home.status(),200,await home.text());
     const returned=await home.json();assert.ok(!returned.edge);
     assert.deepEqual(returned.campaign171.goal,before.campaign171.goal);
     await page.reload({waitUntil:"domcontentloaded"});await campaign.waitFor();await shot("after-side-return");
   }
   }
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
   assert.deepEqual(errors,[]);
   if(recording)await recording();
   console.log(width,height,phase,"signed campaign, preserved revision, mobile layout");
  }finally{await ctx.close();}
 }
}finally{await api.dispose();await browser.close();}
