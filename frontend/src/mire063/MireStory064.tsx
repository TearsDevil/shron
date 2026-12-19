import {Outcome084} from "../ui/Outcome084";
import {inventoryTheme} from "../ui/InventoryArt080";
import {JourneyStage,mireLand} from "../ui/Travel081";
import {currentTurnEvents} from "../combat061/heroLayers";
import {useEffect,useRef,useState,type CSSProperties,type ReactNode} from "react";
import {Prep,ItemMark} from "../combat061/Prep";
import {Stage} from "../combat061/Stage";
import {battleRendererWarmPolicy,loadBattleRenderer,prewarmBattleRenderer} from "../combat061/rendererWarmup";
import {GEAR_ART_062} from "../combat061/gearArt062";
import {enemyFrame} from "../combat061/enemyArt063";
import {heroIdentity,heroPose} from "../combat061/heroArt063";
import type {Battle,ActionId,EnemyArtId,TurnEvent} from "../combat061/api";
import type {Mire,CommandOptions,Choice,Evidence} from "./api";
import portrait from "./art/gatekeeper-portrait.webp?url";
import trophyArt from "./art/gatekeeper-trophy.webp?url";
import arena from "../combat061/art/arena.webp?url";
import {scene} from "../audio/mixer";
import "../combat061/combat.css";
import "./mire.css";
import {StoryScene095} from "../ui/StoryScene095";
import {TravelIcon} from "../ui/TrailIcon095";


