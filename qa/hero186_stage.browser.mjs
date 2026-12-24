/** Real signed Mire/Gatekeeper/Bellringer route using pre-fight isolated saves. */
import assert from "node:assert/strict";
import {createHmac,randomInt} from "node:crypto";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {execFileSync} from "node:child_process";
import {chromium,request} from "playwright-core";
const origin="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT??58482),bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");assert.equal(process.env.APP_ENV,"development");
const folder=process.env.SHRON_RECORD_186_R2; if(folder)mkdirSync(folder,{recursive:true});
const api=await request.newContext({baseURL:origin}),browser=await chromium.launch({executablePath:process.env.CHROME,args:["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"]});
const results=[];
const cases=[[320,568,"preset_m_wanderer_0","gatekeeper"],[375,812,"preset_f_scout_0","bog_wraith"],
 [390,844,"preset_m_hunter_0","deaf_bellringer"],[402,874,"preset_f_fisher_0","gatekeeper"],[430,932,"preset_f_herbalist_0","bog_wraith"],
 [320,568,"preset_m_guardsman_0","deaf_bellringer"],[375,812,"preset_m_fisherman_0","gatekeeper"],[390,844,"preset_f_craftsman_0","bog_wraith"],[402,874,"preset_f_leatherworker_0","deaf_bellringer"]];
