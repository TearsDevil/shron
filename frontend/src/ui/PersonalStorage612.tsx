import {Action681,Slot681,Meter681,Frame681} from "./gameKit681/GameKit681";
import "./storage682.css";
import "./visual678.css";
import {useEffect,useRef,useState,type CSSProperties} from "react";
import {createPortal} from "react-dom";
import {ApiResponseError,request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {InventoryItem} from "../types/game";
import {GameButton,GameHeading,GameMedallion,GameMeter,GameNotice,GameRarity,GameWindow} from "./GameUi096";
import {Goods,itemName} from "./Artwork";
import "./personalStorage612.css";
import "./personalStorage702.css";

// Public view is intentionally a distinct type: never pass other people's
// item IDs, genetics, private inventory or capacity through public cards.
export type Show612={position:number;template_code:string;name:string;category:string;rarity:string;quantity:number;durability:number;max_durability:number;quality_score:number};
type StoredHistory630={origin?:string;creator?:string|null;journeys?:number;repairs?:number;breaks?:number;transfers?:number;reforges?:number;creation?:{site?:string;quality?:number;materials?:{name:string;geneName?:string}[]};history?:{kind:string;at?:number;location?:string;result?:string;before?:number;after?:number}[];notes?:{name:string;text:string;currentText?:string}[]};
type OwnItem612=InventoryItem&{showcased:boolean;history?:StoredHistory630};
const art630="/assets/workshop097/";
export type Storage612={enabled:boolean;admissionOpen:boolean;room:"cellar_1"|"storage_648";capacity:number;displayCapacity:number;
 slots:{slot:number;name:string|null;isOwner:boolean;display:Show612[]}[];
 own:{slot:number;used:number;items:OwnItem612[]}|null;availableItems:InventoryItem[]};
type Operation612={request_id:string;action:"claim"|"deposit"|"withdraw"|"show"|"hide"|"release";item_id?:string};
type ActionResult612={receipt:{action:Operation612["action"];item_id?:string;slot:number;replayed:boolean};storage:Storage612};
const PATH="/hut/personal-storage612";
const title612=(item:{name:string;template_code:string})=>item.name===item.template_code?itemName(item.template_code):item.name;
const unknown=new Map<string,Operation612>(); // same idempotency key for a lost response; no autoplay
function pending612(player:string){const current=unknown.get(player);if(current)return current;try{const raw=sessionStorage.getItem("storage612-pending:"+player);if(raw){const op=JSON.parse(raw) as Operation612;if(typeof op.request_id==="string"&&["claim","deposit","withdraw","show","hide","release"].includes(op.action))return op}}catch{/* storage unavailable */}return undefined}
function remember612(player:string,op?:Operation612){if(op)unknown.set(player,op);else unknown.delete(player);try{if(op)sessionStorage.setItem("storage612-pending:"+player,JSON.stringify(op));else sessionStorage.removeItem("storage612-pending:"+player)}catch{/* retry key still survives in memory */}}
function uuid612(){if(crypto.randomUUID)return crypto.randomUUID();const a=crypto.getRandomValues(new Uint8Array(16));a[6]=(a[6]&15)|64;a[8]=(a[8]&63)|128;const h=Array.from(a,x=>x.toString(16).padStart(2,"0")).join("");return `${h.slice(0,8)}-${h.slice(8,12)}-${h.slice(12,16)}-${h.slice(16,20)}-${h.slice(20)}`;}
function timeout612(controller:AbortController){return window.setTimeout(()=>controller.abort(),8000)}
const actionText:Record<Operation612["action"],string>={claim:"Место закреплено.",deposit:"Вещь убрана в сундук.",withdraw:"Вещь возвращена в рюкзак.",show:"Вещь выставлена без создания копии.",hide:"Вещь снята с витрины.",release:"Пустое место освобождено."};

export default function PersonalStorage612({token,playerId,open,setOpen,disabled,onWorkbench,onExit,onReconcile,sceneSlot}:{
 token:string;playerId:string;open:boolean;setOpen:(value:boolean)=>void;disabled:boolean;onWorkbench:()=>void;onExit:()=>void;onReconcile:()=>void;sceneSlot?:number}){
 const [data,setData]=useState<Storage612>();
 const [busy,setBusy]=useState(false),[selected,choose]=useState<number|undefined>(sceneSlot),[tab,setTab]=useState<"chest"|"bag"|"display">("chest");
 const [inspect,setInspect]=useState<string>(),[note,setNote]=useState(""),[lost,setLost]=useState(()=>pending612(playerId));
 const [confirmRelease,setConfirmRelease]=useState(false),[loadError,setLoadError]=useState("");
 const lessonText="Сундук держит вещь целиком. На витрине соседи видят её, но не могут забрать. Материалы в сундуке не расходуются на верстаке, пока ты не заберёшь их в сумку.";
 const gate=useRef(false),active=useRef<AbortController>(),map=useRef<HTMLDivElement>(null),detail=useRef<HTMLElement>(null),[row,setRow]=useState(5);
 const isCurrent=useRef(true);
 useEffect(()=>{isCurrent.current=true;setData(undefined);choose(sceneSlot);setInspect(undefined);setLoadError("");setLost(pending612(playerId));
  const c=new AbortController(),t=timeout612(c);void request<Storage612>(PATH,token,undefined,c.signal).then(r=>{if(!c.signal.aborted&&isCurrent.current)setData(r)}).catch(e=>{if(sceneSlot&&!c.signal.aborted&&isCurrent.current)setLoadError(String(e.message||"Не удалось открыть сундук"))}).finally(()=>clearTimeout(t));
  return()=>{isCurrent.current=false;c.abort();active.current?.abort()};
 },[token,playerId,sceneSlot]);
 const selectedSlot=data?.slots.find(x=>x.slot===selected),mine=!!selectedSlot?.isOwner&&data?.own?.slot===selected;
 const canSee=!!data&&(data.enabled||!!data.own);
 const locked=busy||!!lost||!!(sceneSlot&&selected!==sceneSlot);
 function move(slot:number){setRow(slot);choose(slot);setTab("chest");setInspect(undefined);setConfirmRelease(false);requestAnimationFrame(()=>detail.current?.scrollIntoView({block:"nearest",behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?"auto":"smooth"}));}
 async function refresh(){if(gate.current)return;gate.current=true;setBusy(true);setNote("");const c=active.current=new AbortController(),t=timeout612(c);
  try{
   let committed=false;
   if(lost){try{await request<{receipt:ActionResult612["receipt"]}>(PATH+"/receipt/"+lost.request_id,token,undefined,c.signal);remember612(playerId);setLost(undefined);committed=true}catch(e){if(!(e instanceof ApiResponseError&&e.status===404))throw e}}
   const r=await request<Storage612>(PATH,token,undefined,c.signal);if(!c.signal.aborted&&isCurrent.current){setData(r);setNote(committed?"Состояние сверено. Прежнее действие подтверждено квитанцией.":lost?"Квитанция пока не найдена. Можно повторить именно тот запрос.":"Состояние сверено.");await useGameStore.getState().refreshSnapshot223();onReconcile()}
  }
  catch(e){if(isCurrent.current)setNote(e instanceof ApiResponseError?e.message:"Не удалось сверить сундук. Имущество не изменялось этим чтением.")}
  finally{clearTimeout(t);if(active.current===c)active.current=undefined;gate.current=false;if(isCurrent.current)setBusy(false)}
 }
 async function send(op:Operation612){if(gate.current)return;gate.current=true;setBusy(true);setNote("");const c=active.current=new AbortController(),t=timeout612(c);
  // Remember key before sending: timeout, reload or unmount never fabricates
  // a receipt and never blindly issues a second different mutation.
  remember612(playerId,op);
  try{const r=await request<ActionResult612>(PATH+"/action",token,op,c.signal);remember612(playerId);
   if(isCurrent.current&&!c.signal.aborted){setData(r.storage);setLost(undefined);setConfirmRelease(false);setNote(actionText[op.action]+(r.receipt.replayed?" Подтверждение прежнего запроса.":""));if(op.action==="claim")choose(r.storage.own?.slot);if(op.action==="release")choose(sceneSlot);if(op.action==="deposit"||op.action==="withdraw")setInspect(undefined);await useGameStore.getState().refreshSnapshot223();onReconcile()}
  }catch(e){if(e instanceof ApiResponseError&&e.status<500){remember612(playerId);if(isCurrent.current){setLost(undefined);setNote(e.message)}}else if(isCurrent.current){setLost(op);setNote("Ответ потерян. Не создавай новую операцию: сверь сундук или повтори тот же запрос.")}}
  finally{clearTimeout(t);if(active.current===c)active.current=undefined;gate.current=false;if(isCurrent.current)setBusy(false)}
 }
 function action(a:Operation612["action"],id?:string){if(!locked)void send({request_id:uuid612(),action:a,...(id?{item_id:id}:{})});}
 function close(){if(!busy){setOpen(false);setInspect(undefined);setConfirmRelease(false);onReconcile();}}
 function openPanel(){setOpen(true);setInspect(undefined);setNote("");void refresh();}
 if(!canSee||!data){
  if(sceneSlot&&open)return createPortal(<GameWindow data-kit682="personal" data-visual678="personal" label="Личные закрома" className="storage612-window" onClose={close}>{dismiss=><><GameMedallion className="wax-close" aria-label="Закрыть" onClick={dismiss}>✕</GameMedallion><GameHeading title="Личные закрома"/><GameNotice>{loadError||"Сверяем сундук…"}</GameNotice><Action681 onClick={dismiss}>К ремесленной палате</Action681></>}</GameWindow>,document.body);
  return null;
 }
 const ownDisplay=data.own?.items.filter(x=>x.showcased)??[];
 const ownItems=tab==="bag"?data.availableItems:tab==="display"?ownDisplay:data.own?.items??[];
 const total=data.slots.filter(s=>s.name).length;
 const picked=ownItems.find(x=>x.id===inspect);
 const displayCount=tab==="chest"?data.capacity:tab==="display"?data.displayCapacity:ownItems.length;
 return <>
  {!sceneSlot&&<Action681 className="storage612-entry" data-storage612-entry aria-label="Личные закрома" disabled={disabled||busy} onClick={openPanel}><span aria-hidden="true" className="storage612-icon"/>Закрома</Action681>}
  {open&&createPortal(<GameWindow data-kit682="personal" data-visual678="personal" label="Личные закрома" className="storage612-window" onClose={close} canClose={!busy}>{dismiss=><>
   <GameMedallion aria-label="Закрыть" className="wax-close" disabled={busy} onClick={dismiss}>✕</GameMedallion>
   <div className="storage612-scroll">
    {!sceneSlot&&<><GameHeading title="Личные закрома"/><p className="storage612-intro">Занято мест: {total}/10</p></>}
    {!data.admissionOpen&&<GameNotice tone="quiet">Новые операции закрыты. Своё имущество можно забрать, снять с витрины и освободить пустое место.</GameNotice>}
    {!sceneSlot?<><div className="storage612-map" ref={map} aria-label="План закромов">
     <button type="button" className="storage612-furniture storage612-bench" disabled={busy} onClick={()=>{close();onWorkbench()}}>⚒ Верстак</button>
     <div className="storage612-aisle" aria-hidden="true"><span className="storage612-avatar" style={{"--row":(row-1)%5+1,"--compact-row-avatar":row} as CSSProperties}>Я</span></div>
     {data.slots.map(s=><button type="button" key={s.slot} data-storage612-slot={s.slot} data-own={s.isOwner||undefined} data-empty={!s.name||undefined} className="storage612-furniture storage612-chest" style={{gridColumn:s.slot<=5?1:3,gridRow:(s.slot-1)%5+2,"--compact-row":s.slot+1} as CSSProperties} aria-pressed={selected===s.slot} aria-label={`Сундук ${s.slot}, ${s.name||"свободное место"}${s.isOwner?", твой":", осмотр"}`} disabled={busy} onClick={()=>move(s.slot)}><span className="storage612-icon" aria-hidden="true"/><span className="storage612-labels"><b>{s.name||"Свободен"}</b><small>№ {s.slot}{s.name?" · "+s.display.length+" в витрине":""}</small></span></button>)}
     <button type="button" className="storage612-furniture storage612-exit" disabled={busy} onClick={()=>{close();onExit()}}>К лестнице · общий ларь в избе</button>
    </div>
    <p className="storage612-note">План осмотра: фишка движется по проходу внутри панели, а не меняет серверные координаты героя. Верстак и общий ларь — прежние игровые объекты. Для ларя вернись в клеть и поднимись по лестнице.</p></>:null}
    <section className="storage612-detail" ref={detail} aria-label="Осмотр сундука">
    {!selectedSlot?<p>Выбери именную табличку.</p>:<>
      <header className="storage702-lid">
       <img src={art630+(mine?"chest_open":"showcase_empty")+".webp"} alt="" aria-hidden="true"/>
       <div><div className="storage702-heading" data-kit681="plate"><h3>{selectedSlot.name?(mine?"Сундук "+selectedSlot.name:"Витрина "+selectedSlot.name):"Свободный сундук"}</h3></div>
       <span className="storage702-capacity">{mine&&data.own?data.own.used+" / "+data.capacity+" ячеек":"№ "+selectedSlot.slot}</span></div>
      </header>
      {!selectedSlot.name?<><p>Место определяется сервером, на выбор не резервируется.</p><Action681 disabled={locked||!data.admissionOpen||!!data.own} onClick={()=>action("claim")}>Занять первое свободное место</Action681></>:
       mine&&data.own?<><div className="storage612-tabs storage702-tabs" role="tablist">{([["chest","Сундук"],["bag","Рюкзак"],["display","Витрина"]] as const).map(([key,label])=><Action681 key={key} role="tab" aria-selected={tab===key} disabled={busy} onClick={()=>{setTab(key);setInspect(undefined)}}>{label}{key==="display"&&<small aria-hidden="true"> {ownDisplay.length}/{data.displayCapacity}</small>}</Action681>)}</div>
       {tab==="bag"&&data.own.used>=data.capacity&&<p role="status">Сундук полон. Забери вещь, чтобы освободить ячейку.</p>}
       {tab==="display"&&<p className="storage612-note">Вещи остаются в сундуке.</p>}
       <div className="storage630-cells storage702-grid" aria-label={tab==="chest"?"Ячейки личного сундука":tab==="display"?"Пять мест витрины":"Вещи рюкзака"}>{Array.from({length:displayCount},(_,i)=>{const item=ownItems[i];return <Slot681 key={item?.id??"empty-"+i} rarity={item?.display_rarity??item?.rarity} count={item&&item.quantity>1?item.quantity:undefined} broken={!!item&&item.max_durability>0&&item.durability===0} data-occupied={!!item||undefined} data-showcase={!!item&&"showcased" in item&&item.showcased||undefined} aria-pressed={!!item&&inspect===item.id} aria-label={item?title612(item):"Свободная ячейка "+(i+1)} disabled={!item||busy} onClick={()=>{if(item){setInspect(item.id);requestAnimationFrame(()=>document.querySelector(".storage702-selection")?.scrollIntoView({block:"nearest",behavior:"auto"}))}}}>{item?<Goods code={item.template_code} name={title612(item)} rarity={item.display_rarity??item.rarity} category={item.category} artCode={item.art_code} variant={item.equipment160?.id??item.genetics.equipment160} cudgelAppearance267={item.cudgelAppearance267} relicPhase={item.equipment160?.relic252?.phase} defer/>:<span aria-hidden="true">·</span>}</Slot681>})}</div>
       {picked?<Frame681 tone="leather" className="storage702-selection" data-storage630-inspected="true">
       <div className="storage612-item-detail storage702-picked"><Goods code={picked.template_code} name={title612(picked)} rarity={picked.display_rarity??picked.rarity} category={picked.category} artCode={picked.art_code} variant={picked.equipment160?.id??picked.genetics.equipment160} cudgelAppearance267={picked.cudgelAppearance267} relicPhase={picked.equipment160?.relic252?.phase} defer/><div><strong>{title612(picked)}{picked.quantity>1?" × "+picked.quantity:""}</strong><GameRarity code={picked.display_rarity??picked.rarity}/>{picked.quality_score>0&&<p>Качество {picked.quality_score}</p>}{picked.max_durability>0&&<Meter681 label="Прочность" current={picked.durability} max={picked.max_durability} kind="wear"/>}</div></div>
       <div className="storage612-actions">{tab==="bag"?<Action681 tone="primary" disabled={locked||!data.admissionOpen||data.own.used>=data.capacity} onClick={()=>action("deposit",picked.id)}>Положить</Action681>:<><Action681 tone="primary" disabled={locked} onClick={()=>action("withdraw",picked.id)}>Забрать в рюкзак</Action681><Action681 disabled={locked||(!("showcased" in picked&&picked.showcased)&&(!data.admissionOpen||ownDisplay.length>=data.displayCapacity))} onClick={()=>action("showcased" in picked&&picked.showcased?"hide":"show",picked.id)}>{"showcased" in picked&&picked.showcased?"Снять с витрины":"Выставить на витрину"}</Action681></>}</div>
       {"history" in picked&&!!picked.history&&<StoredMemory630 history={picked.history as StoredHistory630}/>}
       </Frame681>:<p className="storage702-empty">{ownItems.length?"Выбери вещь для осмотра.":tab==="display"?"Витрина пуста. Выстави вещь из сундука.":tab==="chest"?"Сундук пуст. Вклад — из рюкзака.":"В рюкзаке нет доступных вещей."}</p>}
       {data.own.used===0&&(confirmRelease?<div className="storage612-confirm"><p>Освободить пустой сундук и убрать именную табличку?</p><Action681 tone="danger" disabled={locked} onClick={()=>action("release")}>Да, освободить</Action681><Action681 disabled={busy} onClick={()=>setConfirmRelease(false)}>Отмена</Action681></div>:<Action681 disabled={locked} onClick={()=>setConfirmRelease(true)}>Освободить пустое место</Action681>)}
       </>:<><p className="storage612-note">Чужая витрина · только осмотр.</p>
       <div className="storage630-cells storage702-grid" aria-label="Пять мест чужой витрины">{Array.from({length:data.displayCapacity},(_,i)=>{const item=selectedSlot.display.find(x=>x.position===i+1),key="public-"+selectedSlot.slot+"-"+(i+1);return <Slot681 key={key} rarity={item?.rarity} count={item&&item.quantity>1?item.quantity:undefined} data-occupied={!!item||undefined} disabled={!item||busy} aria-pressed={!!item&&inspect===key} aria-label={item?title612(item):"Свободное место "+(i+1)} onClick={()=>setInspect(key)}>{item?<Goods code={item.template_code} name={title612(item)} rarity={item.rarity} category={item.category} defer/>:"·"}</Slot681>})}</div>
       {selectedSlot.display.map(item=>inspect==="public-"+selectedSlot.slot+"-"+item.position&&<Frame681 tone="leather" className="storage702-selection" key={item.position}><div className="storage612-item-detail storage702-picked"><Goods code={item.template_code} name={title612(item)} rarity={item.rarity} category={item.category} defer/><div><strong>{title612(item)}</strong><GameRarity code={item.rarity}/>{item.quality_score>0&&<p>Качество {item.quality_score}</p>}{item.max_durability>0&&<Meter681 label="Прочность" current={item.durability} max={item.max_durability} kind="wear"/>}</div></div></Frame681>)}
       {!selectedSlot.display.length&&<p>На витрине пока пусто.</p>}</>}
      </>}
    </section>
    <details className="storage612-note"><summary>Правила личных закромов</summary><p>{lessonText}</p></details>
    {note&&<GameNotice>{note}</GameNotice>}
    <div className="storage612-reconcile"><Action681 disabled={busy} onClick={()=>void refresh()}>Сверить сундук</Action681>{lost&&<Action681 tone="primary" disabled={busy} onClick={()=>void send(lost)}>Повторить тот же запрос</Action681>}</div>
   </div>
  </>}</GameWindow>,document.body)}
 </>;
}

function StoredMemory630({history:h}:{history:StoredHistory630}){return <details className="storage630-history"><summary>Память вещи</summary><p>{h.origin||"Происхождение не установлено"}{h.creator?" · Мастер: "+h.creator:""}</p><p>{[typeof h.journeys==="number"?"Походы: "+h.journeys:"",typeof h.repairs==="number"?"Ремонты: "+h.repairs:"",typeof h.breaks==="number"?"Поломки: "+h.breaks:"",typeof h.transfers==="number"?"Передачи: "+h.transfers:""].filter(Boolean).join(" · ")||"Число прежних событий не установлено."}</p>{h.creation&&<p>{h.creation.site} · качество {h.creation.quality} · {h.creation.materials?.map(m=>m.name+(m.geneName?" ("+m.geneName+")":"")).join(", ")}</p>}{h.notes?.map((n,i)=><p key={i}><b>{n.name}</b> {n.text} {n.currentText}</p>)}{h.history?.length?<ol>{h.history.map((v,i)=><li key={i}>{v.kind} {[v.location,v.result].filter(Boolean).join(" · ")} {v.before!==undefined&&v.after!==undefined?`${v.before} → ${v.after}`:""}</li>)}</ol>:<p>Записей пока нет.</p>}</details>}
