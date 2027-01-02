import {Action681} from "../ui/gameKit681/GameKit681";
import "../ui/storage682.css";
import "../ui/visual678.css";
import React,{useEffect,useLayoutEffect,useRef,useState} from "react";
import {createPortal} from "react-dom";
import {request} from "../api/client";
import {GameHeading,GameMedallion,GameWindow,GameNotice} from "../ui/GameUi096";
import type {Point} from "./LivingWorldStage";
import {stagePoint219r1} from "./roomComposition219r1";
import "./storageRoom648.css";
export type StorageProjection648={enabled:boolean;canEnter:boolean;canExit:boolean};
type Slot={slot:number;name:string|null;isOwner:boolean;displayCount:number;point:Point};
type View={enabled:boolean;admissionOpen:boolean;slots:Slot[]};

const newArt="/assets/workshop097/",oldArt=newArt;
type Layout={base:Point;width:number;height:number};
const chestLayout:Layout[]=[
 {base:[237,568],width:52,height:38},{base:[200,603],width:60,height:44},{base:[156,643],width:70,height:51},{base:[110,688],width:80,height:58},{base:[66,739],width:92,height:67},
 {base:[412,568],width:52,height:38},{base:[435,605],width:60,height:44},{base:[455,645],width:70,height:51},{base:[480,692],width:80,height:58},{base:[492,744],width:92,height:67}
];

