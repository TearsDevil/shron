/** Short signed browser proof for the unified map. No real account or database. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {resolve} from "node:path";
import {chromium,request} from "playwright-core";

const width=Number(process.argv[2]||390), height={320:568,390:844,402:874}[width];
assert.ok(height);
const port=Number(process.env.SHRON_093_PORT||58493);
assert.ok(Number.isInteger(port)&&port>1024&&port<65535);
const origin="http://127.0.0.1:"+port;
const pg=new URL(process.env.DATABASE_URL);
assert.equal(pg.hostname,"127.0.0.1");
assert.equal(pg.pathname,"/shron_mire063_ridge067");
assert.equal(pg.search,"");
const token="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,token);
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700930000+width,first_name:"Ива"})});
const secret=createHmac("sha256","WebAppData").update(token).digest();
init.set("hash",createHmac("sha256",secret).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const api=await request.newContext({baseURL:origin});
let browser;
try{
  const a=await api.post("/auth/telegram",{data:{init_data:init.toString()}});
  assert.equal(a.status(),200,await a.text());
  const {snapshot,access_token}=await a.json();
  const headers={Authorization:"Bearer "+access_token};
  execFileSync("python",["qa/world093_seed.py",snapshot.me.id,String(width)],{stdio:"pipe"});
  const json=async path=>{const r=await api.get(path,{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const story=()=>json("/v030/snapshot");
  const player=async()=>(await json("/hut/snapshot")).me;
  const life=async()=>{const p=await player();return [p.hp,p.stamina,p.status,p.inventory.map(x=>[x.template_code,x.quantity,x.durability]).sort()]};
  const baseline=await life();
  assert.deepEqual(baseline.slice(0,2),[47,63]);
  const initial=await story();
  assert.equal(initial.done,true);
  assert.equal(initial.roads.regions.length,8);

  const out=process.env.SHRON_093_PROOF;
  const frames=width===390&&process.env.SHRON_093_FRAMES;
  if(out)mkdirSync(out,{recursive:true});
  if(frames)mkdirSync(frames,{recursive:true});
  browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader"]});
  const context=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,
    reducedMotion:width===320?"reduce":"no-preference"});
  const page=await context.newPage(), posted=[], errors=[];
  page.on("pageerror",error=>errors.push(error.message));
  page.on("request",r=>{if(r.method()==="POST"&&r.url().endsWith("/v030/command"))posted.push(r.postDataJSON().action);});
  await page.route(/https?:\/\/(?!127\.0\.0\.1(:|\/)).+/,r=>r.fulfill({body:""}));
  await page.addInitScript(s=>{
    window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
    window.addEventListener("DOMContentLoaded",()=>{
      const style=document.documentElement.style;
      style.setProperty("--tg-safe-area-inset-top","32px");
      style.setProperty("--tg-content-safe-area-inset-top","12px");
      style.setProperty("--tg-safe-area-inset-bottom","21px");
    });
  },init.toString());
  const cdp=await context.newCDPSession(page);
  let captured=[];
  const proof=async(name,hold=700)=>{
    if(out)await page.screenshot({path:out+"/"+width+"-"+name+".png",animations:"disabled"});
    if(frames)await page.waitForTimeout(hold);
  };
  const map=page.getByRole("dialog",{name:"Живая карта долины"});
  const sheet=map.locator(".world093__sheet");
  const point=title=>map.locator(".world093__point").and(map.getByRole("button",{name:new RegExp("^"+title.replace(/[()]/g,"\\$&")+" · ")}));
  const select=async name=>{
    await point(name).click();
    await sheet.waitFor();
    await page.waitForTimeout(width===320?20:330);
  };
  const lower=()=>sheet.locator(".world093__sheet-actions");
  const closeSheet=()=>sheet.getByRole("button",{name:"Свернуть сведения"}).click();
  const closeMap=()=>map.getByRole("button",{name:"Закрыть карту"}).click();
  const cta=id=>map.locator(`[data-map-action="${id}"]`).first();
  const clickMap=async entry=>{
    await entry.click();
    await map.waitFor();
    await page.waitForFunction(()=>document.querySelectorAll(".world093__point").length>=10);
    assert.equal(await page.locator(".prep").count(),0);
  };
  await page.goto(origin+"/",{waitUntil:"domcontentloaded"});
  const door=page.locator(".hearth-scene .fixture.door");
  const outing=page.locator(".home .map").first();
  await door.waitFor();
  await outing.waitFor();
  if(frames){
    cdp.on("Page.screencastFrame", frame=>{
      const t=frame.metadata.timestamp ?? Date.now()/1000;
      const name=String(captured.length).padStart(6,"0")+".jpg";
      writeFileSync(resolve(frames,name),Buffer.from(frame.data,"base64"));
      captured.push([name,t]);cdp.send("Page.screencastFrameAck",{sessionId:frame.sessionId}).catch(()=>{});
    });
    await cdp.send("Page.startScreencast",{format:"jpeg",quality:82,maxWidth:width,maxHeight:height,everyNthFrame:2});
  }
  await proof("01-cabin",1250);
  await clickMap(door);
  assert.deepEqual(posted,["door"]);
  assert.deepEqual(await life(),baseline);
  assert.equal((await story()).edge,null);
  assert.equal(await sheet.count(),0);
  assert.equal(await map.getByText("Последняя запись",{exact:true}).count(),0);
  assert.equal(await map.getByText("Нити судьбы",{exact:true}).count(),0);
  const title=await map.locator(".world079__top h2").boundingBox().catch(()=>null);
  const close=await map.getByRole("button",{name:"Закрыть карту"}).boundingBox();
  assert.ok(close&&close.y>=44,"map controls must clear the simulated Telegram top edge");
  if(title)assert.ok(title.y>=44);
  await proof("02-map",2200);
  for(const name of ["Чернолесье","Гнилая топь","Заброшенный погост","Каменная межа","Мёртвая деревня","Затопленная мельница","Капище расколотого Идола","Разлом под корнями"])
    assert.equal(await point(name).count(),1,name);
  const closed=width===402?"Каменная межа":"Капище расколотого Идола";
  await select(closed);
  const card=await sheet.boundingBox();
  assert.ok(card&&card.height<=height*.47&&card.height>=height*.32,JSON.stringify(card));
  const bounds=await lower().boundingBox();
  assert.ok(bounds&&bounds.y+bounds.height<=height-19,JSON.stringify(bounds));
  assert.equal(await cta("depart-road").count(),0);
  assert.match(await sheet.innerText(),width===402?/оружие/iu:/Заверши|след Хранителей|походов/iu);
  assert.deepEqual(posted,["door"]);
  assert.deepEqual(await life(),baseline);
  await proof("03-locked",1600);
  if(width===402){
    const gear=sheet.getByRole("button",{name:/Надеть.*оружие/iu});
    await gear.click();
    const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
    await bag.waitFor();
    const gearTab=bag.getByRole("button",{name:"Снаряжение",exact:true});
    assert.equal(await gearTab.getAttribute("aria-pressed"),"true");
    const spear=bag.getByRole("button",{name:/копь[её].*×1/iu});
    await spear.click();
    await bag.getByRole("button",{name:"Надеть",exact:true}).click();
    await bag.locator('.pack-tile[data-equipped="true"]').first().waitFor();
    assert.equal((await player()).inventory.find(item=>item.template_code==="hunter_spear")?.equipped_slot,"MAIN_HAND");
    await bag.locator(".wax-close").click();
    await sheet.waitFor();
    assert.equal(await sheet.getAttribute("aria-label"),closed);
    await cta("depart-road").waitFor();
    assert.ok(await cta("depart-road").isEnabled());
    assert.deepEqual(await life(),baseline);
    await proof("03b-geared");
  } else {
    await sheet.getByRole("button",{name:"Подробности"}).click();
    assert.equal(await sheet.getByRole("button",{name:"Скрыть"}).getAttribute("aria-expanded"),"true");
    await sheet.getByRole("button",{name:"Скрыть"}).click();
  }
  await closeSheet();
  await closeMap();
  await clickMap(outing);
  assert.deepEqual(posted,["door"]);
  assert.deepEqual(await life(),baseline);
  assert.equal(await sheet.count(),0);

  if(width===390){
    // Touch interaction on the overview: two fingers zoom, then recenter.
    const center=map.getByRole("button",{name:"Центрировать на избе"});
    const y=height*.46;
    const touch=(type,touchPoints)=>cdp.send("Input.dispatchTouchEvent",{type,touchPoints});
    const p=(x,Y,id)=>({x,y:Y,id});
    const surface=map.locator(".world079__map");
    const before=Number(await surface.getAttribute("data-zoom"));
    await touch("touchStart",[p(width*.44,y,1),p(width*.56,y,2)]);
    await touch("touchMove",[p(width*.20,y-12,1),p(width*.80,y+12,2)]);
    await touch("touchEnd",[]);
    await page.waitForTimeout(400);
    assert.equal(await sheet.count(),0,"pinch must not select or depart");
    const after=Number(await surface.getAttribute("data-zoom"));
    assert.ok(after>before+.1,[before,after]);
    await proof("04-zoom",950);
    await center.click();
    await page.waitForTimeout(360);
    assert.deepEqual(posted,["door"]);
  }

  await select("Чернолесье");
  assert.match(await sheet.innerText(),/Опасность|1\/4/iu);
  const go=cta("depart-road");
  assert.ok(await go.isVisible()&&await go.isEnabled());
  assert.equal(await sheet.locator(".world093__loot img").count(),3);
  assert.equal((await story()).edge,null);
  assert.deepEqual(posted,["door"]);
  const shop=await go.boundingBox();
  assert.ok(shop&&shop.height>=44&&shop.y+shop.height<=height-19);
  await proof("05-available",2200);
  const [departure]=await Promise.all([
    page.waitForResponse(r=>r.url().endsWith("/v030/command")&&String(r.request().postDataJSON().action).startsWith("depart")),
    go.click()
  ]);
  assert.equal(departure.status(),200,await departure.text());
  await page.locator(".journey-scene").waitFor();
  const started=await story();
  assert.ok(started.edge);
  assert.equal(posted.filter(x=>x.startsWith("depart")).length,1);
  assert.ok(!posted.includes("rest"));
  await proof("06-travel",3400);
  await page.reload({waitUntil:"domcontentloaded"});
  await page.locator(".journey-scene").waitFor();
  const resumed=await story();
  assert.equal(resumed.edge?.area,started.edge?.area);
  assert.deepEqual(resumed.edge?.road,started.edge?.road);
  assert.deepEqual(resumed.edge?.visited,started.edge?.visited);
  assert.equal(await map.count(),0);
  assert.deepEqual(errors,[]);
  if(frames){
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
  console.log(`Map 0.7.8 ${width}×${height}: door + same map button, no rest/write on open, all eight regional nodes, lock/equipment, explicit departure, preserved reload`);
} finally {
  if(browser) await browser.close();
  await api.dispose();
}
