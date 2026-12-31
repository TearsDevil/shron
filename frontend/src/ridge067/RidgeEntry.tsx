import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {CampaignBook171,CampaignProgress171,HearthSigil171} from "../ui/Campaign171";
import type {Campaign171} from "../ui/objective141";
import {DecisionResult163,type DecisionResult163Data} from "../ui/DecisionResult163";
import {GearWarning160} from "../ui/GearWarning160";
import {openGearPrep160,type GearWarning160 as GearWarning} from "../ui/gearPrepIntent160";
import {CoopCompanions156} from "../coop156/CoopInvite";
import {JourneyRemains155Chapter,type JourneyRemains155Data} from "../ui/JourneyRemains155";
import {publishSparks153} from "../sparks153/projection";
import type {SparksState153} from "../sparks153/model";
import {lightCombat138,useLightCombat138} from "../combat061/combatBudget138";
import {Stage} from "../combat061/Stage";
import "../combat061/combat.css";
import {bellringer151,liveEnemyReady119,type LivingCue} from "../combat061/living117";
import type {BellTurn151} from "../combat061/bellringer151";
import {heroPose,type HeroIdentity} from "../combat061/heroArt063";
import {outfit118} from "../combat061/equipment118";
import type {ActionId,TurnEvent} from "../combat061/api";
import {borderVictoryHold134,isRidgeLive134,ridgeCue134} from "./border134";
import {ridgeAtlasReady134} from "./WolfActor133";
import {wolfVictoryHold133,type WolfCue133} from "./wolf133";
import {RidgeHero126} from "../combat061/RidgeHero126";
import {RidgeBattleHero186,RidgeExactFallback186} from "../combat061/RidgeBattleHero186";
import {confirmedRidgeCue186,synchronizeRidgeFoe186} from "../combat061/ridgeHeroLayout186";
import type {Hero179dCue} from "../combat061/hero179d";
import {ridgeLook126,type DisplayKit118} from "../combat061/equipment118";
import type {Battle as MireBattle} from "../combat061/api";
import {Outcome084,OutcomeAward084} from "../ui/Outcome084";
import {BattleReceipt153} from "../sparks153/BattleReceipt153";
import type {BattleReceipt153 as FightReceipt,LifeOutcome153} from "../sparks153/battleReceipt";
import {inventoryTheme} from "../ui/InventoryArt080";
import {JourneyStage,ridgeLand,ridgeWatchArt} from "../ui/Travel081";
import {useCallback,useEffect,useRef,useState} from "react";
import {VoicePoint} from "../voices072/VoicePoint";
import {request} from "../api/client";
import "./ridge.css";
import type {StoryVitals094} from "../ui/StoryVitals094";
import {StoryScene095} from "../ui/StoryScene095";
import {ArtTrailIcon as TravelIcon,travelVerb,type TrailIconName} from "../ui/TrailIcon095";
import {RidgeMapPlate,RidgeTerrain,RidgeTrophy} from "./RidgeArt";
import {Battle098,RidgeActor098,ridgePulses098,type Pulse098} from "../combat061/Battle098";
import {useGameStore} from "../store/useGameStore";

