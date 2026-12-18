import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {existsSync,mkdirSync,readFileSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_RELEASE_ORIGIN??"http://127.0.0.1:58064";
assert.equal(new URL(origin).hostname,"127.0.0.1");
const pg=new URL(process.env.DATABASE_URL);
assert.equal(pg.hostname,"127.0.0.1");
assert.match(pg.pathname,/^\/shron_release064_tech(?:_[a-z0-9_]+)?$/);
assert.equal(process.env.APP_ENV,"production");
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.BOT_TOKEN,bot);
function signed(id){
 const p=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Ива"})});
 const key=createHmac("sha256","WebAppData").update(bot).digest();
 p.set("hash",createHmac("sha256",key).update([...p].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return p.toString();
}
const out=process.argv[2];if(out)mkdirSync(out,{recursive:true});
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:await binary.executablePath(),headless:true,args:[...binary.args,"--no-sandbox","--disable-dev-shm-usage"]});
const api=await request.newContext({baseURL:origin});
try{
 const health=await api.get("/health");assert.equal(health.status(),200,await health.text());
 const {version}=JSON.parse(readFileSync(new URL("../RELEASE_MANIFEST.json",import.meta.url),"utf8"));
 assert.equal((await health.json()).version,version);
 assert.equal((await api.get("/ready")).status(),200);
 assert.equal((await api.get("/v061/combat")).status(),404);
 assert.ok([400,401,403,422].includes((await api.post("/auth/telegram",{data:{dev_tg_id:1700649999}})).status()));
 for(const [w,h] of [[320,568],[390,844],[402,874]]){
  const initData=signed(1700641000+w);
  const a=await api.post("/auth/telegram",{data:{init_data:initData}});assert.equal(a.status(),200,await a.text());
  const login=await a.json(), expected=login.snapshot.me.id, headers={Authorization:"Bearer "+login.access_token};
  execFileSync("python",["qa/mire064_technical_seed.py",expected],{stdio:"pipe"});
  const ctx=await browser.newContext({viewport:{width:w,height:h},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
  await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
  await ctx.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
   setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};},initData);
  const page=await ctx.newPage(), errors=[];
  page.setDefaultTimeout(18000);
  page.on("pageerror",e=>errors.push(e.message));
  page.on("response",r=>{if(r.status()>=400&&/\.(webp|png|jpg|svg)(\?|$)/i.test(r.url()))errors.push(r.url());});
  const read=async()=>{const r=await api.get("/v063/mire",{headers});assert.equal(r.status(),200,await r.text());return r.json();};
  const action=async(id,options={})=>{
   const s=await read();
   const r=await api.post("/v063/mire/command",{headers,data:{revision:s.revision,action:id,...options}});
   assert.equal(r.status(),200,await r.text());return r.json();
  };
  const shot=async n=>{if(out)await page.screenshot({path:join(out,w+"-"+n+".png"),animations:"disabled"})};
  try{
   await page.goto(origin);
   await page.locator(".home .map").click();
   await page.getByRole("button",{name:/Хозяин( мёртвой гати| Гнилой Топи)/i}).click();
   await page.locator(".mire-shell").waitFor();
   assert.equal(new URL(page.url()).pathname,"/");
   assert.equal((await read()).viewerId,expected);
   await shot("изба-в-сюжет");
   for(const id of ["investigate","follow","read_tracks","inspect_patrol","approach_bolotnik","fight"])await action(id);
   await page.reload();
   await page.locator('.mire-shell[data-status="combat"] .combat-stage[data-render="pixi"]').waitFor();
   assert.equal((await read()).viewerId,expected);
   await shot("активный-бой-после-входа");
   const before=await read();
   const [q1,q2]=await Promise.all([0,1].map(()=>api.post("/v063/mire/command",
       {headers,data:{revision:before.revision,action:"guard"}})));
   assert.equal(q1.status(),200);assert.equal(q2.status(),200);
   const reps=await Promise.all([q1.json(),q2.json()]);assert.equal(reps.filter(x=>x.commandApplied).length,1);
   const saved=await read();
   if(w===390&&process.env.SHRON_RELEASE_RESTART_SIGNAL){
    const p=process.env.SHRON_RELEASE_RESTART_SIGNAL;
    assert.ok(!existsSync(p));writeFileSync(p,"restart");
    const until=Date.now()+25000;
    while(readFileSync(p,"utf8")!=="ready"&&Date.now()<until)await new Promise(r=>setTimeout(r,160));
    assert.equal(readFileSync(p,"utf8"),"ready");
    console.log("API was actually restarted in the middle of the signed battle");
   }
   const reloaded=await read();assert.equal(reloaded.revision,saved.revision);assert.deepEqual(reloaded.combat,saved.combat);
   await page.reload();await page.locator('.mire-shell[data-status="combat"]').waitFor();
   const bounds=await page.locator(".mire-shell").evaluate(e=>[e.scrollHeight,e.clientHeight,e.scrollWidth,e.clientWidth]);
   assert.ok(bounds[0]<=bounds[1]+1&&bounds[2]<=bounds[3]+1,JSON.stringify(bounds));
   await action("retreat");await action("home");assert.equal((await read()).atHut,true);
   assert.deepEqual(errors,[]);
   console.log(`${w}×${h}: built production, signed same principal, no pilot, replay once, resumed exact battle`);
  }finally{await ctx.close();}
 }
}finally{await api.dispose();await browser.close();}
