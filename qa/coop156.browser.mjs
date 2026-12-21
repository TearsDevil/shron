import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const url=process.env.SHRON_COOP156_ORIGIN??"http://127.0.0.1:58456";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
const forest="REG_045_BLACKWOODS";
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.hostname,"127.0.0.1");assert.equal(db.pathname,"/shron_coop156");
assert.equal(new URL(url).hostname,"127.0.0.1");
const proof=process.env.SHRON_COOP156_PROOF;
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
 const r=await api.get("/coop156",{headers:headers(login)});
 assert.equal(r.status(),200,await r.text());return r.json();
}
async function depart(login){
 const response=await api.post("/v030/command",{headers:headers(login),data:{revision:0,action:"depart:road:0:0"}});
 assert.equal(response.status(),200,await response.text());
 const state=await response.json();assert.equal(state.edge.regionId,forest);
}
async function client(login,init,width,height){
 const context=await browser.newContext({viewport:{width,height},isMobile:true,hasTouch:true,deviceScaleFactor:1,
  reducedMotion:"reduce",...(proof?{recordVideo:{dir:join(proof,"raw"),size:{width,height}}}:{})});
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
const stage=s=>s.page.locator("[data-coop156-status]");
const shot=async(s,name)=>{
 if(!proof)return;
 await s.page.screenshot({path:join(proof,s.width+"-"+name+".png"),animations:"disabled"});
 if(!name.endsWith("offline"))await new Promise(resolve=>setTimeout(resolve,850));
};
async function verifySize(s, button){
 const b=await button.boundingBox();
 assert.ok(b&&b.height>=40&&b.x>=0&&b.x+b.width<=s.width+1&&b.y>=0&&b.y+b.height<=s.height+1,JSON.stringify(b));
}
async function invite(s,target){
 const open=s.page.locator("[data-coop156-world-map]");
 await open.waitFor();
 await open.click();
 const map=s.page.getByRole("dialog",{name:"Живая карта долины"});
 await map.waitFor();
 const no=map.locator('[data-world-location="'+forest+'"]');
 await no.press("Enter");
 await map.locator('[data-map-presence-player="'+target+'"]').click();
 return order(s,"/coop156/invite",s.page.locator('[data-coop156-invite="'+target+'"]'));
}
const action=(s,id)=>stage(s).locator('[data-coop156-action="'+id+'"]');
const choose=(s,id)=>stage(s).locator('[data-coop156-choice="'+id+'"]');

try {
 const identities=[[1701560011,"Яромир"],[1701560012,"Мирослава"],[1701560013,"Молчун"]];
 const init=identities.map(([id,name])=>signature(id,name));
 const [a,b,c]=await Promise.all(init.map(auth));
 execFileSync(process.env.PYTHON??"python",["qa/coop156_seed.py",...([a,b,c].map(x=>x.snapshot.me.id))]);
 await Promise.all([depart(a),depart(b)]);
 const aa=await client(a,init[0],320,568),bb=await client(b,init[1],390,844);
 const invite1=await invite(aa,b.snapshot.me.id);assert.equal(invite1.session.status,"invited");
 await action(bb,"decline").waitFor();
 assert.equal((await apiState(c)).session,null,"third player may not see invitation");
 await shot(bb,"invite");
 const declined=await order(bb,"/coop156/command",action(bb,"decline"),"decline");
 assert.equal(declined.session.status,"declined");
 // Opposite sender avoids manipulating the duration/cooldown in the game.
 await stage(bb).getByRole("button",{name:"Вернуться в игру",exact:true}).click();
 await stage(aa).getByRole("button",{name:"Вернуться в игру",exact:true}).click();
 const invite2=await invite(bb,a.snapshot.me.id);assert.equal(invite2.session.status,"invited");
 await action(aa,"accept").waitFor();await verifySize(aa,action(aa,"accept"));
 const accepted=await order(aa,"/coop156/command",action(aa,"accept"),"accept");
 assert.equal(accepted.session.status,"active");
 await stage(aa).waitFor();await stage(bb).waitFor();
 const [sA,sB]=await Promise.all([apiState(a),apiState(b)]);
 assert.equal(sA.session.id,sB.session.id);
 assert.notEqual(sA.session.privateText,sB.session.privateText);
 assert.doesNotMatch(JSON.stringify(sA),new RegExp(sB.session.privateText.replace(/[.*+?^$${}()|[\]\\]/g,"\\$&")));
 await shot(aa,"scene");await shot(bb,"scene");
 const offeredHint=action(aa,"hint");
 if(await offeredHint.count()){
   await order(aa,"/coop156/command",offeredHint,"hint");
   const shared=stage(bb).locator("[data-coop156-received-hint]"); await shared.waitFor(); assert.ok((await shared.textContent()).includes(sA.session.hint));
   await shot(bb,"hint");
 }
 // Reload the second independent signed page; server session must restore at
 // the same stage, and the first page receives an invalidation from the socket.
 await bb.context.setOffline(true);
 await bb.page.evaluate(()=>window.__coopProof.sockets.at(-1)?.close());
 await stage(aa).locator('[data-coop156-partner-online="false"]').waitFor();
 await shot(aa,"partner-offline");
 await bb.context.setOffline(false);
 await bb.page.reload({waitUntil:"domcontentloaded"});await stage(bb).waitFor();
 await stage(aa).locator('[data-coop156-partner-online="true"]').waitFor();
 assert.equal((await apiState(b)).session.stage,sB.session.stage);
 const decisions=[];
 for(let i=0;i<5;i++){
  const [pa,pb]=await Promise.all([apiState(a),apiState(b)]);
  assert.equal(pa.session.stage,pb.session.stage);
  if(pa.session.status!=="active"){assert.equal(pa.session.status,"finished");break;}
  const pickA=pa.session.choices[0].id;
  const pickB=pb.session.choices[0].id;
  const x=choose(aa,pickA),y=choose(bb,pickB);
  await x.waitFor();await y.waitFor();await verifySize(aa,x);await verifySize(bb,y);
  const replies=await Promise.all([order(aa,"/coop156/command",x,"choose"),order(bb,"/coop156/command",y,"choose")]);
  decisions.push({stage:pa.session.stage,replies:replies.map(x=>x.session.status)});
  await aa.page.waitForFunction(async ({access,old})=>{
   const p=await fetch("/coop156",{headers:{Authorization:"Bearer "+access}}).then(x=>x.json());
   return p.session.status!=="active"||p.session.stage>old;
  },{access:a.access_token,old:pa.session.stage});
 }
 const [end1,end2]=await Promise.all([apiState(a),apiState(b)]);
 assert.equal(end1.session.status,"finished");
 const {personal:p1,...common1}=end1.session.ending;
 const {personal:p2,...common2}=end2.session.ending;
 assert.deepEqual(common1,common2);
 assert.ok(p1&&p2&&p1!==p2);
 await stage(aa).getByText(p1,{exact:false}).waitFor();
 await stage(bb).getByText(p2,{exact:false}).waitFor();
 assert.ok(!(await stage(aa).textContent()).includes(p2));
 await stage(aa).getByText(end1.session.ending.title,{exact:true}).waitFor();
 await stage(bb).getByText(end2.session.ending.title,{exact:true}).waitFor();
 await shot(aa,"ending");await shot(bb,"ending");
 assert.deepEqual(aa.errors,[]);assert.deepEqual(bb.errors,[]);
 console.log(JSON.stringify({widths:[320,390],decisions,ending:end1.session.ending.title}));
} finally {
 await Promise.all(contexts.map(x=>x.close()));await api.dispose();await browser.close();
}