const enemyArt=(id?:string):EnemyArtId=>id==="bog_wraith"||id==="mavka"||id==="pilot_leech"||id==="pilot_marsh_hunter"?id:"gatekeeper";
const episodic:Record<string,string>={alarm:"Тревога Борислава",tracks:"Следы на сухом настиле",patrol:"Пропавший дозор",backwater:"Хозяин болотной заводи",order:"Последний приказ смотрителя",sluice:"У мёртвого шлюза"};
const clues:Record<string,string>={clue_starosta_pile_found:"Ремень со сваи",patrol_track:"След дозора",sluice_marks:"Метки шлюза",ferryman_name:"Имя смотрителя",hidden_order:"Оборванная приписка",silt_path:"Тропа под илом"};
const mandatory=["clue_starosta_pile_found","patrol_track","sluice_marks"];
const symbols:Record<string,string>={attack:"⚔",heavy:"✦",guard:"⛨",dodge:"➳",use:"✚",retreat:"⇠"};
const evidenceArt:Record<string,string>={
 clue_starosta_pile_found:"/assets/060/mire-strap-art022.webp",patrol_track:"/assets/042/tracks.webp",
 sluice_marks:"/assets/042/palisade.webp",hidden_order:"/assets/055/marsh_bone.png",
 ferryman_name:"/assets/055/crest.png",silt_path:"/assets/042/tracks.webp",
};
const icon=(id:string)=>evidenceArt[id]??"/assets/055/starosta_key.png";
const mireRoute = ["tracks","patrol","backwater","order","sluice"];
function MireRoute({story}:{story:Mire}){
 const step=mireRoute.indexOf(story.episode??"");
 if(step<0)return null;
 return <ol className="story094-stepper" style={{"--steps":mireRoute.length} as CSSProperties} aria-label="Этапы расследования">
  {mireRoute.map((id,n)=><li key={id} aria-current={n===step?"step":undefined}
    data-known={story.visited.includes(id)||undefined} aria-label={n===step?episodic[id]:story.visited.includes(id)?"Посещённый этап":"Неразведанный этап"}>
    <span aria-hidden="true">{n===step?"Сейчас":"·"}</span>
  </li>)}
 </ol>;
}
type StoryPulse={revision:number;clue?:string;title:string;icon:string;kind:string;chronicle:boolean;goal:boolean};
function storyPulse(last:Mire,next:Mire):StoryPulse|undefined{
 const update=(kind:string,title:string,icon:string,clue?:string)=>({kind,title,icon,clue,revision:next.revision,
  chronicle:next.chronicle.length>last.chronicle.length,goal:next.objective!==last.objective});
 const keeper=portrait;
 if(next.trophy?.status==="granted"&&last.trophy?.status!=="granted")return update("trophy","Трофей получен",trophyArt);
 if(next.status==="decision"&&last.status!=="decision")return update("victory","Гатейник повержен",keeper);
 if(next.decision&&next.decision!==last.decision)return update("decision","Решение принято",keeper);
 if(next.bossDiscovered&&!last.bossDiscovered)return update("arrival","Гатейник найден",keeper);
 if(next.status==="combat"&&last.status==="combat"&&next.bossPhase&&next.bossPhase.number!==last.bossPhase?.number)
   return update("phase",next.bossPhase.label,keeper);
 if(next.status==="prepare"&&last.status!=="prepare"&&next.activeEnemy)
   return update("arrival","Противник замечен",enemyFrame(enemyArt(next.activeEnemy),"warning").url);
 const prior=new Set([...last.clues,...last.optional]);
 const clue=[...next.clues,...next.optional].find(id=>!prior.has(id));
 if(clue)return update("evidence",next.clues.includes(clue)?"Новая улика":"Новое знание",icon(clue),clue);
 if(next.chronicle.length>last.chronicle.length)return update("chronicle","Новая запись в летописи","/assets/055/crest.png");
 if(next.objective!==last.objective)return update("goal","Цель обновлена","/assets/042/tracks.webp");
}
function StorySignal({pulse}:{pulse:StoryPulse}){
 return <aside key={pulse.revision} className="mire-signal" data-signal={pulse.kind} role="status">
   <img src={pulse.icon} alt=""/><span>{pulse.title}{pulse.clue&&<small>{clues[pulse.clue]}</small>}</span>
 </aside>;
}
const actions:ActionId[]=["attack","heavy","guard","dodge","use","retreat"];
function eventText(event:TurnEvent){
 const n=event.amount??0;
 switch(event.type){
  case "damage":return `${event.source==="poison"?"Яд · ":event.source==="recoil"?"Отдача · ":""}−${n} здоровья`;
  case "heal":return `+${n} здоровья`;
  case "block":return "Блок";
  case "dodge":return "Уклонение";
  case "stamina":return `${(event.after??0)>=(event.before??0)?"+":"−"}${n} сил`;
  case "poison":return "Отравление";
  case "wear":return `Износ −${n}%`;
  case "opening":return "Брешь в защите";
  case "item_debit":return "Припас использован";
  case "victory":return "Победа";
  case "defeat":return "Поражение";
 }
}
function Meter({label,value,max,tone}:{label:string;value:number;max:number;tone:string}){
 return <div className="combat-meter" data-tone={tone}><div><span>{label}</span><b>{value} / {max}</b></div>
  <progress aria-label={label} max={Math.max(1,max)} value={Math.max(0,value)}/></div>;
}
const trailArt:Record<string,string>={
 investigate:"/assets/060/mire-strap-art022.webp",resume:"/assets/042/tracks.webp",
 follow:"/assets/042/tracks.webp",read_tracks:"/assets/042/tracks.webp",inspect_patrol:"/assets/042/marsh.webp",
 track_hunter:"/assets/042/tracks.webp",use_torch:"/assets/042/candle.webp",
 read_marks:"/assets/042/palisade.webp",examine_order:"/assets/055/crest.png",
 discover:"/assets/042/palisade.webp",hail_keeper:"/assets/055/crest.png",
 home:"/assets/042/door.webp",cancel:"/assets/042/door.webp",burn:"/assets/042/ashes.webp",
 restore:"/assets/042/logs.webp",secret:"/assets/055/starosta_key.png",
 claim:trophyArt,report:trophyArt,
};
const routeEnemies:Record<string,EnemyArtId>={approach_bolotnik:"bog_wraith",listen_mavka:"mavka",
 probe_silt:"pilot_leech",prepare_boss:"gatekeeper"};
