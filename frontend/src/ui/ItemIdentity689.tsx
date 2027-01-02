import {useEffect,useState,type ReactNode} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {GameRarity} from "./GameUi096";
import {TraitCard169} from "./Trait169";
import {displayRarity} from "./rarity160";
import type {InventoryItem} from "../types/game";
import {Art220} from "./Art220";
import {Goods,itemName} from "./Artwork";
import {Meter681,Plate681} from "./gameKit681/GameKit681";
import "./itemIdentity689.css";
import "./passport702.css";

/** Read-only presentation of the selected native inventory row. No guessed
 * scars, owner, repair count, variant, properties or material genealogy. */
export function ItemIdentity689({item}:{item:PassportItem702}){
 const valid=Number.isFinite(item.durability)&&Number.isFinite(item.max_durability)
  &&item.max_durability>0&&item.durability>=0&&item.durability<=item.max_durability;
 if(!valid)return null;
 const state=item.durability===0?"broken":item.durability===item.max_durability?"whole":"worn";
 const condition=state==="broken"?"Сломано":state==="whole"?"Без текущего износа":"Есть износ";
 const materialCodes=Array.isArray(item.genetics?.materials)?item.genetics.materials.filter((code):code is string=>typeof code==="string"&&code.length>0):[];
 const materialRows=new Map<string,{code:string;name:string;count:number}>();
 for(const code of materialCodes){
  // itemName resolves established public labels; never print internal code.
  const translated=/^[a-z0-9_]+$/i.test(code)?itemName(code):"Находка";
  const key=translated==="Находка"?"unknown":code;
  const previous=materialRows.get(key);
  if(previous)previous.count+=1;
  else materialRows.set(key,{code:key,name:translated==="Находка"?"Неопознанный материал":translated,count:1});
 }
 const quality=Number.isFinite(item.quality_score)?item.quality_score:null;
 return <section className="item689-identity" aria-label="Состояние экземпляра" data-condition689={state}>
  <div className="item689-heading"><Plate681>Состояние вещи</Plate681><strong>{condition}</strong></div>
  <div className="item689-measures">
   <Meter681 label="Прочность" current={item.durability} max={item.max_durability} kind="wear"/>
   {quality!==null&&<div className="item689-quality"><Art220 name="craft" size={23}/><span><small>Качество изготовления</small><b>{quality}</b></span></div>}
  </div>
  {!!materialRows.size&&<details className="item689-materials"><summary>Материалы этого экземпляра</summary>
   <ul>{[...materialRows.values()].map(({code,name,count})=><li key={code}>{code!=="unknown"&&<Goods code={code} name={name} defer/>}<span>{name}</span><b>×{count}</b></li>)}</ul>
   <small>Записано при изготовлении этой вещи.</small>
  </details>}
 </section>;
}


export type PassportItem702=Pick<InventoryItem,"template_code"|"name"|"quantity"|"durability"|"max_durability"|"quality_score"> & {category:string;rarity:string} & Partial<Omit<InventoryItem,"category"|"rarity">>;
export type PassportHistory702={itemId?:string;origin?:string;creator?:string|null;createdAt?:number;journeys?:number;repairs?:number;breaks?:number;transfers?:number;reforges?:number;creation?:{site?:string;quality?:number;materials?:{name:string;geneName?:string}[]};history?:{kind:string;at?:number;source?:string;location?:string;result?:string;before?:number;after?:number;outcome?:string;opponent?:string}[];notes?:{name:string;text:string;currentText?:string}[]};
type Notice702={eventId:string;name:string;text:string};
type Reply702={itemId:string;history:PassportHistory702|null;propertyNotice?:Notice702|null};
const noticed702=new Set<string>();
const slotNames702:Record<string,string>={MAIN_HAND:"Правая рука",OFF_HAND:"Левая рука",BODY:"Тело",BOOTS:"Обувь",BACK:"Спина",NECK:"Шея",BELT:"Пояс",CLOAK:"Накидка",TRAP:"Силок"};
const date702=(time?:number)=>typeof time==="number"&&Number.isFinite(time)&&time>0?new Date(time*1000).toLocaleDateString("ru-RU"):null;
function acceptNotice702(itemId:string,notice:Notice702){
 const k="shron.item702:"+itemId+":"+notice.eventId;
 if(noticed702.has(k))return false;
 try{if(localStorage.getItem(k))return false;localStorage.setItem(k,"1")}catch{/* in-memory dedup still protects this session */}
 noticed702.add(k);return true;
}
/** Same passport for a bag, private chest or public showcase. The public scope
 * never accesses genetics/history, never sends an authenticated item request. */
