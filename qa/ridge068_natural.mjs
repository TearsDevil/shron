import assert from "node:assert/strict";

const PATH="/v067/ridge";
export const RIDGE_TROPHY="ridge_cracked_clapper";
export const ridgeRecipes=Object.freeze({
 craft_cloak:["ridge_wind_cloak","ridge_watch_felt","bast"],
 craft_mallet:["ridge_signal_mallet","hazel_rod","ridge_bell_bronze"],
 craft_marker:["ridge_trail_marker","ridge_slate","bast"],
});
export const nextRidgeRecipe=choices=>Object.keys(ridgeRecipes)
 .find(id=>(choices??[]).some(c=>c.id===id&&c.enabled!==false));
export function assertRidgeRecipeReceipt(action,before,after){
 const [product,...materials]=ridgeRecipes[action];
 assert.equal((after[product]??0)-(before[product]??0),1,`Missing crafted item: ${product}`);
 for(const code of materials){
  assert.equal((before[code]??0)-(after[code]??0),1,`Wrong material debit: ${code}`);
 }
}

export const ridgePolicy=(battle,losing=false)=>{
 const id=battle.enemy.intent.id;
 const legal=(x)=>battle.actions.some(a=>a.id===x&&a.enabled!==false);
 if(losing)return ["guard","cover"].find(legal); // Refuse attacking at all, deliberately ignore windows.
 if (battle.player.hp <= Math.round((battle.player.maxHp??100)*.36)){
  const aid=battle.actions.find(a=>/^use_?(field_wrap|tonic)$|^(field_wrap|tonic)$/.test(a.id)&&a.enabled!==false);
  if(aid)return aid.id;
 }
 if(battle.opening||["rest","recovery"].includes(id)){
  if(legal("heavy"))return "heavy";
  if(legal("attack"))return "attack";
 }
 const defend=({
  pounce:"cover",circle:"flank",screech:"cover",dive:legal("dodge")?"dodge":"guard",
  brace:"flank",thrust:"guard",freeze:"cover",feint:"flank",listen:"flank",
  swing:"flank",bell:"cover",rampage:"cover",
 })[id];
 return [defend,"cover","guard","attack"].filter(Boolean).find(legal);
};

export async function waitForRidgeActions(page, state){
 const terminal = state.step === "complete";
 assert.ok(Array.isArray(state.choices),"Ridge choices must be a server list");
 if(terminal) assert.ok(state.choices.every(c=>["craft_cloak","craft_mallet","craft_marker","store_findings"].includes(c.id)),
   "Completed Ridge may expose only optional inventory actions");
 const panel = page.locator(".ridge-actions[aria-busy=false]");
 await panel.waitFor({state:terminal&&state.choices.length===0?"hidden":"visible"});
}

