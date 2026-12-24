import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {lazy,Suspense,useEffect,useLayoutEffect,useRef,useState} from "react";
import {DuoCanvas157} from "./DuoCanvas157";
import {enemyFrame} from "../combat061/enemyArt063";
import {contentAsset147} from "../art/contentAssets147";
import {Goods} from "../ui/Artwork";
import {leshyArt179,leshyProfile179,freshLeshyRound179,leshyReply179,leshyRate179} from "../combat061/leshy179";
import {HeroRig179d,rigModel179d,type Hero179dCue} from "../combat061/hero179d";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {HeroBody179,canonicalHero179,useHeroBodies179} from "../combat061/HeroBody179";
import {leshyComposition179} from "../combat061/leshyComposition179";
import {useLightCombat138} from "../combat061/combatBudget138";
import "../combat061/leshy179.css";
import type {CoopSession} from "./session";
const LeshyActor=lazy(()=>import("../combat061/LeshyActor179"));
// 179B authored clip timing (seconds), shared with the candidate atlas.
// Duo resolves incoming damage before surviving actors attack. The contact
// frame is identical to the DuoCanvas157 boss presentation.
const replyTiming179d={attack:[2.25,1.05],heavy_attack:[3,1.7],root_grab:[2.65,1.35]} as const;
function duoCues179d(previous:CoopSession,current:CoopSession):Array<Hero179dCue|undefined>{
 if(!freshLeshyRound179(previous,current,isForeground136()))return [];
 const at=performance.now();
 const ev=current.events??[];
 const reply=ev.some(e=>(e.type==="hurt"||e.type==="root")&&e.actor==="enemy");
 const t=replyTiming179d[leshyReply179(previous.intent) as keyof typeof replyTiming179d];
 const mark=reply?t[1]*1000/leshyRate179:0;
 const swing=reply?Math.max(t[0]*1000/leshyRate179*.84,mark+90):0;
 return current.heroes.map((hero,i)=>{
  const old=previous.heroes[i];if(!old||old.id!==hero.id||hero.retreated)return undefined;
  const actor=(type:string,target?:number|"enemy")=>ev.some(e=>e.type===type&&e.actor===i&&(target===undefined||e.target===target));
  const target=(type:string)=>ev.some(e=>e.type===type&&e.target===i);
  const hit=actor("damage","enemy");
  const shield=typeof old.renderKit?.shield?.condition==="number"&&old.renderKit.shield.condition>0;
  const guard=shield?"shieldGuard":"guard";
  const falling=hero.down||hero.defeated;
  const terminal=falling?"defeat":current.status==="victory"?"victory":undefined;
  // Coop public payload exposes defeat/down, not the personal life severity.
  // Never claim death from a defeat animation alone.
  let pose:Hero179dCue["pose"]="weight",delayMs=0;
  if(actor("free",i))pose="freeRoots";
  else if(actor("free",1-i)||actor("aid",1-i)||actor("heal",1-i)||actor("rescue",1-i))pose="aidPartner";
  else if(actor("cover")||actor("defend"))pose=guard;
  else if(actor("distract"))pose="stepForward";
  else if(actor("attack")){
   if(target("stagger"))pose="windup";
   else if(!falling){pose="attack";delayMs=swing;}
  }else if(old.down&&!hero.down)pose="stepForward";
  else if(falling)pose="defeat";
  const injury:Hero179dCue["pose"]|undefined=target("hurt")?(target("stagger")?"stagger":hero.hp*3<=hero.maxHp?"severeWound":"hurt"):target("root")?"stagger":undefined;
  if(injury&&pose==="attack"&&delayMs>mark){
   // Native enemy hits first. React on impact, then draw only a confirmed
   // surviving, non-interrupted swing; otherwise leave the injury reaction.
   return {pose:injury,revision:current.round,at,hit,delayMs:mark,
    reaction:{pose:"attack",delayMs:Math.max(0,swing-mark)},
    followUp:terminal?{pose:terminal,delayMs:Math.max(0,swing-mark)+420}:undefined};
  }
  if(terminal)return {pose,revision:current.round,at,hit,delayMs,reaction:{pose:terminal,delayMs:falling?Math.max(0,mark-delayMs):Math.max(420,swing+420-delayMs)}};
  return {pose,revision:current.round,at,hit,delayMs,reaction:injury?{pose:injury,delayMs:Math.max(0,mark-delayMs)}:undefined};
 });
}

