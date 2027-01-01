import {Action681,Slot681,Meter681,Plate681} from "./gameKit681/GameKit681";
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

// Public view is intentionally a distinct type: never pass other people's
// item IDs, genetics, private inventory or capacity through public cards.
export type Show612={position:number;template_code:string;name:string;category:string;rarity:string;quantity:number;durability:number;max_durability:number;quality_score:number};
type StoredHistory630={origin?:string;creator?:string|null;journeys?:number;repairs?:number;breaks?:number;transfers?:number;reforges?:number;creation?:{site?:string;quality?:number;materials?:{name:string;geneName?:string}[]};history?:{kind:string;at?:number;location?:string;result?:string;before?:number;after?:number}[];notes?:{name:string;text:string;currentText?:string}[]};
type OwnItem612=InventoryItem&{showcased:boolean;history?:StoredHistory630};
const art630="/assets/workshop097/";
const visual630=true;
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
   if(isCurrent.current&&!c.signal.aborted){setData(r.storage);setLost(undefined);setConfirmRelease(false);setNote(actionText[op.action]+(r.receipt.replayed?" Подтверждение прежнего запроса.":""));if(op.action==="claim")choose(r.storage.own?.slot);if(op.action==="release")choose(sceneSlot);await useGameStore.getState().refreshSnapshot223();onReconcile()}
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
 return <>
  {!sceneSlot&&<Action681 className="storage612-entry" data-storage612-entry aria-label="Личные закрома" disabled={disabled||busy} onClick={openPanel}><span aria-hidden="true" className="storage612-icon"/>Закрома</Action681>}
  {open&&createPortal(<GameWindow data-kit682="personal" data-visual678="personal" label="Личные закрома" className="storage612-window" onClose={close} canClose={!busy}>{dismiss=><>
   <GameMedallion aria-label="Закрыть" className="wax-close" disabled={busy} onClick={dismiss}>✕</GameMedallion>
   <div className="storage612-scroll">
    <GameHeading title="Личные закрома" eyebrow="Личная мастерская"/>
    <p className="storage612-intro">Занято мест: {total}/10. Выбери сундук. Чужие вещи можно только осматривать на витринах.</p>
    <details className="storage612-note"><summary>Правила личных закромов</summary><p>{lessonText}</p></details>
    {!data.admissionOpen&&<GameNotice tone="quiet">Новые операции закрыты. Своё имущество можно забрать, снять с витрины и освободить пустое место.</GameNotice>}
    {!sceneSlot?<><div className="storage612-map" ref={map} aria-label="План закромов">
     <button type="button" className="storage612-furniture storage612-bench" disabled={busy} onClick={()=>{close();onWorkbench()}}>⚒ Верстак</button>
     <div className="storage612-aisle" aria-hidden="true"><span className="storage612-avatar" style={{"--row":(row-1)%5+1,"--compact-row-avatar":row} as CSSProperties}>Я</span></div>
     {data.slots.map(s=><button type="button" key={s.slot} data-storage612-slot={s.slot} data-own={s.isOwner||undefined} data-empty={!s.name||undefined} className="storage612-furniture storage612-chest" style={{gridColumn:s.slot<=5?1:3,gridRow:(s.slot-1)%5+2,"--compact-row":s.slot+1} as CSSProperties} aria-pressed={selected===s.slot} aria-label={`Сундук ${s.slot}, ${s.name||"свободное место"}${s.isOwner?", твой":", осмотр"}`} disabled={busy} onClick={()=>move(s.slot)}><span className="storage612-icon" aria-hidden="true"/><span className="storage612-labels"><b>{s.name||"Свободен"}</b><small>№ {s.slot}{s.name?" · "+s.display.length+" в витрине":""}</small></span></button>)}
     <button type="button" className="storage612-furniture storage612-exit" disabled={busy} onClick={()=>{close();onExit()}}>К лестнице · общий ларь в избе</button>
    </div>
    <p className="storage612-note">План осмотра: фишка движется по проходу внутри панели, а не меняет серверные координаты героя. Верстак и общий ларь — прежние игровые объекты. Для ларя вернись в клеть и поднимись по лестнице.</p></>:<p className="storage612-note">Герой подошёл к месту осмотра. Для другого сундука вернись в палату. Верстак и общий ларь остались прежними.</p>}
    <section className="storage612-detail" ref={detail} aria-label="Осмотр сундука">
    {!selectedSlot?<p>Выбери именную табличку.</p>:<>
      <h3>№ {selectedSlot.slot} · {selectedSlot.name||"Свободное место"}</h3>
      {visual630&&<div className="storage630-detail-art" aria-hidden="true"><img src={art630+(mine?"chest_open":"showcase_empty")+".webp"} alt=""/></div>}
      {!selectedSlot.name?<><p>Место определяется сервером, на выбор не резервируется.</p><Action681 disabled={locked||!data.admissionOpen||!!data.own} onClick={()=>action("claim")}>Занять первое свободное место</Action681></>:
       mine&&data.own?<><p className="storage612-counts">{data.own.used} / {data.capacity} ячеек · {ownDisplay.length} / {data.displayCapacity} на витрине</p><Meter681 label="Ячейки сундука" current={data.own.used} max={data.capacity} kind="wear"/><p className="storage612-note">{tab==="bag"?"Материалы в сундуке недоступны верстаку. Верни их в рюкзак перед работой.":"Соседи видят только витрину. Выставленная вещь остаётся в твоём сундуке."}</p>
       {visual630&&<div className="storage630-cells" aria-label="Ячейки личного сундука">{Array.from({length:data.capacity},(_,i)=>{const item=data.own!.items[i];return <Slot681 key={i} rarity={item?.display_rarity??item?.rarity} count={item&&item.quantity>1?item.quantity:undefined} broken={!!item&&item.max_durability>0&&item.durability===0} data-occupied={!!item||undefined} data-showcase={item?.showcased||undefined} aria-label={item?title612(item):"Свободная ячейка "+(i+1)} disabled={!item||busy} onClick={()=>{setTab("chest");setInspect(item.id);requestAnimationFrame(()=>document.querySelector("[data-storage630-inspected=true]")?.scrollIntoView({block:"center"}))}}>{item?<Goods code={item.template_code} name={title612(item)} rarity={item.display_rarity??item.rarity} category={item.category} defer/>:i+1}</Slot681>})}</div>}
       {visual630&&<div className="storage630-showcells" aria-label="Пять мест витрины">{Array.from({length:data.displayCapacity},(_,i)=><span key={i} data-occupied={!!ownDisplay[i]||undefined} title={ownDisplay[i]?title612(ownDisplay[i]):"Свободное место"}>{ownDisplay[i]?<Goods code={ownDisplay[i].template_code} name={title612(ownDisplay[i])} rarity={ownDisplay[i].display_rarity??ownDisplay[i].rarity} category={ownDisplay[i].category} defer/>:"◇"}</span>)}</div>}
       <div className="storage612-tabs" role="tablist">{([['chest','Сундук'],['bag','Рюкзак'],['display','Витрина']] as const).map(([key,label])=><Action681 key={key} role="tab" aria-selected={tab===key} disabled={busy} onClick={()=>{setTab(key);setInspect(undefined)}}>{label}</Action681>)}</div>
       {tab==="bag"&&data.own.used>=data.capacity&&<p role="status">Сундук полон. Забери вещь в рюкзак, чтобы освободить ячейку.</p>}
       {tab!=="bag"&&ownDisplay.length>=data.displayCapacity&&<p role="status">Все места на витрине заняты. Сними один экспонат, чтобы выставить другой.</p>}
       <div className="storage612-list">{ownItems.map(item=>{const show="showcased" in item&&item.showcased;const key=item.id,visible=inspect===key;return <article className="storage612-item" key={key} data-storage630-inspected={visible||undefined}>
        <div className="storage612-item-summary"><strong>{title612(item)}{item.quantity>1?` × ${item.quantity}`:""}</strong><small>{item.quality_score>0?`Качество ${item.quality_score}`:""}{item.max_durability>0?` · ${item.durability}/${item.max_durability}`:""}{show?" · На витрине":""}</small></div>
        <div className="storage612-actions">{tab==="bag"?<Action681 disabled={locked||!data.admissionOpen||data.own!.used>=data.capacity} onClick={()=>action("deposit",key)}>Положить</Action681>:<><Action681 disabled={locked} onClick={()=>action("withdraw",key)}>Забрать в рюкзак</Action681><Action681 disabled={locked||(!show&&(!data.admissionOpen||ownDisplay.length>=data.displayCapacity))} onClick={()=>action(show?"hide":"show",key)}>{show?"Снять с витрины":"Выставить на витрину"}</Action681></>}
        <Action681 disabled={busy} aria-expanded={visible} onClick={()=>setInspect(visible?undefined:key)}>{visible?"Свернуть описание":"Осмотр"}</Action681></div>
        {visible&&<div className="storage612-item-detail"><Goods code={item.template_code} name={title612(item)} rarity={item.display_rarity??item.rarity} category={item.category} defer/><div><GameRarity code={item.display_rarity??item.rarity}/>{item.quality_score>0&&<p>Качество {item.quality_score}</p>}{item.max_durability>0&&<Meter681 label="Прочность" current={item.durability} max={item.max_durability} kind="wear"/>}<small>Свойства сохраняются у того же экземпляра.</small>{'history' in item&&!!item.history&&<StoredMemory630 history={item.history as StoredHistory630}/>}</div></div>}
       </article>})}{!ownItems.length&&<p>{tab==="display"?"Выбери вещь в сундуке и нажми «Выставить на витрину».":tab==="chest"?"Открой «Рюкзак», чтобы положить первую вещь.":"В рюкзаке нет доступных для хранения вещей."}</p>}</div>
       {data.own.used===0&&(confirmRelease?<div className="storage612-confirm"><p>Освободить пустой сундук и убрать именную табличку?</p><Action681 tone="danger" disabled={locked} onClick={()=>action("release")}>Да, освободить</Action681><Action681 disabled={busy} onClick={()=>setConfirmRelease(false)}>Отмена</Action681></div>:<Action681 disabled={locked} onClick={()=>setConfirmRelease(true)}>Освободить пустое место</Action681>)}
       </>:<><p>Чужая витрина · доступ к содержимому сундука закрыт.</p>{visual630&&<div className="storage630-showcells" aria-label="Пять мест чужой витрины">{Array.from({length:data.displayCapacity},(_,i)=><span key={i} data-occupied={selectedSlot.display.some(x=>x.position===i+1)||undefined}>{selectedSlot.display.find(x=>x.position===i+1)?<Goods code={selectedSlot.display.find(x=>x.position===i+1)!.template_code} name={title612(selectedSlot.display.find(x=>x.position===i+1)!)} rarity={selectedSlot.display.find(x=>x.position===i+1)!.rarity} category={selectedSlot.display.find(x=>x.position===i+1)!.category} defer/>:"◇"}</span>)}</div>}<div className="storage612-list">{selectedSlot.display.map(item=>{const key=`public-${selectedSlot.slot}-${item.position}`,visible=inspect===key;return <article className="storage612-item" key={key}>
       <div className="storage612-item-summary"><strong>{title612(item)}{item.quantity>1?` × ${item.quantity}`:""}</strong><small>{item.quality_score>0?`Качество ${item.quality_score}`:""}{item.max_durability>0?` · ${item.durability}/${item.max_durability}`:""}</small></div><div className="storage612-actions"><Action681 disabled={busy} aria-expanded={visible} onClick={()=>setInspect(visible?undefined:key)}>{visible?"Свернуть описание":"Осмотр"}</Action681></div>
       {visible&&<div className="storage612-item-detail"><Goods code={item.template_code} name={title612(item)} rarity={item.rarity} category={item.category} defer/><div><GameRarity code={item.rarity}/>{item.max_durability>0&&<Meter681 label="Прочность" current={item.durability} max={item.max_durability} kind="wear"/>}<small>Публичная витрина, без доступа к чужому имуществу.</small></div></div>}</article>})}{!selectedSlot.display.length&&<p>На витрине пока пусто.</p>}</div></>}
      </>}
    </section>
    {note&&<GameNotice>{note}</GameNotice>}
    <div className="storage612-reconcile"><Action681 disabled={busy} onClick={()=>void refresh()}>Сверить сундук</Action681>{lost&&<Action681 tone="primary" disabled={busy} onClick={()=>void send(lost)}>Повторить тот же запрос</Action681>}</div>
   </div>
  </>}</GameWindow>,document.body)}
 </>;
}

function StoredMemory630({history:h}:{history:StoredHistory630}){return <details className="storage630-history"><summary>Память вещи</summary><p>{h.origin||"Происхождение не установлено"}{h.creator?" · Мастер: "+h.creator:""}</p><p>{[typeof h.journeys==="number"?"Походы: "+h.journeys:"",typeof h.repairs==="number"?"Ремонты: "+h.repairs:"",typeof h.breaks==="number"?"Поломки: "+h.breaks:"",typeof h.transfers==="number"?"Передачи: "+h.transfers:""].filter(Boolean).join(" · ")||"Число прежних событий не установлено."}</p>{h.creation&&<p>{h.creation.site} · качество {h.creation.quality} · {h.creation.materials?.map(m=>m.name+(m.geneName?" ("+m.geneName+")":"")).join(", ")}</p>}{h.notes?.map((n,i)=><p key={i}><b>{n.name}</b> {n.text} {n.currentText}</p>)}{h.history?.length?<ol>{h.history.map((v,i)=><li key={i}>{v.kind} {[v.location,v.result].filter(Boolean).join(" · ")} {v.before!==undefined&&v.after!==undefined?`${v.before} → ${v.after}`:""}</li>)}</ol>:<p>Записей пока нет.</p>}</details>}
