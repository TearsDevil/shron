import {useEffect,useLayoutEffect,useRef,useState,type CSSProperties} from "react";
import type {EnemyArtId,Pose} from "../combat061/api";
import {HeroRig179d,rigModel179d,type Hero179dKit,type Hero179dCue} from "../combat061/hero179d";
import {enemyFrame} from "../combat061/enemyArt063";
import {heroFrame} from "../combat061/heroArt063";
import {Meter681,Plate681} from "../ui/gameKit681/GameKit681";
import {Stage} from "../combat061/Stage";
import {Meter497} from "./CardFace497";
import type {CardFeedback708} from "./feedback708";
import {cardArtwork708} from "./art";
import {ambientArt708,ambientFrame708,ambientFit708} from "./ambientArt708";
import {combatCues711} from "./art711";
import {CombatArt711} from "./CombatArt711";

export type Intent523="strike"|"heavy"|"brace";
type V={enemyName:string;enemyKind?:string;enemyHealth:number;enemyMaxHealth:number;health:number;maxHealth:number;block?:number;turn:number;phase:string;phaseNumber?:number;intent:string;intentCode?:Intent523;hero?:{model?:"male"|"female"|"neutral";preset?:string};heroKit186?:Hero179dKit;weaponCondition?:number;shieldCondition?:number;sources?:{weapon?:{template:string};shield?:{template:string}}};
const maps:Record<string,string>={"Болотник":"rotten_mire","Лесные упыри-следопыты":"blackwoods","Берестяной сторож":"blackwoods","Болотный пиявочник":"rotten_mire","Каменный сторож":"stone_mezha","Тень у ограды":"dead_village","Волчья стая":"blackwoods","Погостные упыри":"graveyard","Одичавшие псы":"dead_village","Водяные упыри":"drowned_mill","Осквернённые стражи":"outer_shrine"};
export function canonicalEnemy523(v:Pick<V,"enemyName"|"phaseNumber"|"enemyKind">,native:boolean):EnemyArtId|undefined{
 if(v.phaseNumber!=null&&v.enemyName==="Гатейник"||!native&&v.enemyKind==="gatekeeper"&&v.enemyName==="Гатейник")return "gatekeeper";
 // Existing mire063 pilot_leech is the canonical Piyavochnik; no human
 // substitute and never relabel a generic fast or ordinary training enemy.
 if(native&&v.enemyName==="Болотник")return "bog_wraith";
 if(native&&v.enemyName==="Болотный пиявочник")return "pilot_leech";
 return undefined;
}
export function intentVisual523(intent:Intent523|undefined,active:boolean):{pose:Pose;warning:boolean;code?:Intent523}{
 if(!active)return {pose:"idle",warning:false};
 if(intent==="heavy")return {pose:"warning",warning:true,code:intent};
 if(intent==="brace")return {pose:"defend",warning:false,code:intent};
 if(intent==="strike")return {pose:"idle",warning:false,code:intent};
 return {pose:"idle",warning:false};
}
export function CardArena523({view:v,revision,active,native,retained=false,feedback}:{view:V;revision:number;active:boolean;native:boolean;retained?:boolean;feedback?:CardFeedback708}){
 const foe=canonicalEnemy523(v,native),vis=intentVisual523(v.intentCode,active);
 const background=foe==="gatekeeper"?"rotten_mire":native&&Object.prototype.hasOwnProperty.call(maps,v.enemyName)?maps[v.enemyName]:undefined;
 const landscape=background?import.meta.env.BASE_URL+"assets/shron221-private/backgrounds/"+background+".webp":native&&v.enemyName==="Порождение разлома"?import.meta.env.BASE_URL+"assets/042/bg_night_thicket.webp":native&&v.enemyName==="Тени под затворами"?import.meta.env.BASE_URL+"assets/042/bg_rotting_marsh.webp":undefined;
 // Both locations already have exact native server admissions. Keep the
 // previous landscape underneath the accepted location-specific layer.
 const replacement=native&&v.enemyName==="Порождение разлома"?"/assets/arena706-approved/root-rift.webp":native&&v.enemyName==="Тени под затворами"?"/assets/arena706-approved/tikhovodie.webp":undefined;
 const scene=useRef<HTMLDivElement>(null);
 const [size,setSize]=useState({w:0,h:0});
 useLayoutEffect(()=>{if(!scene.current||!native)return;const node=scene.current;const m=()=>setSize(old=>old.w===node.clientWidth&&old.h===node.clientHeight?old:{w:node.clientWidth,h:node.clientHeight});m();const ro=new ResizeObserver(m);ro.observe(node);return()=>ro.disconnect()},[native]);
 // One local acknowledgement owns all cues. A GET or reconnect never creates
 // one, even if it happens to advance the projection by exactly one revision.
 const effect=feedback?.revision===revision&&!feedback.victory?feedback:undefined;
 const played=effect?.played,playedArt=played?(played.exactArtP4?played.exactArt:cardArtwork708(played.code,{weapon:played.weapon,weaponUsable:played.weaponUsable===true,shieldUsable:played.shieldUsable,sourceRole:played.sourceRole,sourceTemplate:played.sourceTemplate,armorUsable:played.armorUsable})):undefined;
 const exchange=effect&&(effect.enemy!==0||effect.health!==0||effect.block>0)?effect:undefined;
 const rig=native&&rigModel179d(v.hero?.model,v.hero?.preset);
 const actorHeight=retained?Math.min(size.h*.57,size.w*.46,200):Math.min(size.h*.47,size.w*.34,156),ground=size.h*(native ? .94 : .79);
 const nativeCue:Hero179dCue|undefined=exchange?{revision:exchange.revision,pose:exchange.enemy<0?"attack":exchange.health<0?"hurt":exchange.health>0?"consume":"guard",hit:exchange.enemy<0}:undefined;
 const enemyKey=foe&&enemyFrame(foe,exchange&&exchange.health<0?"attack":vis.pose,v.phaseNumber);
 const enemyScale=enemyKey&&Math.min(size.h*.56/(enemyKey.bounds[3]-enemyKey.bounds[1]),size.w*.62/(enemyKey.bounds[2]-enemyKey.bounds[0]));
 const knownStyle=enemyKey&&enemyScale?{width:(enemyKey.axis??512)*enemyScale,height:(enemyKey.axis??512)*enemyScale,left:size.w*.62-enemyKey.ground[0]*enemyScale,top:size.h*(native ? .90 : .72)-enemyKey.ground[1]*enemyScale}:undefined;
 const ambient=ambientArt708(v.enemyName,native);
 const ambientPose=effect?.resolvedAttack||exchange&&exchange.health<0?"attack":vis.warning?"warning":"idle";
 const frame=ambientFrame708(v.enemyName,native,ambientPose);
 const compactArena=size.h>0&&size.h<=150;
 const ambientStyle=frame?ambientFit708(frame,size.w,size.h,size.w*.66,size.h*(compactArena ? .94 : .90),compactArena ? .50 : .60,.62):undefined;
 const [failedFrame,setFailedFrame]=useState<string>();
 const ambientFailed=frame?.url===failedFrame;
 // Warm only already-disclosed active enemy poses, not the terminal art or
 // other regions. Never block commands on image readiness.
 useEffect(()=>{if(!ambient)return;for(const pose of ["idle","warning","attack"] as const){
  const next=ambientFrame708(v.enemyName,true,pose);if(next){const img=new Image();img.fetchPriority="low";img.src=next.url;}
 }},[ambient,v.enemyName]);
 useEffect(()=>{
  if(!native||window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  for(const kind of ["hit","guard","heal"]){const img=new Image();img.fetchPriority="low";img.src=import.meta.env.BASE_URL+"assets/combat-vfx711/"+kind+".webp";}
 },[native]);
 const portrait=v.hero?.preset&&rig?import.meta.env.BASE_URL+"assets/0.3.0/characters/"+v.hero.preset+".png":heroFrame({model:"neutral",weapon:null,shield:null},"right","idle").url;
 const neutralFallback=<img className="card681-hero-fallback" style={{left:size.w*.20,bottom:size.h-ground,height:actorHeight}} src={portrait} alt="" />;
 const intent=<p className="card523-intent" data-intent523={vis.code}><span aria-hidden="true">{vis.code==="heavy"?"⚠":vis.code==="brace"?"◇":vis.code==="strike"?"›":"·"}</span> <strong>{v.intent}</strong></p>;
 return <section className="card523-encounter" aria-label="Арена">

  <div ref={scene} className="card405-arena card523-arena" data-actual-hero681={native?(rig??"neutral"):undefined} data-intent523={vis.code} data-card-feedback708={effect?.revision} data-exchange667={exchange?(exchange.enemy<0||exchange.health<0?"hit":exchange.block>0?"guard":exchange.health>0?"heal":undefined):undefined} data-canonical523={ambient?.id??foe} data-pose708={frame&&!ambientFailed?frame.pose:undefined} data-landscape523={landscape?"verified":undefined} data-arena706={replacement?"verified":undefined} style={landscape?{"--card523-landscape":`url("${landscape}")`,...(replacement?{"--card708-landscape":`url("${replacement}")`}:{})} as CSSProperties:undefined}>
   {native?<div className="card681-depth-scene">
    {size.h>0&&(rig?<HeroRig179d model={v.hero?.model} preset={v.hero?.preset} name="Герой" kit={v.heroKit186} left={size.w*.20} ground={ground} height={actorHeight} cue={nativeCue} fallback={neutralFallback} target={{x:size.w*.59,y:ground-actorHeight*.52,maxAdvance:size.w*.31,bare:{x:size.w*.59,y:ground-actorHeight*.52,maxAdvance:size.w*.31}}}/>:<>{neutralFallback}<small className="card681-hero-unknown">Облик героя не задан</small></>)}
    {frame&&ambientStyle&&!ambientFailed?<img key={frame.url} className="card681-foe" src={frame.url} style={ambientStyle} alt="" onError={()=>setFailedFrame(frame.url)}/>:enemyKey&&knownStyle&&<img className="card681-foe" src={enemyKey.url} style={knownStyle} alt="" />}
   </div>:<Stage enemy={foe} fullScene={foe==="gatekeeper"} bossPhase={v.phaseNumber} enemyIntent={vis.code} warning={vis.warning} hero={{model:v.hero?.model??"neutral",preset:v.hero?.preset,weapon:(v.weaponCondition??0)>0?v.sources?.weapon?.template??null:null,shield:(v.shieldCondition??0)>0?v.sources?.shield?.template??null:null}} heroKit={v.heroKit186} heroPose="idle" pose={vis.pose} revision={revision} active={active}/>}
   {!foe&&(!ambient||ambientFailed)&&<div className="card667-unknown" aria-label="Облик противника не разведан"><img src={import.meta.env.BASE_URL+"assets/bestiary084-private/05_bestiary_unknown_silhouette.webp"} alt="Облик противника не разведан"/><small>Облик врага неизвестен</small></div>}
   {effect&&effect.block>0&&<span key={"guard-"+effect.revision} className="card708-guardflash" data-card-guard708="committed" aria-hidden="true"/>}
   {effect?.played&&<span key={"play-"+effect.revision} className="card708-playmark" data-card-play708={effect.played.id} aria-hidden="true">{playedArt&&<img src={import.meta.env.BASE_URL+playedArt} alt="" decoding="async" onError={e=>e.currentTarget.hidden=true}/>}<span><small>Разыграна карта</small>{effect.played.name}</span></span>}
   {effect?.turn&&<span key={"turn-"+effect.revision} className="card708-turncue" data-card-turn708={effect.turn} aria-hidden="true">Ход {effect.turn}</span>}
   {/* Purely visual: only a positive server-committed health delta can show the wisp. */}
   {native&&exchange&&exchange.health>0&&<span key={`heal-${exchange.revision}`} className="card687-heal-wisp" data-heal687="committed" aria-hidden="true"/>}
   {combatCues711(effect,revision,native).map(cue=><CombatArt711 key={effect!.revision+"-"+cue.kind+"-"+cue.side} cue={cue}/>)}
   {exchange&&<span key={exchange.revision} className="card523-exchange" aria-hidden="true">{exchange.block>0&&<b data-side="block">⬡ +{exchange.block}</b>}{exchange.health!==0&&<b data-side="hero">{exchange.health>0?"+":""}{exchange.health}</b>}{exchange.enemy!==0&&<b data-side="enemy">{exchange.enemy>0?"+":""}{exchange.enemy}</b>}</span>}
  <div className="card523-enemy-head">{native?<><Meter681 label={v.enemyName} current={v.enemyHealth} max={v.enemyMaxHealth} kind="health"/><Plate681>Ход {v.turn}{v.phase?" · "+v.phase:""}</Plate681></>:<><Meter497 label={v.enemyName} current={v.enemyHealth} max={v.enemyMaxHealth} kind="enemy"/><span>Ход {v.turn}{v.phase?" · "+v.phase:""}</span></>}</div>
  {!native&&intent}
  </div>
  {native&&intent}
 </section>
}
