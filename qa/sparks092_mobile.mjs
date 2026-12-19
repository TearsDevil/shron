/** Real input against the local game + isolated R2 API. No real Telegram or Drive calls. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {resolve} from "node:path";
import {chromium,request} from "playwright-core";

const width=Number(process.argv[2]||390);
const height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHRON_092_PORT||58492);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port;
const pg=new URL(process.env.DATABASE_URL);
assert.equal(pg.hostname,"127.0.0.1");
assert.equal(pg.pathname,"/shron_mire063_ridge067");
assert.equal(pg.search,"");
const token="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,token);
assert.equal(process.env.SHRON_SPARKS092_QA,"1");
assert.equal(process.env.SHRON_SPARKS092_DEMO,"1");
const url="/v092/sparks";
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700870000+width,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(token).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
  const a=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
  assert.equal(a.status(),200,await a.text());
  const {snapshot,access_token}=await a.json();
  const headers={Authorization:"Bearer "+access_token};
  execFileSync("python",["qa/hunt087_seed.py",snapshot.me.id,String(width)],{stdio:"pipe"});
  const read=async()=>{const r=await api.get(url,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const command=async(revision,action)=>api.post(url+"/command",{headers,data:{revision,action}});
  assert.equal((await read()).sparks,5);
  assert.equal((await api.get(url)).status(),401);

  const out=process.env.SHRON_092_PROOF;
  const frames=width===390&&process.env.SHRON_092_FRAMES;
  if(out)mkdirSync(out,{recursive:true});
  if(frames)mkdirSync(frames,{recursive:true});
  browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
  const context=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,
    reducedMotion:width===320?"reduce":"no-preference"});
  const page=await context.newPage();
  const errors=[];
  page.on("pageerror",error=>errors.push(error.message));
  await page.route(/https?:\/\/(?!127\.0\.0\.1(:|\/)).+/,r=>r.fulfill({body:""}));
  await page.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},init.toString());
  const proof=async(name,hold=700)=>{
    if(out)await page.screenshot({path:out+"/"+width+"-"+name+".png",animations:"disabled"});
    if(frames)await page.waitForTimeout(hold);
  };
  const button=id=>page.locator(`[data-sparks092-action="${id}"]`).first();
  const openDemo=async()=>{
    const summary=page.getByText("Сценарии стенда",{exact:true});
    await summary.waitFor();
    if(!await button("demo_injury").isVisible())await summary.click();
    await button("demo_injury").waitFor();
  };
  const ack=async()=>{
    const control=page.locator("[data-sparks092-ack]").first();
    if(await control.isVisible())await control.click();
  };
  const act=async id=>{
    const [response]=await Promise.all([
      page.waitForResponse(r=>r.url().endsWith(url+"/command")&&r.request().method()==="POST"&&r.request().postDataJSON().action===id),
      button(id).click()
    ]);
    assert.equal(response.status(),200,await response.text());
    return response.json();
  };
  let cdp, captured=[];
  await page.goto(origin+"/experiments/five-sparks");
  await openDemo();
  const hudIcon=page.getByRole("button",{name:"Подробности об искрах"}).locator(".sparks092-icon").first();
  assert.equal((await hudIcon.boundingBox()).width,width===320?20:28);
  if(process.env.SHRON_092_REQUIRE_ART==="1"){
    const icons=page.getByRole("button",{name:"Подробности об искрах"}).locator("img");
    assert.equal(await icons.count(),5);
    assert.ok(await icons.first().evaluate(async img=>{await img.decode();return img.naturalWidth===256}));
  }
  if(frames){
    cdp=await context.newCDPSession(page);
    cdp.on("Page.screencastFrame", frame=>{
      const t=frame.metadata.timestamp ?? Date.now()/1000;
      const name=String(captured.length).padStart(6,"0")+".jpg";
      writeFileSync(resolve(frames,name),Buffer.from(frame.data,"base64"));
      captured.push([name,t]);
      cdp.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
    });
    await cdp.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:width,maxHeight:height,everyNthFrame:2});
  }
  await proof("01-living",1800);
  await page.getByRole("button",{name:"Подробности об искрах"}).click();
  await proof("02-details",1500);
  await page.keyboard.press("Escape");
  const toggler=page.getByRole("button",{name:"Подробности об искрах"});
  if(await toggler.getAttribute("aria-expanded")==="true") await toggler.click();
  let view=await act("demo_injury");
  assert.equal(view.sparks,5);
  assert.equal(view.lastOutcome.kind,"injury");
  await page.locator("[data-sparks092-ack]").waitFor();
  await proof("03-injury",1600);
  await ack();
  for(let i=4;i>=0;i--){
    await openDemo();
    view=await act("demo_lethal");
    await page.locator("[data-sparks092-ack]").waitFor();
    assert.equal(view.sparks,i);
    assert.equal(view.lastOutcome.kind,"death");
    if(i===4)await proof("04-spark-fades",1300);
    if(i===1)await proof("05-last-spark",1500);
    if(i===0)await proof("06-death",1200);
    await ack();
    if(frames&&i>1)await page.waitForTimeout(550);
  }
  const spirit=page.locator('[data-sparks092-state="spirit"]').first();
  await spirit.waitFor();
  await page.waitForFunction(()=>{
    const boots=document.querySelector(".sparks092-room .traveller:not(.neighbor)")?.getBoundingClientRect();
    const tray=document.querySelector(".sparks092-tray")?.getBoundingClientRect();
    return !!boots&&!!tray&&boots.bottom<=tray.top-5&&boots.top>70;
  });
  await proof("07-navi",1750);
  if(width===402) {
    // Drop one real committed response. Reload must recover the same task.
    await page.route(origin+url+"/command",async route=>{
      if(route.request().postDataJSON().action!=="hearth"){await route.continue();return;}
      const r=await route.fetch();
      assert.equal(r.status(),200);
      await route.abort("connectionreset");
    },{times:1});
    await button("hearth").click();
    await page.waitForFunction(()=>document.readyState==="complete");
    for(let i=0;i<30&&!(await read()).usedTasks.includes("hearth");i++)await page.waitForTimeout(100);
    assert.ok((await read()).usedTasks.includes("hearth"));
    await page.reload();
    await spirit.waitFor();
    await button("gather").waitFor();
  } else {
    view=await act("hearth");
    assert.ok(view.usedTasks.includes("hearth"));
  }
  for(const id of ["gather","help","prepare"]){
    view=await act(id);
    assert.ok(view.usedTasks.includes(id));
    if(frames)await page.waitForTimeout(650);
  }
  await proof("08-tasks",1600);
  view=await act("advance_12h");
  const beforeRevive=view.revision;
  await proof("09-rite-ready",1550);
  view=await act("revive");
  assert.equal(view.sparks,1);
  assert.equal(view.spirit,false);
  assert.equal(view.lastOutcome.kind,"revived");
  await proof("10-revived",2100);
  await ack();
  const replay=await command(beforeRevive,"revive");
  assert.equal(replay.status(),200);
  assert.equal((await replay.json()).applied,false);
  const fresh=await command(view.revision,"revive");
  assert.equal(fresh.status(),409);
  assert.equal((await read()).sparks,1);
  if(width===402) {
    await page.reload();
    await openDemo();
  }
  await proof("11-living-one",1350);
  await page.getByRole("link",{name:"Продолжить игру"}).click();
  await page.waitForURL(origin+"/");
  assert.equal(await page.locator("[data-sparks092-state]").count(),0);
  if(frames)await page.waitForTimeout(1400);
  if(cdp){
    await cdp.send("Page.stopScreencast");
    const finalAt=captured.at(-1)?.[1]??0;
    assert.ok(captured.length>10,"CDP captured too few real frames");
    const lines=["ffconcat version 1.0"];
    for(let i=0;i<captured.length;i++){
      const delta=Math.min(3,Math.max(.04,(captured[i+1]?.[1]??(finalAt+1))-captured[i][1]));
      lines.push(`file '${captured[i][0]}'`,`duration ${delta.toFixed(5)}`);
    }
    lines.push(`file '${captured.at(-1)[0]}'`);
    writeFileSync(resolve(frames,"frames.ffconcat"),lines.join("\n")+"\n");
  }
  assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
  assert.deepEqual(errors,[]);
  console.log(`R2 ${width}×${height}: live courtyard/cabin, injury, five spark losses, Navi and four tasks, 12h test jump, one resurrection, retry/reload, no page errors`);
} finally {
  if(browser)await browser.close();
  await api.dispose();
}
