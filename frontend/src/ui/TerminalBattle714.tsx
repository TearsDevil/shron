import {useEffect,useLayoutEffect,useRef,useState,type ReactNode} from "react";
import {Action681,Frame681,Meter681,Sparks681,Plate681} from "./gameKit681/GameKit681";
import {HeroRig179d,rigModel179d,type Hero179dKit} from "../combat061/hero179d";
import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {enemyFrame} from "../combat061/enemyArt063";
import {ambientFrame708,ambientFit708} from "../card405/ambientArt708";
import {BattleConsequences153} from "../sparks153/BattleReceipt153";
import type {BattleReceipt153,LifeOutcome153} from "../sparks153/battleReceipt";
import {OutcomeLoot084} from "./Outcome084";
import {Goods} from "./Artwork";
import {DecisionResult163} from "./DecisionResult163";
import type {ReturnSummary} from "./ExpeditionReturnModal";
import "./terminal714.css";

type Loot714={code:string;name:string;quantity:number};
export type Presentation714={
 revision:number;region:string;hp:number;maxHp:number;stamina:number;maxStamina:number;sparks?:number;
 hero?:{model?:string;preset?:string};heroKit186?:Hero179dKit;
 gear:{code:string;name:string;now:number;max:number;lost?:number}[];wraps:number;
 bag:Loot714[];lostLoot?:Loot714[];lootPending?:boolean;nativeEnemyId?:"bog_wraith";
};
const landscapes:Record<string,string>={
 REG_045_BLACKWOODS:"/assets/shron221-private/backgrounds/blackwoods.webp",
 REG_045_ROTTEN_MIRE:"/assets/shron221-private/backgrounds/rotten_mire.webp",
 REG_045_STONE_MEZHA:"/assets/shron221-private/backgrounds/stone_mezha.webp",
 REG_045_ROOT_RIFT:"/assets/arena706-approved/root-rift.webp",
 REG_045_ABANDONED_GRAVEYARD:"/assets/shron221-private/backgrounds/graveyard.webp",
 REG_045_DEAD_VILLAGE:"/assets/shron221-private/backgrounds/dead_village.webp",
 REG_045_DROWNED_MILL:"/assets/shron221-private/backgrounds/drowned_mill.webp",
 REG_045_SHATTERED_IDOL_SHRINE:"/assets/shron221-private/backgrounds/outer_shrine.webp",
 REG_268_TIKHOVODIE:"/assets/arena706-approved/tikhovodie.webp",
};
function isFact(n:unknown):n is number{return typeof n==="number"&&Number.isFinite(n)&&n>=0;}
export function presentation714(receipt?:BattleReceipt153):Presentation714|undefined{
 const p=receipt?.presentation714;
 // Zero sparks belongs to the existing spirit/death interface. Never offer
 // the new "wake in the hut" presentation for that distinct native state.
 if(receipt?.kind==="defeat"&&p?.sparks===0)return undefined;
 return p&&isFact(p.revision)&&[p.hp,p.maxHp,p.stamina,p.maxStamina,p.wraps].every(isFact)&&p.maxHp>0&&p.maxStamina>0&&Array.isArray(p.gear)&&Array.isArray(p.bag)&&Object.hasOwn(landscapes,p.region)?p:undefined;
}
/** Only visual emphasis. No difficulty/award/game logic changes. */
function hardVictory714(receipt:BattleReceipt153,p:Presentation714){
 return receipt.kind==="victory"&&(p.hp<=p.maxHp*.25||p.stamina===0||p.gear.some(row=>row.now===0&&(row.lost??0)>0));
}
function usedGear(p:Presentation714){
 return p.gear.filter(g=>isFact(g.now)&&isFact(g.max)&&g.max>0);
}
function Scene714({receipt,p,hard}:{receipt:BattleReceipt153;p:Presentation714;hard:boolean}){
 const ref=useRef<HTMLDivElement>(null);
 const [size,setSize]=useState({w:0,h:0});
 useLayoutEffect(()=>{const n=ref.current;if(!n)return;const measure=()=>setSize({w:n.clientWidth,h:n.clientHeight});measure();const ro=new ResizeObserver(measure);ro.observe(n);return()=>ro.disconnect()},[]);
 const [failed,fail]=useState(false);
 const victory=receipt.kind==="victory";
 const enemy=victory?ambientFrame708(receipt.enemyName,true,"defeated"):undefined;
 const nativeEnemy=victory&&p.nativeEnemyId==="bog_wraith"?enemyFrame("bog_wraith","defeated"):undefined;
 const scale=nativeEnemy&&size.w>0&&size.h>0?Math.min(size.w*.46/(nativeEnemy.bounds[2]-nativeEnemy.bounds[0]),size.h*.58/(nativeEnemy.bounds[3]-nativeEnemy.bounds[1])):undefined;
 const nativeStyle=nativeEnemy&&scale?{width:(nativeEnemy.axis??512)*scale,height:(nativeEnemy.axis??512)*scale,left:size.w*.30-nativeEnemy.ground[0]*scale,top:size.h*.86-nativeEnemy.ground[1]*scale}:undefined;
 const enemyStyle=enemy?ambientFit708(enemy,size.w,size.h,size.w*.30,size.h*.86,.64,.58):undefined;
 const rig=rigModel179d(p.hero?.model,p.hero?.preset);
 const portrait=savedHeroPortrait180(p.hero?.preset);
 const pose=receipt.kind==="defeat"?"defeat":hard&&p.hp<=p.maxHp*.25?"hurt":victory?"victory":undefined;
 const height=Math.min(size.h*.84,size.w*.47,290),ground=size.h*.9,left=size.w*(victory?.71:.52);
 const fallback=portrait?<img className="out714-hero-fallback" src={portrait} style={{left,bottom:size.h-ground,height}} alt="Облик героя"/>:undefined;
 return <div ref={ref} className="out714-scene" data-result-scene714={receipt.kind} style={{backgroundImage:`url("${landscapes[p.region]}")`}} aria-label="Место завершения боя">
  {nativeEnemy&&nativeStyle&&!failed&&<img className="out714-enemy" src={nativeEnemy.url} alt="Поверженный Болотник" style={nativeStyle} onError={()=>fail(true)}/>}
  {enemy&&enemyStyle&&!failed&&<img className="out714-enemy" src={enemy.url} alt="Поверженный противник" style={enemyStyle} onError={()=>fail(true)}/>}
  {size.h>0&&rig?<HeroRig179d model={p.hero?.model} preset={p.hero?.preset} name="Герой" kit={p.heroKit186} left={left} ground={ground} height={height} cue={pose?{revision:p.revision,pose}:undefined} light facing={receipt.kind==="retreat"?-1:1} fallback={fallback}/>:fallback}
  <span className="out714-scene-caption">{receipt.enemyName??"Дорожная схватка"}</span>
 </div>;
}
function Pile714({label,rows,empty,loss=false}:{label:string;rows:Loot714[];empty?:string;loss?:boolean}){
 const items=rows.filter(r=>isFact(r.quantity)&&r.quantity>0);
 if(!items.length&&!empty)return null;
 return <section className="out714-pile" aria-label={label}><h3>{label}</h3>{items.length?<ul>{items.map(row=><li key={row.code}><div><Goods code={row.code} name={row.name}/><b>{loss?"−":"×"}{row.quantity}</b></div><small>{row.name}</small></li>)}</ul>:<p>{empty}</p>}</section>;
}
export function TerminalBattle714({receipt,p,life,summary,close,primary,primaryLabel,secondary,secondaryLabel,busy=false,extra}:{
 receipt:BattleReceipt153;p:Presentation714;life?:LifeOutcome153;summary?:ReturnSummary;
 close:()=>void;primary:()=>void;primaryLabel:string;secondary?:()=>void;secondaryLabel?:string;busy?:boolean;extra?:ReactNode;
}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const n=ref.current;if(!n)return;const before=document.activeElement;n.showModal();return()=>{if(n.open)n.close();if(before instanceof HTMLElement&&before.isConnected)before.focus({preventScroll:true})}},[]);
 const hard=hardVictory714(receipt,p);
 const type=hard?"hard":receipt.kind;
 const title=type==="hard"?"Тяжёлая победа":type==="victory"?"Победа":type==="retreat"?"Отступление":"Поражение";
 const caption=type==="hard"?"Цена сражения высока":type==="victory"?"Путь снова открыт":type==="retreat"?"Схватка оставлена позади":"Бой завершён";
 const gear=usedGear(p);
 const loot=receipt.loot??[];
 const pendingOther=p.lootPending&&receipt.kind==="victory"
   ?p.bag.map(item=>({...item,quantity:Math.max(0,item.quantity-loot.filter(gain=>gain.code===item.code).reduce((n,gain)=>n+gain.quantity,0))})).filter(item=>item.quantity>0)
   :p.bag;
 return <dialog ref={ref} className="out714-dialog" data-outcome714={type} aria-label={title} aria-busy={busy} onCancel={e=>{e.preventDefault();if(!busy)close()}}>
  <article className="out714-shell">
   <Frame681 tone={type==="defeat"?"iron":"wood"} as="header" className="out714-header">
    <h2>{title}</h2><p>{caption}</p>
   </Frame681>
    <Frame681 tone="iron" className="out714-vitals" aria-label="Состояние при завершении боя">
     <Meter681 label="Здоровье" current={p.hp} max={p.maxHp}/><Meter681 label="Силы" kind="stamina" current={p.stamina} max={p.maxStamina}/>
     <Sparks681 count={p.sparks} className="out714-sparks"/>
     {life?.lost_spark&&<p className="out714-spark-loss">Утрачена искра жизни</p>}
    </Frame681>
   <main className="out714-scroll" tabIndex={0} aria-label="Подтверждённые итоги боя">
    <Scene714 receipt={receipt} p={p} hard={hard}/>
    <Frame681 tone="leather" className="out714-facts">
     <Frame681 tone="wood" as="div" className="out714-facts-title"><h3>{receipt.kind==="defeat"?"Последствия поражения":receipt.kind==="retreat"?"Последствия отхода":hard?"Износ и добыча":"Добыча"}</h3></Frame681>
     {receipt.kind==="victory"&&(loot.length?<>{p.lootPending&&<p className="out714-note">Добыча найдена. Будет доставлена при возвращении в Схрон.</p>}<OutcomeLoot084 items={loot}/></>:<p className="out714-note">Добыча в этой схватке не получена.</p>)}
     {receipt.kind==="defeat"&&life&&<BattleConsequences153 life={life}/>}
     {summary?<Pile714 label="Доставлено в Схрон" rows={summary.loot} empty="Ничего не принесено."/>:<Pile714 label={p.lootPending?(receipt.kind==="victory"?"Другие находки ожидают доставки":"Находки ожидают доставки"):"В походной сумке"} rows={pendingOther}/>}
     {receipt.kind==="retreat"&&!summary&&<Pile714 label="Утеряно при отходе" rows={p.lostLoot??[]} loss/>}
     {summary&&(summary.lostOnReturn>0)&&<p>Потеряно в пути: {summary.lostOnReturn} ед. сырья.</p>}
     {(gear.length>0||p.wraps>0)&&<div className="out714-costs">
      <h3>Цена боя</h3>
      {gear.map((g,i)=><div className="out714-gear" key={g.code+":"+i}><Goods code={g.code} name={g.name}/><span><b>{g.name}</b><Meter681 label={receipt.kind==="defeat"?"Прочность в конце боя":"Прочность"} kind="wear" current={g.now} max={g.max}/></span>{(g.lost??0)>0&&<strong>−{g.lost}</strong>}</div>)}
      {p.wraps>0&&<div className="out714-gear"><Goods code="field_wrap"/><span>Перевязи потрачены</span><strong>−{p.wraps}</strong></div>}
     </div>}
     {typeof receipt.experience==="number"&&receipt.experience>0&&<Plate681 className="out714-xp">+{receipt.experience} опыт</Plate681>}
     {summary&&<details className="out714-detail"><summary>Подробности всего путешествия</summary>
      <p>{summary.location} → Схрон</p>{summary.credited&&<p>Разведка зачтена.</p>}
      {summary.journey&&<><p>Событий в пути: {summary.journey.visited}</p>
       {(summary.journey.hpLost??0)>0&&<p>Расход в походе: −{summary.journey.hpLost} здоровья</p>}
       {(summary.journey.staminaSpent??0)>0&&<p>Расход в походе: −{summary.journey.staminaSpent} сил</p>}
       {Object.entries(summary.journey.spent??{}).filter(([,n])=>n>0).map(([code,n])=><p key={code}><Goods code={code}/> −{n}</p>)}</>}
      {summary.community&&summary.community.quantity>0&&<p>В общий ларь: <Goods code={summary.community.code}/> ×{summary.community.quantity}</p>}
      {summary.decisionResult163&&<DecisionResult163 result={summary.decisionResult163}/>}
      {summary.consequences179?.map((row,i)=><p key={i}>{row}</p>)}
     </details>}
     {extra}
    </Frame681>
   </main>
   <Frame681 tone="iron" as="footer" className="out714-actions"><Action681 tone="primary" disabled={busy} onClick={primary}>{primaryLabel}</Action681>{secondary&&secondaryLabel&&<Action681 disabled={busy} onClick={secondary}>{secondaryLabel}</Action681>}</Frame681>
  </article>
 </dialog>;
}
