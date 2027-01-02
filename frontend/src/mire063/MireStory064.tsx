import {mireNative714} from "../card405/mireArt714";
import {TerminalBattle714,presentation714} from "../ui/TerminalBattle714";
import {acceptedCardFeedback708,type CardFeedback708} from "../card405/feedback708";
import {signalWisdom266} from "../ui/Wisdom266";
import RoadCard431 from "../card405/RoadCard431";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {BorislavPortrait219} from "../ui/BorislavPortrait219";
import {CampaignBook171,CampaignProgress171,HearthSigil171} from "../ui/Campaign171";
import {DecisionResult163} from "../ui/DecisionResult163";
import {DuoInvite157} from "../coop157/DuoHost157";
import {CoopCompanions156} from "../coop156/CoopInvite";
import {JourneyRemains155Chapter} from "../ui/JourneyRemains155";
import {publishSparks153} from "../sparks153/projection";
import {phase140} from "../combat061/gatekeeper140";
import {Outcome084,OutcomeAward084} from "../ui/Outcome084";
import {BattleReceipt153} from "../sparks153/BattleReceipt153";
import {inventoryTheme} from "../ui/InventoryArt080";
import {JourneyStage,mireLand} from "../ui/Travel081";
import {currentTurnEvents} from "../combat061/heroLayers";
import {useEffect,useRef,useState,type CSSProperties,type ReactNode} from "react";
import {Prep} from "../combat061/Prep";
import {outfit118} from "../combat061/equipment118";
import {live117Eligible,liveEnemyReady119,type LivingCue} from "../combat061/living117";
import {Battle098,BattleSupply098,BattleSupplies098,battlePulse,type BattleAction098} from "../combat061/Battle098";
import {Stage} from "../combat061/Stage";
import {battleRendererWarmPolicy,loadBattleRenderer,prewarmBattleRenderer} from "../combat061/rendererWarmup";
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
import {ArtTrailIcon as TravelIcon,travelVerb,type TrailIconName} from "../ui/TrailIcon095";
import {ChapterDialogue145,ChapterGoal145,ChapterNotes145,ChapterPreparation145} from "./MireChapter145";