type Choice={id:string;label:string;magicLabel?:string;note?:string;enabled?:boolean;cost?:number};
type Battle={heroKit186?:import("../combat061/hero179d").Hero179dKit;trait169_notice?:string;hero?:MireBattle["hero"];renderKit?:DisplayKit118|null;status?:string;opening:boolean;enemy:{id:string;name:string;hp:number;maxHp:number;phase?:{number:number;label:string};intent:{id?:string;label:string;tip:string}};player:{hp:number;maxHp:number;stamina:number;maxStamina:number;weaponCondition?:number|null};actions:Choice[];lastEvent?:string};
type Ridge={magicReceipt201?:{text:string;nativeAction:string;code?:string};heroAfter186?:import("../combat061/hero179d").Hero179dKit;visited?:string[];travelKit182?:import("../combat061/hero179d").Hero179dKit;campaign171?:Campaign171;trait169_notice?:string;gearWarnings?:GearWarning[];decisionResult163?:DecisionResult163Data;remains155?:JourneyRemains155Data;sparks153?:SparksState153;vitals?:StoryVitals094;encounter?:{id:string;name:string}|null;revision:number;away:boolean;step:string;title:string;text:string;objective?:string;discovery?:string|null;suppliesPreview?:Record<string,number>;clues:string[];note?:string;consequence?:string;reward?:string;outcome?:FightReceipt|{kind:"home";enemyId?:undefined};lifeOutcome153?:LifeOutcome153;weather:{heat:number;maxHeat:number;wind?:string;windLabel:string;hint:string;route?:string;sheltered?:boolean;visibility?:string;noise?:string};choices:Choice[];battle?:Battle;bellTurn?:BellTurn151;applied:boolean};

const bellAction151=(action?:string):ActionId|undefined=>
 action==="cover"?"guard":action==="flank"||action==="lure"?"dodge":action==="field_wrap"?"use":
 ["attack","heavy","guard","dodge","tonic"].includes(action??"")?action as ActionId:undefined;
function bellCue151(turn:BellTurn151,revision:number,action:string,battle:Battle):LivingCue{
 const add=(type:TurnEvent["type"],target:TurnEvent["target"],amount:number,slot?:string,after?:number,code?:string):TurnEvent=>
  ({id:`ridge-bell:${revision}:${type}:${target}`,revision,type,target,amount,slot,after,code,source:"enemy"});
 const events:TurnEvent[]=[];
 if(turn.hit)events.push(add("damage","enemy",turn.hit));
 if(turn.damage)events.push(add("damage","player",turn.damage));
 if(turn.healed)events.push(add("heal","player",turn.healed));
 if(turn.weaponWear&&battle.player.weaponCondition!=null&&battle.renderKit?.weapon)
  events.push(add("wear","item",turn.weaponWear,"weapon",Math.max(0,battle.player.weaponCondition-turn.weaponWear),battle.renderKit.weapon.code));
 return {key:`ridge-bell:${revision}`,action:bellAction151(action)??action,events,
  intent:turn.intent==="bell"||turn.intent==="rampage"?"heavy":turn.intent,bell:turn};
}

const stops=[
  {x:23,y:126,title:"Изба",steps:["briefing","tracks","supply"]},
  {x:83,y:92,title:"Подъём",steps:["ascent","paused"]},
  {x:144,y:114,title:"Вешки",steps:["markers","witness"]},
  {x:211,y:61,title:"Дозор",steps:["watch"]},
  {x:285,y:47,title:"Звонница",steps:["tower","tower_prep","battle","decision"]},
  {x:240,y:124,title:"Спуск",steps:["return","report","complete"]},
];
const goals:Record<string,string>={briefing:"Поговорить с Бориславом",tracks:"Проверить след сигнальщиков",supply:"Подготовиться к холоду",ascent:"Выбрать путь на Кряж",markers:"Найти две верные вешки",witness:"Узнать, кто дошёл до кряжа",watch:"Проверить старый дозор",tower:"Найти Звонницу",tower_prep:"Подготовиться к Звонарю",battle:"Следить за намерением",decision:"Решить судьбу Звонницы",paused:"Собраться и продолжить",report:"Доложить Бориславу",complete:"Путь разведан",return:"Спуститься по сухой тропе"};
const glyph:Record<string,string>={distract_wolf:"◈",ridge_high:"⛰",ridge_low:"⌁",ridge_shelter:"⌂",home:"↶",attack:"✦",heavy:"◆",guard:"◈",dodge:"↔",field_wrap:"✚",tonic:"✚"};
const ridgeIcons:Partial<Record<string,TrailIconName>>={distract_wolf:"hand",ridge_high:"map",ridge_low:"road",ridge_shelter:"fire",home:"home",face:"blade",avoid:"back",read_ledger:"note",inspect_tower:"eye",prepare_boss:"blade"};
function ridgeIcon(id:string,label:string){return ridgeIcons[id]??travelVerb(id,label);}
const visibility:Record<string,string>={concealed:"Скрыт",limited:"Плохой обзор",clear:"На виду"};
const noise:Record<string,string>={quiet:"Тихо",audible:"Слышно",loud:"Шумно"};

