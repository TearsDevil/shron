import type {MireChapter145} from "../mire063/api";
import {useEffect,useRef} from "react";
import {Goods} from "./Artwork";
import type {CharacterSelf} from "../types/game";
import type {ReturnSummary} from "./ExpeditionReturnModal";
import {MireClueIcon} from "./MireArt";
import "../styles/mire060.css";
import {BorislavPortrait219} from "./BorislavPortrait219";
import {mireEmotion219} from "./borislav219Model";

export type Mire={stage:"brief"|"prepare"|"debrief"|"goal";text:string;attempt:number;known:boolean;clue:boolean;
  clueId?:string;outcome?:string;label?:string;receipt?:ReturnSummary};
export const mireOutcomes:Record<string,string>={
  A_FULL:"Добыта весть и сырьё",B_PARTIAL:"Ранение и часть добычи",
  C_RETREAT:"Отступление с гати",D_DEFEAT:"Поражение в трясине",
};

export function MireConversation({mire,current,busy,send,close,pack,receipt,community,investigate,ridge,voices}:{
  mire:Mire;current?:MireChapter145["current"];busy:boolean;send:(id:string)=>void;close:()=>void;pack:()=>void;receipt:()=>void;community:()=>void;investigate?:()=>void;ridge?:()=>void;voices?:React.ReactNode;
}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const el=ref.current;if(el&&!el.open)el.showModal();return ()=>{if(el?.open)el.close()}},[]);
 return <dialog ref={ref} className="mire-dialog" aria-label="Борислав" onCancel={e=>{e.preventDefault();close()}}>
  <article>
   <div className="mire-dialog-title"><BorislavPortrait219 emotion={mireEmotion219(mire)}/>
    <div><small>АКТ II · ГНИЛЬ ТОПИ</small><h2>Борислав</h2></div>
    <button className="wax-close" autoFocus aria-label="Закрыть" onClick={close}>✕</button></div>
   {voices}
   {mire.label&&<strong className="mire-caption">{mire.label}</strong>}
   {current&&mire.stage!=="goal"&&<p data-mire145-prelude><b>{current.number}/8 · {current.title}</b><br/>{current.summary}</p>}
   <p>{mire.text}</p>
   {mire.clue&&<div className="mire-clue"><MireClueIcon id={mire.clueId}/>Обрывок ремня старосты</div>}
   {mire.stage==="brief"?<div className="mire-actions">
     <button disabled={busy} onClick={()=>send("mire:brief:cautious")}>Что искать на гати?</button>
     <button disabled={busy} onClick={()=>send("mire:brief:daring")}>Я выдержу. Где искать?</button>
   </div>:mire.stage==="prepare"?<div className="mire-actions"><button disabled={busy} onClick={pack}>Собраться в Топь</button></div>:
     mire.stage==="debrief"?<div className="mire-actions">
       {mire.receipt&&<button disabled={busy} onClick={receipt}>Посмотреть итог похода</button>}
       <button disabled={busy} onClick={()=>send("mire:debrief:ask")}>Расспросить о знаке</button>
       <button disabled={busy} onClick={()=>send("mire:debrief")}>Поблагодарить Борислава</button>
     </div>:<div className="mire-actions"><button disabled={busy} onClick={community}>Открыть общину</button>{investigate&&<button disabled={busy} onClick={investigate}>Хозяин мёртвой гати</button>}{ridge&&<button disabled={busy} onClick={ridge}>Дорога на Сухой Кряж</button>}</div>}
  </article>
 </dialog>;
}

export function MirePreparation({player,busy,recover,send}:{
 player:CharacterSelf;busy:boolean;recover:number;send:(id:string)=>void;
}){
 const gear=player.inventory;
 const ready=[["knotted_cudgel","Оружие",gear.find(i=>i.category==="WEAPON"&&i.equipped_slot&&i.durability>0)],
  ["bast_lapti","Обувь",gear.find(i=>["bast_lapti","marsh_boots"].includes(i.template_code)&&i.equipped_slot&&i.durability>0)],
  ["hearth_torch","Свет",gear.find(i=>i.template_code==="hearth_torch"&&i.durability>0)],
  ["field_wrap","Лечение",gear.find(i=>["field_wrap","tonic","antivenom"].includes(i.template_code)&&i.quantity>0)],
  ["rawhide_satchel","Сума",gear.find(i=>i.template_code==="rawhide_satchel"&&i.equipped_slot&&i.durability>0)],
  ["trail_ration","Еда",gear.find(i=>["trail_ration","dried_catch"].includes(i.template_code)&&i.quantity>0)]] as const;
 return <section className="mire-prep" aria-label="Подготовка к старой гати">
  <img className="mire-prep-art" src="/assets/042/bg_rotting_marsh.webp" alt=""/>
  <small>АКТ II</small><h2>Гнилая Топь · Старая гать</h2>
  <p>Проверь межевую сваю. Можно идти без редкого снаряжения, но свет и целая обувь помогут.</p>
  <ul>{ready.map(([code,label,item])=><li key={code} data-ready={Boolean(item)}>
   <Goods code={item?.template_code??code}/>
   <span><b>{label}</b><small>{item?(item.max_durability>0?`Прочность ${item.durability}/${item.max_durability}`:"Есть"):"Нет"}</small></span>
  </li>)}</ul>
  {recover>0&&<p role="status">Рана ещё заживает. Сначала отдохни.</p>}
  <button className="mire-start" disabled={busy||recover>0} onClick={()=>send("depart:mire")}>Выйти к старой гати</button>
 </section>;
}
