import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {mkdirSync,mkdtempSync,readFileSync,writeFileSync,rmSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const origin=process.env.SHRON_RELEASE_ORIGIN??"http://127.0.0.1:58440";
const db=new URL(process.env.DATABASE_URL);
const bot="123456:LOCAL_TEST_BOT";
assert.equal(process.env.APP_ENV,"production");
assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(db.host.split(":")[0],"127.0.0.1");
assert.equal(db.pathname,"/shron_release064_tech_gate140");
assert.equal(new URL(origin).hostname,"127.0.0.1");
const atlas=process.env.SHRON_VERIFY_GATE140==="1";
const output=process.env.SHRON_RECORD_GATE140;
const pageWidths=atlas?JSON.parse(readFileSync("frontend/public/assets/live140/foe.json","utf8")).pages.map(p=>{
 const b=readFileSync("frontend/public/assets/live140/"+p.src);
 return [1+b.readUIntLE(24,3),1+b.readUIntLE(27,3)].join("x");
}):[];
if(output)mkdirSync(output,{recursive:true});
const browser=await chromium.launch({executablePath:process.env.CHROME??"/usr/bin/chromium",headless:true,args:["--no-sandbox","--disable-dev-shm-usage"]});
const api=await request.newContext({baseURL:origin});
let ctx,dir;
try{
 const id=atlas?1701400390:1701400320;
 const signed=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Ива"})});
 const key=createHmac("sha256","WebAppData").update(bot).digest();
 signed.set("hash",createHmac("sha256",key).update([...signed].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
 const init=signed.toString();
 const auth=await api.post("/auth/telegram",{data:{init_data:init}});assert.equal(auth.status(),200,await auth.text());
 const login=await auth.json(), headers={Authorization:"Bearer "+login.access_token};
 execFileSync("python",["qa/gatekeeper140_seed.py",login.snapshot.me.id],{stdio:"pipe"});
 const fetchState=async()=>{const r=await api.get("/v063/mire",{headers});assert.ok(r.ok(),await r.text());return r.json();};
 const send=async(state,action)=>{
  const r=await api.post("/v063/mire/command",{headers,data:{revision:state.revision,action}});
  assert.equal(r.status(),200,action+" "+await r.text());
  return r.json();
 };
 let s=await fetchState();
 for(const action of ["resume","prepare_boss"])s=await send(s,action);
 assert.equal(s.status,"prepare");
 ctx=await browser.newContext({viewport:{width:390,height:844},isMobile:true,hasTouch:true,deviceScaleFactor:1});
 await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await ctx.addInitScript(data=>{
  window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},isVersionAtLeast(){return true},
   setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},disableVerticalSwipes(){},requestFullscreen(){}}};
  window.gateSamples=[];
  const old=CanvasRenderingContext2D.prototype.drawImage;
  CanvasRenderingContext2D.prototype.drawImage=function(src,...args){
   const value=Reflect.apply(old,this,[src,...args]);
   const host=this.canvas.closest(".combat-stage-host"), clip=host?.dataset.gateClip140;
   if(clip&&args.length===8&&window.gateSamples.length<10000)
    window.gateSamples.push([clip,args.slice(0,4).join(","),src.width,src.height]);
   return value;
  };
 },init);
 const page=await ctx.newPage(),errors=[],atlasRequests=[],posted=[];
 page.setDefaultTimeout(15000);
 page.on("pageerror",error=>errors.push(error.message));
 page.on("response",r=>{if(r.status()>=400&&/\.(webp|png|jpg|svg)(\?|$)/i.test(r.url()))errors.push(r.url());});
 page.on("request",r=>{
  if(r.url().includes("/assets/live140/"))atlasRequests.push(r.url());
  if(r.method()==="POST"&&r.url().endsWith("/v063/mire/command"))posted.push(r.postDataJSON().action);
 });
 const entry=async()=>{
  await page.goto(origin,{waitUntil:"domcontentloaded"});
  const section=page.locator(".mire-shell");
  const map=page.locator(".home .map");
  await section.or(map).first().waitFor();
  if(!await section.isVisible()){
   await map.click();
   await page.getByRole("button",{name:/Хозяин( мёртвой гати| Гнилой Топи)/i}).click();
  }
  await section.waitFor();
 };
 const waitState=state=>page.locator(`.mire-shell[data-status="${state.status}"][data-revision="${state.revision}"]`).waitFor();
 const click=async(hook,action)=>{
  const [r]=await Promise.all([page.waitForResponse(r=>r.url().endsWith("/v063/mire/command")&&
       r.request().method()==="POST"&&r.request().postDataJSON().action===action),page.locator(`[data-${hook}="${action}"]`).click()]);
  assert.equal(r.status(),200,action+" "+await r.text());const next=await r.json();await waitState(next);return next;
 };
 await entry();await waitState(s);
 assert.equal(atlasRequests.length,0,"optional atlas must not load before the battle");
 let session,frames=[];
 if(output){
  dir=mkdtempSync(join(tmpdir(),"shron140-video-"));
  session=await ctx.newCDPSession(page);
  session.on("Page.screencastFrame",({data,metadata,sessionId})=>{
   void session.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
   if(frames.length>1700)return;
   const name=join(dir,`f${frames.length}.jpg`);writeFileSync(name,Buffer.from(data,"base64"));
   frames.push({name,t:metadata.timestamp??Date.now()/1000});
  });
  await session.send("Page.startScreencast",{format:"jpeg",quality:86,maxWidth:390,maxHeight:844,everyNthFrame:2});
 }
 s=await click("choice","fight");
 assert.equal(s.combat.enemy.id,"gatekeeper");assert.equal(s.combat.enemy.hp,138);assert.equal(s.combat.enemy.maxHp,138);
 const animated=page.locator('.combat-stage-host[data-live117~="gatekeeper"]');
 const both=page.locator('.combat-stage-host[data-live117~="gatekeeper"][data-live118-kit="male:pierce:hunter_spear:bark_buckler"]');
 const shot=async n=>{if(output)await page.screenshot({path:join(output,n+".png")});};
 if(atlas)await both.waitFor();else assert.equal(atlasRequests.length,0);
 const phases=new Set(),motion=new Map();let reopened=false;
 // A bounded gate boss encounter only; no natural prologue or duplicate run.
 for(let n=0;n<28&&s.status==="combat";n++){
  const phase=s.bossPhase.number, intent=s.combat.enemy.intent.id;
  if(!phases.has(phase)){
   phases.add(phase);
   if(atlas){
    const re=phase===1?/^(idle|ready)$/:new RegExp(`^(idle|ready|guard)${phase}$`);
    await page.waitForFunction(([pat])=>new RegExp(pat).test(document.querySelector(".combat-stage-host")?.dataset.gateClip140??""),[re.source]);
   }
   await shot("phase-"+phase);
  }
  if(phase===2&&!reopened){
   reopened=true;
   const saved=await fetchState(), before=posted.length;
   if(atlas){
    await page.evaluate(()=>{window.gateBeforeReload=window.gateSamples;});
    for(const row of await page.evaluate(()=>window.gateBeforeReload))motion.set(row.join("|"),row);
   }
   if(atlas){
    await page.emulateMedia({reducedMotion:"reduce"});
    await page.locator('.combat-stage[data-quality138="light"] img.fallback-beast:not([data-gate-poster140])').waitFor();
    assert.equal(await animated.count(),0,"light mode must use the old pose");
    await page.emulateMedia({reducedMotion:"no-preference"});
   }
   // Stall the full-size arena, old poses and new atlas through the
   // first restored paint. The immediate previews must not depend on them.
   let resumeArt,heldArt=0;
   const pendingArt=new Promise(resolve=>{resumeArt=resolve;});
   const isCombatArt=url=>/\/assets\/(arena-[^/]+\.webp|gatekeeper-(idle|warning|attack|hurt|defend|defeated)-[^/]+\.webp|live140\/foe\.json)$/.test(url.pathname);
   const holdArt=async route=>{heldArt++;await pendingArt;await route.continue().catch(()=>{});};
   if(atlas)await page.route(isCombatArt,holdArt);
   try{
    await entry();await waitState(saved);
    if(atlas){
     const scene=page.locator('.combat-stage[data-gate-underlay140="true"]');
     await scene.locator('img[data-gate-poster140="true"]').waitFor();
     const restored=await scene.evaluate(async root=>{
      const style=getComputedStyle(root);
      const urls=[...style.backgroundImage.matchAll(/url\("([^"]+)"\)/g)].map(m=>m[1]);
      const placeholder=urls.find(url=>url.startsWith("data:image/webp"));
      const bg=new Image();bg.src=placeholder??"";await bg.decode();
      const foe=root.querySelector("img[data-gate-poster140]");
      await foe.decode();
      return {layers:urls.length,preview:[bg.naturalWidth,foe.naturalWidth],bounds:[root.clientWidth,root.clientHeight]};
     });
     assert.ok(heldArt>0&&restored.layers===2&&restored.preview.every(Boolean)&&restored.bounds.every(Boolean),JSON.stringify(restored));
     assert.equal(await animated.count(),0,"the preview must work while the approved atlas is withheld");
     console.log("Restored both immediate previews before full graphics",JSON.stringify(restored));
    }
   }finally{
    resumeArt();
    if(atlas)await page.unroute(isCombatArt,holdArt);
   }
   const actual=await fetchState();
   assert.equal(actual.revision,saved.revision);assert.deepEqual(actual.combat,saved.combat);
   assert.equal(posted.length,before,"opening a saved fight must not send a turn");
   if(atlas){
    await both.waitFor();
    await page.waitForTimeout(315);
    const clips=await page.evaluate(()=>[...new Set(window.gateSamples.map(x=>x[0]))]);
    assert.ok(clips.every(x=>/^(idle|ready|guard)2$/.test(x)),"reload must not replay a hit: "+clips);
   }
  }
  const enabled=id=>s.combat.actions.some(a=>a.id===id&&a.enabled);
  const action=intent==="heavy"?(enabled("dodge")?"dodge":"guard"):
    phase===3&&intent==="brace"&&enabled("heavy")?"heavy":
    (!enabled("attack")||s.combat.player.stamina<9||phase===2&&intent==="brace"&&s.combat.player.stamina<17)?"guard":"attack";
  s=await click("action",action);
  if(atlas&&s.status==="combat")await page.waitForTimeout(650);
 }
 assert.deepEqual([...phases],[1,2,3]);assert.equal(s.status,"decision",JSON.stringify(s));assert.equal(s.trophy.status,"earned");
 if(atlas){
  await page.locator('.combat-stage-host[data-gate-clip140="fall"]').waitFor();
  await page.waitForFunction(dims=>new Set(window.gateSamples.filter(row=>row[0]==="fall"&&dims.includes(row[2]+"x"+row[3])).map(row=>row[1])).size>=2,pageWidths);
  const finalRows=await page.evaluate(()=>window.gateSamples);
  for(const row of finalRows)motion.set(row.join("|"),row);
  // New atlas pages are larger than the old 512px poses. Require distinct
  // source cells for each phase and actual Canvas paints of the fall.
  const real=[...motion.values()].filter(r=>pageWidths.includes(r[2]+"x"+r[3]));
  for(const phase of [1,2,3]){
   const pattern=phase===1?/^(idle|ready|heavy|incoming|guard)$/:new RegExp(`^(idle|ready|heavy|incoming|guard)${phase}$`);
   assert.ok(new Set(real.filter(r=>pattern.test(r[0])).map(r=>r[1])).size>=2,`phase ${phase} atlas did not paint multiple cells`);
  }
  assert.ok(new Set(real.filter(r=>r[0]==="fall").map(r=>r[1])).size>=2,"fall must be actually painted");
  console.log("Painted distinct atlas cells in all phases and fall",Object.fromEntries([...new Set(real.map(r=>r[0]))].map(k=>[k,new Set(real.filter(r=>r[0]===k).map(r=>r[1])).size])));
 }
 await shot("decision");
 s=await click("choice","restore");s=await click("choice","home");s=await click("choice","report");
 assert.equal(s.status,"complete");assert.equal(s.trophy.status,"granted");
 const repeat=await send({...s,revision:s.revision-1},"report");
 assert.equal(repeat.commandApplied,false);
 const inventory=await (await api.get("/hut/snapshot",{headers})).json();
 assert.equal(inventory.me.inventory.filter(x=>x.template_code===s.trophy.code).reduce((a,x)=>a+x.quantity,0),1);
 assert.deepEqual(errors,[]);
 if(session){
  await session.send("Page.stopScreencast");
  assert.ok(frames.length>=20);
  let entries=frames.map((x,i)=>`file '${x.name}'\nduration ${frames[i+1]?Math.max(.026,Math.min(.9,frames[i+1].t-x.t)):.5}`).join("\n");
  entries+=`\nfile '${frames.at(-1).name}'\n`;
  writeFileSync(join(dir,"list.txt"),entries);
  execFileSync("ffmpeg",["-loglevel","error","-f","concat","-safe","0","-i",join(dir,"list.txt"),"-vf","scale=390:844,format=yuv420p","-r","24","-c:v","libx264","-movflags","+faststart","-y",join(output,"gatekeeper-0.7.33.mp4")]);
 }
 console.log(JSON.stringify({version:"0.7.33",atlas,phases:[...phases],reopened,trophy:s.trophy.status,errors,assetRequests:atlasRequests.length}));
}finally{await ctx?.close();await api.dispose();await browser.close();if(dir)rmSync(dir,{recursive:true,force:true});}