function RidgeMap({current,route,hideFuture=false}:{current:number;route?:string;hideFuture?:boolean}) {
  return <svg className="ridge-map" viewBox="0 0 310 158" role="img" aria-label={"Тропа · сейчас: "+stops[current].title}>
    <path d="M23 126 Q60 108 83 92 T144 114 Q177 98 211 61 Q246 47 285 47 Q276 91 240 124" className="ridge-trail"/>
    <path d="M83 92 Q119 58 211 61" className={"ridge-trail ridge-shortcut "+(route==="high"?"selected":"")}/>
    {stops.map((stop,index)=><g key={stop.title} className={index===current?"current":index<current?"passed":""} transform={`translate(${stop.x} ${stop.y})`}>
      <circle r={index===current?9:5}/><text dx={index===4?-2:0} dy={index===0?-10:18} textAnchor={index===4?"end":"middle"}>{hideFuture&&index>current?"":stop.title}</text>
    </g>)}
  </svg>;
}

export default function RidgeEntry({token,onClose,forced,heroPreset}:{token:string;onClose:()=>void;forced:boolean;heroPreset?:string}){
  const [s,set]=useState<Ridge>();
  const [rigCue,setRigCue]=useState<Hero179dCue>();
  const light186=useLightCombat138();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [mapOpen,setMapOpen]=useState(false);
  const [combatCue,setCombatCue]=useState<{revision:number;action:string;pulses:Pulse098[]}>();
  const [bellCue,setBellCue]=useState<{revision:number;cue:LivingCue}>();
  const [wolfCue,setWolfCue]=useState<WolfCue133>();
  const [wolfEnding,setWolfEnding]=useState<{revision:number;battle:Battle}>();
  const [bellEnding,setBellEnding]=useState<{revision:number;battle:Battle}>();
  useEffect(()=>{
   if(!bellEnding)return;
   const t=window.setTimeout(()=>setBellEnding(undefined),1550);
   return()=>window.clearTimeout(t);
  },[bellEnding]);
  useEffect(()=>{
    if(!wolfEnding)return;
    const t=window.setTimeout(()=>setWolfEnding(undefined),wolfEnding.battle.enemy.id==="boundary_guard"?borderVictoryHold134:wolfVictoryHold133);
    return()=>window.clearTimeout(t);
  },[wolfEnding]);
  const weapon=useGameStore(store=>store.snapshot?.me.inventory.find(item=>item.equipped_slot==="MAIN_HAND"&&item.quantity>0));
  const shield=useGameStore(store=>store.snapshot?.me.inventory.find(item=>item.equipped_slot==="OFF_HAND"&&item.quantity>0));
  const lock=useRef(false);
  const revision=useRef(-1);
  const reading=useRef<AbortController>();
  const load=useCallback(async(signal?:AbortSignal)=>{
    try{
      const latest=await request<Ridge>("/v067/ridge",token,undefined,signal);
      if(!signal?.aborted&&!lock.current&&latest.revision>=revision.current){if(latest.revision!==revision.current)setCombatCue(undefined);setWolfCue(undefined);setRigCue(undefined);setWolfEnding(undefined);setBellCue(undefined);setBellEnding(undefined);revision.current=latest.revision;publishSparks153(latest.sparks153,latest);set(latest);setError("");}
    }catch(e){if(!signal?.aborted&&!lock.current)setError(e instanceof Error?e.message:"Не удалось сверить путь.");}
  },[token]);
  useEffect(()=>{
    const resync=()=>{
      if(!isForeground136()){reading.current?.abort();return;}
      if(lock.current||!navigator.onLine)return;
      reading.current?.abort();const work=reading.current=new AbortController();
      void load(work.signal);
    };
    resync();
    window.addEventListener("online",resync);
    const dispose=subscribeForeground136(resync);
    return()=>{reading.current?.abort();dispose();window.removeEventListener("online",resync);};
  },[load]);
  async function send(action:string){
    if(lock.current||!s||error||wolfEnding||bellEnding)return;
    reading.current?.abort();lock.current=true;setBusy(true);setError("");
    const controller=new AbortController(),timeout=window.setTimeout(()=>controller.abort(),12000);
    try{
      const updated=await request<Ridge>("/v067/ridge/command",token,{action,revision:s.revision},controller.signal);
      if(updated.revision>=revision.current){
   if(action==="incantation"&&updated.applied===true)action=(updated as {magicReceipt201?:{nativeAction?:string}}).magicReceipt201?.nativeAction??action;
       if(updated.applied&&updated.revision===s.revision+1&&updated.battle&&s.battle){
         setCombatCue({revision:updated.revision,action,pulses:ridgePulses098("ridge:"+updated.revision,s.battle,updated.battle)});
       }else setCombatCue(undefined);
       const confirmed=updated.applied&&updated.revision===s.revision+1;
       const foe=s.battle?.enemy.id;
       const bell=confirmed&&foe==="deaf_bellringer"&&s.battle&&updated.bellTurn;
       setBellCue(bell?{revision:updated.revision,cue:bellCue151(bell,updated.revision,action,s.battle!)}:undefined);
       const receipt=bell&&updated.outcome?.enemyId===foe?updated.outcome.kind:undefined;
       setBellEnding((receipt==="victory"||receipt==="defeat")&&bellringer151&&!lightCombat138()&&liveEnemyReady119(foe)&&s.battle
        ?{revision:updated.revision,battle:{...s.battle,heroKit186:s.battle.heroKit186?updated.heroAfter186:undefined,status:receipt,enemy:{...s.battle.enemy,hp:receipt==="victory"?0:s.battle.enemy.hp},
          player:{...s.battle.player,...(updated.vitals?{hp:receipt==="defeat"?0:updated.vitals.hp,stamina:updated.vitals.stamina}:{})}}}
        :undefined);
       const outcome=updated.outcome?.enemyId===foe?updated.outcome?.kind:undefined;
       const terminal=outcome==="victory"||outcome==="defeat"||outcome==="retreat"?outcome:undefined;
       setRigCue(confirmedRidgeCue186(s.battle,updated.battle,updated.revision,!!confirmed,action,
         (s.battle?.heroKit186?.shield?.condition??0)>0,performance.now(),terminal,updated.lifeOutcome153?.severity==="death"));
       const victory=outcome==="victory"&&isRidgeLive134(foe)&&ridgeAtlasReady134(foe);
       setWolfCue(synchronizeRidgeFoe186(ridgeCue134(s.battle,updated.battle??undefined,updated.revision,confirmed,performance.now(),
         terminal,action),action,s.battle,updated.battle,!!s.battle?.heroKit186));
       setWolfEnding(confirmed&&(victory||!!s.battle?.heroKit186&&foe!=="deaf_bellringer"&&(outcome==="victory"||outcome==="defeat"))&&s.battle
        ?{revision:updated.revision,battle:{...s.battle,heroKit186:s.battle.heroKit186?updated.heroAfter186:undefined,status:outcome,enemy:{...s.battle.enemy,hp:outcome==="victory"?0:s.battle.enemy.hp},
          player:{...s.battle.player,...(updated.vitals?{hp:updated.vitals.hp,stamina:updated.vitals.stamina}:{})}}}
        :undefined);
       revision.current=updated.revision;publishSparks153(updated.sparks153,updated);set(updated);
      }
    }catch(e){setError(controller.signal.aborted?"Ответ не получен. Сверь бой перед повтором.":e instanceof Error?e.message:"Команда не подтверждена.");}
    finally{clearTimeout(timeout);lock.current=false;setBusy(false);}
  }
  const syncBattle=()=>{if(lock.current)return;reading.current?.abort();const controller=reading.current=new AbortController();const timeout=window.setTimeout(()=>controller.abort(),12000);void load(controller.signal).finally(()=>{clearTimeout(timeout);if(reading.current===controller)reading.current=undefined;});};
  const wolfAftermath=wolfEnding?.revision===s?.revision?wolfEnding?.battle:undefined;
  const bellAftermath=bellEnding?.revision===s?.revision?bellEnding?.battle:undefined;
  const b=s?.battle??wolfAftermath??bellAftermath;
  if(s&&b){
   const cue=combatCue?.revision===s.revision?combatCue:undefined;
   const body={model:"neutral" as const,weapon:(b.player.weaponCondition??0)>0?weapon?.template_code??null:null,shield:shield?.template_code??null};
   const phase=b.enemy.phase?`Фаза ${b.enemy.phase.number} · ${b.enemy.phase.label}`:undefined;
   const animateBell=bellringer151&&b.enemy.id==="deaf_bellringer";
   const live=bellCue?.revision===s.revision?bellCue.cue:undefined;
   const bellHero:HeroIdentity={...body,model:b.hero?.model??"neutral",preset:b.hero?.preset,
    weapon:b.renderKit?(b.renderKit.weapon?.condition??0)>0?b.renderKit.weapon!.code:null:body.weapon,
    shield:b.renderKit?(b.renderKit.shield?.condition??0)>0?b.renderKit.shield!.code:null:body.shield};
   const bellKit=animateBell?outfit118(bellHero,{loadout:b.renderKit??undefined,player:{condition:{weapon:b.player.weaponCondition??null,armor:null}}}):null;
   const end=b.status==="victory"||b.status==="defeat"?b.status:undefined;
   const lastHeroEvent=live?.events.find(e=>e.target==="player"&&(e.type==="heal"||e.type==="damage"));
   const bellAct=bellAction151(live?.action);
   return <main className="ridge-journey story-travel094" data-combat={true}>
    <Battle098 backdrop={<><RidgeTerrain step="battle" enemy={b.enemy} sheltered={s.weather.sheltered} strongWind={s.weather.wind==="gust"&&!s.weather.sheltered} wolfCue={wolfCue?.revision===s.revision?wolfCue:undefined} wolfFallen={b.enemy.hp===0} bossStage={animateBell}/>
     {animateBell?<Stage fullScene enemy="deaf_bellringer" bossPhase={b.enemy.phase?.number} enemyIntent={b.enemy.intent.id}
      hero={bellHero} heroKit={b.heroKit186} death={s.lifeOutcome153?.severity==="death"} heroPose={heroPose(end??"active",bellAct,undefined,lastHeroEvent)}
      active={!end} livingHero={!!bellKit} livingLook={bellKit} livingCue={live} result={end}
      pose={end==="victory"?"defeated":"idle"} revision={s.revision} heroAction={bellAct}
      heroDamaged={lastHeroEvent?.type==="damage"} heroHealed={lastHeroEvent?.type==="heal"} reactionId={lastHeroEvent?.id}/>
     :<RidgeBattleHero186 identity={bellHero} enemy={b.enemy.id} name="Герой" kit={b.heroKit186}
      cue={rigCue?.revision===s.revision?rigCue:undefined} light={light186} fallback={<RidgeExactFallback186 identity={bellHero}/>}
      legacy={<RidgeHero126 look={ridgeLook126(b.hero,b.renderKit)} action={cue?.action} sequence={cue?.revision}
       reaction={cue?.pulses.find(x=>x.side==="hero")?.kind} result={b.status}
       fallback={<RidgeActor098 key={cue?.revision??"idle"} identity={body} action={cue?.action} pulse={cue?.pulses.find(x=>x.side==="hero")}/>}/>}/>}</>}
     region="Сухой Кряж" enemy={b.enemy} player={b.player} phase={phase} opening={b.opening} pulses={cue?.pulses} magicNotice={s.magicReceipt201?.text} magicVisual={cue&&s.magicReceipt201?{key:"ridge:"+s.revision,code:s.magicReceipt201.code}:undefined} feedback={b.lastEvent} traitNotice={b.trait169_notice}
     condition={b.player.weaponCondition} details={<p>Тепло {s.weather.heat}/{s.weather.maxHeat} · {s.weather.windLabel}</p>}
     hook="data-ridge-action" locked={busy||!!error||!!wolfAftermath||!!bellAftermath} working={busy}
     onSync={syncBattle} syncing={busy} error={error&&<p role="alert">{error}</p>}
     actions={b.actions.map(a=>({...a,art:a.id==="attack"||a.id==="heavy"?body.weapon??undefined:a.id==="guard"?body.shield??undefined:["field_wrap","tonic"].includes(a.id)?a.id:undefined}))} onAction={id=>void send(id)}/>
   </main>;
  }

  const routeIndex=Math.max(0, stops.findIndex(stop=>stop.steps.includes(s?.step??"briefing")));
  const goal=s?.objective??goals[s?.step??"briefing"]??s?.title??"Найти сухую тропу";
  const list=s?.choices??[];
  const landscape=s?.away?(s.step==="return"?"ridge-foot":ridgeLand(s.step)):undefined;
  const showTravel=!!landscape&&s?.step!=="decision";
  const visibleChoices=showTravel?list.filter(c=>c.id!=="home"):list;
  const back=showTravel?list.find(c=>c.id==="home"):undefined;
  const actions=<div className="ridge-actions" aria-busy={busy}>{visibleChoices.map(choice=><button type="button" key={choice.id}
    data-ridge-action={choice.id} disabled={busy||choice.enabled===false} onClick={()=>void send(choice.id)}>
    {showTravel?<span className="story095-art" aria-hidden="true"><TravelIcon name={ridgeIcon(choice.id,choice.label)}/></span>:<i aria-hidden="true">{glyph[choice.id]??"◇"}</i>}<span>{choice.label}</span>
    {choice.enabled===false&&<small>Недоступно</small>}
  </button>)}</div>;
  if(showTravel&&s)return <main className="ridge-journey story-travel094" data-art095="trail" data-chapter094="trail" data-combat={false} data-travel081-mode="story">
   <JourneyStage land={landscape} scene="night_thicket" preset={heroPreset} move={busy} kit={s?.travelKit182} hp={s?.vitals?.hp} revision={s?.revision} walkKey={JSON.stringify([s?.step,s?.visited])}/>
   <StoryScene095 campaign={s.campaign171} region="Сухой Кряж" title={s.encounter?.name??s.title} description={s.text} note={!s.outcome&&!s.decisionResult163?s.note:undefined} vitals={s.vitals}
    remains={s.remains155&&<JourneyRemains155Chapter terrain="ridge" data={s.remains155} revision={s.revision} busy={busy} send={id=>void send(id)}/>}
    outcome={<><GearWarning160 warnings={s.gearWarnings}/>{s.outcome&&(s.outcome.kind==="home"?<Outcome084 compact kind="home" note={s.note}/>:
     <BattleReceipt153 compact region="ridge" receipt={s.outcome} life={s.lifeOutcome153} note={s.note} objective={goal} adviceKey={"ridge:"+s.revision} adviceVitals={s.vitals}/>)}
     {s.decisionResult163&&<DecisionResult163 result={s.decisionResult163}/>}
     {s.trait169_notice&&!s.decisionResult163?.text.includes(s.trait169_notice)&&!s.note?.includes(s.trait169_notice)&&<p className="trait169-proc" role="status">{s.trait169_notice}</p>}</>}
    weather={<div className="ridge-weather" aria-label="Условия на кряжу"><span>☀ Тепло <b>{s.weather.heat}/{s.weather.maxHeat}</b></span>
     {s.weather.sheltered&&<span>⌂ Под укрытием</span>}</div>}
    scene={<>{s.step==="watch"&&ridgeWatchArt&&<img className="story095-watch" src={ridgeWatchArt} alt="" decoding="async" onError={e=>e.currentTarget.hidden=true}/>}
     {s.encounter&&<RidgeTerrain step={s.step} enemy={s.encounter} sheltered={s.weather.sheltered} strongWind={false}/>}</>}
    pressure={error&&<div className="story095-sync"><span role="alert">{error}</span> <button type="button" onClick={()=>void load()} disabled={busy}>Сверить</button></div>}
    actions={actions}
    exit={back&&<button type="button" className="story095-medal story095-exit" data-ridge-action="home" disabled={busy||back.enabled===false} aria-label={back.label} title={back.label} onClick={()=>void send(back.id)}><TravelIcon name="home"/></button>}
    pockets={[
     {id:"map",label:"Открыть рисунок карты",content:<><RidgeMap current={routeIndex} route={s.weather.route} hideFuture/><CoopCompanions156 regionId="belltower"/>{routeIndex>=4&&<RidgeMapPlate current={routeIndex}/>}</>},
     {id:"read",label:"Путевые сведения",content:<><p><b>Цель:</b> {goal}</p>
       <VoicePoint token={token} ids={["ridge_witness_note"]} version={s.revision} notices/>
       {s.discovery&&<p className="ridge-hint" data-story-discovery-122>{s.discovery}</p>}
       {s.clues.length>0&&<><h3>Свидетельства</h3><ul>{s.clues.map(clue=><li key={clue}>{clue}</li>)}</ul></>}</>},
     {id:"weather",label:"Погода и тропа",content:<><p>Тепло {s.weather.heat}/{s.weather.maxHeat} · {s.weather.windLabel}</p>
       {s.weather.hint&&<p>{s.weather.hint}</p>}
       {s.weather.visibility&&visibility[s.weather.visibility]&&<p>Обзор: {visibility[s.weather.visibility]}</p>}
       {s.weather.noise&&noise[s.weather.noise]&&<p>Звук: {noise[s.weather.noise]}</p>}
</>},
    ]}/>
  </main>;
  return <main className="ridge-journey story-travel094" data-chapter094={showTravel?"trail":s?.outcome?"resolution":undefined} data-combat={false} data-travel081-mode={landscape?"story":undefined}>
    {landscape&&<JourneyStage land={landscape} scene="night_thicket" preset={heroPreset} move={busy} kit={s?.travelKit182} hp={s?.vitals?.hp} revision={s?.revision} walkKey={JSON.stringify([s?.step,s?.visited])}/>}
    <header><div><small>{s?.campaign171?"ПОСЛЕДНИЙ ОЧАГ · ГЛАВА "+s.campaign171.chapter.number:"СХРОН · ГЛАВА III"}</small><h1>Сухой Кряж</h1></div>
      {(s?!s.away:!forced)&&<button type="button" onClick={onClose} disabled={busy}>Закрыть</button>}
    </header>
    <div className="ridge-body">
      {!s&&!error&&<p role="status">Ищем сухую тропу…</p>}
      {error&&<p role="alert">{error} <button type="button" onClick={()=>void load()} disabled={busy}>Сверить</button></p>}
      {s&&<>
        {s.away&&<div className="ridge-weather" aria-label="Условия на кряжу">
          <span>☀ Тепло <b>{s.weather.heat}/{s.weather.maxHeat}</b></span><span>≋ {s.weather.windLabel}</span>
          {s.weather.sheltered&&<span>⌂ Под укрытием</span>}
          {s.weather.visibility&&visibility[s.weather.visibility]&&<span>◉ {visibility[s.weather.visibility]}</span>}
          {s.weather.noise&&noise[s.weather.noise]&&<span>◖ {noise[s.weather.noise]}</span>}
        </div>}
        <section className="ridge-frame" key={s.step+":"+(s.encounter?.id??"")} data-watch={s.step==="watch"&&!!ridgeWatchArt||undefined} data-encounter={!!s.encounter||undefined}>
          <div className="ridge-landscape" aria-hidden="true">{s.step==="watch"&&ridgeWatchArt&&<img className="event081-watch-art" src={ridgeWatchArt} alt="" decoding="async" onError={e=>e.currentTarget.hidden=true}/>}</div>
          <RidgeTerrain step={s.step} enemy={s.encounter??undefined} sheltered={s.weather.sheltered} strongWind={s.weather.wind==="gust"&&!s.weather.sheltered}/>
          <RidgeMap current={routeIndex} route={s.weather.route} hideFuture/>
          <div className="ridge-caption">
            <small data-campaign171-native={!!s.campaign171||undefined}>ТЕКУЩАЯ ЦЕЛЬ · {goal}</small>
            <h2>{s.encounter?.name??s.title}</h2><p>{s.text}</p>
          </div>
        </section>
        {s.campaign171&&<details className="campaign171-native-book ridge-campaign171"><summary><HearthSigil171 className="campaign171-native-sigil"/>Последний очаг <CampaignProgress171 campaign={s.campaign171}/></summary><div className="campaign171-story-pocket"><CampaignBook171 campaign={s.campaign171}/></div></details>}
        {s.outcome&&(s.outcome.kind==="home"?<Outcome084 kind="home" note={s.note}/>:
     <BattleReceipt153 region="ridge" receipt={s.outcome} life={s.lifeOutcome153} note={s.note} objective={goal} adviceKey={"ridge:"+s.revision} adviceVitals={s.vitals}/>)}
        {!s.outcome&&s.step==="decision"&&<BattleReceipt153 receipt={{kind:"victory",enemyId:"deaf_bellringer"}} region="ridge" objective={goal} adviceKey={"ridge:"+s.revision} adviceVitals={s.vitals}/>}
        {s.suppliesPreview&&<p className="ridge-hint">✚ К бою: повязок {s.suppliesPreview.field_wrap??0}, настоев {s.suppliesPreview.tonic??0}.</p>}
        {s.decisionResult163&&<DecisionResult163 result={s.decisionResult163}/>}
     {s.trait169_notice&&!s.decisionResult163?.text.includes(s.trait169_notice)&&!s.note?.includes(s.trait169_notice)&&<p className="trait169-proc" role="status">{s.trait169_notice}</p>}
        {!s.outcome&&!s.decisionResult163&&<p className="ridge-feedback" aria-live="polite">{s.note}</p>}
        {s.remains155&&<JourneyRemains155Chapter terrain="ridge" data={s.remains155} revision={s.revision} busy={busy} send={id=>void send(id)} inline/>}
        <GearWarning160 warnings={s?.gearWarnings} onPrepare={!s?.away?openGearPrep160:undefined} disabled={busy}/>{actions}
        {<details className="ridge-clues ridge-map-details story094-context" onToggle={e=>setMapOpen(e.currentTarget.open)}>
          <summary>Открыть рисунок карты</summary>{mapOpen&&<RidgeMapPlate current={routeIndex}/>}
        </details>}
        {s.away&&(s.weather.hint)&&<details className="story094-context"><summary>Погода и тропа</summary>
          {s.weather.hint&&<p className="ridge-hint">≋ {s.weather.hint}</p>}

        </details>}
        <VoicePoint token={token} ids={["ridge_witness_note"]} version={s.revision} notices/>
        {s.clues.length>0&&<details className="ridge-clues story094-context"><summary>Свидетельства · {s.clues.length}</summary>{s.discovery&&<p className="ridge-hint" data-story-discovery-122>{s.discovery}</p>}<ul>{s.clues.map(clue=><li key={clue}>{clue}</li>)}</ul></details>}
        {s.consequence&&<p>{s.consequence}</p>}
        {s.reward&&<OutcomeAward084 className="ridge-reward" theme={inventoryTheme} name={s.reward} art={<RidgeTrophy/>} granted/>}
      </>}
    </div>
  </main>
}
