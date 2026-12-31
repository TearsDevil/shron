import "./leshy179.css";
import {SparksHud} from "../sparks153/SparksHud";
import {useId,useLayoutEffect,useRef,useState,type ReactNode} from "react";
import {leshyComposition179} from "./leshyComposition179";
import {GameButton,GameMedallion,GameMeter} from "../ui/GameUi096";
import {TravelIcon} from "../ui/TrailIcon095";
import {ItemMark} from "./Prep";
import {GEAR_ART_062} from "./gearArt062";
import {heldShield,heldWeapon,heroFrame,heroPose,type HeroIdentity} from "./heroArt063";
import {Goods} from "../ui/Artwork";
import {EnergyIcon220} from "../ui/Art220";
import type {ActionId,Gear,TurnEvent} from "./api";
import "./battle098.css";
import "./magic202.css";

const paths:Record<string,string>={
 home:"M3 11 12 3 21 11M5 10v11h14V10M10 21v-7h4v7",trail:"M3 19c4-7 11 2 15-6m-2-2 6 1-2 5",
 attack:"M6 17 20 3l1 4L9 19M5 15l6 6M3 21l4-4",heavy:"M5 20 17 8M12 5l4-3 6 6-3 4zM3 22l3-3",
 guard:"M12 3 21 7v5c0 4-4 7-9 9-5-2-9-5-9-9V7zM8 12l3 3 5-6",dodge:"M2 14h12M9 8l6 6-6 6M15 5h5m-2 0 2 2-2 2",
 use:"M9 3h6m-5 0v7l-4 7a3 3 0 0 0 3 4h6a3 3 0 0 0 3-4l-4-7V3M8 15h8",retreat:"M12 3h7v18h-7M14 12H3m0 0 5-5m-5 5 5 5",
 cover:"M2 20 8 9l4 4 4-8 6 15zM4 20h15",flank:"M3 18h4c7 0 6-12 11-12h3m-4-4 4 4-4 4",lure:"M6 5H3v7a7 7 0 0 0 14 0V6m-3 3 3-3 3 3",rest:"M17 3a9 9 0 1 0 4 14 10 10 0 0 1-4-14",
 life:"M12 21S2 15 2 8a5 5 0 0 1 10-1 5 5 0 0 1 10 1c0 7-10 13-10 13z",energy:"m13 2-9 12h7l-1 8 10-13h-7z",
};
const smallLabel:Record<string,string>={attack:"Удар",heavy:"Сильный",guard:"Защита",dodge:"Уклон",cover:"Укрытие",flank:"Обход",lure:"Приманка",rest:"Передышка",retreat:"Отступить",use:"Припасы",tonic:"Настой",field_wrap:"Повязка"};
const how:Record<string,string>={attack:"Обычная атака оружием или без него.",heavy:"Усиленная атака. Смотри, не готовит ли противник защиту.",guard:"Принять удар в защите.",dodge:"Попытаться уйти с линии удара.",use:"Открыть только взятые в бой припасы.",retreat:"Выйти из боя, если это разрешено.",tonic:"Использовать настой.",field_wrap:"Использовать повязку."};
const art218Combat:Readonly<Record<string,string>>={attack:"strike",heavy:"heavy_strike",guard:"block",dodge:"dodge",cover:"cover",lure:"distract",flank:"flank",retreat:"retreat",field_wrap:"bandage"};
export function BattleGlyph({id,code}:{id:string;code?:string}){
 const url=(code&&GEAR_ART_062[code])||(import.meta.env.VITE_SHRON217_PRIVATE_ART==="1"&&art218Combat[id]?"/assets/shron217-private/combat/"+art218Combat[id]+".webp":undefined);
 const [loaded,setLoaded]=useState<string>();
 return <span className="battle098-glyph" aria-hidden="true">
   {(!url||loaded!==url)&&<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d={paths[id]??paths.use}/></svg>}
   {url&&<img src={url} alt="" hidden={loaded!==url} onLoad={()=>setLoaded(url)} onError={()=>setLoaded(undefined)} decoding="async"/>}
 </span>;
}
export type BattleAction098={id:string;label:string;cost?:number;enabled?:boolean;reason?:string;note?:string;art?:string;magicLabel?:string};
type Vitals={hp:number;maxHp:number;stamina:number;maxStamina:number};
type Intent={id?:string;label:string;tip?:string};
export type Pulse098={id:string;kind:string;side:"hero"|"enemy";label:string};
export function battlePulse(event?:TurnEvent):Pulse098|undefined{
 if(!event)return;
 const side=event.target==="enemy"?"enemy":"hero";
 const n=event.amount;
 let label:string;
 switch(event.type){
  case "damage":if(!n)return;label=(event.source==="poison"?"Яд ":"")+"−"+n+" здоровья";break;
  case "heal":if(!n)return;label="+"+n+" здоровья";break;
  case "block":label="Блок";break;
  case "dodge":label="Уклонение";break;
  case "opening":label="Брешь";break;
  case "poison":label="Отравление";break;
  case "item_debit":label="Припас использован";break;
  case "wear":label="Износ оружия";break;
  case "victory":label="Победа";break;
  case "defeat":label="Поражение";break;
  default:return;
 }
 return {id:event.id,kind:event.type,side,label};
}
export function ridgePulses098(key:string,old:{player:Vitals;enemy:{hp:number}},next:{player:Vitals;enemy:{hp:number}}):Pulse098[]{
 const out:Pulse098[]=[];
 for(const [side,a,b] of [["hero",old.player.hp,next.player.hp],["enemy",old.enemy.hp,next.enemy.hp]] as const){
  if(a===b)continue;
  const delta=b-a;
  out.push({id:key+":"+side,kind:delta>0?"heal":"damage",side,label:`${delta>0?"+":"−"}${Math.abs(delta)} здоровья`});
 }
 return out;
}
export function RidgeActor098({identity,action,pulse}:{identity:HeroIdentity;action?:string;pulse?:Pulse098}){
 const sprite=heroFrame(identity,"right",heroPose("active",action as ActionId|undefined,undefined,undefined));
 const mark=(gear:ReturnType<typeof heldWeapon>,slot:string)=>gear&&<img className="battle098-ridge-held" alt="" data-held={gear.code} data-slot={slot}
  src={gear.url} style={{left:`${gear.x/sprite.width*100}%`,top:`${gear.y/sprite.height*100}%`,width:`${gear.scale*44}%`,transform:`translate(-50%,-75%) rotate(${gear.angle}rad)`}}/>;
 return <div className="battle098-ridge-actor" data-move={action} data-reaction={pulse?.kind} aria-hidden="true">
   <i/><div><img src={sprite.url} alt="" width={sprite.width} height={sprite.height} decoding="async"/>{mark(heldWeapon(identity,sprite),"weapon")}{mark(heldShield(identity,sprite),"shield")}</div>
 </div>;
}
function BattleMeter100({label,value,max,kind}:{label:string;value:number;max:number;kind:"health"|"energy"}){
 const meter=<GameMeter label={label} value={value} max={max} kind={kind} compact/>;
 return <span className="battle100-meter">{meter}</span>;
}
type P={
 backdrop:ReactNode;region:string;enemy:{id?:string;name:string;hp:number;maxHp:number;intent:Intent;hideHP?:boolean};player:Vitals;
 actions:BattleAction098[];onAction:(id:string)=>void;locked?:boolean;working?:boolean;
 notice?:string;statusNotice?:string;phase?:string;round?:number;opening?:boolean;details?:ReactNode;error?:ReactNode;feedback?:string|null;traitNotice?:string|null;magicNotice?:string|null;magicVisual?:{key:string;code?:string};
 effects?:{id:string;label:string;turnsRemaining:number}[];pulses?:Pulse098[];condition?:number|null;drawer?:ReactNode;
 onSync?:()=>void;syncing?:boolean;drawerOpen?:boolean;wornGear?:readonly Gear[];hook?:"data-action"|"data-hunt-action"|"data-ridge-action";
};
export function Battle098({backdrop,region,enemy,player,actions,onAction,locked,working,notice,statusNotice,phase,round,opening,details,error,feedback,traitNotice,magicNotice,magicVisual,effects,pulses,condition,drawer,onSync,syncing,drawerOpen,wornGear,hook="data-action"}:P){
 const [info,showInfo]=useState(false),[scrollNeeded,setScrollNeeded]=useState(false),id=useId();
 const leshy=enemy.id==="leshy_bonebreaker";
 const root=useRef<HTMLElement>(null),top=useRef<HTMLDivElement>(null),bottom=useRef<HTMLDivElement>(null),scroll=useRef<HTMLDivElement>(null);
 useLayoutEffect(()=>{
  const panel=scroll.current;if(!panel)return;
  const measure=()=>setScrollNeeded(panel.scrollHeight>panel.clientHeight+1);measure();
  if(typeof ResizeObserver==="undefined")return;
  const observer=new ResizeObserver(measure);observer.observe(panel);for(const child of panel.children)observer.observe(child);
  return()=>observer.disconnect();
 },[actions.length,drawerOpen,info,error,drawer!=null]);
 // Measure the actual free field after all warnings, sparks, safe-area
 // insets and action rows are laid out. One observer, no animation timer.
 useLayoutEffect(()=>{
  if(!leshy||!root.current||!top.current||!bottom.current)return;
  const r=root.current,t=top.current,b=bottom.current;
  const place=()=>{
   const base=r.getBoundingClientRect();
   const y=Math.max(0,Math.ceil(t.getBoundingClientRect().bottom-base.top+4));
   const end=Math.min(base.height,Math.floor(b.getBoundingClientRect().top-base.top-4));
   const h=Math.max(0,end-y),layout=leshyComposition179(base.width,h);
   r.style.setProperty("--leshy179-stage-top",y+"px");
   r.style.setProperty("--leshy179-stage-height",h+"px");
   r.style.setProperty("--leshy179-floor",layout.floor+"px");
   r.style.setProperty("--leshy179-hero-x",layout.heroXs[0]+"px");
   r.style.setProperty("--leshy179-hero-height",layout.heroHeight+"px");
   // Shrine foreground at approximately 90% of this accepted landscape:
   // align the actors' feet to the dirt in front of the stone circle.
   r.style.setProperty("--leshy179-background-height",Math.min(base.height,Math.max(y+h,(y+layout.floor)/.90))+"px");
   r.dataset.leshyStageTop=String(y);r.dataset.leshyStageHeight=String(h);
  };
  place();
  if(typeof ResizeObserver==="undefined")return;
  const observer=new ResizeObserver(place);observer.observe(r);observer.observe(t);observer.observe(b);
  return()=>observer.disconnect();
 },[leshy]);
 const intentLabel=leshy?enemy.intent.label.replace(/^Леший(?:-Костолом)?\s*[:—–]?\s+/iu,"").replace(/^./u,ch=>ch.toLocaleUpperCase("ru")):enemy.intent.label;
 const paidOffer=actions.find(a=>a.id==="incantation")?.magicLabel;
 const passiveAction=actions.find(a=>a.id!=="incantation"&&a.magicLabel);
 const paidPrice=paidOffer&&passiveAction?paidOffer+" · Также при: "+(smallLabel[passiveAction.id]??passiveAction.id):paidOffer;
 const danger=enemy.intent.id==="heavy"||["pounce","dive","thrust","feint","swing","bell","rampage","leshy_cleave","leshy_sweep","leshy_stomp","leshy_wood_shards","leshy_root_grab","leshy_root_crush","leshy_shatter","leshy_ravage"].includes(enemy.intent.id??"");
 const protective=enemy.intent.id==="brace"||enemy.intent.id==="guard"||enemy.intent.id==="leshy_support";
 const why=(a:BattleAction098)=>a.reason??(a.enabled===false?(a.cost!=null&&a.cost>player.stamina?"Не хватает сил":"Действие недоступно"):undefined);
 return <section ref={root} className="battle098" data-battle098="active" data-battle117="live" data-leshy179-battle={leshy||undefined} data-battle100-art="d1" data-art100="battle" data-art101="battle" aria-label="Сражение" onKeyDown={e=>{if(e.key==="Escape"&&info){e.stopPropagation();showInfo(false);}}}>
  <div className="battle098-world" aria-hidden="true"><div className="battle098-ridge-fx" key={pulses?.find(p=>p.side==="enemy")?.id??"no-reaction"} data-hit={pulses?.some(p=>p.side==="enemy"&&p.kind==="damage")||undefined}/>{backdrop}{magicVisual&&!document.hidden&&<i key={magicVisual.key} className="magic202-flash" data-seal={magicVisual.code??"seal"} aria-hidden="true"/>}</div>
  <div ref={top} className="battle098-top">
   <header className="battle098-heading">
    <div><small>{leshy?"Глава VIII":region}{typeof round==="number"&&round>0?` · Ход ${round}`:""}</small><h1>{enemy.name}</h1></div>
    <GameMedallion className="battle098-info" icon={<TravelIcon name="note"/>} aria-label="Сведения о бое" aria-expanded={info} aria-controls={info?id:undefined} onClick={()=>showInfo(v=>!v)}/>
   </header>
   {!enemy.hideHP&&<div className="battle098-enemy">
    <BattleMeter100 label="Здоровье противника" value={enemy.hp} max={enemy.maxHp} kind="health"/><b aria-label="Здоровье противника">{enemy.hp}/{enemy.maxHp}</b>
   </div>}
   <div className="battle098-intent" data-danger={danger||undefined} data-intent={enemy.intent.id}>
    <BattleGlyph id={danger?"heavy":protective?"guard":"attack"}/>
    <div><small>{phase??"Намерение"}</small><strong>{intentLabel}</strong></div>
    {opening&&<em>Брешь</em>}
   </div>
   {notice&&<p className="leshy179-art-note" role="status">{notice}</p>} {statusNotice&&<p className="leshy179-root-note" role="status">{statusNotice}</p>}
  </div>

  {info&&<aside id={id} className="battle098-sheet" aria-label="Сведения о бое">
   <strong>{enemy.intent.label}</strong>{enemy.intent.tip&&<p>{enemy.intent.tip}</p>}
   {details}{feedback&&<p>{feedback}</p>}
   {!!wornGear?.length&&<section className="battle118-gear" aria-label="Надетая экипировка">
    <b>Надето</b>{wornGear.map((gear,i)=><div key={gear.code+":"+i} data-worn118={gear.code}>
     <Goods code={gear.code} name={leshy?undefined:gear.name}/>
     {gear.condition!=null&&<small>{gear.condition===0?"Сломано":"Прочность: "+gear.condition}</small>}
    </div>)}
   </section>}
   {condition!=null&&<p>{condition===0?"Оружие сломано":`Прочность оружия: ${condition}`}</p>}
   <ul>{actions.map(a=><li key={a.id}><BattleGlyph id={a.id} code={a.art}/><div><b>{a.label}</b>{why(a)||a.note||how[a.id]?<p>{why(a)??a.note??how[a.id]}</p>:null}</div>
    {a.cost!=null&&<small>{a.cost} сил</small>}</li>)}</ul>
  </aside>}
  <div ref={bottom} className="battle098-bottom">
   <div className="battle100-instruments">
   <div className="battle098-vitals">
    {([["Здоровье",player.hp,player.maxHp,"health","life"],["Силы",player.stamina,player.maxStamina,"energy","energy"]] as const).map(([label,hp,max,kind,icon])=>
     <div key={label} data-stat={kind}><span className="battle098-glyph">{kind==="energy"?<EnergyIcon220 size={22}/>:<BattleGlyph id={icon}/>}</span><span><b>{label} {hp}/{max}</b><BattleMeter100 label={label} value={hp} max={max} kind={kind}/></span></div>)}
   </div>
   <SparksHud/>
   {error&&<div className="battle098-error battle098-inline-error">{error}</div>}
   <div className="battle098-log" tabIndex={0} aria-label="Последствия и эффекты">
   <div className="battle098-signals" aria-live="polite">
    {(magicNotice||paidPrice)&&<span className="magic202-price" title={magicNotice??paidPrice}>{magicNotice??paidPrice}</span>}
    {traitNotice?<span className="battle098-feedback battle169-feedback" data-trait169-proc title={traitNotice}>{traitNotice}</span>:pulses?.length?pulses.slice(0,3).map(p=><span className="battle098-pulse" key={p.id} data-side={p.side} data-reaction={p.kind}>{p.label}</span>):feedback&&!magicNotice?<span title={feedback} className="battle098-feedback">{feedback}</span>:null}
   </div>
   {!!effects?.length&&<div className="battle098-effects" aria-label="Действующие эффекты">{effects.map(e=><span key={e.id} data-effect={e.id}>{e.label} · {e.turnsRemaining}</span>)}</div>}
   </div>
   <div ref={scroll} className="battle098-scroll" tabIndex={0} aria-label="Панель боевых действий; прокрутите при необходимости">
   <div className="battle098-actions" aria-label="Действия в бою" aria-busy={working} data-count={actions.length}>
    {actions.map(a=>{
     const actionTitle=[a.label,a.cost!=null?`${a.cost} сил`:null,why(a)].filter(Boolean).join(" · ");
     return <GameButton key={a.id} {...{[hook]:a.id}} data-battle-action={a.id}
      tone={a.id==="retreat"?"danger":a.id==="attack"||a.id==="heavy"?"primary":"quiet"} className="battle098-action"
      icon={<BattleGlyph id={a.id} code={["use","field_wrap","tonic"].includes(a.id)?a.art:undefined}/>} disabled={locked||working||a.enabled===false}
      aria-expanded={a.id==="use"?drawerOpen:undefined} aria-label={actionTitle} title={actionTitle} onClick={()=>onAction(a.id)}>
      <span>{(a.id==="rest"?"Отдых":leshy&&a.id==="retreat"?"Отход":leshy&&a.id==="field_wrap"?"Бинт":leshy&&a.id==="lure"?"Отвлечь":undefined)??(a.id==="incantation"?"Наговор":smallLabel[a.id]??a.label)}</span>{a.cost!=null&&a.cost>0&&<small><EnergyIcon220 size={13}/> {a.cost} сил</small>}
     </GameButton>;
    })}
   </div>
   {drawer}
   </div>
   {(onSync||scrollNeeded)&&<div className="battle098-footer">{onSync&&<button type="button" className="battle098-resync" onClick={onSync} disabled={syncing} aria-label="Сверить бой с сервером без хода">{syncing?"Сверка…":"Сверить бой"}</button>}{scrollNeeded&&<small aria-label="Прокрутите панель действий">⇅<span> Действия</span></small>}</div>}
   </div>
  </div>
 </section>;
}
export function BattleSupplies098({children}:{children:ReactNode}){
 return <div className="battle098-pouch" aria-label="Взятые припасы">{children}</div>;
}
export function BattleSupply098({code,name,count,reason,disabled,onClick}:{code:string;name:string;count:number;reason?:string;disabled:boolean;onClick:()=>void}){
 return <GameButton className="battle098-supply" disabled={disabled} onClick={onClick} icon={<ItemMark code={code} fallback="✚"/>}>
  <span>{name} ×{count}{reason&&<small>{reason}</small>}</span>
 </GameButton>;
}
