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
const base=localUrl(process.env.SHRON_VOICES_BASELINE);
const candidate=localUrl(process.env.SHRON_VOICES_CANDIDATE);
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
const marks={baseline:[],candidate:[]};

async function measure(origin){
 const context=await chrome.newContext({viewport:{width:390,height:844},deviceScaleFactor:1,
   isMobile:true,hasTouch:true,reducedMotion:"reduce",serviceWorkers:"block"});
 try {
  await context.route("https://telegram.org/**",r=>r.fulfill({body:""}));
  await context.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
  await context.addInitScript(initData=>{window.Telegram={WebApp:{initData,platform:"ios",ready(){},
   expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},
   setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},signed);
  const page=await context.newPage();
  const faults=[];page.on("pageerror",error=>faults.push(error.message));
  await page.goto(origin);
  await page.getByRole("button",{name:"Борислав",exact:true}).click();
  const button=page.locator('[data-voice-scene="meet_borislav"]');
  await button.waitFor();
  await button.evaluate(el=>el.addEventListener("click",()=>performance.mark("voices-open"),{once:true,capture:true}));
  await button.click();
  const modal=page.locator(".voices072-dialog");
  await modal.waitFor();
  const next=modal.getByRole("button",{name:"Дальше",exact:true});
  if(await next.count())await next.click();
  const values=await modal.evaluate(async el=>{
   const img=el.querySelector(".voices072-hero img");
   if(!img) throw new Error("Missing portrait");
   await img.decode();
   await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
   const start=performance.getEntriesByName("voices-open").at(-1)?.startTime;
   if(start==null||!el.matches(":modal"))throw new Error("Dialog did not reach painted state");
   const resources=performance.getEntriesByType("resource")
     .filter(x=>x.name===img.currentSrc||x.name.includes("/assets/073/"));
   return {ms:Math.round(performance.now()-start),
    dialogBytes:resources.reduce((n,x)=>n+x.transferSize,0)};
  });
  assert.deepEqual(faults,[]);
  return values;
 }finally{await context.close();}
}
try{
 await measure(base); await measure(candidate); // warm the two server processes only.
 for(let i=0;i<count;i++){
  const order=i%2?[["candidate",candidate],["baseline",base]]:[["baseline",base],["candidate",candidate]];
  for(const [label,origin] of order) marks[label].push(await measure(origin));
 }
 const median=a=>{
  const n=a.length,s=[...a].sort((a,b)=>a-b);
  return n%2?s[n>>1]:(s[n/2-1]+s[n/2])/2;
 };
 console.log(JSON.stringify({viewport:[390,844],count,method:"cold context, click and advance to decoded Borislav portrait plus two frames, loopback",
  results:Object.fromEntries(Object.entries(marks).map(([label,rows])=>[label,{
    medianMs:median(rows.map(r=>r.ms)),medianDialogBytes:median(rows.map(r=>r.dialogBytes)),samples:rows
  }]))},null,2));
}finally{await chrome.close();await api.dispose();}