const enemyArt=(id?:string):EnemyArtId=>id==="bog_wraith"||id==="mavka"||id==="pilot_leech"||id==="pilot_marsh_hunter"?id:"gatekeeper";
const episodic:Record<string,string>={alarm:"Тревога Борислава",tracks:"Следы на сухом настиле",patrol:"Пропавший дозор",backwater:"Хозяин болотной заводи",order:"Последний приказ смотрителя",sluice:"У мёртвого шлюза"};
const clues:Record<string,string>={clue_starosta_pile_found:"Ремень со сваи",patrol_track:"След дозора",sluice_marks:"Метки шлюза",ferryman_name:"Имя смотрителя",hidden_order:"Оборванная приписка",silt_path:"Тропа под илом"};
const mandatory=["clue_starosta_pile_found","patrol_track","sluice_marks"];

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
const actionOrder=["attack","heavy","guard","dodge","use","retreat"];
const mireIcons:Partial<Record<string,TrailIconName>>={follow:"road",resume:"road",investigate:"hand",inspect_patrol:"eye",read_tracks:"eye",read_marks:"note",examine_order:"note",use_torch:"fire",listen_mavka:"ear",fight:"blade",prepare_boss:"blade",home:"home",cancel:"back",burn:"fire",claim:"hand",report:"note"};
function mireIcon(id:string,label:string){return mireIcons[id]??travelVerb(id,label);}
function ChoiceButtons({choices,busy,send}:{choices:Choice[];busy:boolean;send:(action:string)=>void}){
 return <div className="mire063-actions" aria-label="Следующий ход">{choices.map(c=><button key={c.id} type="button"
  className="mire-step" data-choice={c.id} data-leave={c.id==="home"||c.id==="cancel"||undefined} disabled={busy} onClick={()=>send(c.id)}>
  <span className="mire-step-mark" aria-hidden="true"><TravelIcon name={mireIcon(c.id,c.label)}/></span>
  <span>{c.label}</span><i aria-hidden="true"/>
 </button>)}</div>;
}
function Goal({story,pulse,hideNote=false,compact702=false}:{story:Mire;pulse?:StoryPulse;hideNote?:boolean;compact702?:boolean}){
 return <section className="mire-goal" aria-label="Текущая цель" data-compact702={compact702||undefined} data-fresh={pulse?.goal||undefined}>
  {story.campaign171?<HearthSigil171 className="campaign171-native-sigil"/>:<img src="/assets/042/tracks.webp" alt="" decoding="async"/>}
  <div><small>{story.campaign171?"ПОСЛЕДНИЙ ОЧАГ · ГЛАВА "+story.campaign171.chapter.number:"СЕЙЧАС"}</small><h2>{story.objective}</h2>{!hideNote&&story.note&&story.note!==story.epilogue&&(compact702?<details><summary>Сведения о пути</summary><p>{story.note}</p></details>:<p role="status">{story.note}</p>)}
   {story.campaign171&&<>{!compact702&&<CampaignProgress171 campaign={story.campaign171}/>}<details className="campaign171-native-book"><summary>Книга «Последний очаг»</summary><div className="campaign171-story-pocket"><CampaignBook171 campaign={story.campaign171}/></div></details></>}</div>
 </section>;
}
function Combat({story,battle,blocked,send,command,pending,reaction,pulse,livingCue,finishing,onSync,syncing,error}:{story:Mire;battle:Battle;blocked:boolean;send:(action:string,opts?:CommandOptions)=>void;command?:ActionId;pending?:ActionId;reaction?:TurnEvent;pulse?:StoryPulse;livingCue?:LivingCue;finishing?:"victory"|"defeat";onSync:()=>void;syncing:boolean;error?:string}){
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
 const controls:BattleAction098[]=battle.actions.map(action=>{
  const id=action.id as string;
  const art=id==="attack"||id==="heavy"?battle.loadout?.weapon?.code:id==="guard"?battle.loadout?.armor?.find(i=>i.code==="bark_buckler")?.code:id==="use"?supplies[0]?.code:undefined;
  return {...action,id,art,enabled:id==="use"?supplies.length>0&&action.enabled!==false:action.enabled};
 });
 if(!controls.some(a=>a.id==="use"))controls.push({id:"use",label:"Припасы",enabled:supplies.length>0,art:supplies[0]?.code,reason:!supplies.length?"Нет взятых припасов":undefined});
 controls.sort((a,b)=>(actionOrder.includes(a.id)?actionOrder.indexOf(a.id):actionOrder.length)-(actionOrder.includes(b.id)?actionOrder.indexOf(b.id):actionOrder.length));
 const signal=battlePulse(reaction);
 const identity=heroIdentity(battle);
 return <Battle098 backdrop={<Stage fullScene enemy={art} pose={artPose} bossPhase={story.bossPhase?.number} enemyIntent={battle.enemy.intent.id} warning={battle.enemy.intent.id==="heavy"} revision={battle.revision}
    hero={identity} heroKit={battle.heroKit186} death={story.lifeOutcome153?.severity==="death"} livingHero={live117Eligible(identity,battle)} livingLook={outfit118(identity,battle)} livingCue={livingCue} result={finishing} heroPose={heroPose(battle.status,command,pending,reaction)} active={battle.status==="active"}
    heroAction={command} onVisualReady={startMusic} reactionId={reaction?.id} heroDamaged={reaction?.type==="damage"&&reaction.target==="player"} heroHealed={reaction?.type==="heal"&&reaction.target==="player"}/>}
  region="Гнилая Топь" round={battle.round} player={battle.player} wornGear={battle.loadout?.armor} enemy={{...battle.enemy,intent:{...battle.enemy.intent,tip:battle.enemy.tacticHint}}}
  phase={story.bossPhase?`Фаза ${story.bossPhase.number} · ${story.bossPhase.label}`:undefined} opening={battle.enemy.opening}
  effects={battle.player.effects} pulses={signal?[signal]:undefined} condition={battle.player.condition?.weapon}
  magicNotice={battle.magicReceipt201?.text} magicVisual={livingCue&&battle.magicReceipt201?{key:livingCue.key,code:battle.magicReceipt201.code}:undefined} feedback={pulse?.kind==="phase"?pulse.title:battle.lastEvent??story.note} traitNotice={battle.trait169_notice} details={story.knowledge&&<p>{story.knowledge}</p>}
  actions={controls} locked={blocked} working={!!pending} hook="data-action" onSync={onSync} syncing={syncing} error={error&&<p role="alert">{error}</p>}
  drawerOpen={pouch} onAction={id=>id==="use"?open(v=>!v):send(id)}
  drawer={pouch&&<BattleSupplies098>{supplies.map(item=><BattleSupply098 key={item.id} code={item.code} name={item.name} count={item.selected}
   reason={item.reason} disabled={blocked||!item.enabled} onClick={()=>send("use",{itemId:item.id})}/>)}</BattleSupplies098>}/>;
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
  {story.chapter145&&<ChapterNotes145 chapter={story.chapter145} completed={story.status==="complete"}/>}
  <h2>{story.chapter145?"Все свидетельства":"Улики"}</h2>
  {story.discovery&&<p className="mire-knowledge" data-story-discovery-122>{story.discovery}</p>}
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
export default function MireStory064({transport,viewerId,onClose,canCloseWhileLoading=false,heroPreset,voices}:{
 transport:StoryTransport;viewerId?:string;onClose?:()=>void;canCloseWhileLoading?:boolean;heroPreset?:string;voices?:(revision:number)=>ReactNode;
}){
 const close=()=>onClose?.();
 const [story,show]=useState<Mire>(),[picked,pick]=useState<string[]>([]),[busy,wait]=useState(false);
 const [error,fail]=useState(""),[resync,requireSync]=useState(false),[attempt,animate]=useState<ActionId>(),[pending,pend]=useState<ActionId>();
 const [events,queue]=useState<TurnEvent[]>([]);
 const [livingCue,setLivingCue]=useState<LivingCue>();
 const [finishCue,setFinishCue]=useState<number>();
 const [cardFeedback,setCardFeedback]=useState<CardFeedback708>();
 const [dismissedTerminal,dismissTerminal]=useState<number>();
 useEffect(()=>{if(finishCue===undefined)return;const t=window.setTimeout(()=>setFinishCue(undefined),story?.combat?.enemy.id==="gatekeeper"?1750:["mavka","pilot_leech"].includes(story?.combat?.enemy.id??"")?1360:1200);return()=>window.clearTimeout(t);},[finishCue,story?.combat?.enemy.id]);
 const [pulse,setPulse]=useState<StoryPulse>();
 const current=useRef<Mire>(),running=useRef<AbortController>(),live=useRef(true);
 const root=useRef<HTMLElement>(null);
 const reaction=events[0];
 const [syncing,setSyncing]=useState(false);
 async function refresh(action?:string,opts:CommandOptions={}){
  if(!live.current||running.current||action&&resync)return;
  const controller=new AbortController();running.current=controller;
  const timer=window.setTimeout(()=>controller.abort(),12000);
  wait(true);setSyncing(!action);fail("");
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
   if(action&&last?.status==="combat"&&!last.cardMire714&&next.commandApplied===true&&next.revision===last.revision+1){
    if(action==="incantation")action=(next.combat as {magicReceipt201?:{nativeAction?:string}}|undefined)?.magicReceipt201?.nativeAction??action;
    const turn=currentTurnEvents(next.combat);
    queue(turn.filter(event=>["damage","heal","block","dodge","opening","poison"].includes(event.type)).slice(0,3));
    animate(action as ActionId);
    setLivingCue({key:"mire:"+next.revision,action,events:turn,intent:last.combat?.enemy.intent.id,gatePhase:phase140(last.bossPhase?.number)});
    if(next.combat&&["victory","defeat"].includes(next.combat.status)&&(liveEnemyReady119(next.combat.enemy.id)||!!next.combat.heroKit186))setFinishCue(next.revision);
   }else{queue([]);animate(undefined);setLivingCue(undefined);setFinishCue(undefined);}
   if(next.status!=="prepare"||last?.status!=="prepare"||next.activeEnemy!==last.activeEnemy)pick([]);
   if(action&&last&&next.commandApplied===true&&next.revision===last.revision+1){
    const changed=storyPulse(last,next);
    if(changed)setPulse(changed);
   }else if(!last||next.revision!==last.revision)setPulse(undefined);
   // Only the accepted action may animate, never GET/reconnect.
   if(action&&last?.cardMire714&&mireNative714(last.cardMire714.version)&&next.commandApplied===true&&next.revision===last.revision+1){
    const play=/^card_mire_(?:play|cast)_([a-x])$/.exec(action);
    const mapped=play?"card431:play:"+(play[1].charCodeAt(0)-97):action==="card_mire_end"?"card431:end":"";
    if(/^card_mire_cast_[a-x]$/.test(action))signalWisdom266("card_mire_magic714:"+next.revision);
    setCardFeedback(mapped?acceptedCardFeedback708({revision:last.revision,edge:{card431:last.cardMire714}},{revision:next.revision,edge:{card431:next.cardMire714,battleOutcome153:next.cardMireTerminal714,enemy:next.combat?.enemy.hp}},mapped):undefined);
   }else setCardFeedback(undefined);
   if(next.cardMire714&&!last?.cardMire714&&mireNative714(next.cardMire714.version))signalWisdom266("card_mire714:"+next.revision);
   publishSparks153(next.sparks153,next);
   current.current=next;show(next);requireSync(false);
  }catch(cause){
   if(!live.current||running.current!==controller)return;
   requireSync(true);
   fail(cause instanceof Error&&cause.name!=="AbortError"&&cause.name!=="TypeError"?cause.message:"Ответ не получен. Сверь запись с сервером; ход повторять не нужно.");
  }finally{
   window.clearTimeout(timer);
   if(running.current===controller){
    running.current=undefined;
    if(live.current){wait(false);setSyncing(false);pend(undefined);}
   }
  }
 }
 useEffect(()=>{
  live.current=true;
  void refresh();
  const online=()=>{if(isForeground136()&&navigator.onLine)void refresh();};
  const dispose=subscribeForeground136(online);
  window.addEventListener("online",online);
  window.addEventListener("shron:duo157-finish",online);
  return ()=>{live.current=false;running.current?.abort();running.current=undefined;window.removeEventListener("online",online);window.removeEventListener("shron:duo157-finish",online);dispose();};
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
 const syncBattle=()=>{
  // Cancel only the local transport, never re-send the command. The server
  // revision and row lock remain authoritative; ignore any late response.
  running.current?.abort();running.current=undefined;pend(undefined);
  requireSync(true);void refresh();
 };
 const blocked=busy||resync;
 const send=(action:string,options?:CommandOptions)=>void refresh(action,options);
 const finishing=finishCue!==undefined&&story?.revision===finishCue&&(story.combat?.status==="victory"||story.combat?.status==="defeat")?story.combat.status:undefined;
 const combat=(story?.status==="combat"||finishing)&&story?.combat,prepare=story?.status==="prepare"&&story.combat;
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
 const remains=story?.remains155;
 const back=story?.choices.find(choice=>choice.id==="home"||choice.id==="cancel");
 const terminalReceipt=story?.cardMireTerminal714,terminalPresentation=presentation714(terminalReceipt);
 const terminalPrimary=story?.choices.find(c=>c.id==="proceed")??story?.choices.find(c=>c.id==="home");
 const terminalSecondary=terminalPrimary?.id!=="home"?story?.choices.find(c=>c.id==="home"):undefined;
 const terminalSeenKey=story?.viewerId&&terminalPresentation?"shron:mire714-seen:"+story.viewerId:undefined;
 let terminalSeen=false;
 try{terminalSeen=!!terminalSeenKey&&sessionStorage.getItem(terminalSeenKey)===String(terminalPresentation?.revision)}catch{/* storage may be disabled */}
 const terminal=story&&terminalReceipt&&terminalPresentation&&terminalPrimary&&terminalPresentation.revision===story.revision&&!terminalSeen&&dismissedTerminal!==story.revision&&
   <TerminalBattle714 key={story.revision} receipt={terminalReceipt} p={terminalPresentation} life={story.lifeOutcome153} busy={blocked}
    close={()=>{dismissTerminal(story.revision);try{if(terminalSeenKey)sessionStorage.setItem(terminalSeenKey,String(story.revision))}catch{/* optional viewing preference only */}}} primary={()=>send(terminalPrimary.id)} primaryLabel={terminalPrimary.label}
    secondary={terminalSecondary?()=>send(terminalSecondary.id):undefined} secondaryLabel={terminalSecondary?.label}
    extra={<>{story.note&&<p className="out714-note">{story.note}</p>}{(error||resync)&&<p role="alert">{error}<button type="button" onClick={syncBattle}>Сверить с сервером</button></p>}</>}/>;
 if(story&&routeJournal)return <main ref={root} className="combat-shell mire-shell story-travel094" data-art095="trail" data-chapter094="trail" data-view="prep" aria-label="Хозяин мёртвой гати" data-status={story.status} data-revision={story.revision} data-travel081-mode="story">
  <JourneyStage land={landscape??"swamp-path"} scene="rotting_marsh" preset={heroPreset} move={busy} kit={story?.travelKit182} hp={story?.vitals?.hp} revision={story?.revision} walkKey={JSON.stringify([story?.episode,story?.visited])}/>
  {terminal}
  <StoryScene095 key={story.episode+":"+story.status} campaign={story.campaign171} region="Гнилая Топь" title={story.status==="return"?"Путь домой":title} description={story.status==="return"?story.objective:story.episodeData?.text}
   note={!story.decisionResult163&&!result&&story.note&&story.note!==story.epilogue?story.note:undefined} vitals={story.vitals}
   remains={remains&&<JourneyRemains155Chapter terrain="swamp" data={remains} revision={story.revision} busy={blocked} send={send}/>}
   outcome={<>{result&&(result==="home"?<Outcome084 compact kind="home" note={story.note}/>:
    <BattleReceipt153 compact region="mire" receipt={{kind:result,enemyId:story.activeEnemy}} battle={story.combat}
     life={story.lifeOutcome153} note={story.note} objective={story.objective} adviceKey={"mire:"+story.revision} adviceVitals={story.combat?.player??story.vitals}/>)}
    {story.decisionResult163&&<DecisionResult163 result={story.decisionResult163} hideRepeatedTitle702={story.decisionResult163.title===title}/>}
    {story.trait169_notice&&!story.decisionResult163?.text.includes(story.trait169_notice)&&!story.note?.includes(story.trait169_notice)&&<p className="trait169-proc" role="status">{story.trait169_notice}</p>}</>}
   scene={isDiscovery?<img className="mire-discovery095" src={enemyFrame("gatekeeper","idle").url} alt="Гатейник в полный рост" width={512} height={512} decoding="async"/>:undefined}
   pressure={<>{pulse&&<StorySignal pulse={pulse}/>}{(error||resync)&&<div className="story095-sync"><span role="alert">{error}</span> <button type="button" onClick={()=>void refresh()} disabled={busy}>Сверить с сервером</button></div>}</>}
   conversation={story.chapter145?.dialogue&&<ChapterDialogue145 chapter={story.chapter145} busy={blocked} send={send}/>}
   actions={<ChoiceButtons choices={story.choices.filter(choice=>choice.id!==back?.id)} busy={blocked} send={send}/>}
   exit={back&&<button type="button" className="story095-medal story095-exit" data-choice={back.id} aria-label={back.label} title={back.label} disabled={blocked} onClick={()=>send(back.id)}><TravelIcon name="home"/></button>}
   pockets={[
    {id:"map",label:"Тропа старой гати",content:<><MireRoute story={story}/><p>{story.objective}</p><CoopCompanions156 regionId="swamp_gate"/>
     {story.chapter145&&<ChapterGoal145 chapter={story.chapter145}/>}
     {story.visited.length>0&&<ol>{(story.episodes??story.visited.map(id=>({id,title:episodic[id]??"Запись у гати"}))).map(episode=><li key={episode.id}>{episode.title}</li>)}</ol>}</>},
    {id:"read",label:"Путевые сведения",content:<><p><b>Цель:</b> {story.objective}</p>{voices?.(story.revision)}{story.chapter145&&<ChapterGoal145 chapter={story.chapter145}/>}</>},
    {id:"clues",label:"Журнал расследования",content:<Journal story={story} pulse={pulse} openBook/>},
   ]}/>
 </main>;
 return <main ref={root} className="combat-shell mire-shell story-travel094" data-chapter094={chapter} data-view={combat?"battle":"prep"} aria-label="Хозяин мёртвой гати" data-status={story?.status} data-revision={story?.revision} data-travel081-mode={landscape?"story":undefined}>
  {terminal}
  {landscape&&<JourneyStage land={landscape} scene="rotting_marsh" preset={heroPreset} move={busy} kit={story?.travelKit182} hp={story?.vitals?.hp} revision={story?.revision} walkKey={JSON.stringify([story?.episode,story?.visited])}/>}
  <header className="combat-mast"><span>СХРОН · СТАРАЯ ГАТЬ</span><span>{combat?`Раунд ${combat.round}`:story?.atHut?"В избе":"Гнилая Топь"}</span></header>
  {pulse&&!combat&&<StorySignal pulse={pulse}/>}
  {!combat&&(error||resync)&&<div className="mire-sync"><p role="alert">{error}</p><button type="button" onClick={()=>void refresh()} disabled={busy}>Сверить с сервером</button></div>}
  {!story&&canCloseWhileLoading&&onClose&&<button type="button" className="mire-backlink" onClick={close}>Назад в избу</button>}
  {!story&&!error&&<p className="mire-loading" role="status"><img src="/assets/055/crest.png" alt=""/>Сверяем записи у гати…</p>}
  {story?.status==="combat"&&story.cardMire714?<RoadCard431 v={story.cardMire714} revision={story.revision} busy={blocked} notice={error||story.note} sync={syncBattle} feedback={cardFeedback} send={action=>{
    if(action==="card431:end")send("card_mire_end");
    else if(action==="card431:retreat")send("card_mire_retreat");
    else if(/^card_mire_cast_[a-x]$/.test(action)&&story.cardMire714&&mireNative714(story.cardMire714.version)&&story.cardMire714.hand.some(c=>c.castAction===action&&c.enabled&&c.sourceRole==="magic"))send(action);
    else if(/^card431:play:(?:[0-9]|1[0-9]|2[0-3])$/.test(action))send("card_mire_play_"+"abcdefghijklmnopqrstuvwx"[Number(action.split(":")[2])]);
  }}/> : story&&combat?<Combat story={story} battle={combat} blocked={blocked||!!finishing} livingCue={livingCue} finishing={finishing} send={send} command={attempt} pending={pending} reaction={reaction} pulse={pulse} onSync={syncBattle} syncing={syncing} error={error}/> :
  story&&prepare?<div className="mire-preparing" data-story702-preparing><Prep battle={prepare} busy={blocked} profile="pressure" chooseProfile={()=>{}} picked={picked}
    choose={(id,n)=>pick(values=>{
     const idx=values.lastIndexOf(id);
     if(n<0)return idx<0?values:values.filter((_,i)=>i!==idx);
     const supply=prepare.supplies?.find(item=>item.id===id);
     return supply?.enabled&&values.length<3&&values.filter(x=>x===id).length<supply.quantity?[...values,id]:values;
    })} start={()=>send("fight",{itemIds:picked})}
    story={{warnings:story.gearWarnings,enemyName:prepare.enemy.name,portrait:enemyFrame(art,"warning").url,
      note:story.knowledge??prepare.enemy.tacticHint,startLabel:fight?.label??"Начать бой",canStart:!!fight}}/>
    {!!fight&&["backwater","sluice"].includes(story.episode??"")&&<DuoInvite157 disabled={blocked}/>}
    {!!story.chapter145?.prepared?.length&&<ChapterPreparation145 notes={story.chapter145.prepared}/>}
    <ChoiceButtons choices={story.choices.filter(c=>c.id!=="fight")} busy={blocked} send={send}/>
    <Goal story={story} pulse={pulse} compact702 hideNote={!!story.decisionResult163}/>
    {story.decisionResult163&&<DecisionResult163 result={story.decisionResult163} compact702/>}
    {story.trait169_notice&&!story.decisionResult163?.text.includes(story.trait169_notice)&&!story.note?.includes(story.trait169_notice)&&<p className="trait169-proc" role="status">{story.trait169_notice}</p>}
    {voices?.(story.revision)}
   {remains&&<JourneyRemains155Chapter terrain="swamp" data={remains} revision={story.revision} busy={blocked} send={send} inline/>}
   </div>:
  story&&<div className="mire-book">
   <header key={story.episode+":"+story.status} className="mire-cover" style={{"--mire-cover":`url("${cover}")`} as CSSProperties}>
    {isDiscovery&&<img data-full-boss src={enemyFrame("gatekeeper","idle").url} alt="Гатейник в полный рост"/>}
    {story.activeEnemy&&["aftermath","decision"].includes(story.status)&&<img src={enemyFrame(art,"defeated").url} alt=""/>}
    <div><small>ГНИЛАЯ ТОПЬ</small><h1>{story.status==="decision"?"После победы":story.status==="aftermath"?"Противник повержен":story.status==="complete"?"Гать пройдена":title}</h1>
     {story.episodeData?.text&&!["locked","report","pending","complete","decision","aftermath","return"].includes(story.status)&&<p>{story.episodeData.text}</p>}</div>
   </header>
   {result&&(result==="home"?<Outcome084 kind="home" note={story.note}/>:
    <BattleReceipt153 region="mire" receipt={{kind:result,enemyId:story.activeEnemy}} battle={story.combat}
     life={story.lifeOutcome153} note={story.note} objective={story.objective} adviceKey={"mire:"+story.revision} adviceVitals={story.combat?.player??story.vitals}/>)}
   {story.decisionResult163&&<DecisionResult163 result={story.decisionResult163}/>}
    {story.trait169_notice&&!story.decisionResult163?.text.includes(story.trait169_notice)&&!story.note?.includes(story.trait169_notice)&&<p className="trait169-proc" role="status">{story.trait169_notice}</p>}
   <Goal story={story} pulse={pulse} hideNote={!!result||!!story.decisionResult163}/>
   {remains&&<JourneyRemains155Chapter terrain="swamp" data={remains} revision={story.revision} busy={blocked} send={send} inline/>}
   {!!story.recoverySeconds&&<p role="status">Рана заживает · {story.recoverySeconds} с на момент проверки.</p>}
   {story.atHut&&(onClose?<button type="button" className="mire-backlink" onClick={close} disabled={busy||resync}>В избу к печи и верстаку</button>:
    <a className="mire-backlink" href="/">{story.status==="locked"?"Вернуться к Бориславу":"В избу к печи и верстаку"}</a>)}
   {story.decisionLabel&&<aside className="mire-epilogue" aria-label="Судьба переправы">
    {story.epilogue&&<BorislavPortrait219 emotion="tired"/>}
    <div><small>{story.epilogue?"БОРИСЛАВ · ПОСЛЕДСТВИЯ":"ТВОЁ РЕШЕНИЕ"}</small><h2>{story.decisionLabel}</h2>
    {story.epilogue&&<p>{story.epilogue}</p>}</div></aside>}
   {story.trophy&&<OutcomeAward084 className="mire-trophy" theme={inventoryTheme} name={story.trophy.name}
    art={<img src={trophyArt} alt="" decoding="async"/>} granted={story.trophy.status==="granted"}>
    {story.status==="complete"?<p>Область пройдена.</p>:story.status==="pending"?<p>Награда ждёт получения.</p>:null}
   </OutcomeAward084>}
   {story.chapter145&&story.status!=="complete"&&<><ChapterGoal145 chapter={story.chapter145}/><ChapterDialogue145 chapter={story.chapter145} busy={blocked} send={send}/></>}
   <ChoiceButtons choices={story.choices} busy={blocked} send={send}/>
   {voices?.(story.revision)}
   <Journal story={story} pulse={pulse}/>
  </div>}
 </main>;
}
