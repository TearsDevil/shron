import {wardrobeKit179e} from "../ui/wardrobe179e";
/** A signed client of the native story. The existing battle component draws
 * only the confirmed Ridge combat state, not a local simulator. */
import {useEffect,useLayoutEffect,useRef,useState,useCallback,lazy,Suspense} from "react";
import {request} from "../api/client";
import {contentAsset147} from "../art/contentAssets147";
import {useGameStore} from "../store/useGameStore";
import {isForeground136,subscribeForeground136,useForeground136} from "../lifecycle/foreground136";
import {publishSparks153} from "../sparks153/projection";
import {BattleReceipt153} from "../sparks153/BattleReceipt153";
import {JourneyRemains155Chapter} from "../ui/JourneyRemains155";
import {EvidenceBadge175,RelicRecord175} from "../ui/Campaign171";
import {StoryScene095} from "../ui/StoryScene095";
import {BorislavPortrait219} from "../ui/BorislavPortrait219";
import {ArtTrailIcon} from "../ui/TrailIcon095";
import {DuoInvite157} from "../coop157/DuoHost157";
import {useCoop157,isCoopOpen157} from "../coop157/session";
import {useLightCombat138} from "../combat061/combatBudget138";
import {leshyCue179,leshyArt179,type LeshyCue179} from "../combat061/leshy179";
import {GearWarning160} from "../ui/GearWarning160";
import {openGearPrep160} from "../ui/gearPrepIntent160";
import {DecisionResult163} from "../ui/DecisionResult163";
import {AdventureArt165} from "../ui/AdventureArt165";
import {Battle098,ridgePulses098,type Pulse098} from "../combat061/Battle098";
import {RidgeHero126} from "../combat061/RidgeHero126";
import {RidgeBattleHero186} from "../combat061/RidgeBattleHero186";
import {confirmedRidgeCue186,synchronizeRidgeFoe186} from "../combat061/ridgeHeroLayout186";
import {HeroRig179d,rigModel179d,warmHero179d,type Hero179dCue,type Hero179dKit} from "../combat061/hero179d";
import {HeroBody179,canonicalHero179,useHeroBodies179} from "../combat061/HeroBody179";
import {leaseLeshyPages179} from "../combat061/leshyPages179";
import {leshyComposition179} from "../combat061/leshyComposition179";
import {outfit118} from "../combat061/equipment118";
import type {HeroIdentity} from "../combat061/heroArt063";
import {RidgeTerrain} from "../ridge067/RidgeArt";
import {borderVictoryHold134,isRidgeLive134,ridgeCue134} from "../ridge067/border134";
import {ridgeAtlasReady134} from "../ridge067/WolfActor133";
import type {WolfCue133} from "../ridge067/wolf133";
import {scene} from "../audio/mixer";
import type {Grave173,GraveBattle173} from "./api";
import "../ridge067/ridge.css";
import "../combat061/combat.css";
import "./grave173.css";
import {runeArt193} from "./runeArt193";

const LeshyActor179=lazy(()=>import("../combat061/LeshyActor179"));

const memoryRooms={
 izba:{name:"Изба",art:"/assets/052/day.jpg"},
 cellar_1:{name:"Сырая клеть",art:"/assets/056/vault.jpg"},
 butchery_2:{name:"Мясницкий погреб",art:"/assets/041/cellar.webp"},
 smeltery_3:{name:"Старая плавильня",art:"/assets/174-smeltery/bg.webp"},
 herbalist_4:{name:"Знахарский чулан",art:"/assets/176-herbalist/bg.webp"},
 field:{name:"Каменная межа",art:"/assets/042/bg_night_thicket.webp"}
} as const;

type Props={token:string;onClose:()=>void;forced:boolean;heroPreset?:string;chapter?:"graveyard"|"memory"|"starosta"|"shrine"|"leshy"|"rune"};

// A saved exact neutral/reference appearance is not an animated fitted
// wardrobe. The existing detailed equipment panel remains authoritative.
function LeshyFallback179({identity,name,down,rooted,kit,heroCue,light}:{identity:HeroIdentity;name:string;down:boolean;rooted:boolean;kit?:Hero179dKit;heroCue?:Hero179dCue;light:boolean}){
 const host=useRef<HTMLDivElement>(null),[size,setSize]=useState({w:0,h:0});
 const bodies=useHeroBodies179(true),preset=canonicalHero179(identity.model,identity.preset);
 useLayoutEffect(()=>{
  const el=host.current;if(!el)return;
  const measure=()=>setSize(old=>old.w===el.clientWidth&&old.h===el.clientHeight?old:{w:el.clientWidth,h:el.clientHeight});
  measure();if(typeof ResizeObserver==="undefined")return;
  const observer=new ResizeObserver(measure);observer.observe(el);return()=>observer.disconnect();
 },[]);
 const layout=leshyComposition179(size.w,size.h);
 return <div ref={host} className="leshy179-solo-body" data-leshy-hero-height={layout.heroHeight.toFixed(2)} data-leshy-floor={layout.floor.toFixed(2)}>
  {size.w>0&&size.h>0&&(()=>{
   const fallback=<HeroBody179 model={identity.model} preset={identity.preset} name={name} spec={preset?bodies?.[preset]:undefined}
     left={layout.heroXs[0]} ground={layout.floor} height={layout.heroHeight} down={down} rooted={rooted}/>;
   return leshyArt179&&rigModel179d(identity.model,identity.preset)?<HeroRig179d model={identity.model} preset={identity.preset} name={name}
      kit={kit??{}} left={layout.heroXs[0]} ground={layout.floor} height={layout.heroHeight} cue={heroCue} light={light} facing={layout.heroFacings[0]} target={layout.heroTargets[0]} fallback={fallback}/>:fallback;
   })()}
 </div>;
}

