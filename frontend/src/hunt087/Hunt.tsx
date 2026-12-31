import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {GearWarning160} from "../ui/GearWarning160";
import {openGearPrep160} from "../ui/gearPrepIntent160";
import {displayRarity} from "../ui/rarity160";
import {publishSparks153} from "../sparks153/projection";
import {borderVictoryHold134,isRidgeLive134,ridgeCue134} from "../ridge067/border134";
import {ridgeAtlasReady134} from "../ridge067/WolfActor133";
import {wolfVictoryHold133,type WolfCue133} from "../ridge067/wolf133";
import {remark} from "../narrative129/engine";
import {huntMoment} from "../narrative129/context";
import {RidgeHero126} from "../combat061/RidgeHero126";
import {RidgeBattleHero186,RidgeExactFallback186} from "../combat061/RidgeBattleHero186";
import {confirmedRidgeCue186,synchronizeRidgeFoe186} from "../combat061/ridgeHeroLayout186";
import {useLightCombat138} from "../combat061/combatBudget138";
import type {Hero179dCue} from "../combat061/hero179d";
import {ridgeLook126} from "../combat061/equipment118";
import {useEffect,useRef,useState} from "react";
import {actHunt,huntRegions,readHunt,type HuntRegion,type HuntSnapshot} from "./api";
import {JourneyStage} from "../ui/Travel081";
import {HuntTrophyMark,HuntTrophyProgress} from "../ui/HuntTrophy088";
import {Battle098,RidgeActor098,BattleSupply098,BattleSupplies098,battlePulse,ridgePulses098,type BattleAction098,type Pulse098} from "../combat061/Battle098";
import {Outcome084,OutcomeLoot084} from "../ui/Outcome084";
import {BattleReceipt153} from "../sparks153/BattleReceipt153";
import {GameButton as OutcomeAction} from "../ui/GameUi096";
import {useGameStore} from "../store/useGameStore";
import {Goods} from "../ui/Artwork";
import type {ActionId,TurnEvent} from "../combat061/api";
import {currentTurnEvents} from "../combat061/heroLayers";
import {outfit118} from "../combat061/equipment118";
import {live117Eligible,liveEnemyReady119,type LivingCue} from "../combat061/living117";
import {Stage} from "../combat061/Stage";
import {heroIdentity,heroPose} from "../combat061/heroArt063";
import {RidgeTerrain} from "../ridge067/RidgeArt";
import "../combat061/combat.css";
import "../ridge067/ridge.css";
import "./hunt.css";
import "./hunt095.css";
import {TravelIcon,type TrailIconName} from "../ui/TrailIcon095";

