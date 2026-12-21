import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_COMMUNITY152_ORIGIN??"http://127.0.0.1:58452";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_community152");
assert.equal(new URL(origin).hostname,"127.0.0.1");
const proof=process.env.SHRON_COMMUNITY152_PROOF;
if(proof)mkdirSync(proof,{recursive:true});
const portable=process.env.SHRON_PORTABLE_CHROME?(await import("@sparticuz/chromium")).default:null;
const browser=await chromium.launch({
 executablePath:portable?await portable.executablePath():process.env.CHROME??"/usr/bin/chromium",
 args:portable?portable.args.filter(x=>x!=="--single-process"):["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"],
});
const api=await request.newContext({baseURL:origin}), contexts=[];
const key=createHmac("sha256","WebAppData").update(bot).digest();

function signature(id,name){
 const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:name})});
 signed.set("hash",createHmac("sha256",key).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return signed.toString();
}
async function auth(init_data){
 const r=await api.post("/auth/telegram",{data:{init_data}});
 assert.equal(r.status(),200,await r.text());
 return r.json();
}
async function player(initData){
 const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 contexts.push(context);
 await context.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await context.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await context.addInitScript(data=>{
  const events=new Map(),ws=[];
  window.__community152={ws,emit(name){for(const callback of [...(events.get(name)??[])])callback();}};
  const Native=window.WebSocket;
  window.WebSocket=class extends Native{
    constructor(...args){super(...args);if(new URL(args[0],location.href).pathname.startsWith("/ws/hut/"))ws.push(this);}
  };
  window.Telegram={WebApp:{initData:data,platform:"ios",isActive:true,ready(){},expand(){},isVersionAtLeast(){return true},
   setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){},
   onEvent(name,fn){if(!events.has(name))events.set(name,new Set());events.get(name).add(fn);},
   offEvent(name,fn){events.get(name)?.delete(fn);}
  }};
 },initData);
 const page=await context.newPage(), requests=[], errors=[];
 page.setDefaultTimeout(16000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("request",r=>{if(r.method()==="POST"&&r.url().endsWith("/v030/command"))requests.push(r.postDataJSON().action);});
 await page.goto(origin,{waitUntil:"domcontentloaded"});
 await page.locator(".hearth-scene.layered.izba").waitFor();
 return {context,page,requests,errors};
}
const owns=(session,account)=>session.page.locator(`[data-remote-character="${account.id}"]`);
const sockets=session=>session.page.evaluate(()=>window.__community152.ws.filter(socket=>socket.readyState===1).length);
const socketsTracked=session=>session.page.evaluate(()=>window.__community152.ws.length);
async function waitGear(target,code,has=true){
 await target.evaluate((node,{code,has})=>{
  if((node.getAttribute("data-remote-equipment")??"").includes(code)!==has)throw new Error("Gear projection mismatch");
 },{code,has});
}
async function visible(session,peer){
 const node=owns(session,peer);
 await node.waitFor();
 assert.equal(await node.count(),1,"one remote actor");
 assert.equal(await node.evaluate(el=>el.closest(".traveller").querySelectorAll("canvas").length),0,"remote actors do not allocate a Canvas");
 assert.equal(await node.getAttribute("data-remote-preset"),peer.preset);
 assert.match("" + await node.getAttribute("data-remote-gender"),peer.preset.startsWith("preset_f")?/^(female|f|ж)$/i:/^(male|m|м)$/i);
 await waitGear(node,peer.weapon);
 const validArt=await node.evaluate(async (el,preset)=>{
  const candidates=[...el.closest(".traveller").querySelectorAll("img")].filter(img=>img.src.includes(preset));
  return (await Promise.all(candidates.map(async img=>{try{await img.decode();return img.naturalWidth>0;}catch{return false;}}))).some(Boolean);
 },peer.preset);
 assert.equal(validArt,true,"selected appearance asset is actually loaded");
 return node;
}
async function action(session,type,trigger){
 const [response]=await Promise.all([
  session.page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/v030/command")&&r.request().postDataJSON().action===type),
  trigger(),
 ]);
 assert.equal(response.status(),200,await response.text());
 const s=await response.json();
 assert.equal(s.arrived,type);
 return s;
}
async function snapshot(token){
 const r=await api.get("/v030/snapshot",{headers:{Authorization:"Bearer "+token}});
 assert.equal(r.status(),200,await r.text());
 return r.json();
}
async function until(page,cb,arg){return page.waitForFunction(cb,arg,{timeout:15000});}

