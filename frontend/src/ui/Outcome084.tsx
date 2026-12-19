import {useState} from "react";
import ridgeVictory from "../ridge067/art/ridge_terrain_main.webp";
import {Goods} from "./Artwork";
import "./outcome084.css";

export type OutcomeKind="victory"|"defeat"|"retreat"|"home"|"trophy";
type Region="mire"|"ridge";
const title:Record<OutcomeKind,string>={victory:"Победа",defeat:"Поражение",retreat:"Отступление",home:"Возвращение в схрон",trophy:"Редкий трофей"};
const arts={
 victory_mire:"/assets/042/bg_rotting_marsh.webp",
 victory_ridge:ridgeVictory,
 defeat:"/assets/042/bg_night_thicket.webp",
 retreat:"/assets/042/bg_rotting_marsh.webp",
 return_home:"/assets/01_izba_day.jpg",
 rare_trophy:"/assets/042/bg_ancient_sanctum.webp",
};
function PlaquePicture({stem}:{stem:keyof typeof arts}){
 const optional=(import.meta.env.VITE_SHRON_BESTIARY084_ART==="1"||import.meta.env.VITE_OUTCOME084_PRIVATE_ART==="1")?"/assets/outcome084-private/outcome_"+stem+".webp":null;
 const [failed,fail]=useState(false);
 const [fallbackFailed,failFallback]=useState(false);
 return fallbackFailed?null:<img alt="" src={failed||!optional?arts[stem]:optional} decoding="async" loading="eager"
   onError={()=>optional&&!failed?fail(true):failFallback(true)}/>;
}

export function Outcome084({kind,region,enemyId,label,trophy,compact=false}:{kind:OutcomeKind;region?:Region;enemyId?:string;label?:string;trophy?:{name:string;code?:string};compact?:boolean}){
 if(kind==="trophy"&&!trophy)return null;
 if(kind==="victory"&&!region)return null;
 const stem=kind==="victory"?(region==="mire"?"victory_mire":"victory_ridge"):kind==="home"?"return_home":kind==="trophy"?"rare_trophy":kind;
 return <section className="outcome084" data-outcome084={kind} data-compact={compact||undefined} aria-label={title[kind]}>
   <PlaquePicture key={stem} stem={stem}/>
   <div className="outcome084-copy">
     <strong>{title[kind]}</strong>
     {trophy?.code&&<Goods code={trophy.code}/>}
     {(trophy?.name||label)&&<small>{trophy?.name??label}</small>}
   </div>
   {enemyId&&!compact&&<button type="button" className="outcome084-bestiary" aria-label="Открыть бестиарий"
     onClick={()=>window.dispatchEvent(new CustomEvent("shron:open-bestiary-084",{detail:enemyId}))}>Бестиарий</button>}
 </section>;
}
