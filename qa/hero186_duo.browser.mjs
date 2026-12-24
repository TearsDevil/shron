import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const url="http://127.0.0.1:"+(process.env.SHRON_UI096_PORT??58482);
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(new URL(url).hostname,"127.0.0.1");
const proof=process.env.SHRON_COOP157_PROOF;
const shots=process.env.SHRON_COOP157_SCREENSHOTS;
if(shots)mkdirSync(shots,{recursive:true});
if(proof)mkdirSync(proof,{recursive:true});
const portable=process.env.SHRON_PORTABLE_CHROME?(await import("@sparticuz/chromium")).default:null;
const browser=await chromium.launch({
 executablePath:portable?await portable.executablePath():process.env.CHROME??"/usr/bin/chromium",
 args:portable?portable.args.filter(x=>x!=="--single-process"):
   ["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader","--autoplay-policy=user-gesture-required"]});
const api=await request.newContext({baseURL:url}), contexts=[];
const initKey=createHmac("sha256","WebAppData").update(bot).digest();

function signature(id,name){
 const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:name})});
 signed.set("hash",createHmac("sha256",initKey).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return signed.toString();
}
async function auth(init){
 const r=await api.post("/auth/telegram",{data:{init_data:init}});
 assert.equal(r.status(),200,await r.text());
 return r.json();
}
const headers=login=>({Authorization:"Bearer "+login.access_token});
async function apiState(login){
 const r=await api.get("/coop157",{headers:headers(login)});
 assert.equal(r.status(),200,await r.text());return r.json();
}
async function client(login,init,width,height){
 const context=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,
  reducedMotion:"no-preference",...(proof?{recordVideo:{dir:join(proof,"raw"),size:{width,height}}}:{})});
 contexts.push(context);
 await context.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await context.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await context.addInitScript(data=>{
  const handlers=new Map(), sockets=[], incoming=[];
  const Native=window.WebSocket;
  window.__coopProof={sockets,incoming,emit(name){for(const fn of handlers.get(name)??[])fn();}};
  window.WebSocket=class extends Native {
   constructor(...args){super(...args);
    if(!new URL(args[0],location.href).pathname.startsWith("/ws/hut/"))return;
    sockets.push(this);this.addEventListener("message",event=>{
     try{incoming.push(JSON.parse(event.data).type)}catch{}
    });
   }
  };
  window.Telegram={WebApp:{initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},
   setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},
   onEvent(name,fn){if(!handlers.has(name))handlers.set(name,new Set());handlers.get(name).add(fn);},
   offEvent(name,fn){handlers.get(name)?.delete(fn);}}};
 },init);
 const page=await context.newPage();page.setDefaultTimeout(18000);
 const errors=[];page.on("pageerror",e=>errors.push(e.message));
 await page.goto(url,{waitUntil:"domcontentloaded"});
 await page.waitForFunction(()=>window.__coopProof.incoming.includes("HUT_SNAPSHOT"));
 return {login,context,page,errors,width,height};
}
async function order(s,kind,selector,input){
 const r=s.page.waitForResponse(x=>x.request().method()==="POST"&&new URL(x.url()).pathname===kind&&
  (input===undefined||x.request().postDataJSON()?.action===input));
 await selector.click();
 const reply=await r;assert.equal(reply.status(),200,await reply.text());return reply.json();
}
const stage=s=>s.page.locator("[data-coop157-status]");
const action=(s,id)=>stage(s).locator('[data-coop157-action="'+id+'"]');
const clock=process.env.SHRON_COOP157_CLOCK;
assert.ok(clock,"provide an isolated test clock");
const both=(a,b)=>Promise.all([apiState(a),apiState(b)]).then(rows=>rows.map(x=>x.session));
async function seed(foe,a,b,i){
 writeFileSync(clock,String(i*60));
 execFileSync(process.env.PYTHON??"python",["qa/hero186_duo_seed.py",foe,...[a,b].map(x=>x.snapshot.me.id)]);
}
async function invite(s,targetId){
 await s.page.locator("[data-coop157-invite-open]").click();
 return order(s,"/coop157/invite",s.page.locator('[data-coop157-invite="'+targetId+'"]'));
}
async function send(s,id){
 const button=action(s,id);
 if(id==="retreat") await button.click();
 return order(s,"/coop157/command",button,id);
}
function choice(s){
 const own=s.heroes[s.heroIndex], other=s.heroes[1-s.heroIndex];
 if(!s.canAct.length)return;
 if(s.canAct.includes("aid")&&(other.down||other.hp<15))return "aid";
 if(s.balance159===1&&s.intent==="heavy"){
  if(own.hp<25||other.hp<25)return "defend";
  return s.heroIndex===0?(s.canAct.includes("cover")?"cover":"defend"):
    (s.canAct.includes("attack")?"attack":"defend");
 }
 if(s.balance159===1&&s.intent==="brace"&&s.phase===2&&s.heroIndex===0&&s.canAct.includes("distract"))return "distract";
 if(s.intent==="heavy")return s.canAct.includes("distract")&&own.hp>=25&&s.heroIndex===0?"distract":"defend";
 if(s.intent==="strike"&&own.hp<21)return "defend";
 return s.canAct.includes("attack")?"attack":"defend";
}
try{
 const init=[signature(1861570011,"Яромир"),signature(1861570012,"Мирослава")];
 const [a,b]=await Promise.all(init.map(auth));
 await seed("story_gatekeeper",a,b,0);
 const A=await client(a,init[0],320,568),B=await client(b,init[1],390,844);
 for(let i=0;i<5;i++){
  if(i){
   await seed("bog_wraith",a,b,i);
   for(const s of [A,B]){
    await s.page.reload({waitUntil:"domcontentloaded"});
    await s.page.locator("[data-coop157-invite-open]").waitFor();
   }
  }
  const offer=await invite(A,b.snapshot.me.id);
  assert.equal(offer.session.status,"invited");
  const started=await send(B,"accept");assert.equal(started.session.status,"active");
  if(process.env.ENABLE_DUO_BALANCE159==="true"&&i===0){
   assert.equal(started.session.balance159,1);
   assert.ok(started.session.tacticalHint&&started.session.costs.attack>0);
  }else if(i>0)assert.equal(started.session.balance159,undefined);
  await Promise.all([A,B].map(s=>s.page.locator('[data-coop157-status="active"]').waitFor()));
  for(const s of [A,B]){
   const b=await action(s,"attack").boundingBox();
   assert.ok(b&&b.height>=40&&b.x>=0&&b.y>=0&&b.x+b.width<=s.width+1&&b.y+b.height<=s.height+1,JSON.stringify(b));
   assert.ok(await s.page.evaluate(()=>window.__coopProof.sockets.filter(s=>s.readyState===1).length===1));
  }
  for(const s of [A,B]){
   await s.page.locator('[data-coop157-art="1"] [data-coop157-canvas] canvas').waitFor({timeout:18000});
   assert.equal(await s.page.locator('[data-coop157-canvas] canvas').count(),1);
   await s.page.waitForFunction(()=>[...document.querySelectorAll('.duo157-field [data-hero-render="skeletal179d"]')].length===2);
   const presets=await s.page.locator('.duo157-field [data-hero-render="skeletal179d"]').evaluateAll(es=>es.map(e=>e.dataset.heroPreset).sort());
   assert.deepEqual(presets,["preset_f_leatherworker_0","preset_m_guardsman_0"]);
   await s.page.waitForFunction(()=>[...document.querySelectorAll('.duo157-field [data-hero-render="skeletal179d"]')].every(e=>e.dataset.heroEquipment?.includes("spiked_club")&&e.dataset.heroCoat==="hide_coat"&&e.dataset.heroShoes==="marsh_boots"));
  }
  if(i===0&&shots)for(const s of [A,B]){
   await s.page.locator('.duo157-actions [data-art-ready="loaded"]').first().waitFor({state:"attached"});
   await s.page.screenshot({path:join(shots,s.width+"-boss.png")});
  }
  if(i===1){
   const pixelSig=async s=>s.page.locator('[data-coop157-canvas] canvas').evaluate(c=>c.toDataURL());
   await A.page.evaluate(()=>window.__coopProof.emit("deactivated"));
   const frozen=await pixelSig(A);
   await new Promise(resolve=>setTimeout(resolve,240));
   assert.equal(await pixelSig(A),frozen,"inactive combat continued to animate");
   await A.page.evaluate(()=>window.__coopProof.emit("activated"));
   await A.page.waitForFunction(old=>document.querySelector('[data-coop157-canvas] canvas')?.toDataURL()!==old,frozen);
   await B.context.setOffline(true);
   await B.page.evaluate(()=>window.__coopProof.sockets.at(-1)?.close());
   await A.page.locator('[data-coop157-partner-online="false"]').waitFor();
   await B.context.setOffline(false);
   await B.page.reload({waitUntil:"domcontentloaded"});
   await stage(B).waitFor();
   await A.page.locator('[data-coop157-partner-online="true"]').waitFor();
   const [sa,sb]=await both(a,b);assert.equal(sa.id,sb.id);assert.equal(sa.round,1);
  }
  if(i===0){
   const seen=new Set();let status;
   for(let j=0;j<40;j++){
    const [sa,sb]=await both(a,b);
    assert.equal(sa.id,sb.id);assert.equal(sa.round,sb.round);
    status=sa.status;if(status!=="active")break;
    seen.add(sa.phase);
    const moves=[[A,choice(sa)],[B,choice(sb)]].filter(([,id])=>id);
    await Promise.all(moves.map(([s,id])=>send(s,id)));
    if(proof) await new Promise(resolve=>setTimeout(resolve,560));
   }
   assert.deepEqual([...seen].sort(),[1,2,3]);assert.equal(status,"victory");
   if(proof) await new Promise(resolve=>setTimeout(resolve,1250));
   for(const login of [a,b]){
    const native=await api.get("/v063/mire",{headers:headers(login)});
    assert.equal(native.status(),200,await native.text());
    const m=await native.json();
    assert.equal(m.status,"decision");
    assert.equal(m.trophy.status,"earned");
    for(const id of ["restore","home","report"]){
     const latest=await api.get("/v063/mire",{headers:headers(login)});
     const data={revision:(await latest.json()).revision,action:id};
     const sent=await api.post("/v063/mire/command",{headers:headers(login),data});
     assert.equal(sent.status(),200,await sent.text());
     if(id==="report"){
      assert.equal((await sent.json()).trophy.status,"granted");
      const replay=await api.post("/v063/mire/command",{headers:headers(login),data});
      assert.equal(replay.status(),200,await replay.text());
      assert.equal((await replay.json()).trophy.status,"granted");
     }
    }
   }
  }else{
   await Promise.all([send(A,"retreat"),send(B,"retreat")]);
   const [sa,sb]=await both(a,b);
   assert.equal(sa.status,"retreated");assert.equal(sb.status,"retreated");
  }
  await Promise.all([A,B].map(s=>s.page.locator("[data-coop157-continue]").click()));
  for(const s of [A,B]){
   assert.equal(await s.page.locator('[data-coop157-canvas] canvas').count(),0);assert.equal(await s.page.locator(".duo157-field .hero179d-canvas").count(),0);
   assert.deepEqual(s.errors,[]);
  }
  console.log("completed",i+1,offer.session.foe);
 }
 console.log("SHR-DEV-157: five sequential two-player encounters, mobile layouts, reconnect and canvas cleanup");
}finally{
 for(const context of contexts)await context.close();
 await api.dispose();await browser.close();
}
