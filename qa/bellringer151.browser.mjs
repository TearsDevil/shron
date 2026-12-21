import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,writeFileSync} from "node:fs";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_BELL151_ORIGIN??"http://127.0.0.1:58451";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.APP_ENV,"development");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.hostname,"127.0.0.1");
assert.equal(db.pathname,"/shron_mire063_ridge067");
assert.equal(new URL(origin).hostname,"127.0.0.1");
const atlas=process.env.SHRON_BELL151_ATLAS==="1",record=process.env.SHRON_BELL151_RECORD;
const portable=process.env.SHRON_PORTABLE_CHROME?(await import("@sparticuz/chromium")).default:null;
const browser=await chromium.launch({
 executablePath:portable?await portable.executablePath():process.env.CHROME??"/usr/bin/chromium",
 args:portable?.args??["--no-sandbox","--disable-dev-shm-usage"],
});
const api=await request.newContext({baseURL:origin});
let context;
try{
 const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id:1701510390,first_name:"Ратибор"})});
 const key=createHmac("sha256","WebAppData").update(bot).digest();
 signed.set("hash",createHmac("sha256",key).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const auth=await api.post("/auth/telegram",{data:{init_data:signed.toString()}});assert.equal(auth.status(),200,await auth.text());
 const login=await auth.json(),headers={Authorization:"Bearer "+login.access_token};
 execFileSync("python",["qa/bellringer151_seed.py",login.snapshot.me.id],{stdio:"pipe"});
 const fetchState=async()=>{
  const r=await api.get("/v067/ridge",{headers});assert.ok(r.ok(),await r.text());return r.json();
 };
 context=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 await context.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await context.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await context.addInitScript(data=>{
  window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
   setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
  window.bellFrames=[];
  const old=CanvasRenderingContext2D.prototype.drawImage;
  CanvasRenderingContext2D.prototype.drawImage=function(src,...args){
   const value=Reflect.apply(old,this,[src,...args]);
   const host=this.canvas.closest(".combat-stage-host"), clip=host?.dataset.bellClip151;
   if(clip&&args.length===8&&src.width===2048&&window.bellFrames.length<20000)
    window.bellFrames.push([clip,args.slice(0,4).join(","),src.width,src.height]);
   return value;
  };
 },signed.toString());
 const page=await context.newPage(), posted=[], errors=[],requested=[];
 page.setDefaultTimeout(18000);
 page.on("pageerror",e=>errors.push(e.message));
 page.on("request",r=>{
  if(r.url().includes("/assets/live151/"))requested.push(r.url());
  if(r.method()==="POST"&&r.url().endsWith("/v067/ridge/command"))posted.push(r.postDataJSON().action);
 });
 const entry=async()=>{await page.goto(origin,{waitUntil:"domcontentloaded"});await page.locator(".ridge-journey").waitFor();};
 const act=async action=>{
  const [r]=await Promise.all([page.waitForResponse(r=>r.url().endsWith("/v067/ridge/command")&&
   r.request().method()==="POST"&&r.request().postDataJSON().action===action),page.locator(`[data-ridge-action="${action}"]`).click()]);
  assert.equal(r.status(),200,action+" "+await r.text());
  const state=await r.json();assert.equal(state.applied,true);
  return state;
 };
 await entry();
 assert.equal(requested.length,0,"optional art requested before battle");
 let session;
 const frames=[];
 if(record){
  mkdirSync(record,{recursive:true});
  session=await context.newCDPSession(page);
  session.on("Page.screencastFrame",({data,metadata,sessionId})=>{
   void session.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
   if(frames.length>1700)return;
   const name=String(frames.length).padStart(6,"0")+".jpg";
   writeFileSync(join(record,name),Buffer.from(data,"base64"));
   frames.push({name,t:metadata.timestamp??Date.now()/1000});
  });
  await session.send("Page.startScreencast",{format:"jpeg",quality:86,maxWidth:390,maxHeight:844,everyNthFrame:2});
 }
 let s=await act("prepare_boss");
 const both=page.locator('.combat-stage-host[data-live117~="bellringer"][data-live117~="d6"]');
 assert.equal(s.battle.enemy.id,"deaf_bellringer");
 assert.equal(s.battle.enemy.phase.number,1);
 assert.equal(s.battle.enemy.maxHp,126);
 if(atlas){
  await both.waitFor();
  assert.equal(await page.locator(".battle098-world canvas").count(),1,"one shared stage");
  const stance=await both.getAttribute("data-live118-kit");
  assert.match(stance??"",/^male:blunt:knotted_cudgel:bark_buckler$/);
  await page.waitForFunction(()=>window.bellFrames.length>4);
  assert.deepEqual(await both.locator("canvas").boundingBox(),{x:0,y:0,width:390,height:844},"combat canvas must cover the visible mobile viewport");
  const painted=await both.locator("canvas").evaluate(canvas=>{
   const context=canvas.getContext("2d");
   return [ [45,110], [205,115] ].map(([x,width])=>{
    const pixels=context.getImageData(x,310,width,255).data;let count=0;
    for(let i=3;i<pixels.length;i+=4)if(pixels[i]>150)count++;
    return count;
   });
  });
  assert.ok(painted.every(count=>count>650),"both actor regions actually contain painted pixels: "+painted);
  if(record)await page.screenshot({path:join(record,"battle.png")});
 }else{
  assert.equal(await both.count(),0);
  assert.equal(requested.length,0);
  await page.locator('.ridge-sprite-boss').waitFor();
 }
 const observed=new Set(), expected=new Set([1]);
 const samples=async()=>{
  if(atlas)for(const [clip] of await page.evaluate(()=>window.bellFrames))observed.add(clip);
 };
 // Real UI actions at the already discovered boss. Wait only for the short
 // clips the QA needs; no travel clocks or synthetic combat calculations.
 let usedWave=false, moved=0, phase1Checked=false;
 for(;s.battle&&moved<22;moved++){
  const b=s.battle, intent=b.enemy.intent.id,phase=b.enemy.phase.number;
  let action=intent==="listen"?"lure":intent==="swing"?"guard":intent==="bell"?"cover":intent==="rampage"?"cover":"heavy";
  if(b.opening)action="heavy";
  if(intent==="bell"&&!usedWave){action="guard";usedWave=true;}
  if(b.player.hp<=25&&b.actions.some(x=>x.id==="tonic"&&x.enabled))action="tonic";
  if(!b.actions.some(x=>x.id===action&&x.enabled))action="cover";
  s=await act(action);
  assert.equal(s.bellTurn.phaseBefore,phase);
  assert.equal(s.bellTurn.intent,intent);
  if(s.battle)expected.add(s.battle.enemy.phase.number);
  if(atlas&&(s.bellTurn.phaseBefore!==s.bellTurn.phaseAfter||intent==="bell"&&action==="guard"||moved===0)){
   const clip=moved===0?"stun":s.bellTurn.phaseAfter!==phase?`transition${s.bellTurn.phaseAfter}`:`heavy${phase}`;
   await page.waitForFunction(key=>window.bellFrames.some(row=>row[0]===key),clip);
   await page.waitForTimeout(300);
  }else if(record)await page.waitForTimeout(650);
  if(atlas&&expected.has(2)&&!phase1Checked){
   phase1Checked=true;
   // Toggle light mode and restore when not recording, keeping the live
   // recording continuous. A fresh entry must not replay old commands.
   if(!record){
    const pre=posted.length,preArt=requested.length,saved=await fetchState();
    await samples();
    // Give each quality mode a fresh document. CDP media feature updates are
    // not guaranteed to notify an already mounted MediaQueryList in headless
    // Chromium; moreover the existing overload downgrade is document-sticky.
    await page.emulateMedia({reducedMotion:"reduce"});
    await entry();
    assert.equal(await page.evaluate(()=>matchMedia("(prefers-reduced-motion: reduce)").matches),true);
    const light=page.locator('.combat-stage[data-quality138="light"] .fallback-beast');
    await light.waitFor();
    await light.evaluate(async image=>{await image.decode();if(!image.naturalWidth)throw Error("Missing Bellringer fallback image");});
    assert.equal(await page.locator(".combat-stage-host canvas").count(),0);
    assert.equal(requested.length,preArt,"light re-entry must not request the optional atlas");
    assert.equal(posted.length,pre);
    assert.deepEqual(await fetchState(),saved);
    await page.emulateMedia({reducedMotion:"no-preference"});
    await entry();
    assert.equal(await page.evaluate(()=>matchMedia("(prefers-reduced-motion: reduce)").matches),false);
    await both.waitFor();
    assert.equal(posted.length,pre);
    assert.deepEqual(await fetchState(),saved);
    assert.ok(!/^(hurt|stun|transition|heavy|incoming)/.test(await both.getAttribute("data-bell-clip151")??""));
   }
  }
 }
 assert.deepEqual([...expected],[1,2,3]);
 assert.ok(usedWave,"exercise true bell reply");
 assert.equal(s.outcome?.kind,"victory");
 assert.equal(s.step,"decision");
 if(atlas){
  await page.waitForFunction(()=>window.bellFrames.some(row=>row[0]==="fall"));
  await samples();
  for(const name of ["stun","transition2","transition3","heavy2","fall"])assert.ok(observed.has(name),name);
  const drawn=await page.evaluate(()=>window.bellFrames.length);
  assert.ok(drawn>10,"atlas textures must draw in Canvas");
 }
 await page.locator('[data-ridge-action="silent"]').waitFor();
 const rejoined=await fetchState();
 assert.equal(rejoined.revision,s.revision);assert.equal(rejoined.step,"decision");
 if(session){
  await page.waitForTimeout(1100);
  await session.send("Page.stopScreencast");
  writeFileSync(join(record,"frames.json"),JSON.stringify(frames));
 }
 assert.deepEqual(errors,[]);
 console.log(JSON.stringify({version:"0.7.41",atlas,turns:moved,hp:126,phases:[...expected],result:s.outcome.kind,clips:[...observed],atlasRequests:requested.length,postBattle:s.step}));
}finally{await context?.close();await api.dispose();await browser.close();}