export default function DuoStage157({session,onArtReady,artLoading=false,onRetryArt}:{session:CoopSession;onArtReady?:(ready:boolean)=>void;artLoading?:boolean;onRetryArt?:()=>void}){
 const [ready,setReady]=useState(0);
 const leshy=session.foe===leshyProfile179,light=useLightCombat138();
 const field=useRef<HTMLDivElement>(null);
 const [bounds,setBounds]=useState({width:0,height:0});
 useLayoutEffect(()=>{
  if(!leshy||!field.current)return;
  const node=field.current,measure=()=>setBounds(old=>old.width===node.clientWidth&&old.height===node.clientHeight?old:{width:node.clientWidth,height:node.clientHeight});
  measure();const ro=new ResizeObserver(measure);ro.observe(node);return()=>ro.disconnect();
 },[leshy]);
 const previous=useRef(session),latest=useRef(session);latest.current=session;
 const [cues,setCues]=useState<Array<Hero179dCue|undefined>>([]);
 useEffect(()=>{
  const p=previous.current;previous.current=session;
  if(!leshy||p.id!==session.id){setCues([]);return;}
  if(p.round!==session.round||p.status!==session.status)setCues(duoCues179d(p,session));
 },[leshy,session]);
 useEffect(()=>subscribeForeground136(()=>{previous.current=latest.current;setCues([]);}),[]);
 const heroBodies=useHeroBodies179(leshy);
 const composition=leshyComposition179(bounds.width,bounds.height,undefined,true);
 const [postcard,setPostcard]=useState<"loading"|"ready"|"failed">("loading");
 const visibleBits=Math.max(0,ready),usePostcard=leshy&&leshyArt179&&(light||ready<0);
 useEffect(()=>setPostcard("loading"),[usePostcard,session.id]);
 const foePainted=!!(visibleBits&1)||(usePostcard&&postcard==="ready");
 useEffect(()=>onArtReady?.(foePainted),[foePainted,onArtReady]);
 const artText=leshy&&leshyArt179&&!foePainted&&!artLoading;
 const foe=leshy?null:enemyFrame(session.foe==="story_gatekeeper"?"gatekeeper":"bog_wraith",session.status==="victory"?"defeated":session.intent==="heavy"?"warning":"idle",session.phase);
 return <div ref={field} className="duo157-field" data-coop157-art={visibleBits} data-foe-loading={artLoading||undefined} data-foe-text={artText||undefined} style={{backgroundImage:artText?"none":`url(${contentAsset147(leshy?"/assets/042/bg_ancient_sanctum.webp":session.foe==="story_gatekeeper"?"/assets/travel081-private/travel_gatekeeper_approach.webp":"/assets/042/bg_rotting_marsh.webp")})`}} aria-label="Поле боя">
 <DuoCanvas157 session={session} onReady={setReady}/>
 {leshy?!!bounds.width&&!!bounds.height&&session.heroes.map((h,i)=>{
  if(h.retreated||visibleBits&(2<<i))return null;
  const preset=canonicalHero179(h.art?.model,h.art?.preset);
  const fallback=<HeroBody179 model={h.art?.model} preset={h.art?.preset} name={h.name}
    spec={preset?heroBodies?.[preset]:undefined} left={composition.heroXs[i]} ground={composition.floor} height={composition.heroHeight}
    down={h.down||h.defeated} rooted={h.rooted}/>;
  if(!leshyArt179||!rigModel179d(h.art?.model,h.art?.preset))return <div key={h.id}>{fallback}</div>;
  // The current reserved kit is projected from native wear by the server.
  // A legacy checkpoint without a projection must not pretend an entry
  // weapon is still intact. Its labelled reference kit remains separate.
  const cue=cues[i]?.revision===session.round?cues[i]:h.down||h.defeated?{pose:"defeat" as const,revision:session.round}:
      session.status==="victory"?{pose:"victory" as const,revision:session.round}:undefined;
  return <HeroRig179d key={h.id} model={h.art?.model} preset={h.art?.preset} name={h.name}
     kit={{weapon:h.renderKit?.weapon,shield:h.renderKit?.shield,armor:h.renderKit?.armor,visualAccessories:h.renderKit?.visualAccessories}} left={composition.heroXs[i]} ground={composition.floor}
     height={composition.heroHeight} cue={cue} light={light} facing={composition.heroFacings[i]} target={composition.heroTargets[i]} fallback={fallback}/>;
 }):<div className="duo157-figures">{session.heroes.map((h,i)=><figure hidden={h.retreated||!!(visibleBits&(2<<i))} key={h.id} data-down={h.down||h.defeated}>
 {h.art?.preset&&/^preset_[mf]_[a-z_]+_[0-9]+$/.test(h.art.preset)?<img src={contentAsset147(savedHeroPortrait180(h.art.preset)??("/assets/0.3.0/portraits/portrait_"+h.art.preset.slice(7,-2)+".png"))} alt="" onError={e=>e.currentTarget.hidden=true}/>:null}
 <figcaption>{h.name}</figcaption>
 <div>{[h.art?.weapon?.code,h.art?.shield?.code,...(h.art?.armor??[]).map(a=>a.code)].filter((v):v is string=>typeof v==="string").map((code,i)=><Goods key={i} code={code}/>)}</div>
 </figure>)}</div>}{foe&&<img hidden={!!(visibleBits&1)} className="duo157-foe" src={contentAsset147(foe.url)} alt={session.name}/>}
 {usePostcard&&<Suspense fallback={null}><LeshyActor intent={session.intent} fallen={session.status==="victory"} onReady={ok=>setPostcard(ok?"ready":"loading")} onFailed={()=>setPostcard("failed")} postcard/></Suspense>}
 {leshy&&!foePainted&&<div className="leshy179-duo-notice" role="status">{leshyArt179?artText?<><p>Не удалось загрузить сцену. Доступен текстовый бой, ход сохранён.</p>{session.status==="active"&&<button type="button" onClick={onRetryArt}>Повторить загрузку сцены</button>}</>:ready<0?"Загрузка облегчённой сцены…":"Леший выходит из тумана…":"Кандидат: суставная графика Лешего ожидает приёмки."}</div>}
 </div>;
}
