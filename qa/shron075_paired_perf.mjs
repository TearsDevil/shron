import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {fileURLToPath} from "node:url";
import {chromium,request} from "playwright-core";

// Compare builds without mutating existing characters; only the named, fresh QA seed is accepted.
const localUrl=(s)=>{
 const u=new URL(s);
 assert.ok(u.protocol==="http:" && u.hostname==="127.0.0.1" && u.port &&
   u.pathname==="/" && !u.hash && !u.search && !u.username && !u.password);
 return u.origin;
};
const base=localUrl(process.env.SHRON_PERF_BASELINE);
const candidate=localUrl(process.env.SHRON_PERF_CANDIDATE);
assert.notEqual(base,candidate);
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.ok(db.protocol==="postgresql+asyncpg:" && db.hostname==="127.0.0.1" &&
 db.pathname==="/shron_mire063_ridge067" && !db.search && !db.hash);
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.ENABLE_VOICES072,"true");
assert.equal(process.env.BOT_TOKEN,bot);
const count=Number(process.env.SHRON_BENCH_SAMPLES??8);
assert.ok(Number.isInteger(count)&&count>=3&&count<=20);
const makeInitData=(id)=>{
 const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Ива"})});
 const key=createHmac("sha256","WebAppData").update(bot).digest();
 data.set("hash",createHmac("sha256",key).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return data.toString();
};
const signed=makeInitData(1820730000+Math.floor(Math.random()*500000000));
const api=await request.newContext();
const first=await api.post(base+"/auth/telegram",{data:{init_data:signed}});
assert.equal(first.status(),200,await first.text());
const hero=(await first.json()).snapshot.me.id;
const second=await api.post(candidate+"/auth/telegram",{data:{init_data:signed}});
assert.equal(second.status(),200,await second.text());
assert.equal((await second.json()).snapshot.me.id,hero,"Use both builds over the same disposable database");
const seed=fileURLToPath(new URL("./voices072_seed.py",import.meta.url));
execFileSync("python",[seed,hero],{stdio:"pipe"});
const chrome=await chromium.launch({executablePath:process.env.CHROME||"/usr/bin/chromium",
 args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});

const rows=[];
async function painted(page, selector){
  const element=page.locator(selector).first();
  await element.waitFor({state:"visible",timeout:12000});
  await element.evaluate(async el=>{
    const images=[...(el.matches("img")?[el]:[]),...el.querySelectorAll("img")].filter(img=>img.getClientRects().length&&img.loading!=="lazy");
    await Promise.race([Promise.allSettled(images.map(i=>i.decode())),new Promise(r=>setTimeout(r,1500))]);
    await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
  });
}
async function one(origin,build,network){
 const c=await chrome.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,isMobile:true,hasTouch:true,
   reducedMotion:"reduce",serviceWorkers:"block"});
 try {
  await c.route("https://telegram.org/**",r=>r.fulfill({body:""}));
  await c.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
  await c.addInitScript(s=>{window.Telegram={WebApp:{initData:s,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed);
  const p=await c.newPage();
  const cdp=await c.newCDPSession(p);
  await cdp.send("Network.enable");
  if(network==="slow")await cdp.send("Network.emulateNetworkConditions",{offline:false,latency:220,downloadThroughput:192000,uploadThroughput:96000});
  async function measure(label,action,target){
    const t=performance.now();
    await action();await painted(p,target);
    rows.push({build,network,label,ms:Math.round(performance.now()-t)});
  }
  async function run(label,trigger,target,close=".wax-close"){
    for(const period of ["first","repeat"]){
      await measure(label+"/"+period,()=>p.locator(trigger).first().click(),target);
      await p.locator(close).filter({visible:true}).last().click();
      await p.locator(target).first().waitFor({state:"hidden",timeout:8000});
    }
  }
  await measure("initial-to-hut",()=>p.goto(origin,{waitUntil:"domcontentloaded"}),".layered");
  const boot=await p.evaluate(()=>{const n=performance.getEntriesByType("navigation")[0];return {documentMs:Math.round(n.domContentLoadedEventEnd),transferBytes:performance.getEntriesByType("resource").reduce((n,r)=>n+r.transferSize,0)};});
  rows.push({build,network,label:"document",ms:boot.documentMs,bytes:boot.transferBytes});
  await run("chest",".fixture.chest",".coffer-tray");
  await run("bag",".home .bag",".carry-tabs");
  if(build==="candidate"){
    await p.getByRole("button",{name:"Борислав",exact:true}).click();
    const scene='[data-voice-scene="meet_borislav"]';
    for(const kind of ["first","repeat"]){
      if(!await p.locator(scene).isVisible())break;
      await measure("portrait-dialog/"+kind,async()=>{
        await p.locator(scene).click();
        const next=p.locator(".voices072-dialog").getByRole("button",{name:"Дальше",exact:true});
        await next.waitFor({timeout:8000});
        await next.click();
      },".voices072-hero img");
      await p.keyboard.press("Escape");
    }
    await p.keyboard.press("Escape");
  }
  for(const period of ["first","repeat"]){
    await measure("stairs-down/"+period,()=>p.locator(".hatch_stand").click(),".workshop button.workbench");
    await run("bench/"+period,".workshop button.workbench",".guild button");
    await measure("stairs-up/"+period,()=>p.locator(".stairs").click(),".layered");
  }
 }catch(error){rows.push({build,network,label:"error",error:String(error).slice(0,800)});}
 finally {await c.close();}
}
try{
 for(const network of ["normal","slow"]){
    for(let i=0;i<count;i++){
      const order=i%2?[["candidate",candidate],["baseline",base]]:[["baseline",base],["candidate",candidate]];
      for(const [label,origin] of order)await one(origin,label,network);
    }
 }
 const groups={};
 for(const item of rows){if(item.ms!=null)(groups[[item.network,item.label,item.build].join("|")]??=[]).push(item.ms);}
 console.log(JSON.stringify({protocol:"signed isolated loopback Chromium, 390x844, action to visible images and 2 RAF; click automation overhead included, not physical iPhone",
   knownLimits:["No equivalent portrait-dialog on 0.6.6", "Battle not measured by this harness", "DOM image readiness capped at 1500 ms; CSS backgrounds not separately decoded"],
   results:Object.fromEntries(Object.entries(groups).map(([k,a])=>{a.sort((x,y)=>x-y);return [k,{n:a.length,median:(a[Math.floor((a.length-1)/2)]+a[Math.ceil((a.length-1)/2)])/2}]})),rows},null,2));
 if(rows.some(r=>r.error))process.exitCode=2;
}finally{await chrome.close();await api.dispose();}
