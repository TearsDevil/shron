import type {Trait169} from "../types/game";
import {TraitCard169,RareReveal169} from "./Trait169";
import {displayRarity} from "./rarity160";
import {GameRarity} from "./GameUi096";
import {Frame681} from "./gameKit681/GameKit681";
import {useState,type ReactNode} from "react";
import ridgeVictory from "../ridge067/art/ridge_terrain_main.webp";
import type {Battle,TurnEvent} from "../combat061/api";
import {Goods,itemName} from "./Artwork";
import {GameMedallion} from "./GameUi096";
import {TravelIcon,type TrailIconName} from "./TrailIcon095";
import "./outcome084.css";
import "./outcome702.css";

export type OutcomeKind="victory"|"defeat"|"death"|"retreat"|"home"|"trophy";
type Region="mire"|"ridge"|"edge";
type Focus={name:string;code?:string;art?:ReactNode;quantity?:number;guaranteed?:boolean};
const title:Record<OutcomeKind,string>={victory:"Победа",defeat:"Поражение",death:"Гибель",retreat:"Отступление",home:"Возвращение в схрон",trophy:"Редкий трофей"};
const motifs:Record<OutcomeKind,TrailIconName>={victory:"blade",defeat:"fire",death:"fire",retreat:"back",home:"home",trophy:"bag"};
const arts={
 victory_mire:"/assets/042/bg_rotting_marsh.webp",
 victory_ridge:ridgeVictory,
 victory_edge:"/assets/042/bg_ancient_sanctum.webp",
 defeat:"/assets/042/bg_night_thicket.webp",
 retreat:"/assets/042/bg_rotting_marsh.webp",
 return_home:"/assets/01_izba_day.jpg",
 rare_trophy:"/assets/042/bg_ancient_sanctum.webp",
};
function PlaquePicture({stem}:{stem:keyof typeof arts}){
 const optional=stem!=="victory_edge"&&(import.meta.env.VITE_SHRON_BESTIARY084_ART==="1"||import.meta.env.VITE_OUTCOME084_PRIVATE_ART==="1")?"/assets/outcome084-private/outcome_"+stem+".webp":null;
 const [failed,fail]=useState(false);
 const [fallbackFailed,failFallback]=useState(false);
 return fallbackFailed?null:<img alt="" src={failed||!optional?arts[stem]:optional} decoding="async" loading="eager"
   onError={()=>optional&&!failed?fail(true):failFallback(true)}/>;
}

export function Outcome084({kind,region,enemyId,label,trophy,compact=false,note,children}:{
 kind:OutcomeKind;region?:Region;enemyId?:string;label?:string;trophy?:Focus;compact?:boolean;note?:string;children?:ReactNode;
}){
 if(kind==="trophy"&&!trophy)return null;
 if(kind==="victory"&&!region)return null;
 const trophyArt=trophy?.art??(trophy?.code&&<Goods code={trophy.code} name={trophy.name}/>);
 const stem=kind==="death"?"defeat":kind==="victory"?(region==="mire"?"victory_mire":region==="ridge"?"victory_ridge":"victory_edge"):kind==="home"?"return_home":kind==="trophy"?"rare_trophy":kind;
 return <Frame681 as="section" tone="leather" className="outcome084 outcome702" data-outcome084={kind} data-compact={compact||undefined} aria-label={title[kind]}>
  <div className="outcome084-banner">
   <PlaquePicture key={stem} stem={stem}/>
   <span className="outcome084-motif"><TravelIcon name={motifs[kind]}/></span>
   {trophy&&trophyArt&&<span className="outcome084-icon">
     {trophyArt}
     {typeof trophy.quantity==="number"&&trophy.quantity>0&&<b>×{trophy.quantity}</b>}
   </span>}
   <div className="outcome084-copy">
     <strong>{title[kind]}</strong>
     {(trophy?.name||label)&&<small>{trophy?.name??label}</small>}
     {trophy?.guaranteed&&<small>Получен по гарантии</small>}
   </div>
   {enemyId&&kind!=="trophy"&&<GameMedallion className="outcome084-bestiary" aria-label="Открыть бестиарий" title="Открыть бестиарий"
     icon={<TravelIcon name="note"/>}
     onClick={()=>window.dispatchEvent(new CustomEvent("shron:open-bestiary-084",{detail:enemyId}))}/>}
  </div>
  {(note||children)&&<div className="outcome084-summary">
   {note&&<p className="outcome084-note">{note}</p>}
   {children}
  </div>}
 </Frame681>;
}

export function OutcomeAward084({name,art,granted,children,className,theme}:{
 name:string;art:ReactNode;granted:boolean;children?:ReactNode;className:string;theme:string;
}){
 return <section className={className+" outcome084-award inv080 inv080-story-trophy"} data-inventory-art={theme}
   data-granted={granted} aria-label="Сюжетная награда">
  {art}
  <div><small>{granted?"Трофей получен · ×1":"Трофей ещё не получен"}</small>
   <h2>{name}</h2>{children}
  </div>
 </section>;
}
export function OutcomeLoot084({items}:{items:readonly {code:string;name:string;quantity:number;rarity?:string;display_rarity?:string;art_code?:string;variant?:string;trait169?:Trait169}[]}){
 const rows=items.filter(item=>item.quantity>0);
 return rows.length>0&&<section className="outcome084-loot" aria-label="Добыча">
   <h3>Добыча</h3><ul>{rows.map(item=><li key={item.variant??item.code}>
    <div className="outcome702-loot-art"><Goods code={item.code} name={item.name} rarity={displayRarity(item)} artCode={item.art_code} variant={item.variant}/> <b>×{item.quantity}</b></div>{displayRarity(item)!=="COMMON"&&<GameRarity code={displayRarity(item)}/>}<RareReveal169 rarity={displayRarity(item)}/><TraitCard169 trait={item.trait169} heading="Свойство находки"/>
   </li>)}</ul>
 </section>;
}

function turnDetail(event:TurnEvent){
 if(event.target==="player"&&event.type==="damage"&&event.amount)return `Урон герою: ${event.amount}`;
 if(event.target==="player"&&event.type==="heal"&&event.amount)return `Вылечено здоровья: ${event.amount}`;
 if(event.target==="player"&&event.type==="stamina"&&event.before!=null&&event.after!=null&&event.before!==event.after)return `Силы: ${event.before} → ${event.after}`;
 if(event.target==="item"&&event.code&&event.type==="item_debit"&&event.amount)return `${itemName(event.code)} · потрачено ${event.amount}`;
 if(event.target==="item"&&event.type==="wear"&&event.before!=null&&event.after!=null&&event.before!==event.after)
  return `${event.code?itemName(event.code):"Броня"} · прочность ${event.before} → ${event.after}`;
}
export function OutcomeTurn084({battle}:{battle?:Battle}){
 if(!battle||battle.status==="active"||battle.status==="ready")return null;
 const events=(battle.turnEvents??[]).filter(event=>event.revision===battle.revision)
  .flatMap(event=>{const detail=turnDetail(event);return detail?[{id:event.id,detail}]:[]});
 const effects=(battle.player.effects??[]).filter(effect=>effect.turnsRemaining>0);
 if(!events.length&&!effects.length)return null;
 return <details className="outcome084-details">
   <summary>Последний ход</summary>
   <ul>{events.map(({id,detail})=><li key={id}>{detail}</li>)}
    {effects.map(effect=><li key={effect.id}>{effect.label} · осталось ходов: {effect.turnsRemaining}</li>)}
   </ul>
 </details>;
}
