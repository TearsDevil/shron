import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {execFileSync} from "node:child_process";
import {existsSync,mkdirSync,mkdtempSync,readFileSync,renameSync,rmSync,writeFileSync} from "node:fs";
import {tmpdir} from "node:os";
import {performance} from "node:perf_hooks";
import {join} from "node:path";

const bot="123456:LOCAL_TEST_BOT";
const ridge=process.env.SHRON_NATURAL_RIDGE==="1";
const accelerated=process.env.SHRON_QA_ACCELERATED_077==="1", natural077=process.env.SHRON_NATURAL_077==="1";
const clockFile=process.env.SHRON_QA_CLOCK_FILE;
assert.ok(!natural077||ridge);
assert.ok(!accelerated||(ridge&&!natural077&&/^\/tmp\/shron-qa077-clock-[A-Za-z0-9]+$/.test(clockFile??"")));
const db=new URL(process.env.DATABASE_URL);
assert.equal(db.protocol,"postgresql+asyncpg:");
assert.ok(db.hostname==="127.0.0.1"&&!db.search&&!db.hash);
if(ridge){
 assert.equal(db.pathname,"/shron_mire063_ridge067");
 assert.equal(process.env.APP_ENV,"development");
 assert.equal(process.env.ENABLE_RIDGE067,"true");
 assert.equal(process.env.SHRON_MIRE_WIDTH,"390","Opt-in E2 runs one mobile viewport");
 assert.ok(!process.env.SHRON_MIRE_RESTART_SIGNAL);
}else{
 assert.ok(/^\/shron_release064(?:_[a-z0-9_]+)?$/.test(db.pathname));
 assert.equal(process.env.APP_ENV,"production");
 assert.equal(process.env.ENABLE_MIRE063_LIVE,"true");
}
assert.equal(process.env.MIRE063_MODE,"on");
assert.equal(process.env.BOT_TOKEN,bot);
assert.ok(!process.env.SHRON_IDLE_CLOCK);
const idleBudget=Number(process.env.SHRON_RELEASE_IDLE_BUDGET??1200);
// QA observation ceiling, not a server timer. Preserve the old first-chapter cap.
const maxIdleBudget=ridge?(natural077||accelerated?14400:10800):7200;
assert.ok(Number.isInteger(idleBudget)&&idleBudget>=0&&idleBudget<=maxIdleBudget,
 `SHRON_RELEASE_IDLE_BUDGET=${idleBudget}; expected an integer from 0 to ${maxIdleBudget} seconds`);
const cfg=name=>JSON.parse(readFileSync(new URL("../game_data/"+name,import.meta.url),"utf8"));
const cards=cfg("expeditions_045.json"), shallow=cfg("survival_042.json");
const recipe=cfg("recipes_riddles.json").recipes;
// Collect only the materials needed for the next verifiable checkpoint.
 // More bandages are crafted below if stock allows; they are not admission requirements.
 function starterRequirements(){
  const need={};
  for(const code of ["knotted_cudgel","bast_lapti","field_wrap"])
   for(const item of Object.values(recipe[code].slots).filter(Boolean))
    need[item]=(need[item]??0)+1;
  return need;
 }
 const prepNeeds=ridge?starterRequirements():{dry_branch:3,bast:11,rawhide_strap:1};
 const prepDeficits=stock=>Object.fromEntries(Object.entries(prepNeeds)
  .map(([item,need])=>[item,need-(stock[item]??0)]).filter(([,n])=>n>0));
 if(process.argv[2]==="--check-prep-checkpoint"){
  assert.deepEqual(prepNeeds,{dry_branch:1,bast:5,rawhide_strap:1});
  assert.deepEqual(prepDeficits({dry_branch:10,bast:5,rawhide_strap:9}),{});
  assert.deepEqual(prepDeficits({dry_branch:10,bast:4,rawhide_strap:9}),{bast:1});
  assert.deepEqual(prepDeficits({dry_branch:10,bast:5}),{rawhide_strap:1});
  assert.deepEqual(prepDeficits({bast:5,rawhide_strap:9}),{dry_branch:1});
  console.log("Natural gathering checkpoint: recipe requirements, failed-run inventory and three deficits checked");
  process.exit(0);
 }
