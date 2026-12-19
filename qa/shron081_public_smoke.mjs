import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {chromium,request} from "playwright-core";

const approved=process.env.SHRON083_ASSETS==="approved";
const origin="http://127.0.0.1:58081";
const bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.APP_ENV,"development");
assert.ok(process.env.CHROME,"Set the path to the browser explicitly");

const browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const api=await request.newContext({baseURL:origin});
try {
  for(const [width,height] of [[320,568],[390,844],[402,874]]) {
    const initData=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1700810000+width,first_name:"Ива"})});
    const key=createHmac("sha256","WebAppData").update(bot).digest();
    initData.set("hash",createHmac("sha256",key).update([...initData].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
    const auth=await api.post("/auth/telegram",{data:{init_data:initData.toString()}});
    assert.equal(auth.status(),200,await auth.text());
    const {snapshot,access_token}=await auth.json();
    execFileSync("python",["qa/ridge067_seed.py",snapshot.me.id,"restore"],{stdio:"pipe"});
    if(width===320 || approved) execFileSync("python",["qa/shron081_event_seed.py",snapshot.me.id,"cellar"],{stdio:"pipe"});

    const context=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,reducedMotion:"reduce"});
    try {
      const page=await context.newPage();
      page.setDefaultTimeout(12_000);
      const failures=[], requested=[];
      page.on("pageerror",error=>failures.push(error.message));
      page.on("response",response=>{
        if(new URL(response.url()).origin===origin && (response.status()>=500 || (approved && response.status()>=400 && /-private\//.test(response.url())))) failures.push(response.status()+" "+response.url());
      });
      page.on("request",r=>requested.push(r.url()));
      await page.route("**/*",route=>{
        const url=new URL(route.request().url());
        if(url.origin===origin) return route.continue();
        return route.abort();
      });
      await page.addInitScript(s=>{window.Telegram={WebApp:{
        initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
        setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}
      }};},initData.toString());
      await page.goto(origin,{waitUntil:"domcontentloaded"});
      const map=page.getByRole("dialog",{name:"Живая карта долины"});
      const started=page.locator(".home .map");
      await started.waitFor();
      const decoded=async (scope,asset)=>{
        const img=scope.locator(`img[src$="/${asset}.webp"]`).first();
        await img.waitFor({state:"attached"});
        assert.ok(await img.evaluate(async node=>{await node.decode(); return node.naturalWidth>0 && node.naturalHeight>0;}),asset);
      };
      assert.equal(await map.count(),0,"map must be absent in shelter");
      if(approved) assert.ok(!requested.some(url=>/\/travel081-private\//.test(url)),"travel art is eager in shelter");
      if(!approved) assert.ok(!requested.some(url=>/LivingWorldMap078/.test(url)),"map JS is eager");
      for(let n=0;n<2;n++){
        await started.click();
        await map.waitFor();
        if(approved) await decoded(map,"world_map_base");
        const bounds=await map.boundingBox();
        assert.ok(bounds && bounds.x===0 && bounds.y===0 && bounds.width===width && bounds.height===height,JSON.stringify(bounds));
        await map.getByRole("button",{name:"Центрировать на избе"}).click();
        await map.getByRole("button",{name:"Закрыть карту"}).click();
        await map.waitFor({state:"detached"});
        assert.equal(await page.locator(".world079__canvas canvas").count(),0);
      }

      const bag=page.getByRole("dialog",{name:"Сумка и снаряжение"});
      for(let n=0;n<2;n++){
        await page.locator(".home .bag").click();
        await bag.waitFor();
        if(approved && n===0) {
          await bag.getByRole("button",{name:"Снаряжение",exact:true}).click();
          const slots=bag.locator(".kit [data-slot]");
          assert.equal(await slots.count(),8);
          const slot=await slots.first().boundingBox();
          assert.ok(slot && slot.width>=44 && slot.height>=44,"equipment slot is not touch accessible");
        }
        await bag.getByRole("button",{name:"Закрыть",exact:true}).click();
        await bag.waitFor({state:"detached"});
      }
      if(width===320 || approved) {
        await page.getByRole("button",{name:"Спуститься",exact:true}).click();
        await page.getByRole("button",{name:"Верстак",exact:true}).click();
        const bench=page.getByRole("dialog",{name:/^Верстак/});
        const submit=bench.locator(".inv081-craft-dock").getByRole("button",{name:"Смастерить предмет"});
        await submit.waitFor();
        const status=await submit.evaluate(button=>{
          const rect=button.getBoundingClientRect();
          return {top:rect.top,bottom:rect.bottom,height:rect.height,hit:button.contains(document.elementFromPoint(rect.x+rect.width/2,rect.y+rect.height/2)),viewport:window.innerHeight};
        });
        assert.ok(status.height>=44 && status.top>=0 && status.bottom<=status.viewport && status.hit,"320px craft CTA not touch-visible without scrolling: "+JSON.stringify(status));
        await bench.getByRole("button",{name:"Закрыть",exact:true}).click();
        if(approved) {
          await page.getByRole("button",{name:"Подняться",exact:true}).click();
          await started.waitFor();
        }
      }
      if(width===390) {
        const headers={Authorization:"Bearer "+access_token};
        const read=async pathname=>{
          const response=await api.get(pathname,{headers});
          assert.equal(response.status(),200,await response.text());
          return response.json();
        };
        const branches=async()=> (await read("/hut/snapshot")).me.inventory.filter(item=>item.template_code==="dry_branch").reduce((n,item)=>n+item.quantity,0);
        const before=await branches();
        execFileSync("python",["qa/shron081_event_seed.py",snapshot.me.id],{stdio:"pipe"});
        await page.reload({waitUntil:"domcontentloaded"});
        const event=page.locator('.event081-panel[data-event-id="PROP_042_EVT_OE_01"]');
        const travel=page.locator('.hearth.active-travel081 > .travel081-stage');
        await travel.waitFor();
        await event.waitFor();
        const choose=event.getByRole("button",{name:/Обойти сруб стороной/});
        const [response]=await Promise.all([
          page.waitForResponse(r=>r.request().method()==="POST" && r.url().endsWith("/v030/command") && r.request().postDataJSON().action==="c3"),
          choose.click()
        ]);
        assert.equal(response.status(),200,await response.text());
        const confirm=await response.json();
        assert.equal(confirm.edge.bag.dry_branch.qty,1);
        await event.waitFor({state:"detached"});
        await travel.waitFor();
        assert.equal(await branches(),before,"unreturned expedition loot cannot already be in inventory");
        const [returnResponse]=await Promise.all([
          page.waitForResponse(r=>r.request().method()==="POST" && r.url().endsWith("/v030/command") && r.request().postDataJSON().action==="home"),
          page.locator('.forest button[data-journey-action="home"]').click()
        ]);
        assert.equal(returnResponse.status(),200,await returnResponse.text());
        assert.ok((await returnResponse.json()).returnSummary.loot.some(item=>item.code==="dry_branch" && item.quantity===1));
        assert.equal(await branches(),before+1);
        await page.reload({waitUntil:"domcontentloaded"});
        await started.waitFor();
        assert.equal(await branches(),before+1,"reload must not replay server-side return reward");
      }

      if(approved){
        execFileSync("python",["qa/shron081_event_seed.py",snapshot.me.id,"illustrated"],{stdio:"pipe"});
        await page.reload({waitUntil:"domcontentloaded"});
        const travel=page.locator('.hearth.active-travel081 > .travel081-stage');
        const illustrated=page.locator('.event081-panel[data-event-id="PROP_042_EVT_OE_04"]');
        await travel.waitFor();
        await decoded(travel,"travel_forest_edge");
        await illustrated.waitFor();
        await decoded(illustrated,"event_broken_cart");
      }
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width,"page overflows the viewport");
      if(!approved) assert.deepEqual(requested.filter(url=>/-private(?:\/|%2F)/i.test(url)),[],"fallback requests private assets");
      assert.deepEqual(failures,[]);
      console.log(width+"×"+height+(approved?" stock Docker: decoded map and event art, live route, repeated inventory and craft dock":" public fallback: lazy map, open/close cleanup, repeat inventory, no private requests"));
    } finally { await context.close(); }
  }
} finally { await api.dispose(); await browser.close(); }