const poses=new Set(["attack","heavy","guard","dodge","tonic","retreat","use","field_wrap","cover","flank","lure"]);
const mireEnemies=new Set(["bog_wraith","mavka","pilot_leech","pilot_marsh_hunter"]);
const gearSlots=[["MAIN_HAND","Оружие"],["OFF_HAND","Щит / свет"],["BODY","Броня"]] as const;
const trailPlan:Record<string,{title:string;icon:TrailIconName}>={
 cautious:{title:"Осмотр",icon:"eye"},
 quick:{title:"Погоня",icon:"road"},
 ambush:{title:"Засада",icon:"blade"},
 abort:{title:"Назад",icon:"back"},
};
export default function Hunt({token,region:selectedRegion,preset,initial,onChange,onClose}:{token:string;region:HuntRegion;preset?:string;initial?:HuntSnapshot;onChange:(state:HuntSnapshot)=>void;onClose:()=>void}){
 const [state,set]=useState(initial);
 const [rigCue,setRigCue]=useState<Hero179dCue>();
 const light186=useLightCombat138();
 const viewer=useGameStore(s=>s.snapshot?.me.id);
 const [quip,setQuip]=useState<{revision:number;line:string}>();
 const spoken=quip?.revision===state?.revision?quip?.line:undefined;
 const inventory=useGameStore(s=>s.snapshot?.me.inventory);
 const heroGender=useGameStore(s=>s.snapshot?.me.gender);
 const modal=useGameStore(s=>s.activeModal);
 const lastModal=useRef(modal);
 const [enemy,choose]=useState("");
 const [kit,setKit]=useState<string[]>([]);
 const [busy,wait]=useState(false);
 const [error,setError]=useState("");
 const [drawer,open]=useState(false);
 const heading=useRef<HTMLHeadingElement>(null);
 const [lastMove,showMove]=useState<{action:ActionId;event?:TurnEvent;pulses:Pulse098[];revision:number;cue:LivingCue}>();
 const [finishCue,setFinishCue]=useState<number>();
 const [wolfCue,setWolfCue]=useState<WolfCue133>();
 useEffect(()=>{if(finishCue===undefined)return;const t=window.setTimeout(()=>setFinishCue(undefined),state?.enemyId==="slope_wolf"?wolfVictoryHold133:state?.enemyId==="boundary_guard"?borderVictoryHold134:["mavka","pilot_leech"].includes(state?.enemyId??"")?1360:1200);return()=>window.clearTimeout(t);},[finishCue,state?.enemyId]);
 const outstanding=useRef(false),revision=useRef(initial?.revision??-1),work=useRef<AbortController>();
 const latest=useRef(onChange);latest.current=onChange;
 function sync(snapshot:HuntSnapshot){
  if(snapshot.revision<revision.current)return;
  publishSparks153(snapshot.sparks153,snapshot);
  revision.current=snapshot.revision;
  if(snapshot.status==="idle")setKit(old=>{
   const counts=new Map(snapshot.supplies.map(item=>[item.id,item.quantity]));
   return old.filter(id=>{const left=counts.get(id)??0;if(left<1)return false;counts.set(id,left-1);return true;});
  });
  set(snapshot);latest.current(snapshot);
 }
 async function refresh(){
  if(outstanding.current||!isForeground136()||!navigator.onLine)return;
  work.current?.abort();
  const controller=work.current=new AbortController();
  const timeout=window.setTimeout(()=>controller.abort(),12000);
  try{const response=await readHunt(token,controller.signal);if(!controller.signal.aborted&&!outstanding.current){showMove(undefined);setWolfCue(undefined);setRigCue(undefined);setFinishCue(undefined);sync(response);setError("");}}
  catch(e){if(work.current===controller&&isForeground136())setError(controller.signal.aborted?"Сверка не завершилась. Попробуйте снова.":e instanceof Error?e.message:"Не удалось сверить охоту.");}
  finally{clearTimeout(timeout);if(work.current===controller)work.current=undefined;}
 }
 useEffect(()=>{
  void refresh();
  const resume=()=>{if(isForeground136())void refresh();else if(!outstanding.current)work.current?.abort();};
  const dispose=subscribeForeground136(resume);window.addEventListener("online",resume);
  return()=>{work.current?.abort();dispose();window.removeEventListener("online",resume);};
 },[token]);
 async function send(action:string,options:Parameters<typeof actHunt>[3]={}){
  if(!state||outstanding.current||error)return;
  outstanding.current=true;wait(true);setError("");
  work.current?.abort();
  const controller=work.current=new AbortController();
  const timeout=window.setTimeout(()=>controller.abort(),12000);
  try{
   const next=await actHunt(token,state.revision,action,options,controller.signal);
   if(controller.signal.aborted)return;
   if(action==="incantation"&&next.applied===true)action=(next as {magicReceipt201?:{nativeAction?:string}}).magicReceipt201?.nativeAction??action;
   sync(next);open(false);
   const wolfr=next.status==="victory"||next.status==="defeat"||next.status==="retreated"?next.status:undefined;
   setWolfCue(synchronizeRidgeFoe186(ridgeCue134(state.status==="active"?state.combat:undefined,next.combat,next.revision,
     next.applied===true&&next.revision===state.revision+1,performance.now(),wolfr==="retreated"?"retreat":wolfr,action),action,state.combat,next.combat,!!state.combat?.heroKit186));
   if(state.region==="ridge")setRigCue(confirmedRidgeCue186(state.combat,next.combat,next.revision,
    next.applied===true&&next.revision===state.revision+1,action,(state.combat?.heroKit186?.shield?.condition??0)>0,
    performance.now(),wolfr==="retreated"?"retreat":wolfr,next.lifeOutcome153?.severity==="death"));
   const line=remark(viewer,"hunt:"+next.revision,huntMoment(state,next));
   setQuip(line?{revision:next.revision,line}:undefined);
   if(next.applied&&next.combat&&poses.has(action)&&next.revision>state.revision){
    const events=currentTurnEvents(next.combat);
    const signals=events.map(battlePulse).filter((e):e is Pulse098=>!!e);
    showMove({action:action as ActionId,event:events.find(e=>e.target==="player"&&(e.type==="heal"||e.type==="damage")),
     pulses:signals.length?signals:state.combat?ridgePulses098("hunt:"+next.revision,state.combat,next.combat):[],revision:next.combat.revision,
     cue:{key:"hunt:"+next.revision,action,events,intent:state.combat?.enemy.intent.id}});
    if(state.status==="active"&&["victory","defeat"].includes(next.status)&&(liveEnemyReady119(next.enemyId)||(isRidgeLive134(next.enemyId)&&next.status==="victory"&&ridgeAtlasReady134(next.enemyId))||!!next.combat.heroKit186))setFinishCue(next.revision);
   }else{showMove(undefined);setFinishCue(undefined);}
   if(action==="dismiss"&&next.status==="idle")onClose();
  }catch(e){if(work.current===controller)setError(controller.signal.aborted?"Ответ не получен. Сверь бой перед повтором.":e instanceof Error?e.message:"Команда не подтверждена.");}
  finally{clearTimeout(timeout);outstanding.current=false;if(work.current===controller){work.current=undefined;wait(false);}}
 }
 const status=state?.status;
 const kitPreset=heroGender==="FEMALE"?"preset_f_scout_0":"preset_m_wanderer_0";
 useEffect(()=>{
  if((lastModal.current==="BAG"||lastModal.current==="WORKBENCH")&&modal==="NONE"&&status==="idle")void refresh();
  lastModal.current=modal;
 },[modal,status]);
 useEffect(()=>{heading.current?.focus({preventScroll:true});},[status]);
 const region=state?.region??selectedRegion;
 const enemies=(state?.enemies??[]).filter(e=>e.region===region);
 const foe=enemies.find(e=>e.id===state?.enemyId);
 const finishing=finishCue!==undefined&&state?.revision===finishCue&&(status==="victory"||status==="defeat")?status:undefined;
 const battle=status==="active"||finishing?state?.combat:undefined;
 const enemyArt=battle?.enemy.id;
 const mireStage=region==="mire"&&enemyArt&&mireEnemies.has(enemyArt);
 const move=lastMove?.revision===battle?.revision?lastMove:undefined;
 const trophyProgress=status==="idle"?enemies.find(entry=>entry.id===enemy)?.trophyProgress:state?.trophyProgress;
 const loot=state?.receipt?.loot??[];
 const trophies=loot.filter(item=>item.kind==="trophy"&&item.rarity==="rare"&&item.quantity>0);
 const resources=loot.filter(item=>!trophies.includes(item));
 const worn=inventory?.find(item=>item.equipped_slot==="MAIN_HAND"&&item.quantity>0);
 const weaponCode=battle?.loadout?.weapon?.code??worn?.template_code;
 const weaponCondition=battle?.player.condition?.weapon??(battle?.player as {weaponCondition?:number|null}|undefined)?.weaponCondition;
 const tip=battle?.enemy.tacticHint??(battle?.enemy.intent as {tip?:string}|undefined)?.tip;
 const prepSupplies=(state?.supplies??[]).filter(item=>region==="mire"||["field_wrap","tonic"].includes(item.code));
 const supplies=battle?.supplies?.filter(item=>item.selected>0)??[];
 const locked=busy||!!error||modal==="BAG"||modal==="WORKBENCH";
 const closed=state?.acceptingNew===false;
 const landing=()=>status==="idle"||!state?onClose():void send("dismiss");
 const used=(id:string)=>kit.filter(x=>x===id).length;
 if(state&&battle){
  const controls:BattleAction098[]=battle.actions.map(a=>{
   const id=a.id;
   const code=id==="attack"||id==="heavy"?weaponCode:id==="guard"?battle.loadout?.shield?.code:id==="use"?supplies[0]?.code:undefined;
   return {...a,enabled:id==="use"?supplies.length>0:a.enabled,art:code,reason:id==="use"&&!supplies.length?"Нет взятых припасов":a.reason};
  });
  if(!controls.some(a=>a.id==="use")&&supplies.length)controls.push({id:"use",label:"Припасы",art:supplies[0]?.code});
  const identity=heroIdentity(battle);
  return <main className="hunt087" data-hunt087="active" aria-label="Охота" aria-busy={busy}>
   <Battle098 backdrop={<div className="hunt098-world">
    {mireStage&&<Stage fullScene enemy={enemyArt} pose={battle.enemy.pose??"idle"} warning={battle.enemy.intent.id==="heavy"} revision={battle.revision}
      hero={identity} heroKit={battle.heroKit186} death={state.lifeOutcome153?.severity==="death"} livingHero={live117Eligible(identity,battle)} livingLook={outfit118(identity,battle)} livingCue={move?.cue} result={finishing} heroPose={heroPose(battle.status,move?.action,undefined,move?.event)} heroAction={move?.action}
      reactionId={move?.event?.id} heroDamaged={move?.event?.type==="damage"} heroHealed={move?.event?.type==="heal"} active={!finishing}/>}
    {region==="ridge"&&<><RidgeTerrain step="battle" enemy={state.enemyId?{...battle.enemy,id:state.enemyId}:undefined}
       wolfCue={wolfCue?.revision===state.revision?wolfCue:undefined} wolfFallen={battle.enemy.hp===0}/>
      <RidgeBattleHero186 identity={identity} enemy={state.enemyId} name="Герой" kit={battle.heroKit186}
       cue={rigCue?.revision===state.revision?rigCue:undefined} light={light186} fallback={<RidgeExactFallback186 identity={identity}/>}
       legacy={<RidgeHero126 look={ridgeLook126(battle.hero,battle.renderKit)} action={move?.action} sequence={move?.revision}
        reaction={move?.pulses.find(x=>x.side==="hero")?.kind} result={finishing}
        fallback={<RidgeActor098 key={move?.revision??"idle"} identity={{...identity,weapon:weaponCondition!=null&&weaponCondition>0?weaponCode??null:null}} action={move?.action} pulse={move?.pulses.find(x=>x.side==="hero")}/>}/>}/></>}
    {region==="mire"&&!mireStage&&<JourneyStage land="swamp-path" scene="rotting_marsh" preset={preset}/>}
   </div>} region={"Охота · "+huntRegions[region]} round={battle.round} player={battle.player}
     wornGear={battle.loadout?.armor} enemy={{...battle.enemy,intent:{...battle.enemy.intent,tip}}} opening={battle.opening??battle.enemy.opening} effects={battle.player.effects}
     condition={weaponCondition} details={status==="active"&&spoken?<p className="shron129-aside">«{spoken}»</p>:undefined} pulses={move?.pulses} magicNotice={state.magicReceipt201?.text} magicVisual={move&&state.magicReceipt201?{key:"hunt:"+state.revision,code:state.magicReceipt201.code}:undefined} feedback={battle.lastEvent} traitNotice={battle.trait169_notice} hook="data-hunt-action" working={busy} locked={locked||!!finishing}
     onSync={()=>void refresh()} syncing={busy} error={error&&<p role="alert">{error}</p>}
     actions={controls} drawerOpen={drawer} onAction={id=>id==="use"?open(v=>!v):void send(id)}
     drawer={drawer&&<BattleSupplies098>{supplies.map(item=><BattleSupply098 key={item.id} code={item.code} name={item.name} count={item.selected}
       reason={item.reason} disabled={locked||!item.enabled} onClick={()=>void send("use",{itemId:item.id})}/>)}</BattleSupplies098>}/>
  </main>;
 }
 return <main className="hunt087" data-hunt087={status??"loading"} aria-label="Охота" aria-busy={busy}>
  {!battle&&<JourneyStage land={region==="mire"?"swamp-path":"ridge-foot"} scene={region==="mire"?"rotting_marsh":"night_thicket"} preset={preset} fallback={kitPreset} kit={state?.travelKit182} covered={modal!=="NONE"} move={busy&&status==="tracks"}/>}
  <header className="hunt087-mast"><div><small>ОХОТА · {huntRegions[region]}</small><h1 ref={heading} tabIndex={-1}>{battle?.enemy.name??(status==="tracks"?"Свежие следы":"Охотничья тропа")}</h1></div>
   {(!status||status==="idle")&&<button type="button" onClick={landing} aria-label="Закрыть охоту">✕</button>}
  </header>
  <div className="hunt087-scroll">
  {error&&<aside className="hunt087-panel" role="alert"><p>{error}</p><button disabled={busy} onClick={()=>void refresh()}>Сверить с сервером</button></aside>}
  {!state&&!error&&<p role="status">Ищем охотничью тропу…</p>}
  {state&&status==="idle"&&<section className="hunt087-panel" aria-label="Подготовка к охоте">
   <h2>Подготовка</h2>
   {state.blocked&&<p role="status">{state.blocked}</p>}
   {state.remaining!==undefined&&state.dailyCap!==undefined&&<p>Охот сегодня осталось: {state.remaining} из {state.dailyCap}</p>}
   {inventory&&<div className="hunt087-gear" aria-label="Надето перед охотой">
    <ul>{gearSlots.map(([slot,label])=>{
      const item=inventory.find(i=>i.equipped_slot===slot&&i.quantity>0);
      return <li key={slot} data-hunt-equipped={slot}><small>{label}</small>
       {item?<><Goods code={item.template_code} name={item.name} rarity={displayRarity(item)} artCode={item.art_code} variant={item.equipment160?.id??item.genetics.equipment160} category={item.category} cudgelAppearance267={item.cudgelAppearance267}/>{item.max_durability>0&&<small>Прочность {item.durability}/{item.max_durability}</small>}</>:<span>Нет</span>}</li>
    })}</ul>
    <button type="button" className="hunt087-gear-link" disabled={locked||!!state.blocked} onClick={()=>useGameStore.getState().setActiveModal("BAG")}>Открыть сумку и снаряжение</button>
   </div>}
   <GearWarning160 warnings={state.gearWarnings} onPrepare={openGearPrep160} disabled={locked||!!state.blocked}/>
   {enemies.length>0?<fieldset><legend>За кем пойдём?</legend><div className="hunt087-enemies">
    {enemies.map(e=><button type="button" key={e.id} data-hunt-enemy={e.id} aria-pressed={enemy===e.id} disabled={locked||!!state.blocked} onClick={()=>choose(e.id)}>{e.name}</button>)}
   </div></fieldset>:<p>В этой области пока нет доступной охоты.</p>}
   {trophyProgress&&<HuntTrophyProgress progress={trophyProgress}/>}
   {prepSupplies.length>0&&<fieldset><legend>Припасы</legend><div className="hunt087-kit">
    {prepSupplies.map(item=><div key={item.id}><Goods code={item.code} name={item.name}/><span>Взято {used(item.id)} из {item.quantity}</span>
     <button type="button" aria-label={"Убрать: "+item.name} disabled={locked||!used(item.id)} onClick={()=>setKit(old=>old.filter((_,i)=>i!==old.indexOf(item.id)))}>−</button>
     <button type="button" aria-label={"Взять: "+item.name} disabled={locked||item.enabled===false||used(item.id)>=item.quantity||kit.length>=3} onClick={()=>setKit(old=>[...old,item.id])}>+</button>
    </div>)}
   </div></fieldset>}
   <button type="button" className="hunt087-primary" data-hunt-action="start" disabled={locked||closed||!!state.blocked||!enemies.some(e=>e.id===enemy)}
     onClick={()=>void send("start",{enemyId:enemy,itemIds:kit})}>Выйти на след</button>
  </section>}
  {state&&status==="tracks"&&<section className="hunt095-tracks" aria-label="Следы добычи">
   <div className="hunt095-track-heading">
    <h2>{state.enemyName??foe?.name??"Как подойти?"}</h2>
    {state.note&&state.note!=="Впереди свежий след. Как подойти?"&&<p role="status">{state.note}</p>}
   </div>
   <div className="hunt087-approaches hunt095-actions">{state.approaches?.map(action=>{
    const plan=trailPlan[action.id];
    return <button key={action.id} type="button" data-hunt-action={action.id}
     aria-label={action.label}
     disabled={locked||action.enabled===false} onClick={()=>void send(action.id)}>
     <span className="hunt088-action-mark" aria-hidden="true"><TravelIcon name={plan?.icon??"eye"}/></span>
     <strong>{plan?.title??action.label}</strong>
     {action.enabled===false&&<small>Недоступно</small>}
    </button>;
   })}</div>
   {spoken&&<p className="shron129-aside">«{spoken}»</p>}
  </section>}
  {state&&(status==="victory"||status==="defeat"||status==="retreated"||status==="found"||status==="lost")&&<section className="hunt087-panel outcome084-stack" aria-label="Итог охоты">
   {status==="found"||status==="lost"?<><h2>{status==="found"?"Находка на тропе":"След потерян"}</h2>
    {state.note&&<p className="outcome084-note">{state.note}</p>}</>:<BattleReceipt153 receipt={{kind:status==="retreated"?"retreat":status,enemyId:state.enemyId,
     enemyName:state.enemyName??foe?.name,loot:resources}} region={region} note={state.note}
     battle={state.combat} life={state.lifeOutcome153} objective="Вернуться в избу" adviceKey={"hunt:"+state.revision}/>}
   {trophies.map(item=><div key={item.code} data-hunt-rare-trophy={item.code}>
     <Outcome084 kind="trophy" trophy={{name:item.name,art:<HuntTrophyMark code={item.code} name={item.name}/>,
       quantity:item.quantity,guaranteed:item.guaranteed}} compact/>
   </div>)}
   {status==="found"&&<OutcomeLoot084 items={resources}/>}
   {spoken&&<p className="shron129-aside">«{spoken}»</p>}
   {typeof state.receipt?.lost==="number"&&state.receipt.lost>0&&<p className="outcome084-loss">Потеряно сырья: {state.receipt.lost} ед.</p>}
   <OutcomeAction tone="primary" icon={<TravelIcon name="home"/>} data-hunt-action="dismiss" disabled={locked} onClick={landing}>Вернуться в избу</OutcomeAction>
  </section>}
  </div>
 </main>;
}
