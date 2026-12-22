/** Signed, loopback-only new-hero route. No inventory/progress fixtures.
 * It accelerates the existing recovery clock only; no loot/combat/time-of-day
 * overrides. Route policy uses existing QA gathering catalog for repeatability.
 */
import assert from "node:assert/strict";
import {createHmac} from "node:crypto";
import {existsSync,readFileSync,writeFileSync,renameSync} from "node:fs";
import {request} from "playwright-core";
const bot="123456:LOCAL_TEST_BOT";
const db=new URL(process.env.DATABASE_URL), origin=process.env.SHRON_MIRE_API??"http://127.0.0.1:58063";
assert.equal(process.env.APP_ENV,"development");assert.equal(process.env.BOT_TOKEN,bot);
assert.equal(process.env.MIRE063_MODE,"on");
assert.ok(db.hostname==="127.0.0.1"&&!db.search&&/^\/shron_mire063_natural(?:_[a-z0-9_]+)?$/.test(db.pathname));
assert.equal(new URL(origin).hostname,"127.0.0.1");
const clock=process.env.SHRON_IDLE_CLOCK; assert.ok(clock&&existsSync(clock));
const config=name=>JSON.parse(readFileSync(new URL("../game_data/"+name,import.meta.url),"utf8"));
const cards=config("expeditions_045.json"), shallow=config("survival_042.json");
const recipes=config("recipes_riddles.json").recipes;
const api=await request.newContext({baseURL:origin});
let id=+process.env.SHRON_NATURAL_ID||1701600001;
const init=new URLSearchParams({auth_date:String(Math.floor(Date.now()/1000)),user:JSON.stringify({id,first_name:"Ива"})});
init.set("hash",createHmac("sha256",createHmac("sha256","WebAppData").update(bot).digest()).update([...init].sort().map(([k,v])=>k+"="+v).join("\n")).digest("hex"));
const auth=await api.post("/auth/telegram",{data:{init_data:init.toString()}});assert.equal(auth.status(),200,await auth.text());
const login=await auth.json(), headers={Authorization:"Bearer "+login.access_token};
const candidate=process.env.ENABLE_GEAR160==="true"&&process.env.ENABLE_EQUIPMENT160==="true";
const prep166=process.env.ENABLE_PREPARATION166==="true";
if(prep166){assert.ok(candidate); const r=await api.get("/health");assert.equal(r.status(),200);assert.equal((await r.json()).preparation166,true,"Preparation flag not active on test server.");}
const metrics={commands:0,trips:0,restSeconds:0,crafted:[],battles:[],hunts:[],checkpoints:[],errors:[]};
const out=process.env.SHRON_NATURAL_METRICS;
function proof(where,fields){metrics.checkpoints.push({where,...fields}); console.log(where,JSON.stringify(fields));if(out)writeFileSync(out,JSON.stringify(metrics,null,2))}
async function read(path){const r=await api.get(path,{headers});assert.equal(r.status(),200,path+" "+await r.text());return r.json()}
async function post(path,data){const r=await api.post(path,{headers,data});assert.equal(r.status(),200,path+" "+JSON.stringify(data)+" "+await r.text());metrics.commands++;return r.json()}
const hut=async()=> (await read("/hut/snapshot")).me;
const quant=(m,key)=>m.inventory.filter(x=>x.template_code===key).reduce((sum,x)=>sum+x.quantity,0);
const amount=async key=>quant(await hut(),key);
let main=await read("/v030/snapshot");
const v=async(action,extra={})=>main=await post("/v030/command",{revision:main.revision,action,...extra});
const delay=ms=>new Promise(r=>setTimeout(r,ms));
function faster(seconds){
 if(!seconds)return;
 const t=clock+".next";writeFileSync(t,String(Number(readFileSync(clock,"utf8"))+seconds));renameSync(t,clock);
 metrics.restSeconds+=seconds;
}
async function rest(){
 main=await read("/v030/snapshot");const m=await hut();
 assert.ok(!main.edge,"Rest only when back home");
 const seconds=Math.max(main.recover??0,(m.max_hp-m.hp)*30,(m.max_stamina-m.stamina)*10,0);
 faster(seconds+2);
 await v("rest");
}
async function moveFloor(to){
 main=await read("/v030/snapshot");
 if(main.room===to)return;
 const r=await v(to==="izba"?"up":"down");
 const ms=r.route?.slice(1).reduce((n,p,i)=>n+Math.hypot(p[0]-r.route[i][0],p[1]-r.route[i][1])*3.5,0)??0;
 await delay(Math.ceil(ms)+100);main=await read("/v030/snapshot");assert.equal(main.room,to);
}
function rank(choice,edge,wanted){
 const entry=(edge.road?cards.events:shallow.events).find(x=>x.title===edge.event.title);
 const c=entry?.choices.find(x=>x.id===choice.id);if(!c)return 0;
 let points=0;
 for(const o of c.outcomes??c.possible_outcomes??[]){
  const pr=o.probability??o.weight??1;
  points+=pr*((o.loot_gain??[]).reduce((n,k)=>n+(wanted[cards.loot[k]??k]??1),0)
       -(o.hp_loss??o.hp_damage??0)*.15-(o.force_early_return_recommended?4:0));
 }
 return points-.03*(choice.stamina_cost??0);
}
async function collect(which,wanted,steps=9){
 await moveFloor("izba");await rest();await v(which);metrics.trips++;
 for(let n=0;n<steps&&main.edge&&!main.edge.complete;n++){
  const e=main.edge, stock=e.event?await hut():null;
  const opts=(e.event?.choices??[]).filter(c=>!c.unavailable&&(c.stamina_cost??0)<=e.energy&&Object.entries(c.supplies??{}).every(([k,n])=>quant(stock,k)>=n)).sort((a,b)=>rank(b,e,wanted)-rank(a,e,wanted));
  if(e.hp<29||e.energy<5)break;
  const next=e.enemy?"strike":e.event?(opts[0]?.id??"retreat"):e.road?e.paths?.[0]?.id:e.exhausted?null:"explore";
  if(!next)break;await v(next);
 }
 if(main.edge)await v("home");
}
async function craft(code){
 const m=await hut(), book=await read("/crafting/book"), slots=recipes[code].slots;
 const find=k=>{const x=m.inventory.find(i=>i.template_code===k);assert.ok(x,"Missing "+k);return x.id};
 const data={version:book.inventory_version,base_item_id:find(slots.base)};
 if(slots.binding)data.binding_item_id=find(slots.binding);
 if(slots.working_part)data.working_part_item_id=find(slots.working_part);
 const result=await post("/crafting/craft",data);
 if(result.result?.outcome!=="SUCCESS"){proof("craft attempt",{code,outcome:result.result?.outcome});return null}
 const item=result.snapshot.me.inventory.filter(x=>x.template_code===code).find(x=>!m.inventory.some(old=>old.id===x.id));
 assert.ok(item,code);metrics.crafted.push({code,quality:item.quality_score,durability:item.durability});return item;
}
const canCraft=async code=>{const m=await hut(),req={};for(const k of Object.values(recipes[code].slots).filter(Boolean))req[k]=(req[k]??0)+1;return Object.entries(req).every(([k,n])=>quant(m,k)>=n)};
async function variant(code){
 const book=await read("/crafting/book");
 const recipe=book.equipment160?.recipes?.find(r=>r.id===code);
 if(!recipe?.ready)return null;
 const response=await post("/crafting/gear160",{recipe_id:code,version:book.inventory_version});
 const item=response.result.items[0];
 assert.equal(item.equipment160.id,code);metrics.crafted.push({code,quality:item.quality_score,durability:item.durability,rarity:item.display_rarity});
 return item;
}
const equip=async item=>item?post("/crafting/equip",{item_id:item.id,equip:true}):null;
async function healthProof(where){const m=await hut();proof(where,{hp:m.hp,stamina:m.stamina,gear:m.inventory.filter(i=>i.equipped_slot).map(x=>[x.template_code,x.durability,x.max_durability]),inventory:m.inventory.length})}
async function prepareGear(best) {
 // Train through real crafting and gathering; no skills or inventory fixtures.
 let book=await read("/crafting/book");
 const goal={rawhide_strap:4,wolf_sinew:3,bast:10,dry_branch:5,rusty_nails:2,hazel_rod:2,wolf_fang:1,bog_oak:1};
 const equipped=async(slot)=>(await hut()).inventory.find(i=>i.equipped_slot===slot);
 const missing=(m)=>Object.fromEntries(Object.entries(goal).map(([k,n])=>[k,quant(m,k)<n?70:1]));
 for(let t=0;t<10;t++) {
  const m=await hut();book=await read("/crafting/book");
  const rank=j=>book.jobs.find(s=>s.id===j).rank;
  if(rank("hunter")>=3&&rank("tanner")>=3&&Object.entries(goal).every(([k,n])=>quant(m,k)>=n))break;
  await moveFloor("cellar_1");
  let snare=await equipped("TRAP");
  if(!snare&&await canCraft("forest_snare"))await equip(await craft("forest_snare"));
  if(snare&&snare.durability<snare.max_durability/2&&await amount("hazel_rod")&&await amount("bast"))await post("/crafting/maintain",{item_id:snare.id});
  let shoes=await equipped("BOOTS");
  if(shoes&&shoes.durability<=3&&await canCraft("bast_lapti"))await equip(await craft("bast_lapti"));
  await collect("depart:overgrown_edge",missing(m),8);
 }
 await moveFloor("cellar_1");
 book=await read("/crafting/book"); const stock=await hut();
 proof("armor_requirements",{workbench:book.workbench_level,jobs:book.jobs.filter(j=>['tanner','hunter'].includes(j.id)),stock:Object.fromEntries(Object.keys(goal).map(k=>[k,quant(stock,k)])),trips:metrics.trips});
 if(book.workbench_level===1&&await amount("dry_branch")>=2&&await amount("rusty_nails"))await post("/crafting/maintain",{level:1});
 if(book.jobs.find(j=>j.id==="tanner").rank>=2&&await canCraft("hide_coat")){const coat=await craft("hide_coat");await equip(coat)}
 if(book.jobs.find(j=>j.id==="tanner").rank>=3&&await canCraft("bark_buckler")){const shield=await craft("bark_buckler");await equip(shield)}
 if(book.jobs.find(j=>j.id==="hunter").rank>=3&&await canCraft("hunter_spear")){const spear=await craft("hunter_spear");if(spear){await equip(spear);best=spear}}
 const shoes=await equipped("BOOTS");
 if(shoes&&shoes.durability<shoes.max_durability*0.8){
   if(await amount("bast")&&await amount("rags"))await post("/crafting/maintain",{item_id:shoes.id});
   else if(await canCraft("bast_lapti"))await equip(await craft("bast_lapti"));
 }
 if(await amount("bast")&&await amount("dry_branch")){
  const weapon=(await hut()).inventory.find(i=>i.id===best.id);
  if(weapon&&weapon.durability<weapon.max_durability)await post("/crafting/maintain",{item_id:weapon.id});
 }
 for(let n=(await supplies()).length;n<3&&await canCraft("field_wrap");n++)await craft("field_wrap");
 proof("armor_equipped",{trips:metrics.trips,gear:(await hut()).inventory.filter(i=>i.equipped_slot).map(x=>[x.template_code,x.durability,x.max_durability])});
 return best;
}
async function repairReady() {
 await moveFloor("cellar_1");
 for (const piece of (await hut()).inventory.filter(i=>i.equipped_slot&&i.durability<i.max_durability)) {
   const recipe=recipes[piece.template_code]; if(!recipe)continue;
   const costs=piece.equipment160?.repair_cost??recipe.repair_cost;
   let m=await hut();
   if(Object.keys(costs).length&&Object.entries(costs).every(([k,n])=>quant(m,k)>=n)) {
    await post("/crafting/maintain",{item_id:piece.id});
    proof("maintain",{code:piece.template_code,before:piece.durability,after:piece.max_durability});
   }else if(piece.equipped_slot==="BOOTS"&&piece.durability*3<piece.max_durability&&await canCraft("bast_lapti"))await equip(await craft("bast_lapti"));
 }
 for(let n=(await supplies()).length;n<3&&await canCraft("field_wrap");n++)await craft("field_wrap");
 await moveFloor("izba");
}
let story;
const s=async(action,extra={})=>story=await post("/v063/mire/command",{revision:story.revision,action,...extra});
const supplies=async()=> (await hut()).inventory.filter(i=>i.template_code==="field_wrap").flatMap(i=>Array(Math.min(i.quantity,3)).fill(i.id)).slice(0,3);
async function fight(boss=false){
 const weapon=(await hut()).inventory.find(i=>i.equipped_slot==="MAIN_HAND");
 const ids=await supplies();await s("fight",{itemIds:ids});const phases=new Set(),n0=metrics.commands;
 while(story.status==="combat"&&metrics.commands-n0<40){
  const c=story.combat, e=c.enemy, p=c.player, moves=c.actions.filter(a=>a.enabled).map(a=>a.id);
  if(e.phase)phases.add(e.phase.number);
  const heal=c.supplies?.find(i=>i.selected>0&&i.enabled);
  if(heal&&p.hp<=(prep166?55:45)&&(e.intent.id==="brace"||e.opening)&&moves.includes("use")){
   await s("use",{itemId:heal.id??heal.itemId});continue;
  }
  let action=candidate?(e.intent.id==="heavy"?"dodge":
    p.stamina<16||(boss&&e.phase?.number===2&&e.intent.id==="brace"&&(!prep166||weapon?.template_code!=="hunter_spear"))?"guard":
    boss&&e.phase?.number===3&&e.intent.id==="brace"?"heavy":"attack"):
    e.opening?"heavy":e.intent.id==="heavy"?"dodge":e.intent.id==="brace"?(boss&&e.phase?.number===2?"guard":"heavy"):boss?"heavy":"attack";
  if(!moves.includes(action))action=moves.includes("guard")?"guard":moves.includes("attack")?"attack":moves[0];
  assert.ok(action);await s(action);
 }
 proof(boss?"gatekeeper":"bog_wraith",{status:story.status,commands:metrics.commands-n0,phases:[...phases],vitals:story.vitals});
 metrics.battles.push({boss,status:story.status,phases:[...phases]});
 if(boss&&story.status==="decision")assert.deepEqual([...phases],[1,2,3]);
}
try{
 assert.equal(main.done,false,"Test account must be new.");
 await v("preset_f_herbalist_0",{name:"Ива",origin:"herbalist",motive:"Раскрыть тайну Мора"});
 for(let n=0;n<75&&!main.done;n++){
  if(main.edge){await v(main.edge.event?"retreat":main.edge.visited.length?"home":"starosta_cart");}
  else {const action=main.dialogue?.choices?.[0]?.id??main.action;assert.ok(action,JSON.stringify(main));await v(action);}
 }
 assert.ok(main.done&&main.flags.includes("first_night_survived"),JSON.stringify(main));
 await healthProof("after_training");
 for(let i=0;i<5&&main.roads.completed===0;i++)await collect("depart:road:0:0",{dry_branch:12,bast:16,wolf_sinew:3},19);
 assert.ok(main.roads.completed>0,"A normal expedition must be credited");
 for(let i=0;i<20;i++){
  const m=await hut(),branch=candidate?5:3,bast=candidate?14:11;
  if(quant(m,"rawhide_strap")&&quant(m,"dry_branch")>=branch&&quant(m,"bast")>=bast)break;
  await collect("depart:overgrown_edge",{rawhide_strap:!quant(m,"rawhide_strap")?140:2,dry_branch:quant(m,"dry_branch")<branch?18:1,bast:quant(m,"bast")<bast?23:2,hazel_rod:2,bog_amber:7},8);
 }
 let m=await hut();assert.ok(quant(m,"dry_branch")>=2&&quant(m,"bast")>=11&&quant(m,"rawhide_strap"),"Gathering budget exhausted");
 await moveFloor("cellar_1");
 const made=await craft("knotted_cudgel");if(made)await equip(made);
 const boots=await craft("bast_lapti");if(boots)await equip(boots);
 // Shield/coat require level-two bench and profession gates; do not bypass them.
 // A safe first chapter must be feasible from basic recipes.
 for(let n=0;n<3&&await canCraft("field_wrap");n++)await craft("field_wrap");
 m=await hut();
 const better=candidate?await variant("160_grip_club"):null;
 let best=better??m.inventory.filter(i=>i.template_code==="knotted_cudgel"&&i.durability>0).sort((a,b)=>b.quality_score-a.quality_score)[0];assert.ok(best);await equip(best);
 if(prep166)best=await prepareGear(best);
 await moveFloor("izba");await rest();await healthProof("prepared");
 for(const action of ["mire:brief:daring","depart:mire","mire:approach","mire:force","mire:return","mire:debrief:ask"])await v(action);
 assert.equal(main.mire.stage,"goal");await rest();
 story=await read("/v063/mire");
 for(const action of ["investigate","follow","read_tracks","inspect_patrol","approach_bolotnik"])await s(action);
 await fight();
 assert.equal(story.status,"aftermath",JSON.stringify(story));await s("proceed");await s("read_marks");await s("examine_order");await s("discover");
 assert.ok(story.bossDiscovered);
 if(story.choices.some(c=>c.id==="trace_keeper"))await s("trace_keeper");
 proof("weakness",{knowledge:story.knowledge??story.discovery??null,clues:story.clues,optional:story.optional});
 await s("home");
 // Repair and replenish the actual backpack; no injected materials.
 if(prep166)await repairReady();
 else {
  const weapon=(await hut()).inventory.find(i=>i.id===best.id);
  if(weapon?.durability<weapon?.max_durability&&await amount("dry_branch")&&await amount("bast"))await post("/crafting/maintain",{item_id:best.id});
  if((await supplies()).length<2&&await canCraft("field_wrap")){await moveFloor("cellar_1");await craft("field_wrap");await moveFloor("izba")}
 }
 await rest();await s("resume");await s("prepare_boss");proof("boss_preparation",{trips:metrics.trips,supplies:(await supplies()).length,gear:(await hut()).inventory.filter(i=>i.equipped_slot).map(x=>[x.template_code,x.durability,x.max_durability]),knowledge:story.knowledge??null,warnings:story.gearWarnings??[]});await fight(true);
 assert.equal(story.status,"decision",JSON.stringify(story));assert.equal(story.trophy.status,"earned");
 await s("restore");await s("home");await s("report");assert.equal(story.status,"complete");assert.equal(story.trophy.status,"granted");await healthProof("first_boss_reported");
 // At least exercise a real unlocked hunt; the follow-up recipe/material loop
 // is conditional on actual loot rather than manufacturing a desired reward.
 if(candidate){
  const w=(await hut()).inventory.find(i=>i.id===best.id);
  if(w&&w.durability<w.max_durability){
   if(!(await amount("dry_branch"))||!(await amount("bast")))await collect("depart:overgrown_edge",{dry_branch:20,bast:20},8);
   if(await amount("dry_branch")&&await amount("bast"))await post("/crafting/maintain",{item_id:best.id});
   await moveFloor("izba");
  }
 }
 for(let attempt=0;attempt<3;attempt++){
  await rest();
  let h=await read("/v087/hunt");assert.ok(h.regions.mire);assert.equal(h.status,"idle");
  h=await post("/v087/hunt/command",{revision:h.revision,action:"start",enemyId:"bog_wraith",itemIds:await supplies()});
  const approach=h.approaches.find(a=>a.enabled&&a.id==="ambush")??h.approaches.find(a=>a.enabled&&a.id!=="abort");
  h=await post("/v087/hunt/command",{revision:h.revision,action:approach.id});
  for(let turn=0;turn<40&&h.status==="active";turn++){
   const c=h.combat,e=c.enemy,opts=c.actions.filter(a=>a.enabled).map(a=>a.id);
   let action=e.opening?"heavy":e.intent.id==="heavy"?"dodge":e.intent.id==="brace"?"heavy":"attack";
   if(!opts.includes(action))action=opts.includes("guard")?"guard":opts.includes("retreat")?"retreat":opts[0];
   h=await post("/v087/hunt/command",{revision:h.revision,action});
  }
  proof("hunt",{status:h.status,receipt:h.receipt??null});metrics.hunts.push({status:h.status,receipt:h.receipt??null});
  await post("/v087/hunt/command",{revision:h.revision,action:"dismiss"});
  if(h.status==="victory")break;
 }
 if(candidate){
  // The actual successful hunt usually produces bog_oak. Craft the uncommon
  // ward from ordinary inventory, still requiring all other real materials.
  for(let i=0;i<5;i++){
   const b=await read("/crafting/book"),r=b.equipment160?.recipes?.find(r=>r.id==="160_bark_ward");
   if(r?.ready)break;if(r?.lock)break;
   const deficits=Object.fromEntries((r?.cost??[]).filter(m=>m.have<m.quantity).map(m=>[m.code,30]));
   if(!Object.keys(deficits).length)break;
   await collect("depart:overgrown_edge",deficits,8);
  }
  await moveFloor("cellar_1");
  const piece=await variant("160_bark_ward")??await variant("160_firm_lapti")??await variant("160_grip_club");
  if(piece){
   await equip(piece);await moveFloor("izba");await healthProof("equipped_variant_after_hunt");
   await rest();let h=await read("/v087/hunt");
   if(h.status==="idle"&&h.remaining>0&&!h.blocked){
    h=await post("/v087/hunt/command",{revision:h.revision,action:"start",enemyId:"bog_wraith",itemIds:await supplies()});
    const approach=h.approaches.find(a=>a.enabled&&a.id==="ambush")??h.approaches.find(a=>a.enabled&&a.id!=="abort");
    h=await post("/v087/hunt/command",{revision:h.revision,action:approach.id});
    for(let n=0;n<40&&h.status==="active";n++){
     const e=h.combat.enemy,p=h.combat.player,opts=h.combat.actions.filter(a=>a.enabled).map(a=>a.id);
     let action=e.intent.id==="heavy"?"dodge":p.stamina<16?"guard":e.opening?"heavy":"attack";
     if(!opts.includes(action))action=opts.includes("guard")?"guard":opts.includes("retreat")?"retreat":opts[0];
     h=await post("/v087/hunt/command",{revision:h.revision,action});
    }
    proof("repeat_hunt_after_variant",{status:h.status,receipt:h.receipt??null});await post("/v087/hunt/command",{revision:h.revision,action:"dismiss"});
   }
  }else proof("variant_not_ready",{reason:"Material or profession requirements not met after bounded gathering."});
 }
 console.log("NATURAL COMPLETE",JSON.stringify(metrics));
} catch(e){metrics.errors.push(String(e));throw e}
finally{if(out)writeFileSync(out,JSON.stringify(metrics,null,2));await api.dispose()}
