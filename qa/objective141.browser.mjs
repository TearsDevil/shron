import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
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
const evidence=process.env.SHRON_RECORD_141;
if(evidence)mkdirSync(evidence,{recursive:true});
try {
 for(const [width,height] of [[320,568],[390,844],[402,874]].filter(([w])=>!process.env.SHRON_WIDTH_141||+process.env.SHRON_WIDTH_141===w)) for(const returning of [false,true]){
  const label=returning?"returning":"fresh";
  const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),
   user:JSON.stringify({id:1714100000+randomInt(1,900000),first_name:"Ива"})});
  const secret=createHmac("sha256","WebAppData").update(bot).digest();
  signed.set("hash",createHmac("sha256",secret).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:signed.toString()}});
  assert.equal(auth.status(),200,await auth.text());
  const login=await auth.json();
  if(returning){
   execFileSync("python",["qa/ridge067_seed.py",login.snapshot.me.id,"restore"],{stdio:"pipe"});
   execFileSync("python",["-c",`
import asyncio,sys
from uuid import UUID
from app.core.config import settings
from app.core.database import AsyncSessionLocal,engine
from app.domains.world import ridge067
from app.models.game import Character
assert ridge067.isolated(engine.url) and settings.bot_token=="123456:LOCAL_TEST_BOT"
async def main():
    async with AsyncSessionLocal() as db:
        hero=await db.get(Character,UUID(sys.argv[1]))
        assert hero.onboarding_step==5 and ridge067.branch(hero.narrative)=="restore"
        hero.narrative={**hero.narrative,"road_count":0}
        await db.commit()
asyncio.run(main())
   `,login.snapshot.me.id],{stdio:"pipe"});
  }
  else assert.equal(login.snapshot.me.onboarding_step,0);
  const headers={Authorization:"Bearer "+login.access_token};
  const read=async()=>{const r=await api.get("/v030/snapshot",{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  try {
   await ctx.route("**/*",route=>new URL(route.request().url()).origin===origin ? route.continue() : route.fulfill({body:""}));
   await ctx.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed.toString());
   const page=await ctx.newPage(),errors=[],commands=[];
   page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).pathname==="/v030/command")commands.push(r.postDataJSON()?.action);});
   page.on("pageerror",error=>errors.push(error.message));
   page.setDefaultTimeout(12000);
   const goal=page.locator("[data-goal141]:visible").first();
   const target=page.locator("[data-goal-target141]:visible").first();
   const world=page.getByRole("dialog",{name:"Живая карта долины"});
   const chronicle=page.getByRole("dialog",{name:"Летопись"});
   const shot=async n=>{if(evidence)await page.screenshot({path:join(evidence,width+"-"+label+"-"+n+".png")});};
   await page.goto(origin,{waitUntil:"domcontentloaded"});
   if(!returning){
    await page.getByRole("button",{name:"Женщина",exact:true}).click();
    for(let i=0;i<2;i++)await page.getByRole("button",{name:"Продолжить",exact:true}).click();
    await page.getByText("Начать историю",{exact:true}).click();
    await page.getByText("«Где я?»",{exact:true}).click();
    const [ack]=await Promise.all([
     page.waitForResponse(r=>r.request().method()==="POST"&&new URL(r.url()).pathname==="/v030/command"&&r.request().postDataJSON().action==="go_stove"),
     page.getByText(/Хорошо. Подойду/).click()
    ]);
    assert.ok(ack.ok());
    const reply=await ack.json();
    if(reply.action)await page.locator(`[data-goal141="${reply.action}"]`).waitFor();
    assert.equal((await read()).revision,reply.revision);
   }
   await goal.waitFor();
   const stage=await read();
   assert.equal(stage.done,returning);
   const caption=(await goal.innerText()).trim();
   const goalId=await goal.getAttribute("data-goal141"),goalAction=await goal.locator("strong").innerText();
   assert.ok(caption,"compact goal must show a human-readable label");
   const bounds=await goal.boundingBox();
   assert.ok(bounds && bounds.x>=0 && bounds.y>=0 && bounds.x+bounds.width<=width+1 && bounds.y+bounds.height<=height+1,JSON.stringify(bounds));
   await shot("goal");
   if(returning){
    await page.locator(".home .map").click();
    await world.waitFor();
    await world.locator("button[data-locked=true][tabindex='0']:visible").first().click();
    const requirement=world.locator("[data-route-requirement141]:visible").first();
    await requirement.waitFor();
    assert.ok((await requirement.innerText()).trim());
    await shot("requirement");
    await world.getByRole("button",{name:"Закрыть карту",exact:true}).click();
    await page.getByRole("button",{name:"Летопись",exact:true}).click();
    await chronicle.waitFor();
    const chronicleGoal=chronicle.locator("[data-goal-chronicle141]");
    await chronicleGoal.waitFor();
    assert.equal(await chronicleGoal.getAttribute("data-goal-chronicle141"),goalId);
    assert.ok((await chronicle.innerText()).includes(goalAction));
    await shot("chronicle");
    await chronicle.getByRole("button",{name:"Закрыть",exact:true}).click();
   }
   const count=commands.length;
   if(returning){
    await goal.click();
    await target.waitFor();
    const id=await target.getAttribute("data-goal-target141");
    await world.locator(`[data-area-sheet="${id}"]`).waitFor();
    assert.ok((await target.getAttribute("data-goal-target141")).trim());
    await shot("target");
   }else{
    await goal.click();
    if(stage.target)await page.waitForFunction(id=>document.activeElement?.getAttribute("data-goal-fixture141")===id,stage.target);
    else await page.waitForFunction(()=>!!document.activeElement?.closest("[data-goal-dialogue141]"));
   }
   assert.equal(commands.length,count,"navigation must not start a story command");
   await page.reload({waitUntil:"domcontentloaded"});
   await goal.waitFor();
   assert.equal((await goal.innerText()).trim(),caption,"goal changed after reload with no story transition");
   const saved=await read();
   assert.equal(saved.done,stage.done);
   assert.equal(saved.stage,stage.stage);
   assert.equal(saved.revision,stage.revision);
   if(returning&&width===390){
    // Use the canonical road command on the isolated hero, not a forged
    // expedition, then open records without leaving or resolving the road.
    const r=await api.post("/v030/command",{headers,data:{revision:saved.revision,action:"depart:road:0:0"}});
    assert.equal(r.status(),200,await r.text());
    const trip=await r.json();assert.ok(trip.edge);
    await page.reload({waitUntil:"domcontentloaded"});
    await page.getByRole("button",{name:"Найденные записи",exact:true}).click();
    await chronicle.getByRole("region",{name:"Записи",exact:true}).waitFor();
    await shot("travel-records");
    await chronicle.getByRole("button",{name:"Закрыть",exact:true}).click();
    assert.ok((await read()).edge);
    assert.equal((await read()).revision,trip.revision);
   }
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false);
   assert.deepEqual(errors,[]);
   console.log(width,height,label,"signed objective, navigation and persisted story");
  }finally{await ctx.close();}
 }
}finally{await api.dispose();await browser.close();}