export default function StorageRoom648({token,covered,disabled,onSlot,onMove,chestOpen,heroPosition,compactCamera}:{token:string;covered:boolean;disabled:boolean;onSlot:(slot:number,point:Point)=>void;onMove:(action:string)=>void;chestOpen:boolean;heroPosition:Point;compactCamera:boolean}){
 const [view,setView]=useState<View>(),[list,setList]=useState(false),[error,setError]=useState("");
 const indexButton=useRef<HTMLButtonElement>(null);
 // The station shortcut remains available where the real HUD stops. Neither
 // world coordinates nor the chest hitboxes are changed to make room.
 useLayoutEffect(()=>{
  const button=indexButton.current,header=document.querySelector<HTMLElement>(".hud218-header"),footer=document.querySelector<HTMLElement>("footer.home");
  const stage=button?.offsetParent as HTMLElement|null;
  if(!button||!stage)return;
  const position=()=>{
   const bounds=stage.getBoundingClientRect(),top=(header?.getBoundingClientRect().bottom??bounds.top)-bounds.top+6;
   const bottom=Math.min(footer?.getBoundingClientRect().top??bounds.bottom,bounds.bottom)-bounds.top-button.getBoundingClientRect().height-6;
   button.style.top=Math.max(0,Math.min(Math.max(top,bounds.height*.31),Math.max(top,bottom)))+"px";
  };
  const observer=new ResizeObserver(position);observer.observe(stage);if(header)observer.observe(header);if(footer)observer.observe(footer);
  position();window.addEventListener("resize",position);window.visualViewport?.addEventListener("resize",position);
  return()=>{observer.disconnect();window.removeEventListener("resize",position);window.visualViewport?.removeEventListener("resize",position)};
 },[]);
 useEffect(()=>{if(covered)return;const c=new AbortController(),t=window.setTimeout(()=>c.abort(),8000);
  setError("");request<View>("/hut/personal-storage612/scene",token,undefined,c.signal).then(r=>{if(!c.signal.aborted)setView(r)}).catch(e=>{if(!c.signal.aborted){setView(undefined);setError(String(e.message||"Сундуки недоступны"))}}).finally(()=>clearTimeout(t));return()=>{c.abort();clearTimeout(t)};
 },[token,covered]);
 const select=(slot:Slot)=>{const target=!slot.name&&view?.admissionOpen&&!view.slots.some(x=>x.isOwner)?view.slots.find(x=>!x.name)??slot:slot;setList(false);onSlot(target.slot,target.point)};
 const style=(p:Point,w:number,h:number,depth=p[1])=>{const room=compactCamera?"storage_648_compact":"storage_648",q=stagePoint219r1(room,p),z=stagePoint219r1(room,[p[0],depth]);return {left:q[0]/5.4+"%",top:q[1]/9.6+"%",width:w/5.4+"%",height:h*(compactCamera?1:1.2)/9.6+"%",zIndex:Math.round(z[1])}};
 const blocked=covered||disabled;
 const near=view?.slots.reduce<Slot|undefined>((best,s)=>Math.hypot(heroPosition[0]-s.point[0],heroPosition[1]-s.point[1])<=32&&(!best||Math.hypot(heroPosition[0]-s.point[0],heroPosition[1]-s.point[1])<Math.hypot(heroPosition[0]-best.point[0],heroPosition[1]-best.point[1]))?s:best,undefined);
 return <>
  {/* The baked arch is the actual return passage, not a second pasted stair. */}
  <button type="button" className="workshop648-portal" data-workshop648-fixture="exit" aria-label="Вернуться в сырую клеть" style={style([333,539],111,122)} disabled={blocked} onClick={e=>{e.stopPropagation();onMove("storage648:exit")}}><span>В клеть · лестница</span></button>
  <img className="workshop648-decor" alt="" src={newArt+"hanging_herbs.webp"} style={style([102,482],58,92,400)} decoding="async"/>
  <img className="workshop648-decor workshop648-lantern" alt="" src={newArt+"floor_lantern.webp"} style={style([14,883],48,112,883)} decoding="async"/>
  {chestLayout.map((layout,i)=>{const slot=view?.slots.find(s=>s.slot===i+1);const p=layout.base,w=layout.width,h=layout.height;
   // The wall-attached display cabinet stays behind its floor chest. Five
   // dots represent confirmed occupied references, not fake cloned items.
   const shelf:[number,number]=[p[0]+(i<5?-2:2),p[1]-h-8];
   return <React.Fragment key={i}>
    <span aria-hidden="true" className="workshop648-showcase" style={style(shelf,w*.8,w*.77,p[1]-h-10)}>
      <img src={oldArt+"showcase_empty.webp"} alt="" decoding="async"/><span className="workshop648-showcount">{Array.from({length:5},(_,j)=><i key={j} data-filled={j<(slot?.displayCount??0)||undefined}/>)}</span>
    </span>
    <button type="button" className="workshop648-prop workshop648-chest" data-workshop648-slot={i+1} data-own={slot?.isOwner||undefined} data-near={near?.slot===i+1||undefined} data-free={!slot?.name||undefined} style={style(p,w*.78,h*.65)} aria-label={`Сундук ${i+1}: ${slot?.name||"свободное место"}${slot?.isOwner?", свой":""}`}
      disabled={blocked||!view?.enabled||!slot} onClick={e=>{e.stopPropagation();if(slot)select(slot)}}>
      <img className="workshop648-object" src={oldArt+"chest_closed.webp"} alt="" decoding="async"/>
      <span className="workshop648-nameplate" title={slot?.name||"Свободен"}><b>{slot?.name||"№ "+(i+1)}</b><small>№ {i+1} · Витрина {slot?.displayCount??0}/5</small></span>
    </button>
   </React.Fragment>
  })}
  <button type="button" className="workshop648-prop workshop648-bench" data-workshop648-fixture="bench" aria-label="Верстак мастерской" style={style([235,848],166,110)} disabled={blocked} onClick={e=>{e.stopPropagation();onMove("storage648:bench")}}><img className="workshop648-object" alt="" src={newArt+"workbench.webp"} decoding="async"/><span className="workshop648-nameplate">Верстак</span></button>
  <button type="button" className="workshop648-prop workshop648-common" data-workshop648-fixture="chest" aria-label="Общий ларь" style={style([425,861],100,73)} disabled={blocked} onClick={e=>{e.stopPropagation();onMove("storage648:chest")}}><img className="workshop648-object" alt="" src={oldArt+(chestOpen?"chest_open":"chest_closed")+".webp"} decoding="async"/><span className="workshop648-nameplate">Общий ларь</span></button>
  {/* Tiny/far artwork remains physically present; this is an accessible
      alternative to hit-test small rear locations, not a replacement room. */}
  <button type="button" ref={indexButton} className="workshop648-index" aria-label="Список сундуков мастерской" disabled={blocked} onClick={e=>{e.stopPropagation();setList(true)}}><img src={oldArt+"chest_closed.webp"} alt="" aria-hidden="true"/>Закрома</button>
  {error&&<span className="workshop648-notice" role="status">{error}. Выход доступен.</span>}
  {list&&createPortal(<GameWindow data-kit682="index" data-visual678="index" label="Закрома мастерской" className="workshop648-index-dialog" onClick={e=>e.stopPropagation()} onClose={()=>setList(false)}>{close=><><GameMedallion className="wax-close" aria-label="Закрыть" onClick={close}>✕</GameMedallion><GameHeading title="Именные сундуки" eyebrow="Мастерская"/><p>Выбери сундук. Герой дойдёт до него по свободному проходу.</p>{!view?.admissionOpen&&<GameNotice>Новые вклады закрыты. Свои вещи можно забрать.</GameNotice>}<div className="workshop648-index-tools">{[["Верстак","storage648:bench"],["Общий ларь","storage648:chest"],["В клеть","storage648:exit"]].map(([title,action])=><Action681 key={action} disabled={blocked} onClick={e=>{e.stopPropagation();setList(false);onMove(action)}}>{title}</Action681>)}</div><div className="workshop648-index-list">{(view?.slots??[]).map(slot=><Action681 key={slot.slot} data-workshop648-index-slot={slot.slot} aria-label={`Сундук ${slot.slot}: ${slot.name||"свободный"}`} disabled={blocked} onClick={e=>{e.stopPropagation();select(slot)}}><img src={oldArt+"chest_closed.webp"} alt="" decoding="async"/><span>№ {slot.slot} · {slot.name||"Свободен"}<small>{slot.isOwner?"Твой · ":""}Витрина {slot.displayCount}/5</small></span></Action681>)}</div></>}</GameWindow>,document.body)}
 </>;
}