try{
 const signedM=signature(1701520001,"Яромир"), signedF=signature(1701520002,"Мирослава");
 const loginM=await auth(signedM),loginF=await auth(signedF);
 assert.notEqual(loginM.access_token,loginF.access_token);
 const people=JSON.parse(execFileSync(process.env.PYTHON??"python",["qa/community152_seed.py",loginM.snapshot.me.id,loginF.snapshot.me.id],{encoding:"utf8"}));
 const first=await player(signedM),second=await player(signedF);
 const woman=await visible(first,people.female),man=await visible(second,people.male);
 await waitGear(man,"bark_buckler");
 assert.equal(await sockets(first),1);assert.equal(await sockets(second),1);
 if(proof){
  await first.page.screenshot({path:join(proof,"01-yaromir-sees-miroslava.png")});
  await second.page.screenshot({path:join(proof,"02-miroslava-sees-yaromir.png")});
 }
 await man.click();
 const profile=second.page.getByRole("dialog",{name:new RegExp(people.male.name)});
 await profile.waitFor();
 assert.match(await profile.innerText(),/дубин|щит/i);
 if(proof)await second.page.screenshot({path:join(proof,"03-profile.png")});
 await profile.getByRole("button",{name:"Закрыть",exact:true}).click();
 await profile.waitFor({state:"hidden"});

 // A real floor tap on the mover produces a canonical server path. Compare
 // the observing page before, during and after; it must not jump to the end.
 const before=await man.boundingBox(),scene=await first.page.locator(".hearth-scene.layered.izba").boundingBox();
 const walked=await action(first,"walk",()=>first.page.mouse.click(scene.x+scene.width*390/540,scene.y+scene.height*820/960));
 assert.ok(walked.route.length>=2);
 const startX=await man.evaluate(node=>parseFloat(getComputedStyle(node.closest(".traveller")).left));
 const observedWidth=await second.page.locator(".hearth-scene.layered.izba").evaluate(el=>el.clientWidth);
 const end=walked.position[0]/540*observedWidth;
 assert.ok(Math.abs(startX-end)>8,"remote actor must not jump straight to its destination");
 await until(second.page,({id,end})=>{
  const e=document.querySelector('[data-remote-character="'+id+'"]');
  return e&&Math.abs(parseFloat(getComputedStyle(e.closest(".traveller")).left)-end)<2;
 },{id:people.male.id,end});
 assert.ok(Math.abs((await man.boundingBox()).x-before.x)>35);

 // API uses the same real equip action as the bag; no fabricated peer row.
 const equip=async on=>{
  const r=await api.post("/crafting/equip",{headers:{Authorization:"Bearer "+loginM.access_token},
   data:{item_id:people.male.shieldId,equip:on}});
  assert.equal(r.status(),200,await r.text());
  await until(second.page,({id,on})=>{
   const e=document.querySelector('[data-remote-character="'+id+'"]');
   return e&&(e.getAttribute("data-remote-equipment")??"").includes("bark_buckler")===on;
  },{id:people.male.id,on});
 };
 await equip(false);await equip(true);

 // Leave this room, then re-enter. Neither a scenery layer nor a route
 // replay may show a character in two floors simultaneously.
 await action(first,"down",()=>first.page.locator("[data-goal-fixture141=hatch_stand]").click());
 await first.page.locator(".hearth-scene.workshop").waitFor();
 await man.waitFor({state:"detached"});
 await woman.waitFor({state:"detached"});
 await action(first,"up",()=>first.page.locator("[data-goal-fixture141=stairs]").click());
 await first.page.locator(".hearth-scene.layered.izba").waitFor();
 await visible(first,people.female);await visible(second,people.male);

 // Use the real foreground subscription and drop only this test WebSocket.
 // Do not falsify packets or alter the saved character on resume.
 const saved=await snapshot(loginF.access_token),count=second.requests.length;
 const connections=await socketsTracked(second);
 await second.page.evaluate(()=>window.__community152.emit("deactivated"));
 await second.page.locator("html[data-shron-background]").waitFor();
 await first.page.locator(`[data-remote-character="${people.female.id}"][data-away="true"]`).waitFor();
 await second.page.evaluate(()=>{for(const socket of window.__community152.ws)if(socket.readyState===1)socket.close(1000,"qa background disconnect");});
 await woman.waitFor({state:"detached"});
 await second.page.evaluate(()=>window.__community152.emit("activated"));
 await second.page.locator("html[data-shron-background]").waitFor({state:"detached"});
 await visible(first,people.female);await visible(second,people.male);
 assert.equal(second.requests.length,count,"no replay of game commands");
 const current=await snapshot(loginF.access_token);
 assert.equal(current.revision,saved.revision);
 assert.deepEqual(current.position,saved.position);
 assert.equal(current.room,saved.room);
 assert.equal(await sockets(first),1);assert.equal(await sockets(second),1);
 assert.equal(await socketsTracked(second),connections+1,"one reconnect, not a connection storm");
 assert.deepEqual(first.errors,[]);assert.deepEqual(second.errors,[]);
 await second.context.close();
 await woman.waitFor({state:"detached"});

 console.log(JSON.stringify({version:"0.7.42",viewport:"390x844",twoIndependentSignedSessions:true,
   reciprocalAppearance:true,actualEquipment:true,profile:true,observedInterpolation:true,floorScope:true,
   freshSocketOnResume:true,noCommandReplay:true,disconnectedPeerRemoved:true}));
}finally{
 for(const c of contexts)await c.close().catch(()=>{});
 await api.dispose();await browser.close();
}