export async function playRidge({page,api,headers,origin,read,shot,waitAndRest,syncMain,metrics,heartbeat}){
 const started=Date.now();
 const q=metrics.ridge={status:"running",steps:[],actions:[],trips:0,defeats:0,retries:0,
  resourcesSpent:{},resourcesFound:{},crafted:[],turns:[],phases:[],receipt:null};
 const stock=async()=>Object.fromEntries((await read("/hut/snapshot")).me.inventory.reduce((counts,i)=>
   counts.set(i.template_code,(counts.get(i.template_code)??0)+i.quantity),new Map()));
 const changes=(before,after)=>{
  for(const key of new Set([...Object.keys(before),...Object.keys(after)])){
   const change=(after[key]??0)-(before[key]??0);
   if(!change)continue;
   const dest=change<0?q.resourcesSpent:q.resourcesFound;
   dest[key]=(dest[key]??0)+Math.abs(change);
  }
 };
 const at=()=>read(PATH);
 let state;
 async function act(action){
  assert.ok(state,"Open the authoritative Ridge view first");
  const button=page.locator(`[data-ridge-action="${action}"]`).first();
  const before=await stock();
  const [response]=await Promise.all([page.waitForResponse(r=>r.url().endsWith(PATH+"/command")&&
    r.request().method()==="POST"&&r.request().postDataJSON().action===action),button.click()]);
  assert.equal(response.status(),200,action+" "+await response.text());
  const next=await response.json();
  assert.ok(next.applied&&next.revision===state.revision+1,`Ridge action did not advance: ${action}`);
  // Direct data remains assertions, never writes. Allow client transitions to
  // finish before choosing the next button even if the previous isn't removed.
  state=next;
  await waitForRidgeActions(page, next);
  q.actions.push(action);metrics.commands++;
  if(!q.steps.includes(next.step))q.steps.push(next.step);
  changes(before,await stock());
  if(action==="depart"||action==="resume"){q.trips++;metrics.trips++;}
  if(action.startsWith("craft_"))q.crafted.push(action);
  heartbeat("ridge:"+next.step+":"+action);
  return next;
 }
 const can=id=>(state.choices??[]).some(a=>a.id===id&&a.enabled!==false);
 async function opening(){
  await page.goto(origin);
  const entry=page.getByRole("button",{name:/разведать сухой кряж|дорога на сухой кряж|выход на сухой кряж/i});
  if(!(await entry.isVisible())){
   await page.locator(".home .map").click();
  }
  await entry.waitFor();
  await shot("12-ridge-access",entry);
  const [r]=await Promise.all([page.waitForResponse(r=>r.url().endsWith(PATH)&&r.status()===200),entry.click()]);
  await page.locator(".ridge-journey").waitFor();
  state=await r.json();return state;
 }
 async function fight({losing=false,boss=false}={}){
  for(let turn=0;turn<40&&state.step==="battle";turn++){
   const b=state.battle,phase=b.enemy.phase?.number;
   if(boss&&!losing&&phase&&!q.phases.includes(phase)){
    q.phases.push(phase);
    await shot("ridge-boss-phase-"+phase);
   }
   const action=ridgePolicy(b,losing);
   assert.ok(action,JSON.stringify(b));
   q.turns.push({enemy:b.enemy.id,phase,intent:b.enemy.intent.id,action,
      hp:b.player.hp,stamina:b.player.stamina,enemyHp:b.enemy.hp,opening:b.opening});
   await act(action);
  }
  assert.notEqual(state.step,"battle","Battle did not produce an outcome within the ordinary turn cap");
 }
 try{
  await syncMain();
  await waitAndRest(80,60,"перед выходом на Сухой Кряж");
  await opening();
  assert.equal(state.step,"briefing");q.steps.push(state.step);
  assert.equal((await stock())[RIDGE_TROPHY]??0,0);
  await act("talk");await act("read_signal_track");await act("depart");
  await shot("13-ridge-weather");
  if(can("ridge_shelter"))await act("ridge_shelter");
  for(let i=0;i<5&&state.step==="ascent";i++){
   const next=can("ridge_low")?"ridge_low":can("ridge_high")?"ridge_high":undefined;
   assert.ok(next,JSON.stringify(state));await act(next);
  }
  assert.equal(state.step,"markers");
  if(can("face")){await act("face");await shot("14-ridge-first-foe");await fight();}
  assert.equal(state.step,"markers","Ordinary enemy must be won on naturally attained kit");
  for(const action of ["take_slate","check_marks","avoid","take_felt","trace_tracks","avoid","take_bronze","read_ledger"]){
   if(action==="avoid"&&!can(action))continue;
   await act(action);
  }
  if(can("avoid"))await act("avoid");
  assert.equal(state.step,"tower");
  await act("inspect_tower");
  assert.equal(state.step,"tower_prep");
  await shot("15-ridge-tower");
  await act("home");
  assert.equal(state.step,"paused");
  const findings=await stock();
  for(const k of ["ridge_slate","ridge_watch_felt","ridge_bell_bronze"]){
    assert.ok(findings[k]>0,`Ridge finding ${k} was not earned and delivered`);
  }
  const recipe=nextRidgeRecipe(state.choices);
  assert.ok(recipe,`No available Ridge recipe: ${JSON.stringify({choices:state.choices,stock:findings})}`);
  const before=await stock();
  await act(recipe);
  assertRidgeRecipeReceipt(recipe,before,await stock());
  await shot("16-ridge-natural-craft");
  await syncMain();
  await waitAndRest(80,60,"к Звонарю");
  await act("resume");
  if(state.step==="tower")await act("inspect_tower");
  if(can("prepare_shelter"))await act("prepare_shelter");
  await act("prepare_boss");await fight({boss:true,losing:true});
  assert.equal(state.step,"return","The deliberately poor first attempt must defeat the hero");
  const learned=[...state.clues];
  await shot("17-ridge-defeat");
  await act("home");
  assert.equal(state.step,"paused");
  const hurt=await syncMain();
  assert.ok(hurt.recover>0,"Need actual defeat/cooldown, not voluntary retreat");
  q.defeats++;metrics.defeats++;
  await waitAndRest(86,65,"восстановление после поражения у Звонаря");
  await act("resume");q.retries++;metrics.retries++;
  assert.deepEqual(state.clues,learned);
  if(state.step==="tower")await act("inspect_tower");
  if(can("prepare_shelter"))await act("prepare_shelter");
  await act("prepare_boss");await fight({boss:true});
  assert.equal(state.step,"decision",JSON.stringify(state));
  assert.deepEqual(q.phases,[1,2,3]);
  await shot("18-ridge-boss-victory");
  await act("silent");await act("home");
  assert.equal(state.step,"report");
  assert.equal((await stock())[RIDGE_TROPHY]??0,0);
  const reportRevision=state.revision;
  await act("report");
  assert.equal(state.step,"complete");
  assert.equal((await stock())[RIDGE_TROPHY],1);
  const duplicate=await api.post(PATH+"/command",{headers,data:{action:"report",revision:reportRevision}});
  assert.equal(duplicate.status(),200);
  const receipt=await duplicate.json();
  assert.equal(receipt.applied,false);
  assert.equal(receipt.revision,state.revision);
  assert.equal((await stock())[RIDGE_TROPHY],1);
  q.receipt={first:{step:state.step,revision:state.revision,reward:state.reward,
                    consequence:state.consequence,choice:state.choice},
             replay:{applied:receipt.applied,revision:receipt.revision,reward:receipt.reward},trophyQuantity:1};
  assert.equal((await at()).step,"complete");
  await shot("19-ridge-trophy");
  heartbeat("ridge:complete:trophy-verified");
  await page.reload({waitUntil:"domcontentloaded"});
  const afterReload=await at();
  assert.equal(afterReload.step,"complete");
  assert.equal(afterReload.revision,state.revision);
  const persisted=await stock();
  assert.equal(persisted[RIDGE_TROPHY],1);
  assert.equal(persisted.mire_gatekeeper_sign,1,"First-chapter trophy survives Ridge and reload");
  q.reloaded={step:afterReload.step,revision:afterReload.revision,
    mireTrophies:persisted.mire_gatekeeper_sign,ridgeTrophies:persisted[RIDGE_TROPHY]};
  heartbeat("ridge:complete:reloaded");
  q.status="passed";
 }catch(error){
  q.status="blocked";q.error=error.message;
  q.last={step:state?.step,revision:state?.revision,choices:state?.choices?.map(c=>c.id)};
  await shot("ridge-last-observed").catch(()=>{});
  throw error;
 }finally{q.elapsedSeconds=Math.round((Date.now()-started)/1000)}
}