const trailActionArt=(id:string)=>routeEnemies[id]?enemyFrame(routeEnemies[id],"idle").url:trailArt[id]??"/assets/042/marsh.webp";
function ChoiceButtons({choices,busy,send}:{choices:Choice[];busy:boolean;send:(action:string)=>void}){
 return <div className="mire063-actions" aria-label="Следующий ход">{choices.map(c=><button key={c.id} type="button"
  className="mire-step" data-choice={c.id} data-leave={c.id==="home"||c.id==="cancel"||undefined} disabled={busy} onClick={()=>send(c.id)}>
  <span className="mire-step-mark" aria-hidden="true"><img src={trailActionArt(c.id)} alt="" decoding="async"/></span>
  <span>{c.label}</span><i aria-hidden="true"/>
 </button>)}</div>;
}
function Goal({story,pulse}:{story:Mire;pulse?:StoryPulse}){
 return <section className="mire-goal" aria-label="Текущая цель" data-fresh={pulse?.goal||undefined}>
  <img src="/assets/042/tracks.webp" alt="" decoding="async"/>
  <div><small>СЕЙЧАС</small><h2>{story.objective}</h2>{story.note&&story.note!==story.epilogue&&<p role="status">{story.note}</p>}</div>
 </section>;
}
function Combat({story,battle,blocked,send,command,pending,reaction,pulse}:{story:Mire;battle:Battle;blocked:boolean;send:(action:string,opts?:CommandOptions)=>void;command?:ActionId;pending?:ActionId;reaction?:TurnEvent;pulse?:StoryPulse}){
 const [pouch,open]=useState(false);
 const supplies=battle.supplies?.filter(i=>i.selected>0)??[];
 const art=enemyArt(story.activeEnemy??battle.enemy.id);
 const artPose=battle.enemy.pose;
 const musicStarted=useRef(false);
 const startMusic=()=>{
  if(musicStarted.current)return;
  musicStarted.current=true;
  scene("06-combat","pond");
 };
 useEffect(()=>{
  if(musicStarted.current)return;
  scene("06-combat","pond",{deferMusic:true});
  // Graphics are optional: music still starts when WebGL stays unavailable.
  const deadline=window.setTimeout(startMusic,5000);
  return ()=>window.clearTimeout(deadline);
 },[]);
 useEffect(()=>{open(false)},[story.revision]);
 return <>
  <div className="combat-theater">
   <Stage enemy={art} pose={artPose} warning={battle.enemy.intent.id==="heavy"} revision={battle.revision}
    hero={heroIdentity(battle)} heroPose={heroPose(battle.status,command,pending,reaction)} active={battle.status==="active"}
    heroAction={command} onVisualReady={startMusic} reactionId={reaction?.id} heroDamaged={reaction?.type==="damage"&&reaction.target==="player"} heroHealed={reaction?.type==="heal"&&reaction.target==="player"}/>
   <div className="combat-enemy"><h1>{battle.enemy.name}</h1><Meter label="Здоровье противника" value={battle.enemy.hp} max={battle.enemy.maxHp} tone="enemy"/></div>
   <aside className="combat-intent" data-intent={battle.enemy.intent.id} data-opening={battle.enemy.opening?"yes":undefined}>
    <span className="combat-intent-seal" aria-hidden="true">{battle.enemy.intent.id==="heavy"?"✦":battle.enemy.intent.id==="brace"?"⛨":"◆"}</span>
    <div><small>{story.bossPhase?`Фаза ${story.bossPhase.number} · ${story.bossPhase.label}`:"Намерение противника"}</small>
     <strong>{battle.enemy.intent.label}</strong>{battle.enemy.tacticHint&&<small className="combat-tactic">{battle.enemy.tacticHint}</small>}</div>
   </aside>
  </div>
  <section className="combat-hud" aria-label="Состояние и действия героя">
   <div className="combat-vitals"><Meter label="Здоровье" value={battle.player.hp} max={battle.player.maxHp} tone="hero"/>
    <Meter label="Силы" value={battle.player.stamina} max={battle.player.maxStamina} tone="energy"/></div>
   {!!battle.player.effects?.length&&<div className="combat-condition">{battle.player.effects.map(e=><span key={e.id} data-effect={e.id}>{e.label} · {e.turnsRemaining}</span>)}</div>}
   <div className="mire-reactions" role="status">{reaction?eventText(reaction):pulse?.kind==="phase"?pulse.title:battle.lastEvent??story.note}</div>
   {story.knowledge&&<details className="mire-combat-knowledge"><summary>Знание болота</summary><p>{story.knowledge}</p></details>}
   {pouch&&<div className="combat-supply-drawer" aria-label="Взятые припасы">{supplies.map(item=><button key={item.id} type="button"
    disabled={blocked||!item.enabled} onClick={()=>send("use",{itemId:item.id})}><ItemMark code={item.code} fallback="✚"/><span>{item.name} ×{item.selected}{item.reason&&<small>{item.reason}</small>}</span></button>)}</div>}
   <div className="combat-actions" aria-label="Действия" aria-busy={blocked}>{actions.map(id=>{
    const action=battle.actions.find(x=>x.id===id);
    const available=id==="use"?supplies.length>0:action?.enabled;
    if(!action&&id!=="use")return null;
    const equipment=id==="attack"||id==="heavy"?battle.loadout?.weapon?.code:id==="guard"?
      battle.loadout?.armor?.find(i=>i.code==="bark_buckler")?.code:id==="use"?supplies[0]?.code:undefined;
    const artwork=equipment&&GEAR_ART_062[equipment];
    return <button key={id} type="button" className="combat-action" data-action={id} disabled={blocked||!available}
      aria-expanded={id==="use"?pouch:undefined} onClick={()=>id==="use"?open(v=>!v):send(id)}>
      <span className="combat-action-icon" aria-hidden="true">{artwork?<img src={artwork} alt="" decoding="async"/>:symbols[id]}</span><span>{id==="use"?"Припасы":action?.label}</span>
      {id!=="retreat"&&((action?.cost??0)>0||!!action?.reason)&&<small>{action?.reason??`${action?.cost} сил`}</small>}</button>;
   })}</div>
  </section>
 </>;
}
function Ledger({openBook,title,fresh,children}:{openBook:boolean;title:string;fresh?:boolean;children:ReactNode}){
 return openBook?<section><h3>{title}</h3>{children}</section>:<details className="mire-ledger" data-fresh={fresh||undefined}><summary>{title}</summary>{children}</details>;
}
function Journal({story,pulse,openBook=false}:{story:Mire;pulse?:StoryPulse;openBook?:boolean}){
 const [opened,open]=useState<string>();
 const found=new Set([...story.clues,...story.optional]);
 const cards:Evidence[]=story.evidence??[...mandatory,...story.optional].map(id=>({
  id,name:clues[id]??"Свидетельство",found:found.has(id),text:"",
  icon:id==="clue_starosta_pile_found"?"/assets/060/mire-strap-art022.webp":id==="patrol_track"?"/assets/042/tracks.webp":undefined
 }));
 const detail=cards.find(card=>card.found&&card.id===opened);
 return <section className="mire-journal" aria-label="Журнал расследования">
  <h2>Улики</h2>
  <div className="mire-evidence">{cards.map(clue=>clue.found?<button key={clue.id} type="button" className="mire063-clue found" data-clue={clue.id}
    data-revealed={pulse?.clue===clue.id||undefined} aria-expanded={clue.id===opened} aria-controls="mire063-clue-detail" onClick={()=>open(previous=>previous===clue.id?undefined:clue.id)}>
    <span className="mire-clue-mark"><img src={clue.icon??icon(clue.id)} alt="" decoding="async"/></span><b>{clue.name}</b>
   </button>:<div key={clue.id} className="mire063-clue" data-clue={clue.id}><span className="mire-clue-mark"><img src="/assets/055/starosta_key.png" alt="" decoding="async"/></span><b>Неизвестно</b></div>)}</div>
  <div id="mire063-clue-detail" className="mire063-clue-detail" hidden={!detail}><b>{detail?.name}</b><p>{detail?.text}</p>{detail?.benefit&&<p className="mire-knowledge">{detail.benefit}</p>}</div>
  {!!story.visited.length&&<Ledger openBook={openBook} title={`Открытые эпизоды · ${story.visited.length}`}>
   <ul>{(story.episodes??story.visited.map(id=>({id,title:episodic[id]??"Запись у гати"}))).map(item=><li key={item.id}>{item.title}{item.id===story.episode&&!["complete","report","pending"].includes(story.status)?" · сейчас":""}</li>)}</ul></Ledger>}
  {!!story.chronicle.length&&<Ledger openBook={openBook} title="Летопись" fresh={pulse?.chronicle}><ol>{story.chronicle.map((line,i)=><li key={i}>{line}</li>)}</ol></Ledger>}
 </section>;
}
export type StoryTransport={
 read:(signal:AbortSignal)=>Promise<Mire>;
 send:(revision:number,action:string,options:CommandOptions,signal:AbortSignal,received?:()=>void)=>Promise<Mire>;
};
export default function MireStory064({transport,viewerId,onClose,canCloseWhileLoading=false,heroPreset}:{
 transport:StoryTransport;viewerId?:string;onClose?:()=>void;canCloseWhileLoading?:boolean;heroPreset?:string;
}){
 const close=()=>onClose?.();
 const [story,show]=useState<Mire>(),[picked,pick]=useState<string[]>([]),[busy,wait]=useState(false);
 const [error,fail]=useState(""),[resync,requireSync]=useState(false),[attempt,animate]=useState<ActionId>(),[pending,pend]=useState<ActionId>();
 const [events,queue]=useState<TurnEvent[]>([]);
 const [pulse,setPulse]=useState<StoryPulse>();
 const current=useRef<Mire>(),running=useRef<AbortController>(),live=useRef(true);
 const root=useRef<HTMLElement>(null);
 const reaction=events[0];
 async function refresh(action?:string,opts:CommandOptions={}){
  if(!live.current||running.current||action&&resync)return;
  const controller=new AbortController();running.current=controller;
  const timer=window.setTimeout(()=>controller.abort(),12000);
  wait(true);fail("");
  const last=current.current;
  if(action&&last?.status==="combat")pend(action as ActionId);
  try{
   // On 3G the authoritative fight response outranks speculative renderer JS.
   // Starting the import does not delay body parsing, state updates or actions.
   const warmAfterHeaders=action==="fight"&&last?.status==="prepare"&&battleRendererWarmPolicy()==="confirmed"
     ?()=>{if(live.current&&running.current===controller&&!controller.signal.aborted&&!document.hidden)void loadBattleRenderer().catch(()=>{});}
     :undefined;
   const next=action&&last?await transport.send(last.revision,action,opts,controller.signal,warmAfterHeaders):await transport.read(controller.signal);
   if(viewerId&&next.viewerId!==viewerId)throw new Error("Сеанс другого героя. Открой игру снова.");
   if(!live.current||running.current!==controller||last&&next.revision<last.revision)return;
   if(action&&last?.status==="combat"&&next.commandApplied===true&&next.revision===last.revision+1){
    const turn=currentTurnEvents(next.combat);
    queue(turn.filter(event=>["damage","heal","block","dodge","opening","poison"].includes(event.type)).slice(0,3));
    animate(action as ActionId);
   }else{queue([]);animate(undefined);}
   if(next.status!=="prepare"||last?.status!=="prepare"||next.activeEnemy!==last.activeEnemy)pick([]);
   if(action&&last&&next.commandApplied===true&&next.revision===last.revision+1){
    const changed=storyPulse(last,next);
    if(changed)setPulse(changed);
   }else if(!last||next.revision!==last.revision)setPulse(undefined);
   current.current=next;show(next);requireSync(false);
  }catch(cause){
   if(!live.current||running.current!==controller)return;
   requireSync(true);
   fail(cause instanceof Error&&cause.name!=="AbortError"&&cause.name!=="TypeError"?cause.message:"Ответ не получен. Сверь запись с сервером; ход повторять не нужно.");
  }finally{
   window.clearTimeout(timer);
   if(running.current===controller){
    running.current=undefined;
    if(live.current){wait(false);pend(undefined);}
   }
  }
 }
 useEffect(()=>{
  live.current=true;
  void refresh();
  const online=()=>void refresh();
  const visible=()=>{if(!document.hidden)void refresh();};
  window.addEventListener("online",online);
  document.addEventListener("visibilitychange",visible);
  return ()=>{live.current=false;running.current?.abort();running.current=undefined;window.removeEventListener("online",online);document.removeEventListener("visibilitychange",visible);};
 },[]);
 useEffect(()=>{root.current?.scrollTo({top:0,behavior:"instant"});},[story?.status,story?.episode]);
 useEffect(()=>{
  if(!reaction)return;
  const timer=window.setTimeout(()=>queue(old=>old[0]?.id===reaction.id?old.slice(1):old),480);
  return ()=>window.clearTimeout(timer);
 },[reaction]);
 useEffect(()=>{
  if(!pulse)return;
  const timer=window.setTimeout(()=>setPulse(undefined),2300);
  return ()=>window.clearTimeout(timer);
 },[pulse]);
 useEffect(()=>{
  if(story&&story.status!=="combat")scene("12-chronicle","pond");
 },[story?.status]);
 const mayWarmCombat=story?.status==="prepare"&&!!story.combat&&story.choices.some(c=>c.id==="fight");
 useEffect(()=>mayWarmCombat&&battleRendererWarmPolicy()==="prepare" ? prewarmBattleRenderer() : undefined,[mayWarmCombat]);
 // Visual feedback never holds input once the authoritative request finished.
 const blocked=busy||resync;
 const send=(action:string,options?:CommandOptions)=>void refresh(action,options);
 const combat=story?.status==="combat"&&story.combat,prepare=story?.status==="prepare"&&story.combat;
 const title=story?.episodeData?.title??(story?.episode?episodic[story.episode]:"Хозяин мёртвой гати");
 const art=enemyArt(story?.activeEnemy??story?.combat?.enemy.id);
 const cover=story?.episodeData?.scene==="/src/combat061/art/arena.webp"?arena:story?.episodeData?.scene??"/assets/042/bg_rotting_marsh.webp";
 const isDiscovery=story?.episode==="sluice"&&story.status==="investigation"&&story.bossDiscovered;
 const fight=story?.choices.find(c=>c.id==="fight");
 const result=story?.status==="aftermath"||story?.status==="decision"?"victory":
   story?.status==="return"?(story.combat?.status==="defeat"?"defeat":story.combat?.status==="retreated"?"retreat":undefined):
   story?.atHut&&["report","pending"].includes(story.status)?"home":undefined;
 const landscape=story&&!story.atHut&&!combat&&!prepare?mireLand(story.episode):undefined;
 const chapter=result?"resolution":landscape?"trail":undefined;
 const routeJournal=chapter==="trail"||!!(story&&!story.atHut&&!combat&&!prepare&&story.status==="return");
 const back=story?.choices.find(choice=>choice.id==="home"||choice.id==="cancel");
 if(story&&routeJournal)return <main ref={root} className="combat-shell mire-shell story-travel094" data-art095="trail" data-chapter094="trail" data-view="prep" aria-label="Хозяин мёртвой гати" data-status={story.status} data-revision={story.revision} data-travel081-mode="story">
  <JourneyStage land={landscape??"swamp-path"} scene="rotting_marsh" preset={heroPreset} move={busy}/>
  <StoryScene095 region="Гнилая Топь" title={story.status==="return"?"Путь домой":title} description={story.status==="return"?story.objective:story.episodeData?.text}
   note={result==="defeat"?"Поражение · "+(story.note??"Пора в избу"):result==="retreat"?"Отступление · "+(story.note??"Пора в избу"):story.note&&story.note!==story.epilogue&&/ран|потер|урон|истощ|силы|припас|недоступ|не хватает|слом|опас|заметил/i.test(story.note)?story.note:undefined} vitals={story.vitals}
   scene={isDiscovery?<img className="mire-discovery095" src={portrait} alt="Гатейник" decoding="async"/>:undefined}
   pressure={<>{pulse&&<StorySignal pulse={pulse}/>}{(error||resync)&&<div className="story095-sync"><span role="alert">{error}</span> <button type="button" onClick={()=>void refresh()} disabled={busy}>Сверить с сервером</button></div>}</>}
   actions={<ChoiceButtons choices={story.choices.filter(choice=>choice.id!==back?.id)} busy={blocked} send={send}/>}
   exit={back&&<button type="button" className="story095-medal story095-exit" data-choice={back.id} aria-label={back.label} title={back.label} disabled={blocked} onClick={()=>send(back.id)}><TravelIcon name="home"/></button>}
   pockets={[
    {id:"map",label:"Тропа старой гати",content:<><MireRoute story={story}/><p>{story.objective}</p>
     {story.visited.length>0&&<ol>{(story.episodes??story.visited.map(id=>({id,title:episodic[id]??"Запись у гати"}))).map(episode=><li key={episode.id}>{episode.title}</li>)}</ol>}</>},
    {id:"read",label:"Прочитать об этом месте",content:<><h3>{title}</h3>{story.episodeData?.text&&<p>{story.episodeData.text}</p>}{story.note&&<p>{story.note}</p>}<p><b>Цель:</b> {story.objective}</p>{result&&<Outcome084 kind={result} region="mire" enemyId={story.activeEnemy}/>}</>},
    {id:"clues",label:"Журнал расследования",content:<Journal story={story} pulse={pulse} openBook/>},
   ]}/>
 </main>;
 return <main ref={root} className="combat-shell mire-shell story-travel094" data-chapter094={chapter} data-view={combat?"battle":"prep"} aria-label="Хозяин мёртвой гати" data-status={story?.status} data-revision={story?.revision} data-travel081-mode={landscape?"story":undefined}>
  {landscape&&<JourneyStage land={landscape} scene="rotting_marsh" preset={heroPreset} move={busy}/>}
  <header className="combat-mast"><span>СХРОН · СТАРАЯ ГАТЬ</span><span>{combat?`Раунд ${combat.round}`:story?.atHut?"В избе":"Гнилая Топь"}</span></header>
  {pulse&&!combat&&<StorySignal pulse={pulse}/>}
  {(error||resync)&&<div className="mire-sync"><p role="alert">{error}</p><button type="button" onClick={()=>void refresh()} disabled={busy}>Сверить с сервером</button></div>}
  {!story&&canCloseWhileLoading&&onClose&&<button type="button" className="mire-backlink" onClick={close}>Назад в избу</button>}
  {!story&&!error&&<p className="mire-loading" role="status"><img src="/assets/055/crest.png" alt=""/>Сверяем записи у гати…</p>}
  {story&&combat?<Combat story={story} battle={combat} blocked={blocked} send={send} command={attempt} pending={pending} reaction={reaction} pulse={pulse}/>:
  story&&prepare?<div className="mire-preparing"><Goal story={story} pulse={pulse}/><Prep battle={prepare} busy={blocked} profile="pressure" chooseProfile={()=>{}} picked={picked}
    choose={(id,n)=>pick(values=>{
     const idx=values.lastIndexOf(id);
     if(n<0)return idx<0?values:values.filter((_,i)=>i!==idx);
     const supply=prepare.supplies?.find(item=>item.id===id);
     return supply?.enabled&&values.length<3&&values.filter(x=>x===id).length<supply.quantity?[...values,id]:values;
    })} start={()=>send("fight",{itemIds:picked})}
    story={{enemyName:prepare.enemy.name,portrait:art==="gatekeeper"?portrait:enemyFrame(art,"warning").url,
      note:story.knowledge??prepare.enemy.tacticHint,startLabel:fight?.label??"Начать бой",canStart:!!fight}}/>
    <ChoiceButtons choices={story.choices.filter(c=>c.id!=="fight")} busy={blocked} send={send}/>
   </div>:
  story&&<div className="mire-book">
   <header key={story.episode+":"+story.status} className="mire-cover" style={{"--mire-cover":`url("${cover}")`} as CSSProperties}>
    {isDiscovery&&<img src={portrait} alt="Гатейник"/>}
    {story.activeEnemy&&["aftermath","decision"].includes(story.status)&&<img src={enemyFrame(art,"defeated").url} alt=""/>}
    <div><small>ГНИЛАЯ ТОПЬ</small><h1>{story.status==="decision"?"После победы":story.status==="aftermath"?"Противник повержен":story.status==="complete"?"Гать пройдена":title}</h1>
     {story.episodeData?.text&&!["locked","report","pending","complete","decision","aftermath","return"].includes(story.status)&&<p>{story.episodeData.text}</p>}</div>
   </header>
   {result&&<Outcome084 kind={result} region="mire" enemyId={story.activeEnemy} label={story.combat?.enemy.name??undefined}/>}
   <Goal story={story} pulse={pulse}/>
   {!!story.recoverySeconds&&<p role="status">Рана заживает · {story.recoverySeconds} с на момент проверки.</p>}
   {story.atHut&&(onClose?<button type="button" className="mire-backlink" onClick={close} disabled={busy||resync}>В избу к печи и верстаку</button>:
    <a className="mire-backlink" href="/">{story.status==="locked"?"Вернуться к Бориславу":"В избу к печи и верстаку"}</a>)}
   {story.decisionLabel&&<aside className="mire-epilogue" aria-label="Судьба переправы">
    <img src="/assets/0.3.0/portraits/portrait_elder_borislav.png" alt=""/>
    <div><small>{story.epilogue?"БОРИСЛАВ · ПОСЛЕДСТВИЯ":"ТВОЁ РЕШЕНИЕ"}</small><h2>{story.decisionLabel}</h2>
    {story.epilogue&&<p>{story.epilogue}</p>}</div></aside>}
   {story.trophy&&<section className="mire-trophy inv080 inv080-story-trophy" data-inventory-art={inventoryTheme} data-granted={story.trophy.status==="granted"} aria-label="Сюжетная награда"><img src={trophyArt} alt=""/><div>
    <small>ТРОФЕЙ{story.trophy.status==="granted"?" · ×1":""}</small><h2>{story.trophy.name}</h2><p>{story.status==="complete"?"Область пройдена.":story.status==="pending"?"Награда ждёт получения.":""}</p></div></section>}
   <ChoiceButtons choices={story.choices} busy={blocked} send={send}/>
   <Journal story={story} pulse={pulse}/>
  </div>}
 </main>;
}