export default function GraveyardEntry173({token,onClose,forced,heroPreset,chapter="graveyard"}:Props){
 const memory=chapter==="memory";
 const starosta=chapter==="starosta";
 const shrine=chapter==="shrine";
 const leshy=chapter==="leshy";
 const rune=chapter==="rune";
 const shrineArea=shrine||leshy;
 const inquiry=memory||starosta||shrineArea||rune;
 const endpoint=rune?"/v193/rune":leshy?"/v179/leshy":shrine?"/v178/shrine":starosta?"/v177/starosta":memory?"/v175/memory":"/v173/graveyard";
 const chapterTitle=rune?"Ключ без замка":leshy?"Леший-Костолом":shrine?"Капище забытых имён":starosta?"Тот, кто запер двери":memory?"Чужая память":"Железо погоста";
 const field=rune?"Разлом под корнями":shrineArea?"Капище":starosta?"Каменная межа · старый тракт":inquiry?memoryRooms.field.name:"Заброшенный погост";
 const background=rune?"/assets/042/bg_night_thicket.webp":shrineArea?"/assets/042/bg_ancient_sanctum.webp":inquiry?memoryRooms.field.art:"/assets/042/bg_burnt_graveyard.webp";
 const areaArt=rune?"/assets/0510/rift.jpg":shrineArea?"/assets/0510/idol.jpg":inquiry?"/assets/102-private/map/04_stone_boundary.webp":"/assets/102-private/map/02_abandoned_graveyard.webp";
 const chapterKey=rune?"rune193":leshy?"leshy179":shrine?"shrine178":starosta?"starosta177":memory?"memory175":"grave173";
 const [state,set]=useState<Grave173>(),[busy,wait]=useState(false),[error,setError]=useState("");
 const coopBusy=useCoop157(s=>isCoopOpen157(s.session)||s.visible);
 const modal=useGameStore(s=>s.activeModal);
 const viewer=useGameStore(s=>s.snapshot?.me);
 const lock=useRef(false),revision=useRef(-1),work=useRef<AbortController>();
 const [cue,setCue]=useState<WolfCue133>();
 const [leshyCue,setLeshyCue]=useState<LeshyCue179>();
 const [leshyPainted,markLeshyPainted]=useState(false);
 const [artFallback,setArtFallback]=useState(false);
 const [artAttempt,setArtAttempt]=useState(0);
 const [bossAnimated,markBossAnimated]=useState(false);
 const foreground=useForeground136();
 const [impactRevision,setImpactRevision]=useState(-1);
 const [heroCue,setHeroCue]=useState<Hero179dCue>();
 const pendingHeroImpact=useRef<Hero179dCue>();
 const onLeshyImpact=useCallback((rev:number)=>{
  setImpactRevision(rev);
  if(pendingHeroImpact.current?.revision===rev){setHeroCue(pendingHeroImpact.current);pendingHeroImpact.current=undefined;}
 },[]);
 const light=useLightCombat138();
 const [move,setMove]=useState<{revision:number;action:string;pulses:Pulse098[]}>();
 const [final,setFinal]=useState<{revision:number;battle:GraveBattle173;result:"victory"|"defeat"}>();
 const alive=useRef(true);
 const install=(next:Grave173)=>{
  if(next.revision<revision.current)return;
  revision.current=next.revision;publishSparks153(next.sparks153,next);set(next);
 };
 const refresh=useCallback(async()=>{
  if(lock.current||!isForeground136())return;
  work.current?.abort();
  const controller=work.current=new AbortController();
  const timeout=window.setTimeout(()=>controller.abort(),12000);
  try{
   const next=await request<Grave173>(endpoint,token,undefined,controller.signal);
   if(alive.current&&!controller.signal.aborted&&!lock.current){install(next);setMove(undefined);setCue(undefined);setLeshyCue(undefined);setHeroCue(undefined);pendingHeroImpact.current=undefined;setFinal(undefined);setError("");}
  }catch(e){if(alive.current&&work.current===controller&&!lock.current&&isForeground136())setError(e instanceof Error?e.message:"Не удалось сверить путь.");}
  finally{clearTimeout(timeout);if(work.current===controller)work.current=undefined;}
 },[token,endpoint]);
 useEffect(()=>{
  alive.current=true;void refresh();
  const resume=()=>{if(isForeground136())void refresh();else {pendingHeroImpact.current=undefined;setHeroCue(undefined);if(!lock.current)work.current?.abort();}};
  const dispose=subscribeForeground136(resume);window.addEventListener("online",resume);if(leshy)window.addEventListener("shron:duo157-finish",resume);
  return()=>{alive.current=false;work.current?.abort();work.current=undefined;dispose();window.removeEventListener("online",resume);if(leshy)window.removeEventListener("shron:duo157-finish",resume);};
 },[refresh,leshy]);
 const lastModal=useRef(modal);
 useEffect(()=>{
  if(lastModal.current!=="NONE"&&modal==="NONE"&&!state?.away)void refresh();
  lastModal.current=modal;
 },[modal,state?.away,refresh]);
 useEffect(()=>{
  if(!final)return;
  const timer=window.setTimeout(()=>setFinal(undefined),leshy&&leshyArt179?2800:borderVictoryHold134);
  return()=>clearTimeout(timer);
 },[final,leshy]);
 const fighting=!!state?.battle||!!final;
 // The challenge is the only anticipatory phase. Neither the boss pages nor
 // the selected hero rig are fetched while browsing the map or clues.
 const inChallenge=leshy&&state?.step==="challenge"&&!coopBusy;
 const warmWanted=leshyArt179&&(inChallenge||leshy&&fighting)&&foreground&&!coopBusy;
 const warmModel=viewer?.gender==="FEMALE"?"female":viewer?.gender==="MALE"?"male":undefined;
 const warmPreset=viewer?.appearance?.preset;
 const warmWeapon=viewer?.inventory.find(i=>i.equipped_slot==="MAIN_HAND"&&i.quantity>0);
 const warmShield=viewer?.inventory.find(i=>i.equipped_slot==="OFF_HAND"&&i.quantity>0);
 // Use the same exact, non-mutating slot resolver as the wardrobe.
 // This is a preload hint only; the native battle renderKit remains authoritative.
 const warmArmor=wardrobeKit179e(viewer?.inventory??[]).armor??[];
 const warmArmorKey=warmArmor.map(p=>p.code+":"+p.slot+":"+p.name+":"+(Number(p.condition)>0)).join("|");
 // Unlike a speculative inventory hint, accessory preloading receives the
 // same narrow authoritative equipped-row projection as the battle.
 const warmAccessories=state?.battle?.renderKit?.visualAccessories??state?.visualAccessories??[];
 const warmAccessoryKey=warmAccessories.map(p=>p.code+":"+p.slot+":"+p.name+":"+(p.condition>0)).join("|");
 useEffect(()=>{
  if(!warmWanted)return;
  // Start the import and verified atlas decode on challenge arrival. Both
  // leases transfer naturally to the mounted actor by reference counting.
  void import("../combat061/LeshyActor179").catch(()=>{});
  const foe=leaseLeshyPages179(light);
  void foe.ready.catch(()=>{});
  const hero=warmHero179d(warmModel,warmPreset,{
   weapon:warmWeapon?{code:warmWeapon.template_code,condition:warmWeapon.durability}:null,
   shield:warmShield?{code:warmShield.template_code,condition:warmShield.durability}:null,
   armor:warmArmor,
   visualAccessories:warmAccessories
  });
  void hero?.ready.catch(()=>{});
  return()=>{foe.release();hero?.release();};
 },[warmWanted,light,artAttempt,warmModel,warmPreset,warmWeapon?.template_code,warmShield?.template_code,!!warmWeapon?.durability,!!warmShield?.durability,warmArmorKey,warmAccessoryKey]);
 useEffect(()=>{
  if(!leshy||!fighting){setArtFallback(false);return;}
  if(leshyPainted||artFallback)return;
  // Bounded waiting only for the first visual frame. A slow/offline/broken
  // asset is not permitted to strand a signed battle or block retreat.
  const timeout=window.setTimeout(()=>setArtFallback(true),4500);
  return()=>window.clearTimeout(timeout);
 },[leshy,fighting,leshyPainted,artFallback]);
 const artLoading=leshy&&leshyArt179&&fighting&&!leshyPainted&&!artFallback;
 const artText=leshy&&leshyArt179&&fighting&&!leshyPainted&&artFallback;
 const retryArt=()=>{setArtFallback(false);setArtAttempt(n=>n+1);};
 const outside=!!state?.away;
 const location=inquiry&&state?.location&&Object.hasOwn(memoryRooms,state.location)?state.location:undefined;
 const current=inquiry&&state?.currentRoom&&Object.hasOwn(memoryRooms,state.currentRoom)?state.currentRoom as keyof typeof memoryRooms:undefined;
 const mismatch=inquiry&&state&&!outside&&location&&location!=="field"&&current&&current!==location;
 const here=inquiry?(outside?(shrineArea?{name:field,art:background}:memoryRooms.field):memoryRooms[current??location??"izba"]):undefined;
 const runeArt=state&&rune?runeArt193(state):undefined;
 const shrineArt=shrineArea&&outside&&typeof state?.art==="string"&&/^\/assets\/[\w./-]+\.(?:webp|jpg|jpeg|png)$/i.test(state.art)&&!state.art.includes("..")?state.art:undefined;
 const sceneProp=inquiry&&!mismatch&&location==="cellar_1"?(starosta?{src:"/assets/0.3.0/objects/door_open.png",alt:"Старый затвор"}:{src:"/assets/056/workbench.png",alt:"Верстак"}):
   inquiry&&!mismatch&&location==="butchery_2"?{src:"/assets/041/book.webp",alt:"Книга"}:
   inquiry&&!mismatch&&location==="smeltery_3"?{src:"/assets/059/anvil.png",alt:"Наковальня"}:
   inquiry&&!mismatch&&location==="herbalist_4"?{src:"/assets/041/book.webp",alt:"Журнал знахаря"}:undefined;
 useEffect(()=>{if(state)scene(fighting?"06-combat":outside?"05-nav":"12-chronicle",outside?"nav-forest":inquiry&&location==="smeltery_3"?"forge":inquiry&&location!=="izba"?"mine":"campfire");},[fighting,outside,!!state,inquiry,location]);
 async function send(action:string){
  if(!state||lock.current||final||artLoading||modal!=="NONE"||!isForeground136()||leshy&&coopBusy)return;
  lock.current=true;wait(true);setError("");work.current?.abort();
  const controller=work.current=new AbortController();
  const timeout=window.setTimeout(()=>controller.abort(),12000);
  try{
   const next=await request<Grave173>(endpoint+"/command",token,{action,revision:state.revision},controller.signal);
   if(!alive.current||controller.signal.aborted||next.revision<revision.current)return;
   const confirmed=next.applied!==false&&next.revision===state.revision+1;
   if(action==="incantation"&&next.applied===true)action=(next as {magicReceipt201?:{nativeAction?:string}}).magicReceipt201?.nativeAction??action;
   let terminal: "victory"|"defeat"|"retreat"|undefined;
   if(state.battle&&!next.battle&&next.outcome)terminal=next.outcome.kind;
   const oldBattle=state.battle??undefined,newBattle=next.battle??undefined;
   if(leshy){
    const bossCue=leshyCue179(oldBattle,newBattle,next.revision,confirmed,performance.now(),terminal,action);
    setLeshyCue(bossCue);pendingHeroImpact.current=undefined;
    if(bossCue&&oldBattle&&confirmed&&isForeground136()){
     const oldKit=oldBattle.renderKit;
     const shield=typeof oldKit?.shield?.condition==="number"&&oldKit.shield.condition>0;
     const freeing=!!oldBattle.player.rooted&&!!newBattle&&!newBattle.player.rooted;
     const pose:Hero179dCue["pose"]=freeing?"freeRoots":action==="attack"?"attack":action==="heavy"?"heavy":
       action==="guard"||action==="cover"?(shield?"shieldGuard":"guard"):action==="dodge"?"dodge":
       action==="flank"?"dodge":action==="lure"?"stepBack":["field_wrap","tonic"].includes(action)?"consume":"weight";
     const resultPose:Hero179dCue["pose"]|undefined=terminal==="victory"?"victory":
       terminal==="defeat"?(next.lifeOutcome153?.severity==="death"?"death":"defeat"):
       bossCue.taken?(!!newBattle&&newBattle.player.hp*3<=newBattle.player.maxHp?"severeWound":"hurt"):
       bossCue.rooted?"stagger":undefined;
     // Native boss actor reports the actual enemy contact frame. The
     // reaction is tied to that acknowledgement, not to a pending button.
     const responseAt=bossCue.hit?(action==="heavy"?600:340):0;
     const replyContact=(bossCue.intent==="leshy_root_grab"||bossCue.intent==="leshy_root_crush"?1350:
       ["leshy_cleave","leshy_stomp","leshy_shatter","leshy_ravage"].includes(bossCue.intent??"")?1700:1050)/2.65;
     const resultDelay=terminal==="victory"?(action==="heavy"?630:430):responseAt+replyContact;
     // A terminal receipt must remain visible even if the renderer sheds its
     // animation budget between this reply and the enemy's contact callback.
     // The authored attack clock gives the same confirmed terminal contact.
     const waitForContact=!!resultPose&&!terminal&&bossAnimated&&!light&&bossCue.intent!=="rest"&&bossCue.intent!=="leshy_support";
     const timed=resultPose&&!waitForContact?{pose:resultPose,delayMs:resultDelay}:undefined;
     setHeroCue({pose,revision:next.revision,reaction:timed,at:bossCue.at,hit:bossCue.hit});
     if(waitForContact&&resultPose)pendingHeroImpact.current={pose:resultPose,revision:next.revision};
    }else setHeroCue(undefined);
   }
   else {
    setCue(synchronizeRidgeFoe186(ridgeCue134(oldBattle,newBattle,next.revision,confirmed,performance.now(),terminal,action),action,oldBattle,newBattle,!!oldBattle?.heroKit186));
    setHeroCue(confirmedRidgeCue186(oldBattle,newBattle,next.revision,confirmed,action,
      (oldBattle?.heroKit186?.shield?.condition??0)>0,performance.now(),terminal,next.lifeOutcome153?.severity==="death"));
   }
   if(confirmed&&oldBattle&&newBattle)setMove({revision:next.revision,action,pulses:ridgePulses098(chapterKey+":"+next.revision,oldBattle,newBattle)});
   else setMove(undefined);
   if(confirmed&&oldBattle&&(terminal==="victory"&&(isRidgeLive134(oldBattle.enemy.id)&&ridgeAtlasReady134(oldBattle.enemy.id)||leshy&&leshyPainted)||
      (terminal==="defeat"||terminal==="victory")&&((leshy&&leshyArt179)||(!leshy&&!!oldBattle.heroKit186))&&!!rigModel179d(oldBattle.hero?.model,oldBattle.hero?.preset))){
    // Preserve the actual last combat actor until its native fall animation
    // completes; no additional command or reward is produced.
    setFinal({revision:next.revision,result:terminal,battle:{...oldBattle,heroKit186:oldBattle.heroKit186?next.heroAfter186:undefined,status:terminal,enemy:{...oldBattle.enemy,hp:terminal==="victory"?0:oldBattle.enemy.hp},
      player:{...oldBattle.player,...(next.vitals?{hp:next.vitals.hp,stamina:next.vitals.stamina}:{})}}});
   }else setFinal(undefined);
   install(next);
  }catch(e){if(alive.current)setError(controller.signal.aborted?"Ответ не получен. Сверь сохранённый путь перед повтором.":e instanceof Error?e.message:"Команда не подтверждена.");}
  finally{clearTimeout(timeout);if(work.current===controller)work.current=undefined;lock.current=false;if(alive.current)wait(false);}
 }
 const blocked=busy||!!error||modal!=="NONE"||leshy&&coopBusy;
 const battle=state?.battle??(final?.revision===state?.revision?final?.battle:undefined);
 if(state&&battle){
  const confirmedMove=move?.revision===state.revision?move:undefined;
  const hero=battle.hero??{model:viewer?.gender==="FEMALE"?"female" as const:"male" as const,preset:heroPreset};
  const worn=viewer?.inventory.find(i=>i.equipped_slot==="MAIN_HAND"&&i.quantity>0);
  const shield=viewer?.inventory.find(i=>i.equipped_slot==="OFF_HAND"&&i.quantity>0);
  const weaponCode=(battle.player.weaponCondition??0)>0?battle.renderKit?.weapon?.code??worn?.template_code??null:null;
  const identity:HeroIdentity={...hero,weapon:weaponCode,shield:battle.renderKit?.shield?.code??shield?.template_code??null};
  // Use the existing D6 wardrobe with actual confirmed weapon/shield. Its body
  // plate has simple footwear; unsupported fitted body armour keeps the exact
  // saved avatar instead of displaying a different outfit or generic silhouette.
  const kit=battle.renderKit;
  const newRig=leshy&&leshyArt179&&!!rigModel179d(identity.model,identity.preset);
 const look=!newRig&&kit&&(!leshy||canonicalHero179(identity.model,identity.preset)==="preset_f_scout_0")?
    outfit118(identity,{loadout:leshy?kit:{...kit,armor:kit.armor?.filter(a=>a.code!=="bast_lapti")},player:{condition:{weapon:kit.weapon?.condition??null,armor:null}}}):null;
  const wornGear=kit?[...new Map([kit.weapon,kit.shield,...(kit.armor??[]),...(kit.visualAccessories??[])].flatMap(piece=>piece?[[piece.code,piece] as const]:[])).values()]:undefined;
  const presets=identity.model==="female"?["preset_f_scout_0","preset_f_craftsman_0","preset_f_fisher_0","preset_f_herbalist_0","preset_f_leatherworker_0"]:["preset_m_hunter_0","preset_m_fisherman_0","preset_m_guardsman_0","preset_m_wanderer_0"];
  const fallbackPreset=identity.preset&&presets.includes(identity.preset)?identity.preset:presets[0];
  return <main className="grave173" data-grave173-step="battle" data-memory175-step={memory?"battle":undefined} data-starosta177-step={starosta?"battle":undefined} data-shrine178-step={shrine?"battle":undefined} data-leshy179-step={leshy?"battle":undefined} data-combat={true} data-leshy-visual={leshy?(artText?"text":artLoading?"loading":leshyPainted?"painted":"disabled"):undefined} aria-busy={busy||artLoading}>
   <Battle098 backdrop={<div className="grave173-world">
    <img className="grave173-background" src={contentAsset147(shrineArt??background)} alt="" decoding="async" onError={e=>{if(shrineArt&&e.currentTarget.getAttribute("src")!==contentAsset147(background))e.currentTarget.src=contentAsset147(background);}}/>
    <div className={leshy?"leshy179-fighters":"grave173-fighters"} data-foe-loading={artLoading||undefined}>
    {leshy?(leshyArt179&&<Suspense fallback={null}><LeshyActor179 key={artAttempt} cue={leshyCue?.revision===state.revision?leshyCue:undefined} intent={battle.enemy.intent.id} fallen={battle.enemy.hp===0} onReady={markLeshyPainted} onAnimationReady={markBossAnimated} onFailed={()=>setArtFallback(true)} onImpact={onLeshyImpact}/></Suspense>)
      :<RidgeTerrain step="battle" enemy={battle.enemy} wolfCue={cue?.revision===state.revision?cue:undefined} wolfFallen={battle.enemy.hp===0}/>}
    {leshy?<RidgeHero126 allowMale leshyStage={leshy} look={look} action={confirmedMove?.action} sequence={confirmedMove?.revision} impactSequence={leshy&&leshyPainted&&!light?(impactRevision??-1):undefined}
     reaction={confirmedMove?.pulses.find(x=>x.side==="hero")?.kind} result={final?.result}
     fallback={leshy?<LeshyFallback179 identity={identity} name={viewer?.name??"Герой"} down={final?.result==="defeat"} rooted={!!battle.player.rooted}
       kit={kit?{weapon:kit.weapon,shield:kit.shield,armor:kit.armor,visualAccessories:kit.visualAccessories}:undefined} heroCue={heroCue?.revision===state.revision?heroCue:undefined} light={light}/>:null}/>
    :<RidgeBattleHero186 identity={identity} enemy={battle.enemy.id} name={viewer?.name??"Герой"} kit={battle.heroKit186}
      cue={heroCue?.revision===state.revision?heroCue:undefined} light={light}
      fallback={<div className="battle098-ridge-actor grave173-avatar" aria-hidden="true"><i/><div><img data-grave173-hero={fallbackPreset} src={contentAsset147(`/assets/0.3.0/characters/${fallbackPreset}.png`)} alt="" decoding="async"/></div></div>}
      legacy={<RidgeHero126 allowMale look={look} action={confirmedMove?.action} sequence={confirmedMove?.revision}
       reaction={confirmedMove?.pulses.find(x=>x.side==="hero")?.kind} result={final?.result}
       fallback={<div className="battle098-ridge-actor grave173-avatar" key={confirmedMove?.revision??"idle"} data-move={confirmedMove?.action} data-reaction={confirmedMove?.pulses.find(x=>x.side==="hero")?.kind} aria-hidden="true"><i/><div><img data-grave173-hero={fallbackPreset} src={contentAsset147(`/assets/0.3.0/characters/${fallbackPreset}.png`)} alt="" decoding="async"/></div></div>}/>}/>}
    </div>
   </div>} region={chapterTitle} enemy={battle.enemy} player={battle.player} round={battle.round} opening={battle.opening}
   phase={leshy?battle.enemy.phase?.label:undefined} wornGear={leshy?wornGear:undefined} details={<>{state.knowledge&&<p>{state.knowledge}</p>}{leshy&&(!look||light)&&<p>Показан сохранённый облик героя. Фактическое снаряжение указано ниже.</p>}</>}
   notice={artLoading?"Леший выходит из тумана…":artText?"Не удалось загрузить сцену. Доступен текстовый режим боя.":leshy&&!leshyPainted?"Графика кандидата отключена.":undefined}
   statusNotice={leshy&&!!battle.player.rooted?"Корни удерживают героя":undefined} condition={battle.player.weaponCondition}
   traitNotice={battle.trait169_notice} magicNotice={state?.magicReceipt201?.text} magicVisual={confirmedMove&&state.magicReceipt201?{key:chapterKey+":"+state.revision,code:state.magicReceipt201.code}:undefined} feedback={battle.lastEvent} pulses={confirmedMove?.pulses}
   error={error||artText?<>{error&&<><p role="alert">{error}</p><button disabled={busy} onClick={()=>void refresh()}>Сверить с сервером</button></>}
    {artText&&<div className="leshy179-text-retry"><p>{battle.enemy.intent.tip??"Следи за намерением противника."} Можно продолжить или отступить.</p><button disabled={busy||!!final} onClick={retryArt}>Повторить загрузку сцены</button></div>}
   </>:undefined}
   actions={battle.actions.map(a=>({...a,art:a.id==="attack"||a.id==="heavy"?weaponCode??undefined:a.id==="guard"?identity.shield??undefined:["field_wrap","tonic"].includes(a.id)?a.id:undefined}))}
   hook="data-action" onAction={id=>void send(id)} locked={blocked||!!final||artLoading} working={busy||artLoading}/>
  </main>;
 }
 if(!state)return <main className="grave173 grave173-loading" aria-label={chapterTitle}><p role={error?"alert":"status"}>{error||(leshy?"Сверяем следы хозяина леса…":shrine?"Сверяем записи у Капища…":starosta?"Сверяем следы старосты…":memory?"Сверяем записи о памяти…":"Сверяем записи у погоста…")}</p>{error&&<button onClick={()=>void refresh()}>Сверить с сервером</button>}{!forced&&<button onClick={onClose}>В избу</button>}</main>;
 const choiceButtons=(mismatch?[]:state.choices??[]).filter(c=>c.id!=="home").map(c=><button type="button" key={c.id}
  className="grave173-choice" data-grave173-action={c.id} data-rune193-action={rune?c.id:undefined} data-memory175-action={memory?c.id:undefined} data-starosta177-action={starosta?c.id:undefined} data-shrine178-action={shrine?c.id:undefined} data-leshy179-action={leshy?c.id:undefined} disabled={blocked||c.enabled===false}
  onClick={()=>void send(c.id)}>
   <span><b>{c.label}</b>{c.enabled===false&&<small>Недоступно</small>}</span>
 </button>);
 const home=state.choices.find(c=>c.id==="home");
 const leave=home?<button type="button" className="story095-medal story095-exit" data-grave173-action="home" data-memory175-action={memory?"home":undefined} data-starosta177-action={starosta?"home":undefined} data-shrine178-action={shrine?"home":undefined} data-leshy179-action={leshy?"home":undefined} aria-label={home.label} title={home.label} disabled={blocked||home.enabled===false} onClick={()=>void send("home")}><ArtTrailIcon name="home"/></button>:
  !state.away?<button type="button" className="story095-medal story095-exit" aria-label={inquiry?"Вернуться к пути":"В избу"} title={inquiry?"Вернуться к пути":"В избу"} disabled={busy} onClick={onClose}><ArtTrailIcon name="back"/></button>:undefined;
 const clues=state.clues??[];
 const runeComplete=rune&&state.step==="complete";
 const showReceipt=!runeComplete&&state.decisionResult163;
 const shrineSites=shrine?state.sites??[]:[];
 const sitesVisited=shrineSites.filter(site=>site.visited).length;
 return <main className="grave173 story-travel094" data-art095="trail" data-chapter094="trail" data-grave173-step={state.step} data-rune193-step={rune?state.step:undefined} data-rune193-art={runeArt?"scene":undefined} data-memory175-step={memory?state.step:undefined} data-starosta177-step={starosta?state.step:undefined} data-shrine178-step={shrine?state.step:undefined} data-leshy179-step={leshy?state.step:undefined} data-memory175-room={memory?(current??location):undefined} data-starosta177-room={starosta?(current??location):undefined} data-shrine178-room={shrine?(current??location):undefined} data-leshy179-room={leshy?(current??location):undefined} data-combat={false} aria-label={chapterTitle} aria-busy={busy}>
  <img className="grave173-background" src={contentAsset147((rune&&state.away?background:undefined)??shrineArt??here?.art??(state.away?background:"/assets/052/day.jpg"))} alt="" decoding="async" onError={e=>{if(shrineArt&&e.currentTarget.getAttribute("src")!==contentAsset147(background))e.currentTarget.src=contentAsset147(background);}}/>
  <StoryScene095 region={state.away&&(starosta||shrineArea||rune)?field:here?.name??(state.away?"Погост":"Изба")} title={mismatch?"Путь продолжается":state.title}
   description={mismatch?"Продолжи расследование: "+memoryRooms[location!].name+". Спустись или поднимись обычным путём к следующей золотой цели.":state.text}
   scene={runeArt?<div className="rune193-scene-art"><AdventureArt165 key={runeArt.src} art={{src:runeArt.src,effects:[]}} fallback={contentAsset147(background)} title={runeArt.title}/></div>:inquiry&&!mismatch&&location==="izba"&&!(shrineArea?["depart","complete","paused"]:starosta?["s08","complete"]:["s07","complete"]).includes(state.step)?(rune&&state.speaker==="velta"?<img className="memory175-elder" alt="Вельта" src={contentAsset147("/assets/0.3.0/portraits/portrait_f_craftsman.png")} decoding="async"/>:<BorislavPortrait219 className="memory175-elder" alt="Борислав" emotion={state.step==="s01"?"concern":"welcome"}/>):sceneProp?<img className="memory175-elder memory175-room-prop" alt={sceneProp.alt} src={contentAsset147(sceneProp.src)} decoding="async"/>:shrine&&state.step==="hub"&&shrineSites.length>0?<span className="shrine178-site-meter" data-shrine178-site-progress aria-label={"Осмотрено участков "+sitesVisited+" из "+shrineSites.length}>Осмотрено {sitesVisited}/{shrineSites.length}</span>:undefined}
   note={runeComplete?state.objective:!state.decisionResult163&&!state.outcome?state.note??state.blocked:undefined} vitals={state.vitals} campaign={state.campaign171} memory196={state.memory196Enabled?{token,story:chapterKey}:undefined}
   pressure={error&&<div className="story095-sync"><span role="alert">{error}</span> <button disabled={busy} onClick={()=>void refresh()}>Сверить</button></div>}
   outcome={<>{state.outcome&&<BattleReceipt153 compact region="edge" receipt={state.outcome} life={state.lifeOutcome153}
       objective={state.objective} note={state.note} adviceKey={chapterKey+":"+state.revision} adviceVitals={state.vitals}/>}
     {showReceipt&&<DecisionResult163 result={showReceipt} hideArt/>}</>}
   actions={<div className="grave173-rail">{mismatch?<button type="button" className="grave173-choice" data-memory175-transit={memory||undefined} data-starosta177-transit={starosta||undefined} onClick={onClose} disabled={busy}><ArtTrailIcon name="road"/><span><b>К следующей цели</b><small>{memoryRooms[location!].name}</small></span></button>:<>{choiceButtons}{leshy&&state.step==="challenge"&&<div className="leshy179-invite"><DuoInvite157 disabled={busy||!!error||modal!=="NONE"}/></div>}</>}</div>} exit={leave}
   remains={state.remains155&&<JourneyRemains155Chapter terrain="forest" data={state.remains155} revision={state.revision} busy={blocked} send={action=>void send(action)}/>}
   pockets={[
    {id:"read",label:"Путевые сведения",content:<>{state.knowledge&&<p>{state.knowledge}</p>}
      {state.objective&&<p><b>Дальше:</b> {state.objective}</p>}
      {state.blocked&&<p role="status">{state.blocked}</p>}
      {state.gearWarnings&&<GearWarning160 warnings={state.gearWarnings} onPrepare={!state.away?openGearPrep160:undefined} disabled={blocked}/>}
    </>},
    {id:"clues",label:leshy?"Наблюдения и улики":shrine?"Улики и обряд":starosta?"Улики и показания":memory?"Улики и воспоминания":"Собранные улики",content:<><h3>{inquiry?"Записи":"Улики"} · {clues.length}</h3>{clues.length?<dl className="grave173-clues">{clues.map(c=><div key={c.id} data-grave173-clue={c.id} data-memory175-clue={memory?c.id:undefined} data-starosta177-clue={starosta?c.id:undefined} data-shrine178-clue={shrine?c.id:undefined} data-leshy179-clue={leshy?c.id:undefined}><dt>{c.title}{inquiry&&<EvidenceBadge175 row={c}/>}</dt><dd>{c.text}</dd>{c.refutedBy&&<dd className="evidence175-refutation">Опровержение: {c.refutedBy}</dd>}</div>)}</dl>:<p>Пока нет подтверждённых находок.</p>}
     {inquiry&&state.relic&&<RelicRecord175 relic={state.relic}/>}</>},
    {id:"map",label:"Сведения о месте",content:<><img className="grave173-area-art" alt={field} src={contentAsset147(areaArt)} decoding="async"/><h3>{field}</h3>
      {shrineSites.length>0&&<section aria-label="Участки исследования"><h4>Осмотрено {sitesVisited}/{shrineSites.length}</h4><ul className="shrine178-site-list">{shrineSites.map(site=><li data-shrine178-site={site.id} data-visited={site.visited} key={site.id}><b>{site.title}</b><small>{site.visited?"Исследован":"Предстоит осмотреть"}</small></li>)}</ul></section>}
      <p>{leshy?"Личный сюжетный путь не открывает старые экспедиции и ночной рейд. Учитывай подтверждённые следы и возможность возврата за припасами.":shrine?(state.away?"Порядок осмотра выбираешь сам. Чтобы вернуться за припасами, выйди к очагу: собранные сведения сохранятся.":"Личный путь по следам старосты не открывает обычную дальнюю или ближнюю экспедицию. Следуй золотой цели."):state.away?"Ты на месте расследования.":inquiry?"Обычные переходы между этажами и знакомые дороги остаются доступны. Следуй золотой цели.":"Путь из избы. Отдельные походы по этой дороге остались доступны."}</p>{state.objective&&<p><b>Текущая цель:</b> {state.objective}</p>}</>}
   ]}/>
 </main>;
}
