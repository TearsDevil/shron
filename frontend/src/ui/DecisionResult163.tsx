import type {Trait169} from "../types/game";
import {Goods} from "./Artwork";
import {TraitCard169,RareReveal169} from "./Trait169";
import {useEffect,useRef,useState} from "react";
import {TravelIcon} from "./TrailIcon095";
import {readable} from "./Artwork";
import {AdventureArt165,validAdventureArt165,type AdventureArt165Data} from "./AdventureArt165";
import "./decisionResult163.css";

export type DecisionDelta163={kind:"hp"|"stamina"|"heat"|"bag"|"inventory"|"gear"|"xp"|"status"|"wounds"|"spark";name:string;code?:string;before:number;after:number;delta:number};
export type DecisionResult163Data={id:string;title:string;choice:string;text:string;changes:DecisionDelta163[];eventId?:string;art165?:AdventureArt165Data;trait169_loot?:{code:string;name:string;variant:string;rarity:string;trait169:Trait169}[]};
const label=(row:DecisionDelta163)=>row.kind==="bag"?"Походная сумка · "+row.name:row.kind==="inventory"?"Рюкзак · "+row.name:row.kind==="gear"?"Прочность · "+row.name:row.kind==="xp"?"Опыт · "+row.name:row.name;
const amount=(row:DecisionDelta163)=>row.kind==="status"?(row.delta>0?"Появилось":"Снято"):(row.delta>0?"+":"−")+Math.abs(row.delta);
function Content({result,compact=false}:{result:DecisionResult163Data;compact?:boolean}){
 return <>{!compact&&<p className="decision163-choice"><b>Выбор:</b> {readable(result.choice)}</p>}
  <p className="decision163-text">{readable(result.text)}</p>
  {!!result.changes.length&&<ul className="decision163-deltas" aria-label="Что изменилось">{result.changes.map((row,i)=><li key={row.kind+":"+row.code+":"+i} data-change={row.kind} data-delta={row.delta}>
   <span>{readable(label(row))}</span><b data-negative={((row.kind==="status"||row.kind==="wounds")?row.delta>0:row.delta<0)||undefined}>{amount(row)}
    {row.kind==="gear"&&<small> ({row.before} → {row.after})</small>}</b></li>)}</ul>}
  {!!result.trait169_loot?.length&&<div className="trait169-story-loot">{result.trait169_loot.map(item=><div key={item.variant}>
   <Goods code={item.code} variant={item.variant} name={item.name} rarity={item.rarity}/><RareReveal169 rarity={item.rarity}/>
   <TraitCard169 trait={item.trait169} heading="Свойство находки"/>
  </div>)}</div>}
 </>;
}
/** Pure presentation of an already committed server receipt; no new game command. */
export function DecisionResult163({result,hideArt=false,artFallback="/assets/041/forest.webp"}:{result:DecisionResult163Data;hideArt?:boolean;artFallback?:string}){
 const reader=useRef<HTMLDialogElement>(null), button=useRef<HTMLButtonElement>(null), scroll=useRef<HTMLDivElement>(null);
 const [readerOpen,setReaderOpen]=useState(false);
 function close(){reader.current?.close();setReaderOpen(false);button.current?.focus()}
 useEffect(()=>{if(scroll.current)scroll.current.scrollTop=0;reader.current?.close();setReaderOpen(false)},[result.id]);
 return <section className="decision163" data-decision-result163={result.id} aria-label="Итог предыдущего решения">
   <div className="decision163-head"><div><small>Итог решения</small><h3>{readable(result.title)}</h3></div>
    <div className="decision163-controls">{!hideArt&&validAdventureArt165(result.art165)&&<AdventureArt165 key={result.id} art={result.art165} fallback={artFallback} title={readable(result.title)} compact/>}
    <button ref={button} type="button" className="decision163-read" aria-label="Прочитать итог полностью" onClick={()=>{const dialog=reader.current;if(dialog&&!dialog.open){setReaderOpen(true);dialog.showModal();const area=dialog.querySelector(".decision163-reader-scroll");if(area)area.scrollTop=0}}}><TravelIcon name="note"/><span>Читать</span></button></div></div>
   <div ref={scroll} className="decision163-scroll" tabIndex={0} role="region" aria-label="Последствия решения"><Content result={result} compact/></div>
   <dialog ref={reader} className="decision163-reader" aria-label="Полный итог решения" onCancel={event=>{event.preventDefault();close()}}>
    <div className="decision163-head"><h3>{readable(result.title)}</h3><button type="button" autoFocus aria-label="Закрыть итог решения" onClick={close}><TravelIcon name="close"/></button></div>
    <div className="decision163-reader-scroll" role="region" aria-label="Полный текст итога" tabIndex={0}>{readerOpen&&<Content result={result}/>}</div>
   </dialog>
 </section>;
}
const returnedKey=(viewer:string)=>"shron:decision163:return:"+viewer;
export function markedReturn163(viewer:string,id:string){try{return localStorage.getItem(returnedKey(viewer))===id}catch{return false}}
export function markReturn163(viewer:string,id?:string){if(id)try{localStorage.setItem(returnedKey(viewer),id)}catch{/* No write to game state; a reload may show the result again. */}}
