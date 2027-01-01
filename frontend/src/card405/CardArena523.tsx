import {useEffect,useRef,useState,type CSSProperties} from "react";
import type {EnemyArtId,Pose} from "../combat061/api";
import type {Hero179dKit} from "../combat061/hero179d";
import {Stage} from "../combat061/Stage";
import {Meter497} from "./CardFace497";

export type Intent523="strike"|"heavy"|"brace";
type V={enemyName:string;enemyKind?:string;enemyHealth:number;enemyMaxHealth:number;health:number;maxHealth:number;block?:number;turn:number;phase:string;phaseNumber?:number;intent:string;intentCode?:Intent523;hero?:{model?:"male"|"female"|"neutral";preset?:string};heroKit186?:Hero179dKit;weaponCondition?:number;shieldCondition?:number;sources?:{weapon?:{template:string};shield?:{template:string}}};
const maps:Record<string,string>={"Лесные упыри-следопыты":"blackwoods","Берестяной сторож":"blackwoods","Болотный пиявочник":"rotten_mire","Каменный сторож":"stone_mezha","Тень у ограды":"dead_village","Волчья стая":"blackwoods"};
export function canonicalEnemy523(v:Pick<V,"enemyName"|"phaseNumber"|"enemyKind">,native:boolean):EnemyArtId|undefined{
 if(v.phaseNumber!=null&&v.enemyName==="Гатейник"||!native&&v.enemyKind==="gatekeeper"&&v.enemyName==="Гатейник")return "gatekeeper";
 // Existing mire063 pilot_leech is the canonical Piyavochnik; no human
 // substitute and never relabel a generic fast or ordinary training enemy.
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
export function CardArena523({view:v,revision,active,native}:{view:V;revision:number;active:boolean;native:boolean}){
 const foe=canonicalEnemy523(v,native),vis=intentVisual523(v.intentCode,active);
 const background=foe==="gatekeeper"?"rotten_mire":native&&Object.prototype.hasOwnProperty.call(maps,v.enemyName)?maps[v.enemyName]:undefined;
 const old=useRef({revision,enemy:v.enemyHealth,health:v.health,block:v.block??0});
 const [exchange,setExchange]=useState<{enemy:number;health:number;block:number;revision:number}>();
 useEffect(()=>{
  const p=old.current;old.current={revision,enemy:v.enemyHealth,health:v.health,block:v.block??0};
  // Animate only one actually committed new revision; initial load/reconnect
  // with skipped revisions and sync of same revision cannot replay an action.
  if(revision!==p.revision+1){setExchange(undefined);return}
  const enemy=v.enemyHealth-p.enemy,health=v.health-p.health,block=(v.block??0)-p.block;
  if(enemy===0&&health===0&&block<=0){setExchange(undefined);return}
  setExchange({enemy,health,block,revision});const timer=window.setTimeout(()=>setExchange(undefined),650);
  return()=>window.clearTimeout(timer)
 },[revision,v.enemyHealth,v.health,v.block]);
 return <section className="card523-encounter" aria-label="Арена">
  <div className="card523-enemy-head"><Meter497 label={v.enemyName} current={v.enemyHealth} max={v.enemyMaxHealth} kind="enemy"/><span>Ход {v.turn}{v.phase?" · "+v.phase:""}</span></div>
  <div className="card405-arena card523-arena" data-intent523={vis.code} data-exchange667={exchange?(exchange.enemy<0||exchange.health<0?"hit":exchange.block>0?"guard":exchange.health>0?"heal":undefined):undefined} data-canonical523={foe} data-landscape523={background} style={background?{"--card523-landscape":`url("${import.meta.env.BASE_URL}assets/shron221-private/backgrounds/${background}.webp")`} as CSSProperties:undefined}>
   <Stage enemy={foe} fullScene={foe==="gatekeeper"} bossPhase={v.phaseNumber} enemyIntent={vis.code} warning={vis.warning} hero={{model:v.hero?.model??"neutral",preset:v.hero?.preset,weapon:(v.weaponCondition??0)>0?v.sources?.weapon?.template??null:null,shield:(v.shieldCondition??0)>0?v.sources?.shield?.template??null:null}} heroKit={v.heroKit186} heroPose="idle" pose={vis.pose} revision={revision} active={active}/>
   {!foe&&<div className="card667-unknown" aria-label="Облик противника не разведан"><img src={import.meta.env.BASE_URL+"assets/bestiary084-private/05_bestiary_unknown_silhouette.webp"} alt="Облик противника не разведан"/><small>Облик неизвестен</small></div>}
   {exchange&&<span key={exchange.revision} className="card523-exchange" aria-hidden="true">{exchange.block>0&&<b data-side="block">⬡ +{exchange.block}</b>}{exchange.health!==0&&<b data-side="hero">{exchange.health>0?"+":""}{exchange.health}</b>}{exchange.enemy!==0&&<b data-side="enemy">{exchange.enemy>0?"+":""}{exchange.enemy}</b>}</span>}
  </div>
  <p className="card523-intent" data-intent523={vis.code}><span aria-hidden="true">{vis.code==="heavy"?"⚠":vis.code==="brace"?"◇":vis.code==="strike"?"›":"·"}</span> <strong>{v.intent}</strong></p>
 </section>
}
