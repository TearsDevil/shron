import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {existsSync,mkdirSync,mkdtempSync,readFileSync,rmSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {chromium,request} from "playwright-core";

const bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL);
assert.ok(db.hostname==="127.0.0.1"&&!db.search&&/^\/shron_mire063(?:_[a-z0-9_]+)?$/.test(db.pathname));
assert.equal(process.env.APP_ENV,"production");assert.equal(process.env.SHRON_HERO065A_VISUAL,"1");assert.equal(db.pathname,"/shron_mire063_hero065a");assert.equal(process.env.MIRE063_MODE,"on");assert.equal(process.env.BOT_TOKEN,bot);
const origin="http://127.0.0.1:58065";
const apiUrl=origin;
for(const u of [origin,apiUrl])assert.equal(new URL(u).hostname,"127.0.0.1");
const out=process.argv[2];
if(out)mkdirSync(out,{recursive:true});
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:await binary.executablePath(),headless:true,args:[...binary.args,"--no-sandbox","--disable-dev-shm-usage"]});
const api=await request.newContext({baseURL:apiUrl});
function sign(id){
 const p=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Ратибор"})});
 const secret=createHmac("sha256","WebAppData").update(bot).digest();
 p.set("hash",createHmac("sha256",secret).update([...p].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));return p.toString();
}
async function scenario(width,height){
 const failedWeapon=process.env.SHRON_FAIL_WEAPON_ART==="1";
 const id=1700630000+width+(failedWeapon?10000:0),initData=sign(id);
 const auth=await api.post("/auth/telegram",{data:{init_data:initData}});assert.equal(auth.status(),200,await auth.text());
 const token=(await auth.json()).access_token, headers={Authorization:"Bearer "+token};
 const read=async path=>{const r=await api.get(path,{headers});assert.equal(r.status(),200,await r.text());return r.json()};
 const command=async(st,action,extra={})=>{
  const r=await api.post("/v030/command",{headers,data:{revision:st.revision,action,...extra}});
  assert.equal(r.status(),200,action+" "+await r.text());return r.json();
 };
 const fixture=mode=>execFileSync("python",["qa/mire063_fixture.py",mode,String(id)],{stdio:"pipe"});
 let main=await read("/v030/snapshot");
 const appearance=width===390?["preset_f_herbalist_0","Ива","herbalist"]:["preset_m_hunter_0","Ратибор","hunter"];
 main=await command(main,appearance[0],{name:appearance[1],origin:appearance[2],motive:"Раскрыть тайну Мора"});
 for(let n=0;n<45&&!main.done;n++){
  if(main.edge){
   const action=main.edge.event?"retreat":main.edge.visited.length?"home":"starosta_cart";
   main=await command(main,action);
  }else{
   const action=main.dialogue?.choices?.[0]?.id??main.action;
   assert.ok(action,JSON.stringify(main));
   main=await command(main,action);
  }
 }
 assert.ok(main.done&&main.flags.includes("first_night_survived"),JSON.stringify(main));
 fixture("kit");
 // Actual ordinary road credit; no data injection of road or Mire outcomes.
 for(let tries=0;tries<4&&main.roads.completed===0;tries++){
  main=await command(main,"depart:road:0:0");
  for(let step=0;step<25&&main.edge&&!main.edge.complete;step++){
   const edge=main.edge;
   const possible=edge.event?.choices?.find(c=>!c.supplies||!Object.keys(c.supplies).length)
     ?? edge.event?.choices?.[0];
   const move=edge.enemy?"strike":edge.event?possible?.id:edge.paths?.[0]?.id;
   if(!move)break;
   main=await command(main,move);
  }
  if(main.edge)main=await command(main,"home");
 }
 assert.ok(main.roads.completed>=1,JSON.stringify(main));
 for(const id of ["mire:brief:daring","depart:mire","mire:approach","mire:force","mire:return","mire:debrief:ask"])
  main=await command(main,id);
 assert.equal(main.mire.stage,"goal");
 fixture("rest");
 const page=await browser.newPage({viewport:{width,height},deviceScaleFactor:1,isMobile:true,hasTouch:true});
 page.setDefaultTimeout(17000);
 const errors=[];
 page.on("pageerror",e=>errors.push(e.message));
 page.on("response",r=>{if(r.status()>=400&&(/\.(webp|png|jpg)(\?|$)/i.test(r.url())))errors.push(r.url());});
 let rejectedWeapon=0;
 if(failedWeapon){
  assert.equal(width,320);
  await page.route("**/assets/043/knotted_cudgel.webp",r=>{rejectedWeapon++;return r.abort("failed");});
 }
 await page.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await page.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await page.addInitScript(data=>{window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},
  isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},
  disableVerticalSwipes(){},requestFullscreen(){}}};},initData);
 if(width===320)await page.emulateMedia({reducedMotion:"reduce"});
 await page.goto(origin);
 await page.locator(".home .map").click();
 await page.getByRole("button",{name:/Хозяин( мёртвой гати| Гнилой Топи)/i}).click();
 await page.locator(".mire-shell").waitFor();
 const shot=async(name,element)=>{
  if(!out)return;
  if(element)await element.scrollIntoViewIfNeeded();
  await page.evaluate(()=>Promise.all([...document.images].map(x=>x.decode().catch(()=>{}))));
  await page.screenshot({path:join(out,width+"-"+name+".png"),animations:"disabled"});
 };
 const post=async(el,action)=>{
  const [r]=await Promise.all([page.waitForResponse(r=>r.url().endsWith("/v063/mire/command")&&r.request().method()==="POST"&&r.request().postDataJSON().action===action),
     el.click()]);
  assert.equal(r.status(),200,action+" "+await r.text());
  const next=await r.json();
  await page.locator(`.mire-shell[data-status="${next.status}"][data-revision="${next.revision}"]`).waitFor();
  return next;
 };
 const select=id=>post(page.locator(`[data-choice="${id}"]`),id);
 const failureArena=()=>failedWeapon?page.waitForResponse(r=>/\/assets\/arena-[^/]+\.webp/.test(r.url())&&r.ok()):null;
 const fight=async(take=false)=>{
   if(take){
     const supply=page.getByRole("button",{name:/^Взять:.*повязка/i}).first();
     if(await supply.count()&&await supply.isEnabled())await supply.click();
   }
   return post(page.locator('[data-choice="fight"]'),"fight");
 };
 let video;
 const seen=new Set();
 const act=async id=>{
  const next=await post(page.locator(`[data-action="${id}"]`),id);
  if(!seen.has(id)&&["attack","heavy","guard","dodge"].includes(id)){
    seen.add(id);await shot("action-"+id);
  }
  return next;
 };
 const heal=async()=>{
  await page.locator('[data-action="use"]').click();
  const next=await post(page.getByLabel("Взятые припасы").getByRole("button").first(),"use");
  const healed=(next.combat.turnEvents??[]).find(e=>e.type==="heal"&&e.target==="player"&&e.revision===next.combat.revision);
  assert.ok(healed?.amount>0,"Expected confirmed healing event");
  console.log("065A healed",width,healed.amount);
  seen.add("heal");await shot("action-heal");return next;
 };
 async function battleLoop(s,{boss=false,lose=false}={}){
  const phases=new Set();
  await page.locator(".combat-stage[data-render=pixi]").waitFor();
  const shell=await page.locator(".mire-shell").evaluate(el=>[el.clientHeight,el.scrollHeight,el.clientWidth,el.scrollWidth]);
  assert.ok(shell[1]<=shell[0]+1&&shell[3]<=shell[2]+1,JSON.stringify(shell));
  for(let n=0;n<30&&s.status==="combat";n++){
   const e=s.combat.enemy;
   if(boss&&!lose&&!phases.has(e.phase.number)){
    phases.add(e.phase.number);await shot("boss-phase-"+e.phase.number);
    if(width===402&&e.phase.number===3){
      assert.deepEqual([...phases],[1,2,3]);
      return act("retreat"); // This kit exercises the recovery path, not the trophy path.
    }
   }
   const intent=e.intent.id;
   if(boss&&!lose&&intent==="brace"&&!seen.has("heal")&&s.combat.player.hp<85&&s.combat.supplies?.some(x=>x.selected>0&&x.enabled)){
    s=await heal();continue;
   }
   let id=lose?"heavy":e.opening?"heavy":
    ({strike:boss?"heavy":"attack",heavy:"dodge",brace:"attack"}[intent]);
   if(boss&&!lose&&intent!=="heavy"&&s.combat.player.stamina<12)id="guard";
   if(!s.combat.actions.some(a=>a.id===id&&a.enabled))id=lose?"attack":"guard";
   if(!s.combat.actions.some(a=>a.id===id&&a.enabled))id="guard";
   s=await act(id);
   if(video)await new Promise(resolve=>setTimeout(resolve,320));
  }
  if(boss&&!lose)assert.deepEqual([...phases],[1,2,3]);
  return s;
 }
 try{
  let s=await select("investigate");await shot("01-investigation");
  s=await select("follow");s=await select("read_tracks");
  await page.locator('.mire-signal[data-signal="evidence"]').getByText("Новая улика").waitFor();
  const card=page.locator('button[data-clue="patrol_track"]');
  await card.click();await shot("02-clue",card);
  s=await select("inspect_patrol");
  if(width===390){
   s=await select("listen_mavka");await shot("03-mavka");
   s=await select("cancel");
  }
  s=await select("bypass_mavka");
  await page.locator('.mire-signal[data-signal="evidence"]').getByText("Новое знание").waitFor();
  s=await select("approach_bolotnik");
  const arena=failureArena();
  s=await fight();
  assert.equal(s.combat.hero.model,width===390?"female":"male");
  assert.equal(s.combat.loadout.weapon.code,{320:"knotted_cudgel",390:"hunter_spear",402:"iron_cleaver"}[width]);
  assert.equal(s.combat.loadout.shield?.code??null,width===402?"bark_buckler":null);
  if(failedWeapon){
   await arena;
   assert.ok(rejectedWeapon>0);
   await page.locator(".combat-stage[data-render=pixi] canvas").waitFor();
   assert.equal(await page.locator("[data-held-weapon]").count(),0,"do not show a different weapon");
   const next=await act("guard");
   assert.equal(next.combat.round,2);
   assert.deepEqual(errors,[]);
   console.log("067: arena and authoritative guard survive failed equipped-weapon image");
   return;
  }
  console.log("065A loadout",width,s.combat.hero.model,s.combat.loadout.weapon.code,s.combat.loadout.shield?.code??"-");
  await page.locator(".combat-stage[data-render=pixi]").waitFor();await shot("04-bolotnik");
  if(width===390){
   // Commit a real turn, lose only the reply; reload from server, not client memory.
   let committed=false;
   const fault=async route=>{
    if(route.request().method()!=="POST"||route.request().postDataJSON().action!=="guard")return route.continue();
    const response=await route.fetch();assert.ok(response.ok(),await response.text());
    committed=true;await route.abort("connectionreset");
   };
   await page.route("**/v063/mire/command",fault);
   await page.locator('[data-action="guard"]').click();
   await page.getByRole("button",{name:"Сверить с сервером"}).waitFor();
   assert.ok(committed);
   await page.unroute("**/v063/mire/command",fault);
   if(process.env.SHRON_MIRE_RESTART_SIGNAL){
    const signal=process.env.SHRON_MIRE_RESTART_SIGNAL;
    assert.ok(!existsSync(signal));
    writeFileSync(signal,"restart");
    const until=Date.now()+20000;
    while(readFileSync(signal,"utf8")!=="ready"&&Date.now()<until)await new Promise(r=>setTimeout(r,100));
    assert.equal(readFileSync(signal,"utf8"),"ready");
    console.log("Local server process restarted after accepted turn");
   }
   await page.reload();
   await page.locator('[data-status="combat"]').waitFor();
   s=await read("/v063/mire");assert.equal(s.combat.round,2);assert.equal(s.commandApplied,false);
  }
  s=await battleLoop(s);assert.equal(s.status,"aftermath",JSON.stringify(s));
  s=await select("proceed");s=await select("read_marks");s=await select("examine_order");
  s=await select("discover");assert.ok(s.bossDiscovered);
  await page.locator('.mire-signal[data-signal="arrival"]').getByText("Гатейник найден").waitFor();
  await shot("05-gatekeeper");
  s=await select("hail_keeper");assert.match(s.note,/трижды стучали/);
  s=await select("home");
  if(width===390){
   fixture("rest");fixture("low");
   s=await select("resume");s=await select("prepare_boss");s=await fight();
   s=await battleLoop(s,{boss:true,lose:true});assert.equal(s.combat.status,"defeat");
   await shot("06-defeat");
   s=await select("home");assert.equal(s.atHut,true);
   assert.equal(s.bossDiscovered,true);assert.equal(s.clues.length,3);
   await page.reload();
   await page.locator('.home .map, .mire-shell[data-status="investigation"]').first().waitFor();
   if(await page.locator(".home .map").count()){
     await page.locator(".home .map").click();
     await page.getByRole("button",{name:/Хозяин( мёртвой гати| Гнилой Топи)/i}).click();
   }
   await page.locator('.mire-shell[data-status="investigation"]').waitFor();
   await shot("06-recovery");
  }
  fixture("rest");
  s=await select("resume");s=await select("prepare_boss");await shot("07-preparation");
  if(out&&width===390&&process.env.SHRON_MIRE_RECORD==="1"){
   const session=await page.context().newCDPSession(page), frames=[], dir=mkdtempSync(join(tmpdir(),"shron063-video-"));
   video={session,frames,dir};
   session.on("Page.screencastFrame",({data,metadata,sessionId})=>{
    void session.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
    if(frames.length>=1300)return;
    const name=join(dir,`frame-${frames.length}.jpg`);
    writeFileSync(name,Buffer.from(data,"base64"));
    frames.push({name,t:metadata.timestamp??Date.now()/1000});
   });
   await session.send("Page.startScreencast",{format:"jpeg",quality:79,maxWidth:390,maxHeight:844,everyNthFrame:2});
  }
  s=await fight(true);s=await battleLoop(s,{boss:true});
  assert.ok(seen.has("heal"),"Expected confirmation of an actual used bandage");
  if(width===402){
    assert.equal(s.status,"return");
    assert.equal(s.rewardStatus,"none");
    await shot("08-retreat");
    s=await select("home");assert.equal(s.atHut,true);assert.equal(s.bossDiscovered,true);
    assert.equal(s.clues.length,3);
    assert.deepEqual(errors,[]);
    console.log("065A VISUAL 402×874 signed built client, shield/cleaver, all three phases, safe retreat; no trophy");
    return;
  }
  assert.equal(s.status,"decision",JSON.stringify(s));assert.equal(s.trophy.status,"earned");
  await page.locator('.mire-signal[data-signal="victory"]').waitFor();
  await page.getByRole("region",{name:"Текущая цель"}).getByText(/Реши судьбу переправы/).waitFor();
  await shot("08-victory");await shot("09-decision",page.locator('[data-choice="secret"]'));
  s=await select(width===390?"secret":width===402?"burn":"restore");
  await page.locator('.mire-signal[data-signal="decision"]').waitFor();
  await page.getByRole("region",{name:"Текущая цель"}).getByText(/Вернись в избу к Бориславу/).waitFor();
  s=await select("home");s=await select("report");
  assert.equal(s.status,"complete");assert.equal(s.trophy.status,"granted");assert.ok(s.readyForNext);
  await page.locator('.mire-signal[data-signal="trophy"]').waitFor();
  await page.getByRole("region",{name:"Текущая цель"}).getByText(/новая область пока не открыта/).waitFor();
  await page.getByRole("complementary",{name:"Судьба переправы"}).getByText(s.epilogue,{exact:true}).waitFor();
  await shot("10-trophy",page.getByRole("region",{name:"Сюжетная награда"}));
  const log=page.getByText("Летопись",{exact:true});
  await log.click();await shot("11-chronicle",log);
  if(video){
   await video.session.send("Page.stopScreencast");
   const {frames,dir}=video;
   if(frames.length>=12){
    let list="";
    for(let i=0;i<frames.length;i++)
     list+="file '"+frames[i].name+"'\nduration "+(frames[i+1]?Math.max(.025,Math.min(.8,frames[i+1].t-frames[i].t)):.7)+"\n";
    list+="file '"+frames.at(-1).name+"'\n";
    const sequence=join(dir,"frames.txt");writeFileSync(sequence,list);
    execFileSync("ffmpeg",["-hide_banner","-loglevel","error","-f","concat","-safe","0","-i",sequence,
     "-vf","scale=390:844,format=yuv420p","-r","24","-c:v","libx264","-movflags","+faststart","-y",join(out,"12-boss-and-trophy.mp4")]);
   }
   rmSync(dir,{recursive:true,force:true});
  }
  const summary=await read("/hut/snapshot");
  assert.equal(summary.me.inventory.filter(i=>i.template_code===s.trophy.code).reduce((n,i)=>n+i.quantity,0),1);
  assert.deepEqual(errors,[]);
  console.log(`065A VISUAL ${width}×${height} signed built client, all three Gatekeeper phases, ${s.decision}, unique trophy: ${[...seen].join(",")}`);
 }finally{await page.close();}
}
try{
 for(const [w,h] of [[320,568],[390,844],[402,874]])if(!process.env.SHRON_MIRE_WIDTH||+process.env.SHRON_MIRE_WIDTH===w)await scenario(w,h);
}finally{await api.dispose();await browser.close();}
