import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_MAP154_ORIGIN??"http://127.0.0.1:58454";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_map154");
assert.equal(new URL(origin).hostname,"127.0.0.1");
const proof=process.env.SHRON_MAP154_PROOF;
if(proof)mkdirSync(proof,{recursive:true});
const portable=process.env.SHRON_PORTABLE_CHROME?(await import("@sparticuz/chromium")).default:null;
const browser=await chromium.launch({
 executablePath:portable?await portable.executablePath():process.env.CHROME??"/usr/bin/chromium",
 args:portable?portable.args.filter(x=>x!=="--single-process"):["--no-sandbox","--disable-dev-shm-usage","--enable-unsafe-swiftshader"],
});
const api=await request.newContext({baseURL:origin}), contexts=[];
const key=createHmac("sha256","WebAppData").update(bot).digest();
const forest="REG_045_BLACKWOODS";

function signature(id,name){
 const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:name})});
 signed.set("hash",createHmac("sha256",key).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 return signed.toString();
}
async function auth(init_data){
 const res=await api.post("/auth/telegram",{data:{init_data}});
 assert.equal(res.status(),200,await res.text());
 return res.json();
}
async function player(initData,width,height){
 const context=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,reducedMotion:"reduce"});
 contexts.push(context);
 await context.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await context.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await context.addInitScript(data=>{
  const events=new Map(),ws=[], sent=[], received=[];
  window.__map154={ws,sent,received,emit(name){for(const callback of [...(events.get(name)??[])])callback();}};
  const Native=window.WebSocket;
  window.WebSocket=class extends Native{
    constructor(...args){super(...args);if(!new URL(args[0],location.href).pathname.startsWith("/ws/hut/"))return;
      ws.push(this);
      this.addEventListener("message",ev=>{try{
        const packet=JSON.parse(ev.data);
        if(packet.type==="MAP_PRESENCE")received.push(packet);
      }catch{}});
    }
    send(content){try{if(ws.includes(this)&&typeof content==="string")sent.push(JSON.parse(content).type);}catch{}return super.send(content);}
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
 return {context,page,width,height,requests,errors,
  map:page.getByRole("dialog",{name:"Живая карта долины"})};
}
const point=(s,id)=>s.map.locator(`[data-world-location="${id}"]`);
const badge=(s,id)=>point(s,id).locator("[data-map-presence-count]");
const sheet=(s,id)=>s.map.locator(`[data-area-sheet="${id}"]`);
const profile=(s,id)=>s.page.locator(`[data-remote-profile="${id}"]`);
const peer=(s,area,id)=>sheet(s,area).locator(`[data-map-presence-player="${id}"]`);
async function open(s){
 await s.page.locator(".home .map").first().click();
 await s.map.waitFor();
}
async function close(s){
 await s.map.getByRole("button",{name:"Закрыть карту"}).click();
 await s.map.waitFor({state:"hidden"});
}
async function choose(s,id){
 // Use the keyboard if the existing camera puts the scene anchor off screen,
 // otherwise exercise the actual tap through the marker button.
 const el=point(s,id);
 const rect=await el.boundingBox();
 if(rect&&rect.x>=0&&rect.y>=0&&rect.x+rect.width<=s.width&&rect.y+rect.height<=s.height)await el.click();
 else await el.press("Enter");
 await sheet(s,id).waitFor();
}
async function closeSheet(s,id){await sheet(s,id).getByRole("button",{name:"Свернуть сведения"}).click();}
const live=s=>s.page.evaluate(()=>window.__map154.ws.filter(x=>x.readyState===1).length);
const tracked=s=>s.page.evaluate(()=>window.__map154.ws.length);
const packets=s=>s.page.evaluate(()=>window.__map154.received);
async function waitProjection(s,id,location){
 await s.page.waitForFunction(({id,location})=>{
   const player=window.__map154.received.at(-1)?.payload?.players.find(p=>p.id===id);
   return location===null?!player:player?.location===location;
 },{id,location});
}
async function nativeAction(session,match,trigger){
 const [response]=await Promise.all([
  session.page.waitForResponse(r=>r.request().method()==="POST"&&r.url().endsWith("/v030/command")&&match(r.request().postDataJSON().action)),
  trigger(),
 ]);
 assert.equal(response.status(),200,await response.text());
 return response.json();
}
async function status(token){
 const res=await api.get("/v030/snapshot",{headers:{Authorization:"Bearer "+token}});
 assert.equal(res.status(),200,await res.text());
 return res.json();
}
const life=s=>{assert.equal(s.sparks153?.enabled,true,"test requires Five Sparks enabled");
 return {value:s.sparks153.sparks,spirit:s.sparks153.spirit,revision:s.sparks153.commandRev};};
async function capture(session,name){
 if(!proof)return;
 await session.page.bringToFront();
 try{await session.page.screenshot({path:join(proof,`${session.width}-${name}.png`),animations:"disabled",timeout:10000});}
 catch(error){console.warn("Screenshot unavailable in this browser compositor:",name,error.message.split("\n")[0]);}
}
async function onlyPeer(session,area,data){
 await choose(session,area);const item=peer(session,area,data.id);await item.waitFor();
 assert.equal(await item.count(),1,"a room must not duplicate the same peer");return item;
}
function assertPublicRow(player,expected,location){
 assert.equal(player.id,expected.id);assert.equal(player.name,expected.name);
 assert.equal(player.gender,expected.gender);assert.equal(player.appearance?.preset,expected.preset);
 assert.equal(player.location,location);
 for(const k of Object.keys(player))assert.ok(["id","name","gender","avatar_variant","appearance","equipment","profession","activity","activityUntil","location"].includes(k),`unexpected private key: ${k}`);
 if(player.equipment)assert.ok(player.equipment.every(item=>Object.keys(item).every(k=>["slot","template_code"].includes(k))));
}

try{
 const signedM=signature(1701540001,"Яромир"),signedF=signature(1701540002,"Мирослава");
 const loginM=await auth(signedM),loginF=await auth(signedF);
 assert.notEqual(loginM.access_token,loginF.access_token);
 const {male,female}=JSON.parse(execFileSync(process.env.PYTHON??"python",["qa/map154_seed.py",loginM.snapshot.me.id,loginF.snapshot.me.id],{encoding:"utf8"}));
 const first=await player(signedM,320,568),second=await player(signedF,390,844);
 const initialM=await status(loginM.access_token),initialF=await status(loginF.access_token);
 assert.deepEqual(life(initialM),{value:5,spirit:false,revision:0});
 assert.deepEqual(life(initialF),life(initialM));
 await Promise.all([open(first),open(second)]);
 await waitProjection(first,female.id,"shelter");await waitProjection(second,male.id,"shelter");
 const lastM=(await packets(first)).at(-1).payload.players.find(x=>x.id===female.id);
 const lastF=(await packets(second)).at(-1).payload.players.find(x=>x.id===male.id);
 assertPublicRow(lastM,female,"shelter");assertPublicRow(lastF,male,"shelter");
 assert.ok([null,"rest"].includes(lastM.activity));assert.ok([null,"rest"].includes(lastF.activity));
 const woman=await onlyPeer(first,"shelter",female),man=await onlyPeer(second,"shelter",male);
 const initialCount=await badge(first,"shelter").getAttribute("data-map-presence-count");
 assert.equal(initialCount,"1");await capture(first,"same-locus");await capture(second,"same-locus");
 for(const [observer,marker,known,gear] of [[first,woman,female,/копьё/i],[second,man,male,/дубин/i]]){
   await marker.click();
   const card=profile(observer,known.id);
   await card.waitFor();assert.match(await card.innerText(),new RegExp(known.name));
   assert.match(await card.innerText(),gear,"show actual gear from the existing member projection");
   await capture(observer,"peer-profile");
   await card.getByRole("button",{name:"Закрыть",exact:true}).click();
   await card.waitFor({state:"hidden"});
 }
 await closeSheet(second,"shelter");
 assert.equal(first.requests.length,0);assert.equal(second.requests.length,0);
 assert.equal((await status(loginM.access_token)).revision,initialM.revision);

 await choose(second,forest);
 const departure=await nativeAction(second,x=>x.startsWith("depart"),()=>sheet(second,forest).locator('[data-map-action="depart-road"]').click());
 assert.ok(departure.edge,"actual expedition must start");
 await second.page.locator(".journey-scene").waitFor();
 await waitProjection(first,female.id,forest);
 await woman.waitFor({state:"detached"});
 await closeSheet(first,"shelter");
 await badge(first,forest).waitFor();
 assert.equal(await badge(first,forest).getAttribute("data-map-presence-count"),"1");
 assert.equal(await badge(first,"belltower").count(),0,"locked and unvisited story must not receive a presence badge");
 const traveler=await onlyPeer(first,forest,female);
 const traveling=(await packets(first)).at(-1).payload.players.find(x=>x.id===female.id);
 assertPublicRow(traveling,female,forest);assert.equal(traveling.activity,"explore");
 await capture(first,"split-loci");

 const trackedBefore=await tracked(second), countBefore=second.requests.length;
 const stable=await status(loginF.access_token);
 await second.page.evaluate(()=>window.__map154.emit("deactivated"));
 await second.page.locator("html[data-shron-background]").waitFor();
 await second.page.evaluate(()=>window.__map154.ws.forEach(ws=>{if(ws.readyState===1)ws.close(1000,"qa background disconnect");}));
 await waitProjection(first,female.id,null);await traveler.waitFor({state:"detached"});
 await second.page.evaluate(()=>window.__map154.emit("activated"));
 await second.page.locator("html[data-shron-background]").waitFor({state:"detached"});
 await waitProjection(first,female.id,forest);await traveler.waitFor();
 assert.equal(second.requests.length,countBefore,"reconnect does not repeat anything");
 assert.equal(await tracked(second),trackedBefore+1,"one reconnect, not a connection storm");
 assert.equal(await live(second),1);assert.equal(await live(first),1);
 const resumed=await status(loginF.access_token);
 assert.equal(resumed.revision,stable.revision);assert.deepEqual(resumed.edge.visited,stable.edge.visited);
 assert.deepEqual(life(resumed),life(initialF));

 const observerConnections=await tracked(first);
 await first.page.evaluate(()=>{window.__map154.observerHandler=window.__map154.ws.find(x=>x.readyState===1)?.onmessage;});
 for(let n=0;n<3;n++){
   await close(first);await open(first);await onlyPeer(first,forest,female);
   assert.equal(await live(first),1);
 }
 assert.equal(await tracked(first),observerConnections,"parked map does not grow sockets on close/reopen");
 assert.ok(await first.page.evaluate(()=>window.__map154.ws.find(x=>x.readyState===1)?.onmessage===window.__map154.observerHandler));
 assert.ok((await first.page.evaluate(()=>window.__map154.sent)).every(type=>type==="PING"),"map view sends no protocol round trip");
 assert.equal(first.requests.length,0);
 await nativeAction(second,x=>x==="home",()=>second.page.getByRole("button",{name:"Вернуться домой",exact:true}).click());
 const returned=second.page.getByRole("dialog",{name:"Вернулся в схрон"});
 await returned.waitFor();await returned.getByRole("button",{name:"Закрыть",exact:true}).click();
 await waitProjection(first,female.id,"shelter");
 await traveler.waitFor({state:"detached"});
 await closeSheet(first,forest);
 await badge(first,"shelter").waitFor();
 assert.equal(await badge(first,"shelter").getAttribute("data-map-presence-count"),initialCount);
 await open(second);await onlyPeer(second,"shelter",male);await capture(second,"returned");
 assert.deepEqual(life(await status(loginM.access_token)),life(initialM));
 assert.deepEqual(life(await status(loginF.access_token)),life(initialF));
 assert.deepEqual(first.errors,[]);assert.deepEqual(second.errors,[]);
 await second.context.close();
 await waitProjection(first,female.id,null);
 console.log(JSON.stringify({version:"map154",viewports:["320x568","390x844"],twoSignedSessions:true,sameAndSplitLoci:true,
  publicProfiles:true,disconnectedPeerRemoved:true,reconnectOneSocket:true,mapReopened3Times:true,fiveSparksUnchanged:true}));
}finally{
 for(const c of contexts)await c.close().catch(()=>{});
 await api.dispose();await browser.close();
}