export function ItemPassport702({item,scope="owner",history,loadHistory=false,children,actions}:{item:PassportItem702;scope?:"owner"|"showcase";history?:PassportHistory702|null;loadHistory?:boolean;children?:ReactNode;actions?:ReactNode}){
 const own=scope==="owner", token=useGameStore(s=>s.token);
 const [tab,setTab]=useState<"properties"|"history">("properties");
 const [loaded,setLoaded]=useState<Reply702|null>(null),[state,setState]=useState<"idle"|"pending"|"error">("idle");
 const [notice,setNotice]=useState<Notice702|null>(null),[retry,reload]=useState(0);
 const uid=own?item.id:undefined;
 useEffect(()=>{setTab("properties");setNotice(null);setLoaded(null)},[uid,scope,item.template_code]);
 useEffect(()=>{
  if(!own||!loadHistory||!uid||!token)return;
  const ac=new AbortController();setState("pending");
  void request<Reply702>("/crafting/item-passport/"+encodeURIComponent(uid),token,undefined,ac.signal)
   .then(value=>{if(ac.signal.aborted||value.itemId!==uid)return;setLoaded(value);setState("idle");
     if(value.propertyNotice&&acceptNotice702(uid,value.propertyNotice))setNotice(value.propertyNotice)})
   .catch(()=>{if(!ac.signal.aborted){setLoaded(null);setState("error")}});
  return()=>ac.abort();
 },[uid,own,loadHistory,token,item.durability,item.name,retry]);
 const facts=own?(history!==undefined?history:loaded&&loaded.itemId===uid?loaded.history:null):null;
 const name=itemName(item.template_code,own?item.genetics?.custom_name||item.name:item.name);
 const tier=own&&item.id&&item.genetics?displayRarity(item):item.rarity;
 const personal=own&&!!item.id&&!!item.genetics;
 return <section className="passport702" aria-label="Паспорт вещи" data-passport702={scope}>
  <div className="passport702-altar"><div className="passport702-art"><Goods code={item.template_code} name={name} rarity={tier} artCode={own?item.art_code:undefined} category={item.category} relicPhase={own?item.equipment160?.relic252?.phase:undefined} variant={own?item.equipment160?.id??item.genetics?.equipment160:undefined} cudgelAppearance267={own?item.cudgelAppearance267:undefined}/></div>
   <div className="passport702-title"><small>{own?"Паспорт вещи":"Предмет витрины"}</small><h3>{name}{item.quantity>1?" ×"+item.quantity:""}</h3><GameRarity code={tier}/>{own&&item.equipped_slot&&<span>Надето · {slotNames702[item.equipped_slot]||"Снаряжение"}</span>}</div>
  </div>
  <ItemIdentity689 item={own?item:{...item,genetics:undefined}}/>
  {own&&notice&&<aside className="passport702-notice" role="status" data-passport-notice702><b>Вещь обрела характер</b><strong>{notice.name}</strong><p>{notice.text}</p><button type="button" onClick={()=>setNotice(null)}>Понятно</button></aside>}
  {own?<><div className="passport702-tabs" role="group" aria-label="Разделы паспорта">
    <button type="button" aria-pressed={tab==="properties"} onClick={()=>setTab("properties")}>Свойства</button><button type="button" aria-pressed={tab==="history"} onClick={()=>setTab("history")}>История</button>
   </div>
   {tab==="properties"?<div className="passport702-page">
    {personal&&<TraitCard169 item={item as InventoryItem}/>}
    {!!facts?.notes?.length&&facts.notes.map((note,i)=><p className="passport702-known" key={i}><b>{note.name}</b>{note.text}{note.currentText&&<small>{note.currentText}</small>}</p>)}
    {Array.isArray(item.equipment160?.properties)&&!!item.equipment160.properties.length&&<div className="passport702-known">{item.equipment160.properties.join(" · ")}</div>}
    {!!item.genetics?.perks?.length&&<p>{item.genetics.perks.map(p=>p.name).join(" · ")}</p>}
    {children}
    {["WEAPON","ARMOR","TOOL"].includes(item.category)&&<p className="passport702-note">Доступные боевые карты и их точные эффекты определяются сервером при начале боя.</p>}
   </div>:<div className="passport702-page passport702-ledger">
    {state==="pending"&&!facts?<p role="status">Читаем летопись вещи…</p>:state==="error"&&!facts?<><p>Не удалось прочитать историю.</p><button type="button" onClick={()=>reload(n=>n+1)}>Повторить</button></>:<>
    <header><b>{facts?.origin||"Происхождение не записано"}</b>{facts?.creator&&<p>Изготовитель: {facts.creator}</p>}{date702(facts?.createdAt)&&<small>{date702(facts?.createdAt)}</small>}</header>{facts?.creation&&<div className="passport702-creation">{facts.creation.site&&<p>Место изготовления: {facts.creation.site}</p>}{typeof facts.creation.quality==="number"&&<p>Качество при изготовлении: {facts.creation.quality}</p>}{!!facts.creation.materials?.length&&<ul>{facts.creation.materials.map((m,i)=><li key={i}>{m.name}{m.geneName&&" · "+m.geneName}</li>)}</ul>}</div>}
    {facts&&<div className="passport702-counts">{typeof facts.journeys==="number"&&<span>Походы: {facts.journeys}</span>}{typeof facts.repairs==="number"&&<span>Ремонты: {facts.repairs}</span>}{typeof facts.breaks==="number"&&<span>Поломки: {facts.breaks}</span>}{typeof facts.transfers==="number"&&<span>Передачи: {facts.transfers}</span>}{typeof facts.reforges==="number"&&<span>Перековки: {facts.reforges}</span>}</div>}
    {!!facts?.history?.length?<ol>{[...facts.history].reverse().map((row,i)=><li key={i}><strong>{row.kind}</strong>{date702(row.at)&&<time>{date702(row.at)}</time>}<small>{[row.source,row.location,row.opponent,row.result,row.outcome].filter(Boolean).join(" · ")}</small>{typeof row.before==="number"&&typeof row.after==="number"&&<small>Прочность: {row.before} → {row.after}</small>}</li>)}</ol>:<p>Подтверждённых событий этого экземпляра пока нет.</p>}
    {(item.equipment160?.history||item.equipment160?.source)&&<details><summary>Сведения о виде вещи</summary><p>{item.equipment160.history}</p><p>{item.equipment160.source}</p></details>}
    </>}
   </div>}
  </>:<p className="passport702-note">На витрине видны только открытые сведения. История и имущество владельца закрыты.</p>}
  {actions}
 </section>;
}