const origin=process.env.SHRON_RELEASE_ORIGIN??"http://127.0.0.1:58064";
const apiUrl=origin;
for(const u of [origin,apiUrl]){
 const url=new URL(u);
 assert.ok(url.protocol==="http:"&&url.hostname==="127.0.0.1"&&url.port&&!url.username&&!url.password&&!url.search&&!url.hash&&url.pathname==="/");
}
if(process.argv[2]==="--check-config"){
 console.log(`Natural configuration OK: ${ridge?"Mire + Ridge":"Mire"}, real clock, idle budget ${idleBudget}s`);
 process.exit(0);
}
const {chromium,request}=await import("playwright-core");
const out=process.argv[2];
if(out)mkdirSync(out,{recursive:true});
const binary=process.env.CHROME?{args:[],executablePath:async()=>process.env.CHROME}:(await import("@sparticuz/chromium")).default;
const browser=await chromium.launch({executablePath:await binary.executablePath(),headless:true,args:[...binary.args,"--no-sandbox","--disable-dev-shm-usage"]});
const api=await request.newContext({baseURL:apiUrl});
let offset=0;
if(accelerated){
 assert.equal(readFileSync(clockFile,"utf8").trim(),"0");
 assert.equal((await api.get("/ready")).headers()["x-shron-clock"],"isolated-qa077");
}
function sign(id){
 const p=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Ратибор"})});
 const secret=createHmac("sha256","WebAppData").update(bot).digest();
 p.set("hash",createHmac("sha256",secret).update([...p].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));return p.toString();
}
async function scenario(width,height){
 const id=1700640000+width,initData=sign(id);
 const started=performance.now(),metrics={width,height,clock:accelerated?"accelerated-qa":"real",commands:0,trips:0,idleSeconds:0,defeats:0,retries:0,
  reportedLoot:{},crafted:[],turns:[],stalls:[],chosenMaterials:{},timeLog:[]};
 const tally=(key,n)=>metrics.reportedLoot[key]=(metrics.reportedLoot[key]??0)+n;
 const heartbeat=(point)=>{if(ridge&&out){
    metrics.currentCheckpoint=point;metrics.wallElapsedSeconds=Math.round((performance.now()-started)/1000);
    writeFileSync(join(out,width+"-release-natural-metrics.json"),JSON.stringify(metrics,null,2));
 }};
 const auth=await api.post("/auth/telegram",{data:{init_data:initData}});assert.equal(auth.status(),200,await auth.text());
 const token=(await auth.json()).access_token, headers={Authorization:"Bearer "+token};
 const read=async path=>{const r=await api.get(path,{headers});assert.equal(r.status(),200,await r.text());return r.json()};
 const command=async(st,action,extra={})=>{
  const r=await api.post("/v030/command",{headers,data:{revision:st.revision,action,...extra}});
  assert.equal(r.status(),200,action+" "+await r.text());metrics.commands++;return r.json();
 };

 const ctx=await browser.newContext({viewport:{width,height},deviceScaleFactor:1,isMobile:true,hasTouch:true});
 const page=await ctx.newPage();
 page.setDefaultTimeout(17000);
 const errors=[];
 page.on("pageerror",e=>errors.push(e.message));
 page.on("response",r=>{if(r.status()>=400&&(/\.(webp|png|jpg)(\?|$)/i.test(r.url())))errors.push(r.url());});
 await ctx.route("https://telegram.org/**",r=>r.fulfill({body:""}));
 await ctx.route("https://fonts.googleapis.com/**",r=>r.fulfill({body:""}));
 await ctx.addInitScript(data=>{if(location.pathname==="/mire063.html")return;window.Telegram={WebApp:{initData:data,platform:"ios",ready(){},expand(){},
  isVersionAtLeast(){return true},setHeaderColor(){},setBackgroundColor(){},setBottomBarColor(){},
  disableVerticalSwipes(){},requestFullscreen(){}}};},initData);

 const shot=async(name,element)=>{
  if(!out)return;
  if(element)await element.scrollIntoViewIfNeeded();
  await page.evaluate(()=>Promise.all([...document.images].map(x=>x.decode().catch(()=>{}))));
  await page.screenshot({path:join(out,width+"-"+name+".png"),animations:"disabled"});
 };
 try {
 let main=await read("/v030/snapshot");
 if(ridge){
    assert.equal(main.revision,0,"Start E2 proof from an unused new synthetic hero");
    assert.ok(!main.done&&main.presets?.length,"The new synthetic hero must still need creation");
    const inaccessible=await api.get("/v067/ridge",{headers});
    assert.equal(inaccessible.status(),404,"Ridge must be locked before natural first-chapter completion");
 }
 main=await command(main,"preset_f_herbalist_0",{name:"Ива",origin:"herbalist",motive:"Раскрыть тайну Мора"});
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
 heartbeat("first-night-complete");
 const hut=async()=> (await read("/hut/snapshot")).me;
 const quant=(m,key)=>m.inventory.filter(x=>x.template_code===key).reduce((sum,x)=>sum+x.quantity,0);
 const move=async(path,data)=>{
  const r=await api.post(path,{headers,data});assert.equal(r.status(),200,path+" "+await r.text());
  metrics.commands++;return r.json();
 };
 async function waitAndRest(minHp=52,minStamina=34,reason="обычный поход"){
  main=await command(main,"rest");
  while(true){
   const m=await hut();
   const recovery=main.recover??0;
   const need=Math.max(recovery,(minHp-m.hp)*30,(minStamina-m.stamina)*10,0);
   if(!need)return;
   if(metrics.idleSeconds+need>idleBudget){
    metrics.stalls.push({reason,need,actualIdle:metrics.idleSeconds,hp:m.hp,stamina:m.stamina});
    throw new Error(`Real idle budget exceeded at ${reason}; missing ${need}s`);
   }
   const seconds=Math.min(120,need);
   metrics.idleSeconds+=seconds;metrics.timeLog.push({seconds,reason});
   console.log("REAL REST",width,reason,seconds,"cumulative",metrics.idleSeconds);
   heartbeat((accelerated?"qa-virtual-wait:":"real-wait:")+reason);
   if(accelerated){
    offset+=seconds+1;
    writeFileSync(clockFile+".next",String(offset),{mode:0o600});
    renameSync(clockFile+".next",clockFile);
   }else await new Promise(resolve=>setTimeout(resolve,seconds*1000+50));
   main=await command(main,"rest");
  }
 }
 const status=async(where)=>{
  const m=await hut();
  metrics.turns.push({where,hp:m.hp,stamina:m.stamina,gear:m.inventory.filter(i=>i.equipped_slot)
    .map(i=>[i.template_code,i.durability,i.max_durability])});
  return m;
 };
 async function finish(){
  if(!main.edge)return;
  main=await command(main,"home");
  for(const entry of main.returnSummary?.loot??[])tally(entry.code,entry.quantity);
  if(main.returnSummary?.defeated)metrics.defeats++;
 }
 function rank(choice,edge,wanted){
  const entry=(edge.road?cards.events:shallow.events).find(x=>x.title===edge.event.title);
  const c=entry?.choices.find(x=>x.id===choice.id);
  if(!c)return 0;
  let points=0;
  for(const o of c.outcomes??c.possible_outcomes??[]){
   const pr=o.probability??o.chance??o.weight??1;
   points+=pr*((o.loot_gain??[]).reduce((n,k)=>n+(wanted[k]??wanted[cards.loot[k]??k]??1),0)
       -(o.hp_loss??o.hp_damage??o.wound?.hp_loss??0)*.5-(o.loot_loss_ratio??0)*32-(o.force_early_return_recommended?4:0));
  }
  return points-.03*(choice.stamina_cost??0);
 }
 async function collect(which,wanted,steps=9){
  await waitAndRest(58,30,which);
  main=await command(main,which);metrics.trips++;
  for(let n=0;n<steps&&main.edge&&!main.edge.complete;n++){
   const e=main.edge;
   const stock=e.event?await hut():null;
   const options=(e.event?.choices??[]).filter(c=>!c.unavailable&&(c.stamina_cost??0)<=e.energy&&Object.entries(c.supplies??{}).every(([k,n])=>quant(stock,k)>=n)).sort((a,b)=>rank(b,e,wanted)-rank(a,e,wanted));
   if(e.hp<38||e.energy<5)break;
   const next=e.enemy?"strike":e.event?(options[0]?.id??"retreat"):e.road?e.paths?.[0]?.id:e.exhausted?null:"explore";
   if(!next)break;
   main=await command(main,next);
  }
  await finish();
 }
 await page.goto(origin);
 await page.locator(".home .map").waitFor();
 await shot("01-first-hut");
 for(let i=0;i<5&&main.roads.completed===0;i++){
   await collect("depart:road:0:0",{dry_branch:12,bast:16,wolf_sinew:3},19);
 }
 assert.ok(main.roads.completed>0,"A normal expedition must be credited");
 // Craft and equip the first usable weapon before risking the rest of the kit.
 const recipeNeeds=codes=>{
  const need={};
  for(const code of codes)for(const item of Object.values(recipe[code].slots).filter(Boolean))need[item]=(need[item]??0)+1;
  return need;
 };
 const gatherFor=async(need,stage,maxTrips=25)=>{
  const stockOf=m=>Object.fromEntries(Object.keys(need).map(k=>[k,quant(m,k)]));
  let stock=stockOf(await hut());
  const deficits=()=>Object.fromEntries(Object.entries(need).map(([k,n])=>[k,n-stock[k]]).filter(([,n])=>n>0));
  for(let i=0;i<maxTrips;i++){
   const missing=deficits();
   console.log("REAL STOCK",JSON.stringify({stage,trip:metrics.trips,...stock,deficits:missing}));
   if(!Object.keys(missing).length)break;
   await collect("depart:overgrown_edge",{rawhide_strap:missing.rawhide_strap?140:2,
     dry_branch:missing.dry_branch?55:1,bast:missing.bast?90:1,hazel_rod:2,bog_amber:3},8);
   stock=stockOf(await hut());
  }
  assert.deepEqual(deficits(),{},stage+" material deficit");
  heartbeat(stage+"-materials-collected");
 };
 await gatherFor(recipeNeeds(["knotted_cudgel"]),"early-weapon");
 let m=await hut();
 const craft=async code=>{
   const m=await hut(), book=await read("/crafting/book"), slots=recipe[code].slots;
   const find=k=>{const x=m.inventory.find(i=>i.template_code===k);assert.ok(x,"Missing "+k);return x.id};
   const opts={version:book.inventory_version,base_item_id:find(slots.base)};
   if(slots.binding)opts.binding_item_id=find(slots.binding);
   if(slots.working_part)opts.working_part_item_id=find(slots.working_part);
   const answer=await move("/crafting/craft",opts);
   assert.equal(answer.result?.outcome,"SUCCESS",JSON.stringify(answer.result));
   const item=answer.snapshot.me.inventory.filter(x=>x.template_code===code).find(x=>!m.inventory.some(old=>old.id===x.id));
   assert.ok(item,JSON.stringify(answer.result));metrics.crafted.push({code,quality:item.quality_score,durability:item.durability});
   return item;
 };
 await page.reload();
 await page.locator(".hatch_stand").click();
 await page.locator(".stairs").waitFor();
 await page.locator(".workbench").click();
 const slot=page.getByRole("group",{name:"Рецепты"});
 await slot.getByRole("button",{name:/Суковатая дубина.*Сухой сук/}).click();
 await shot("02-natural-craft",page.getByRole("region",{name:"Выбранный рецепт"}));
 const [crafted]=await Promise.all([page.waitForResponse(r=>r.url().endsWith("/crafting/craft")&&r.request().method()==="POST"),
     page.getByRole("button",{name:"Смастерить предмет"}).click()]);
 assert.equal(crafted.status(),200,await crafted.text());
 const receipt=await crafted.json();assert.equal(receipt.result.outcome,"SUCCESS");
 const made=receipt.snapshot.me.inventory.filter(x=>x.template_code==="knotted_cudgel").find(x=>!m.inventory.some(old=>old.id===x.id));
 assert.ok(made);metrics.crafted.push({code:made.template_code,quality:made.quality_score,durability:made.durability});metrics.commands++;
 await page.getByRole("button",{name:"Закрыть",exact:true}).click();
 await page.locator(".stairs").click();
 await page.locator(".hatch_stand").waitFor();
 // Walk transitions have a short authoritative arrive-at delay.
 await page.waitForTimeout(1400);
 main=await read("/v030/snapshot");
 await move("/crafting/equip",{item_id:made.id,equip:true});
 heartbeat("early-weapon-equipped");
 await gatherFor(recipeNeeds(["bast_lapti","field_wrap"]),"remaining-starter");
 m=await hut();
 metrics.chosenMaterials=Object.fromEntries([...new Set([...Object.keys(prepNeeds),"hazel_rod","bog_amber","rusty_nails","wolf_sinew"])].map(k=>[k,quant(m,k)]));
 const boots=await craft("bast_lapti");
 let wraps=[await craft("field_wrap")];
 while(wraps.length<3&&quant(await hut(),"bast")>=2)wraps.push(await craft("field_wrap"));
 let best=(await hut()).inventory.filter(i=>i.template_code==="knotted_cudgel")
  .sort((a,b)=>b.quality_score-a.quality_score)[0]??made;
 if(best.durability<best.max_durability&&quant(await hut(),"dry_branch")&&quant(await hut(),"bast")){
   await move("/crafting/maintain",{item_id:best.id});
   metrics.crafted.push({code:best.template_code,repair:"before-mire"});
 }else if(!best.durability){best=made;metrics.stalls.push("Старая дубина сломалась, надели новую.");}
 await move("/crafting/equip",{item_id:best.id,equip:true});
 await move("/crafting/equip",{item_id:boots.id,equip:true});
 await status("prepared-before-mire");
 await waitAndRest(55,31,"старая гать");
 for(const id of ["mire:brief:daring","depart:mire","mire:approach","mire:force","mire:return","mire:debrief:ask"]){
  main=await command(main,id);if(id==="depart:mire")metrics.trips++;
  if(id==="mire:return")for(const e of main.returnSummary?.loot??[])tally(e.code,e.quantity);
 }
 assert.equal(main.mire.stage,"goal");
 await waitAndRest(70,50,"Болотник");
 await page.reload();
 await page.locator(".home .map").click();
 const storyEntry=page.getByRole("button",{name:/Хозяин( мёртвой гати| Гнилой Топи)/i});
 await storyEntry.waitFor();await shot("03-normal-entry",storyEntry);
 const expected=await hut();
 const [actualStory]=await Promise.all([page.waitForResponse(r=>r.url().endsWith("/v063/mire")&&r.status()===200),storyEntry.click()]);
 await page.locator(".mire-shell").waitFor();
 assert.equal(new URL(page.url()).pathname,"/");
 assert.equal((await actualStory.json()).viewerId,expected.id);
 const post=async(el,action)=>{
  const [r]=await Promise.all([page.waitForResponse(r=>r.url().endsWith("/v063/mire/command")&&r.request().method()==="POST"&&r.request().postDataJSON().action===action),
     el.click()]);
  assert.equal(r.status(),200,action+" "+await r.text());
  const next=await r.json();metrics.commands++;
  await page.locator(`.mire-shell[data-status="${next.status}"][data-revision="${next.revision}"]`).waitFor();
  return next;
 };
 const select=id=>post(page.locator(`[data-choice="${id}"]`),id);
 const fight=async(take=false)=>{
   if(take)for(const wrap of wraps){
     const add=page.getByRole("button",{name:/^Взять:.*повязка/i}).first();
     if(await add.count()&&await add.isEnabled())await add.click();
   }
   return post(page.locator('[data-choice="fight"]'),"fight");
 };
 const useWrap=async()=>{
   await page.locator('[data-action="use"]').click();
   return post(page.getByLabel("Взятые припасы").getByRole("button").first(),"use");
 };
 const act=id=>post(page.locator(`[data-action="${id}"]`),id);
 async function battleLoop(s,{boss=false,lose=false}={}){
  const phases=new Set();
  await page.locator(".combat-stage[data-render=pixi]").waitFor();
  const shell=await page.locator(".mire-shell").evaluate(el=>[el.clientHeight,el.scrollHeight,el.clientWidth,el.scrollWidth]);
  assert.ok(shell[1]<=shell[0]+1&&shell[3]<=shell[2]+1,JSON.stringify(shell));
  for(let n=0;n<30&&s.status==="combat";n++){
   const e=s.combat.enemy;
   if(boss&&!lose&&!phases.has(e.phase.number)){
    phases.add(e.phase.number);await shot("boss-phase-"+e.phase.number);
   }
   if(boss&&!lose&&e.intent.id==="brace"&&s.combat.player.hp<=65&&s.combat.supplies?.some(x=>x.selected>0&&x.enabled)){
    s=await useWrap();continue;
   }
   let id=lose?"heavy":e.opening?"heavy":
    ({strike:boss?"heavy":"attack",heavy:"dodge",brace:boss?((e.phase?.number??1)<3?"guard":"heavy"):"attack"}[e.intent.id]);
   if(!s.combat.actions.some(a=>a.id===id&&a.enabled))id=lose?"attack":"guard";
   if(!s.combat.actions.some(a=>a.id===id&&a.enabled))id="guard";
   s=await act(id);
  }
  if(boss&&!lose)assert.deepEqual([...phases],[1,2,3]);
  return s;
 }
  let s=await select("investigate");await shot("01-investigation");
  s=await select("follow");s=await select("read_tracks");
  const card=page.locator('button[data-clue="patrol_track"]');
  await card.click();await shot("02-clue",card);
  s=await select("inspect_patrol");
  if(width===390){
   s=await select("listen_mavka");await shot("03-mavka");
   s=await select("cancel");
  }
  s=await select("approach_bolotnik");s=await fight();
  await page.locator(".combat-stage[data-render=pixi]").waitFor();await shot("04-bolotnik");
  if(width===390){
   const initial=(await read("/v063/mire"));
   // A fresh tab must reopen the active fight without advancing the turn.
   // Legacy hut reads and attempted departures must not advance that fight either.
   const oldTab=await page.context().newPage();
   try{
    await oldTab.goto(origin);
    await oldTab.locator(`.mire-shell[data-status="combat"][data-revision="${initial.revision}"]`).waitFor();
    await oldTab.locator(".combat-stage[data-render=pixi]").waitFor();
    await Promise.all([read("/hut/snapshot"),read("/v030/snapshot")]);
    const old=await read("/v030/snapshot");
    const denied=await api.post("/v030/command",{headers,data:{revision:old.revision,action:"depart:overgrown_edge"}});
    assert.equal(denied.status(),409);
    const stable=await read("/v063/mire");
    assert.equal(stable.viewerId,expected.id);
    assert.deepEqual(stable.combat,initial.combat);
    assert.equal(await page.locator(".mire-shell").getAttribute("data-revision"),String(initial.revision));
   }finally{await oldTab.close();}
  }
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
  s=await select("discover");assert.ok(s.bossDiscovered);await shot("05-gatekeeper");
  s=await select("home");
  main=await read("/v030/snapshot");
  await status("after-bolotnik");
  async function prepareGatekeeper(){
   const wrapIngredients=Object.values(recipe.field_wrap.slots).filter(Boolean);
   const targetWraps=2, repair=recipe[best.template_code].repair_cost;
   assert.ok(repair && Object.keys(repair).length,"Missing declared repair resources");
   function bossDeficits(m){
    const existing=m.inventory.find(i=>i.id===best.id);
    assert.ok(existing,"Equipped starter weapon was lost");
    const needs=existing.durability<existing.max_durability?{...repair}:{};
    for(const key of wrapIngredients)needs[key]=(needs[key]??0)+Math.max(0,targetWraps-quant(m,"field_wrap"));
    return Object.fromEntries(Object.entries(needs).map(([key,n])=>[key,n-quant(m,key)]).filter(([,n])=>n>0));
   }
   for(let i=0;i<12;i++){
    const missing=bossDeficits(await hut());
    if(!Object.keys(missing).length)break;
    assert.ok(metrics.idleSeconds+180<idleBudget,"Insufficient time remaining for a safe pre-boss restock");
    console.log("BOSS STOCK",JSON.stringify({trip:metrics.trips,missing}));
    await collect("depart:overgrown_edge",{dry_branch:missing.dry_branch?85:1,bast:missing.bast?140:1},8);
   }
   const m=await hut(),missing=bossDeficits(m);
   assert.deepEqual(missing,{},"Unable to arm hero for Gatekeeper within restock limits");
   const current=m.inventory.find(i=>i.id===best.id);
   if(current.durability<current.max_durability){
    await move("/crafting/maintain",{item_id:best.id});
    metrics.crafted.push({code:best.template_code,repair:"before-boss"});
   }
   for(let n=quant(await hut(),"field_wrap");n<targetWraps;n++)await craft("field_wrap");
   const ready=await hut(),weapon=ready.inventory.find(i=>i.id===best.id);
   assert.ok(weapon.durability>0 && quant(ready,"field_wrap")>=targetWraps);
   wraps=Array.from({length:targetWraps});
   await waitAndRest(100,60,"Гатейник");
   await status("prepared-before-gatekeeper");
   if(!(await page.locator(".mire-shell").isVisible())){
    await page.reload();
    await page.locator(".home .map").click();
    await storyEntry.click();
   }
   s=await select("resume");s=await select("prepare_boss");await shot("07-preparation");
  }
  await prepareGatekeeper();
  let video;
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
  if(s.status==="return"&&s.combat?.status==="defeat"){
   metrics.defeats++;
   await shot("07a-gatekeeper-defeat");
   s=await select("home");
   main=await read("/v030/snapshot");
   assert.ok(main.recover>0,"Gatekeeper loss must enter actual recovery");
   heartbeat("gatekeeper-defeat-recovery");
   await prepareGatekeeper();
   metrics.retries++;
   s=await fight(true);s=await battleLoop(s,{boss:true});
  }
  assert.equal(s.status,"decision",JSON.stringify(s));assert.equal(s.trophy.status,"earned");
  await shot("08-victory");await shot("09-decision",page.locator('[data-choice="secret"]'));
  s=await select(width===390?"secret":width===402?"burn":"restore");
  s=await select("home");s=await select("report");
  assert.equal(s.status,"complete");assert.equal(s.trophy.status,"granted");assert.ok(s.readyForNext);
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
  await status("after-boss");
  assert.equal(summary.me.inventory.filter(i=>i.template_code===s.trophy.code).reduce((n,i)=>n+i.quantity,0),1);
  if(ridge){
   metrics.mireReceipt={revision:s.revision,decision:s.decision,trophy:s.trophy.code,quantity:1};
   const {playRidge}=await import("./ridge068_natural.mjs");
   metrics.firstChapter={elapsedSeconds:Math.round((performance.now()-started)/1000),idleSeconds:metrics.idleSeconds,trips:metrics.trips,defeats:metrics.defeats};
   heartbeat("first-chapter-complete");
   await playRidge({page,api,headers,origin,read,shot,waitAndRest,metrics,heartbeat,
      syncMain:async()=>main=await read("/v030/snapshot")});
  }
  assert.deepEqual(errors,[]);
  console.log(`${width}×${height} real tutorial, first road, Mire, all three Gatekeeper phases, ${s.decision}, unique trophy`);
 }catch(error){
   metrics.error=error.message;
   await shot("natural-last-observed").catch(()=>{});
   throw error;
 }finally{
   metrics.wallElapsedSeconds=Math.round((performance.now()-started)/1000);
   metrics.activeElapsedSeconds=Math.max(0,metrics.wallElapsedSeconds-metrics.idleSeconds);
   if(out)writeFileSync(join(out,width+"-release-natural-metrics.json"),JSON.stringify(metrics,null,2));
   console.log("NATURAL",JSON.stringify(metrics));
   await ctx.close();
 }
}
try{
 for(const [w,h] of [[320,568],[390,844],[402,874]])if(!process.env.SHRON_MIRE_WIDTH||+process.env.SHRON_MIRE_WIDTH===w)await scenario(w,h);
}finally{await api.dispose();await browser.close();}
