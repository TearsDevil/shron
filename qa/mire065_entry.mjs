/** Built client + real story API on the explicitly isolated 064 technical DB. */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";
const origin=process.env.SHRON_RELEASE_ORIGIN??"http://127.0.0.1:58064";
const db=new URL(process.env.DATABASE_URL);
assert.equal(new URL(origin).hostname,"127.0.0.1");
assert.ok(db.hostname==="127.0.0.1"&&!db.search&&/^\/shron_release064_tech(?:_[a-z0-9_]+)?$/.test(db.pathname));
assert.equal(process.env.APP_ENV,"production");
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
const out=process.argv[2];if(out)mkdirSync(out,{recursive:true});
function sign(id){
 const data=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Ива"})});
 const key=createHmac("sha256","WebAppData").update(bot).digest();
 data.set("hash",createHmac("sha256",key).update([...data].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return data.toString();
}
const baseline=process.env.SHRON_MIRE_COLD_BASELINE==="1";
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({headless:true,executablePath:await binary.executablePath(),args:[...binary.args,"--no-sandbox","--disable-dev-shm-usage"]});
const api=await request.newContext({baseURL:origin});
try{
 for(const [width,height] of [[320,568],[390,844],[402,874]]){
  const initData=sign(1700641000+width);
  const login=await api.post("/auth/telegram",{data:{init_data:initData}});assert.equal(login.status(),200);
  const principal=(await login.json()).snapshot.me.id;
  execFileSync("python",["qa/mire064_technical_seed.py",principal],{stdio:"pipe"});
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true});
  await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
  await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
  await ctx.addInitScript(data=>{
   Object.defineProperty(navigator,"connection",{value:{saveData:true}}); // force genuinely cold chunk
   window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
    setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
  },initData);
  const page=await ctx.newPage(),errors=[],reads=[];
  page.on("pageerror",e=>errors.push(e.message));
  page.on("response",r=>{if(r.status()>=400&&/\.(webp|png|jpg|svg)(\?|$)/i.test(r.url()))errors.push(r.url());});
  page.on("request",r=>{if(r.method()==="GET"&&new URL(r.url()).pathname==="/v063/mire")reads.push(performance.now());});
  let released=Infinity;
  await page.route(/\/assets\/MireStory064-[\w-]+\.js(?:\?|$)/,async route=>{
   await new Promise(resolve=>setTimeout(resolve,700));
   released=performance.now();
   await route.continue();
  });
  await page.route(/\/v063\/mire$/,async route=>{
   await new Promise(resolve=>setTimeout(resolve,350));
   await route.continue();
  });
  try{
   await page.goto(origin);
   await page.locator(".home .map").click();
   const open=page.getByRole("button",{name:/Хозяин( мёртвой гати| Гнилой Топи)/i});
   await open.waitFor();
   assert.equal(reads.length,0,"nothing reads story until entry");
   const start=performance.now();
   await open.click();
   await page.locator('.mire-shell[data-status="available"]').waitFor();
   const interactive=performance.now()-start;
   assert.ok(Number.isFinite(released));
   assert.equal(reads.length,1,"one authenticated read per entry");
   assert.equal(reads[0]<released,!baseline,"first authenticated GET starts before deferred JS completes");
   assert.equal(new URL(page.url()).pathname,"/");
   await page.locator('button[data-choice="investigate"]').click();
   await page.getByRole("heading",{name:"Тревога Борислава",exact:true}).waitFor();
   const trail=page.locator('button[data-choice="follow"]');
   assert.ok((await trail.boundingBox()).height>=44);
   if(!baseline)assert.equal(await trail.locator("img").count(),1,"show existing action art");
   assert.ok(await page.locator(".mire-shell").evaluate(el=>el.scrollWidth<=el.clientWidth+1));
   if(out){
    const clue=page.locator('button[data-clue="clue_starosta_pile_found"]');
    await clue.click();
    await page.locator('.mire063-clue-detail:not([hidden])').waitFor();
    await page.evaluate(()=>Promise.all([...document.images].map(i=>i.decode().catch(()=>{}))));
    await page.screenshot({path:join(out,width+"-тревога-борислава.png"),animations:"disabled"});
   }
   assert.deepEqual(errors,[]);
   console.log(width+"×"+height, JSON.stringify({mode:baseline?"before":"parallel",clickToInteractiveMs:Math.round(interactive),
    readAfterClickMs:Math.round(reads[0]-start),chunkReleaseMs:Math.round(released-start)}));
  }finally{await ctx.close();}
 }
}finally{await api.dispose();await browser.close();}
