import type {Trait169} from "../types/game";
import {Goods,readable,itemName} from "./Artwork";
import {TraitCard169,RareReveal169} from "./Trait169";
import {useEffect,useRef,useState} from "react";
import {createPortal} from "react-dom";
import {suspendDialogueParent179} from "../voices072/dialogueLayer179";
import {ArtTrailIcon,TravelIcon} from "./TrailIcon095";
import {Art157a} from "../art/Art157a";
import {contentAsset147} from "../art/contentAssets147";
import {art045} from "../sparks153/art045";
import {EnergyIcon220} from "./Art220";
import {AdventureArt165,validAdventureArt165,type AdventureArt165Data} from "./AdventureArt165";
import "./decisionResult163.css";

export type DecisionDelta163={kind:"hp"|"stamina"|"heat"|"bag"|"inventory"|"gear"|"xp"|"status"|"wounds"|"spark";name:string;code?:string;before:number;after:number;delta:number;detail?:string;artCode?:string;variant?:string;rarity?:string};
export type DecisionResult163Data={id:string;title:string;choice:string;text:string;changes:DecisionDelta163[];eventId?:string;art165?:AdventureArt165Data;trait169_loot?:{code:string;name:string;variant:string;rarity:string;trait169:Trait169}[]};
const resource=(row:DecisionDelta163)=>row.kind==="bag"||row.kind==="inventory"||row.kind==="gear";
const label=(row:DecisionDelta163)=>{
 const name=resource(row)&&row.code?itemName(row.code,row.name):readable(row.name);
 return row.kind==="bag"?"Походная сумка · "+name:row.kind==="inventory"?"Рюкзак · "+name:row.kind==="gear"?"Прочность · "+name:row.kind==="xp"?(name==="Опыт героя"?name:"Опыт · "+name):name;
};
const shortStatus=(name:string)=>/отравлен/i.test(name)?"яд":/кровотеч/i.test(name)?"кровь":/лихорад/i.test(name)?"жар":/проклят/i.test(name)?"проклятие":readable(name);
const amount=(row:DecisionDelta163)=>row.kind==="status"?(row.delta>0?"+":"−")+shortStatus(row.name):(row.delta>0?"+":"−")+Math.abs(row.delta);
const negative=(row:DecisionDelta163)=>((row.kind==="status"||row.kind==="wounds")?row.delta>0:row.delta<0);
const changeText=(row:DecisionDelta163)=>row.kind==="status"?(row.delta>0?"Появилось":"Снято"):amount(row);
function statusArt(name:string){
 if(/отравлен/i.test(name))return "flask";
 if(/проклят/i.test(name))return "note";
 if(/лихорад/i.test(name))return "fire";
 return null;
}
function VitalArt({path,icon="fire"}:{path:string;icon?:"fire"|"flask"|"note"|"hand"|"blade"}){
 const [failed,setFailed]=useState(false);
 return failed?<ArtTrailIcon name={icon}/>:<img src={contentAsset147(path)} alt="" decoding="async" onError={()=>setFailed(true)}/>;
}
export function DecisionEffectIcon({kind,name,code,artCode,variant,rarity}:Pick<DecisionDelta163,"kind"|"name"|"code"|"artCode"|"variant"|"rarity">){
 return <span className="decision163-icon" aria-hidden="true">{
 kind==="hp"?<VitalArt path="/assets/041/heart.webp" icon="hand"/>:
 kind==="stamina"?<EnergyIcon220/>:
 kind==="spark"?<VitalArt path={art045("spark-lit")??"/assets/0.3.0/effects/fire_0.png"}/>:
 kind==="heat"?<ArtTrailIcon name="fire"/>:
 kind==="xp"?<ArtTrailIcon name="note"/>:
 kind==="wounds"?<Art157a name="04_bandage" fallback={<ArtTrailIcon name="hand"/>}/>:
 kind==="status"?(statusArt(name)?<ArtTrailIcon name={statusArt(name)!}/>:<Art157a name="04_bandage" fallback={<ArtTrailIcon name="hand"/>}/>):
 code?<span className="decision163-itemicon"><ArtTrailIcon name={kind==="gear"?"blade":"bag"}/><Goods code={code} name={name} artCode={artCode} variant={variant} rarity={rarity}/></span>:
 <ArtTrailIcon name={kind==="gear"?"blade":"bag"}/>
 }</span>;
}
function visibleChanges(changes:DecisionDelta163[]){
 // Status is a state transition, not two separate injuries. Do not deduplicate
 // item rows: different equipped pieces may legitimately have the same code.
 const status=new Set<string>();
 // Keep actual injury/poison/spark consequences visible first on narrow screens.
 const priority:Record<DecisionDelta163["kind"],number>={spark:0,hp:1,status:2,wounds:3,stamina:4,heat:5,gear:6,bag:7,inventory:8,xp:9};
 return changes.filter(row=>{
  if(row.delta===0)return false;
  if(row.kind!=="status"&&row.kind!=="wounds")return true;
  const key=[row.kind,row.name,row.before,row.after].join(":");
  if(status.has(key))return false;
  status.add(key);return true;
 }).sort((a,b)=>priority[a.kind]-priority[b.kind]);
}
function Loot({result}:{result:DecisionResult163Data}){
 return <>{!!result.trait169_loot?.length&&<div className="trait169-story-loot">{result.trait169_loot.map(item=><div key={item.variant}>
   <Goods code={item.code} variant={item.variant} name={item.name} rarity={item.rarity}/><RareReveal169 rarity={item.rarity}/>
   <TraitCard169 trait={item.trait169} heading="Свойство находки"/>
  </div>)}</div>}</>;
}
/** A read-only view of the committed receipt; no new game command. */
export function DecisionResult163({result,hideArt=false,fullText=false,artFallback="/assets/041/forest.webp"}:{result:DecisionResult163Data;hideArt?:boolean;fullText?:boolean;artFallback?:string}){
 const reader=useRef<HTMLDialogElement>(null), button=useRef<HTMLButtonElement>(null), scroll=useRef<HTMLDivElement>(null);
 const origin=useRef<HTMLElement|null>(null);
 const restoreParent=useRef<(()=>void)|undefined>();
 const [readerOpen,setReaderOpen]=useState(false),[selected,setSelected]=useState<number>();
 const rows=visibleChanges(result.changes);
 function close(){reader.current?.close();restoreParent.current?.();restoreParent.current=undefined;setReaderOpen(false);(origin.current??button.current)?.focus()}
 function open(index?:number,from?:HTMLElement){
  origin.current=from??button.current;setSelected(index);setReaderOpen(true);
  if(reader.current&&!reader.current.open){
   if(origin.current?.closest("dialog[open]"))restoreParent.current=suspendDialogueParent179(origin.current);
   reader.current.showModal();
  }
 }
 useEffect(()=>{if(scroll.current)scroll.current.scrollTop=0;reader.current?.close();restoreParent.current?.();restoreParent.current=undefined;setReaderOpen(false);setSelected(undefined);return ()=>{reader.current?.close();restoreParent.current?.();restoreParent.current=undefined}},[result.id]);
 useEffect(()=>{
  if(!readerOpen)return;
  const area=reader.current?.querySelector(".decision163-reader-scroll");
  if(area)area.scrollTop=0;
  if(selected!==undefined)reader.current?.querySelector<HTMLElement>('[data-effect-index="'+selected+'"]')?.scrollIntoView({block:"nearest"});
 },[readerOpen,selected]);
 return <section className="decision163" data-decision-result163={result.id} aria-label="Итог предыдущего решения" data-full-text={fullText||undefined}>
   <h3 className="decision163-event-title">{readable(result.title)}</h3>
   <div className="decision163-main">
    <div ref={scroll} className="decision163-scroll" tabIndex={fullText?undefined:0} role={fullText?undefined:"region"} aria-label={fullText?undefined:"Последствия решения"}><p className="decision163-text">{readable(result.text)}</p></div>
    <div className="decision163-controls">{!hideArt&&validAdventureArt165(result.art165)&&<AdventureArt165 key={result.id} art={result.art165} fallback={artFallback} title={readable(result.title)} compact/>}
    <button ref={button} type="button" className="decision163-read" aria-label="Прочитать итог полностью" aria-haspopup="dialog" onClick={()=>open()}><ArtTrailIcon name="note"/><span>Детали</span></button></div>
   </div>
   {!!rows.length&&<ul className="decision163-effects" aria-label="Что изменилось">{rows.map((row,i)=><li key={row.kind+":"+row.code+":"+i} data-change={row.kind} data-delta={row.delta}>
    <button type="button" aria-label={label(row)+": "+changeText(row)} aria-haspopup="dialog" title={label(row)+": "+changeText(row)} onClick={event=>open(i,event.currentTarget)}>
      <DecisionEffectIcon {...row}/><span className="decision163-mini-name">{resource(row)&&row.code?itemName(row.code,row.name):readable(row.name)}</span><b data-negative={negative(row)||undefined}>{changeText(row)}</b>
    </button>
   </li>)}</ul>}
   {!!result.trait169_loot?.length&&<button type="button" className="decision163-rare" onClick={event=>open(undefined,event.currentTarget)}><ArtTrailIcon name="bag"/>Редкая находка · {result.trait169_loot.length}</button>}
   {createPortal(<dialog ref={reader} className="decision163-reader" aria-label="Полный итог решения" onCancel={event=>{event.preventDefault();close()}}>
    <div className="decision163-head"><h3>{readable(result.title)}</h3><button type="button" autoFocus aria-label="Закрыть итог решения" onClick={close}><TravelIcon name="close"/></button></div>
    <div className="decision163-reader-scroll" role="region" aria-label="Полный текст итога" tabIndex={0}>{readerOpen&&<>
     <p className="decision163-choice">{readable(result.choice)}</p>
     <p className="decision163-text">{readable(result.text)}</p>
     {!!rows.length&&<ul className="decision163-deltas" aria-label="Что изменилось">{rows.map((row,i)=><li key={row.kind+":"+row.code+":"+i} data-effect-index={i} data-selected={selected===i||undefined}>
       <DecisionEffectIcon {...row}/><span>{label(row)}{row.kind!=="status"&&<small>{row.before} → {row.after}</small>}{row.detail&&<small>{readable(row.detail)}</small>}</span><b data-negative={negative(row)||undefined}>{changeText(row)}</b>
     </li>)}</ul>}
     <Loot result={result}/>
    </>}</div>
   </dialog>,document.body)}
 </section>;
}
const returnedKey=(viewer:string)=>"shron:decision163:return:"+viewer;
export function markedReturn163(viewer:string,id:string){try{return localStorage.getItem(returnedKey(viewer))===id}catch{return false}}
export function markReturn163(viewer:string,id?:string){if(id)try{localStorage.setItem(returnedKey(viewer),id)}catch{/* No write to game state; a reload may show the result again. */}}