try{
 for(const [width,height,preset,foe] of cases.filter(x=>!process.env.SHR186_R2_ONLY||x[2]===process.env.SHR186_R2_ONLY)){
  const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1860000000+randomInt(1,999999),first_name:"Воин"})});
  init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
  const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.ok(auth.ok(),await auth.text());const login=await auth.json();
  execFileSync("python",["qa/hero186_stage_seed.py",login.snapshot.me.id,preset,foe]);
  const ridge=foe==="deaf_bellringer",path=ridge?"/v067/ridge":"/v063/mire";
  const read=async()=>{const r=await api.get(path,{headers:{Authorization:"Bearer "+login.access_token}});assert.ok(r.ok(),await r.text());return r.json();};
  const ctx=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1});
  const errors=[],posted=[];
  try{
   await ctx.route("**/*",r=>new URL(r.request().url()).origin===origin?r.continue():r.fulfill({body:""}));
   await ctx.addInitScript(data=>{
    const handlers=new Map(),bits=new Set();let opened=0,closed=0,draws=0;const poses=new Set(),contacts=[];
    const native=window.createImageBitmap?.bind(window),close=window.ImageBitmap?.prototype.close,clear=CanvasRenderingContext2D.prototype.clearRect;
    if(native){window.createImageBitmap=async(...a)=>{const b=await native(...a);bits.add(b);opened++;return b};window.ImageBitmap.prototype.close=function(){if(bits.delete(this))closed++;return close.call(this)}}
    CanvasRenderingContext2D.prototype.clearRect=function(...a){if(this.canvas.matches(".hero179d-canvas"))draws++;return Reflect.apply(clear,this,a)};
    const mini={initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},onEvent(n,f){if(!handlers.has(n))handlers.set(n,new Set());handlers.get(n).add(f)},offEvent(n,f){handlers.get(n)?.delete(f)}};
    window.__r2={emit(n){mini.isActive=n!=="deactivated";for(const f of handlers.get(n)??[])f()},metrics(){return {opened,closed,decoded:[...bits].reduce((n,b)=>n+b.width*b.height*4,0),draws,canvases:document.querySelectorAll(".hero179d-canvas").length,poses:[...poses],contacts}}};
    Object.defineProperty(window,"Telegram",{configurable:true,get:()=>({WebApp:mini}),set(){}});
    window.addEventListener("DOMContentLoaded",()=>new MutationObserver(rows=>{for(const r of rows){const e=r.target;if(!e.matches?.(".hero179d-canvas"))continue;if(e.dataset.heroPose)poses.add(e.dataset.heroPose);if(e.dataset.heroContactMark==="true"&&e.dataset.heroContactError)contacts.push(Number(e.dataset.heroContactError))}}).observe(document.documentElement,{subtree:true,attributes:true,attributeFilter:["data-hero-contact-mark","data-hero-pose"]}));
   },init.toString());
   const page=await ctx.newPage();page.setDefaultTimeout(24000);
   page.on("pageerror",e=>errors.push(e.message));page.on("request",r=>{if(r.method()==="POST"&&new URL(r.url()).pathname===path+"/command")posted.push(r.postDataJSON())});
   const entry=async()=>{
    await page.goto(origin,{waitUntil:"domcontentloaded"});
    const section=page.locator(ridge?".ridge-journey":".mire-shell"),map=page.locator(".home .map");
    await section.or(map).first().waitFor();
    if(!await section.isVisible()){await map.click();await page.getByRole("button",{name:ridge?/Сухой Кряж/i:/Хозяин( мёртвой гати| Гнилой Топи)/i}).click();}
    await section.waitFor();
   };
   const shot=async name=>{if(folder)await page.screenshot({path:join(folder,preset+"-"+name+".png")})};
   const act=async(action,prep=false)=>{
    const hook=ridge?"data-ridge-action":prep?"data-choice":"data-action";
    const [r]=await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname===path+"/command"&&r.request().method()==="POST"&&r.request().postDataJSON().action===action),page.locator(`[${hook}="${action}"]`).click()]);
    assert.ok(r.ok(),action+" "+await r.text());const next=await r.json();return next;
   };
   await entry();
   let s=await act(ridge?"prepare_boss":"fight",true),b=ridge?s.battle:s.combat;
   assert.equal(b.enemy.id,foe);assert.equal(b.hero.preset,preset);assert.ok(b.heroKit186,JSON.stringify(b.hero));
   assert.equal(b.heroKit186.weapon.code,"knotted_cudgel");assert.equal(b.heroKit186.shield.code,"bark_buckler");
   const rig=page.locator('.combat-stage [data-hero-render="skeletal179d"][data-hero-preset="'+preset+'"]');
   const ready=async()=>{await rig.waitFor();await page.waitForFunction(p=>{const el=document.querySelector('.combat-stage [data-hero-preset="'+p+'"]');return el?.getAttribute('data-hero-equipment')?.includes('knotted_cudgel')&&el?.getAttribute('data-hero-shoes')==='marsh_boots'&&el?.hasAttribute('data-hero-coat')},preset);};
   await ready();
   // Wait for existing foe pack when it is available; the static accepted
   // art is still the fallback and the rig is independent of enemy decoding.
   const foeClip=foe==="gatekeeper"?"gatekeeper":ridge?"bellringer":"bolotnik";
   await page.locator('.combat-stage-host[data-live117~="'+foeClip+'"]').waitFor();
   await shot("after");
   if(folder&&foe==="gatekeeper"&&preset==="preset_m_wanderer_0"){
    // Capture old presentation at the exact same native revision. Only
    // additive presentation field is removed; no fabricated state or action.
    const strip=async route=>{const response=await route.fetch();const json=await response.json();if(json.combat)delete json.combat.heroKit186;await route.fulfill({response,json});};
    const matcher=u=>u.pathname===path;await page.route(matcher,strip);await entry();
    await page.locator('.combat-stage-host[data-live117~="gatekeeper"]').waitFor();await shot("before");
    await page.unroute(matcher,strip);await entry();await ready();
   }
   let rec,frames=[];
   if(folder&&preset==="preset_m_wanderer_0"){
    const dir=join(folder,"gate-frames");mkdirSync(dir,{recursive:true});const cd=await ctx.newCDPSession(page);
    cd.on("Page.screencastFrame",f=>{const name=join(dir,"frame"+frames.length+".jpg");writeFileSync(name,Buffer.from(f.data,"base64"));frames.push({name,t:f.metadata.timestamp});void cd.send("Page.screencastFrameAck",{sessionId:f.sessionId}).catch(()=>{})});
    await cd.send("Page.startScreencast",{format:"jpeg",quality:84,maxWidth:width,maxHeight:height,everyNthFrame:2});
    rec=async()=>{await cd.send("Page.stopScreencast");if(frames.length>5){
     const list=frames.map((f,i)=>["file '"+f.name+"'","duration "+(frames[i+1]?Math.max(.026,Math.min(.75,frames[i+1].t-f.t)):.4)].join(String.fromCharCode(10)));list.push("file '"+frames.at(-1).name+"'");
     writeFileSync(join(dir,"list.txt"),list.join(String.fromCharCode(10)));
     try{execFileSync("ffmpeg",["-loglevel","error","-f","concat","-safe","0","-i",join(dir,"list.txt"),"-vf","format=yuv420p","-r","24","-c:v","libx264","-movflags","+faststart","-y",join(folder,"gate-native.mp4")]);}
     catch(error){if(error.code!=="ENOENT")throw error;console.log("ffmpeg unavailable on runner; original signed screencast frames and timing list retained in artifact.");}
    }}
   }
   const command=ridge&&b.enemy.intent.id==="listen"?"lure":"attack";
   s=await act(command);b=ridge?s.battle:s.combat;await page.waitForTimeout(750);await shot("exchange");
   if(b&&b.actions.some(a=>a.id==="attack"&&a.enabled)&&command!=="attack"){s=await act("attack");b=ridge?s.battle:s.combat;await page.waitForTimeout(750);}
   if(rec)await rec();
   if(b&&b.status!=="defeat"&&b.status!=="victory"){
    const strike=await page.evaluate(()=>window.__r2.metrics());
    assert.ok(strike.contacts.length>0,"acknowledged contact frame missing");assert.ok(strike.contacts.every(x=>x<=3),JSON.stringify(strike.contacts));
    const old=posted.length,saved=await read();await entry();await ready();assert.equal((await read()).revision,saved.revision);assert.equal(posted.length,old);
    await page.evaluate(()=>window.__r2.emit("deactivated"));await page.waitForTimeout(150);const frozen=await page.evaluate(()=>window.__r2.metrics().draws);await page.waitForTimeout(220);assert.equal(await page.evaluate(()=>window.__r2.metrics().draws),frozen);
    await page.evaluate(()=>window.__r2.emit("activated"));await page.waitForTimeout(160);
    const pre=await page.evaluate(()=>window.__r2.metrics());await shot("reloaded");
    await act("retreat");await rig.waitFor({state:"detached"});await page.waitForTimeout(350);
    const post=await page.evaluate(()=>window.__r2.metrics());assert.equal(await page.locator(".combat-stage .hero179d-canvas").count(),0);assert.ok(post.closed>=pre.opened,"combat bitmap leases not released");
    results.push({preset,foe,width,height,commands:posted.length,strike,pre,post});
   }
   assert.deepEqual(errors,[]);console.log(JSON.stringify(results.at(-1)??{preset,foe,commands:posted.length}));
  }finally{await ctx.close();}
 }
 if(folder)writeFileSync(join(folder,"report.json"),JSON.stringify(results,null,2));
}finally{await api.dispose();await browser.close();}
