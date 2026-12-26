import { useRef, type ReactNode } from "react";
import { Goods } from "./Artwork";
import "../styles/expedition-map.css";

export type Region = {
  routeIndex?:number; storyOnly?:boolean;
  id?:string; name:string; tier:number; enemy:string; lock:string; step?:number; main?:boolean;
  purpose?:string; countNeeded?:number; clueRequired?:boolean; clueFound?:boolean;
  loot?:{code:string;name:string}[]; hints?:string[];
};

const art:Record<string,string>={
 "Чернолесье":"forest","Гнилая топь":"mire","Заброшенный погост":"crosses","Каменная межа":"stones",
 "Мёртвая деревня":"village","Затопленная мельница":"mill","Капище расколотого Идола":"idol","Разлом под корнями":"rift",
};

const landscape:Record<string,string>={
 "Чернолесье":"forest_camp","Гнилая топь":"rotting_marsh","Заброшенный погост":"burnt_graveyard",
 "Мёртвая деревня":"abandoned_well","Капище расколотого Идола":"ancient_sanctum",
};

const mapArt=(name:string)=>"/assets/0510/"+(art[name]||"parchment")+".jpg";
const regionArt=(name:string)=>landscape[name]?"/assets/042/bg_"+landscape[name]+".webp":mapArt(name);

type Gear = {weapon:boolean;armor:boolean};

export function gearNeed(place:Region,gear:Gear) {
 return place.tier>=3&&!gear.weapon?"Надень исправное оружие лучше дубины":
        place.tier>=4&&!gear.armor?"Надень исправную броню":"";
}

/** Existing road projection and the already-loaded, server-confirmed inventory.
 * No second inventory read, and these rows never grant departure by themselves. */
export function routeRequirements141(place:Region,completed:number,gear:Gear) {
 return [
  ...(place.countNeeded?[{label:`Зачтено походов: ${Math.min(completed,place.countNeeded)} из ${place.countNeeded}`,met:completed>=place.countNeeded}]:[]),
  ...(place.clueRequired?[{label:"Найти след Хранителей на Меже или Погосте",met:!!place.clueFound}]:[]),
  ...(place.tier>=3?[{label:"Исправное оружие лучше стартовой дубины",met:gear.weapon}]:[]),
  ...(place.tier>=4?[{label:"Экипированная исправная броня",met:gear.armor}]:[])
 ];
}

export function recommendedRegion(regions:Region[],completed:number) {
 const shrine=regions.find(place=>place.clueRequired);
 if(completed>=3&&shrine&&!shrine.clueFound){
   return Math.max(0,regions.findIndex(place=>place.name==="Заброшенный погост"));
 }
 const available=regions.flatMap((place,i)=>place.main&&!place.lock?[i]:[]);
 return available.at(-1) ?? 0;
}

function scrollWithinPanel(target:HTMLElement|null){
 if(!target)return;
 const scroller=target.closest(".story-panel");
 if(scroller) scroller.scrollTop+=target.getBoundingClientRect().top-scroller.getBoundingClientRect().top-6;
 else target.scrollIntoView({block:"start",behavior:"instant"});
}

export function ExpeditionMap({regions,region,completed,gear,pick,children}:{
 regions:Region[];region:number;completed:number;gear:Gear;pick:(i:number)=>void;children:ReactNode;
}){
 const selected=regions[region];
 const details=useRef<HTMLDivElement>(null);
 const mapHeading=useRef<HTMLHeadingElement>(null);
 const steps=[...new Set(regions.map(place=>place.step??place.tier))].sort((a,b)=>a-b);
 const next=recommendedRegion(regions,completed);
 const missing=gearNeed(selected,gear);
 const routeStatus=(place:Region)=>place.lock?"Закрыто":gearNeed(place,gear)?"Нужно снаряжение":"Доступно";
 const destination=(place:Region,i:number)=><button type="button" key={place.name} className="region-stop"
   data-stop={place.main?"main":"branch"} data-locked={!!place.lock} aria-pressed={i===region} onClick={event=>{
     pick(i);
     const keyboard=event.detail===0;
     requestAnimationFrame(()=>{
       scrollWithinPanel(details.current);
       if(keyboard) details.current?.focus({preventScroll:true});
     });
   }}>
   <img alt="" src={mapArt(place.name)} width="150" height="96" decoding="async"/>
   <span>{place.name}</span><small>{i===next?(gearNeed(place,gear)?"Цель · ":"Совет · "):""}{place.tier}/4 · {routeStatus(place)}</small>
 </button>;
 return <>
   <h2 ref={mapHeading} tabIndex={-1}>Карта долины</h2>
   <p className="map-intro">Иди по сюжетной дороге или выбери любую открытую тропу.</p>
   <div className="map-key"><b>Сюжетная дорога</b><span>Боковые тропы</span></div>
   <ol className="region-map" aria-label="Маршруты долины">
     {steps.map(step=>{
       const places=regions.map((place,i)=>({place,i})).filter(({place})=>(place.step??place.tier)===step)
       const main=places.find(({place})=>place.main)??places[0];
       const sides=places.filter(({i})=>i!==main.i);
       return <li key={step} data-step={step}>
         <div className="main-road">{destination(main.place,main.i)}</div>
         {!!sides.length&&<div className="side-roads">{sides.map(({place,i})=>destination(place,i))}</div>}
       </li>
     })}
   </ol>
   <div className="danger-band region-detail" ref={details} tabIndex={-1} aria-live="polite">
     <div className="region-plate" aria-hidden="true">
       <img alt="" src={regionArt(selected.name)} width="320" height="90" decoding="async"/>
     </div>
     <div className="region-title">
       <div><strong>{selected.name}</strong> · Опасность {selected.tier}/4
         <small>{selected.enemy} · Зачтено маршрутов: {completed}</small></div>
       <button type="button" className="back-to-map" onClick={()=>{
         scrollWithinPanel(mapHeading.current);
         mapHeading.current?.focus({preventScroll:true});
       }}>К карте</button>
     </div>
     {selected.purpose&&<p>{selected.purpose}</p>}
     {!!selected.loot?.length&&<div className="map-finds">
       <small>Что можно найти <em>(не гарантировано)</em></small>
       <ul>{selected.loot.map(item=><li key={item.code}><Goods code={item.code} name={item.name}/></li>)}</ul>
     </div>}
     {!!selected.hints?.length&&<div className="map-hints">
       <small>Сюжетные следы здесь</small>{selected.hints.map(h=><p key={h}>{h}</p>)}
     </div>}
     {(!!selected.countNeeded||selected.clueRequired||selected.tier>=3)&&<ul className="map-unlocks" aria-label="Требования">
       {!!selected.countNeeded&&<li data-met={completed>=selected.countNeeded}>
        Зачтённые маршруты: {completed>=selected.countNeeded?"выполнено":completed+"/"+selected.countNeeded}</li>}
       {selected.clueRequired&&<li data-met={!!selected.clueFound}>
        {selected.clueFound?"След Хранителей найден":"Найди след Хранителей на Меже или Погосте"}</li>}
       {selected.tier>=3&&<li data-met={gear.weapon}>Исправное оружие лучше стартовой дубины</li>}
       {selected.tier>=4&&<li data-met={gear.armor}>Исправная броня</li>}
     </ul>}
     {selected.lock&&!selected.countNeeded&&!selected.clueRequired&&<p>{selected.lock}</p>}
   </div>
   {selected.lock||missing?<p className="route-blocked">{selected.lock?"Эта дорога пока закрыта.":missing+" · открой сумку в избе."}</p>:children}
 </>;
}
