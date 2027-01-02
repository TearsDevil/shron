import {useEffect,useRef,useState} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {useForeground136} from "../lifecycle/foreground136";
import type {HutSnapshot} from "../types/game";
import {GameNotice} from "./GameUi096";
import {Action681 as GameButton} from "./gameKit681/Action681";
import {Goods,itemName} from "./Artwork";
import "./communityOrders252.css";

type OrderCode="quiet_chest"|"dry_bed"|"spare_wrap";
type Offer={id:OrderCode;name:string;description:string;cost:{code:string;required:number;owned:number}[]};
type State={revision:number;canOrder:boolean;offers:Offer[];
 active:{id:string;code:OrderCode;phase:"reserved"|"road"|"sleep";cost:Record<string,number>}|null;
 last:{code:OrderCode;used:boolean;message:string}|null;
 weapon?:{name:string;durability:number;maxDurability:number;repairCost:Record<string,number>}};
type Command={revision:number;request_id:string;action:"reserve"|"cancel";code?:OrderCode};
type Reply={state:State;snapshot:HutSnapshot};

export function CommunityOrders252(){
 const token=useGameStore(s=>s.token),foreground=useForeground136();
 const [open,setOpen]=useState(false),[state,setState]=useState<State>();
 const [note,setNote]=useState(""),[busy,setBusy]=useState(false);
 const [confirm,setConfirm]=useState<Offer|null>(null),[retry,setRetry]=useState<Command|null>(null);
 const mounted=useRef(true),working=useRef(false),read=useRef<AbortController|null>(null);
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false;read.current?.abort();}},[]);
 useEffect(()=>{
  if(!open||!token||!foreground||working.current)return;
  read.current?.abort();
  const controller=new AbortController();read.current=controller;
  request<State>("/hut/orders252",token,undefined,controller.signal).then(result=>{
   if(mounted.current&&!controller.signal.aborted){setState(result);setRetry(null);}
  }).catch((e:Error)=>{if(mounted.current&&!controller.signal.aborted)setNote(e.message);});
  return()=>controller.abort();
 },[open,token,foreground]);
 async function mutate(body:Command){
  if(!token||working.current)return;
  read.current?.abort();working.current=true;setBusy(true);setNote("");
  try{
   const reply=await request<Reply>("/hut/orders252",token,body);
   const store=useGameStore.getState();
   if(store.token===token&&store.snapshot?.me.id===reply.snapshot.me.id)store.publishSnapshot223(reply.snapshot);
   if(mounted.current){setState(reply.state);setRetry(null);setConfirm(null);}
  }catch(e){if(mounted.current){setNote((e as Error).message);setRetry(body);}}
  finally{working.current=false;if(mounted.current)setBusy(false);}
 }
 function choose(action:Command["action"],code?:OrderCode){
  if(!state||!state.canOrder||busy)return;
  const body:Command={revision:state.revision,request_id:crypto.randomUUID(),action,...(code?{code}:{})};
  void mutate(body);
 }
 return <section className="orders252" aria-label="Заказы общины">
  <GameButton className="orders252-summary" aria-expanded={open} onClick={()=>setOpen(!open)}>
    <img alt="" src="/assets/042/basket.webp"/><span><small>Добровольная подготовка</small><strong>Заказы общины</strong></span><span>{open?"⌄":"›"}</span>
  </GameButton>
  {open&&<div className="orders252-bodies" aria-busy={busy}>
   <small>Один заказ одновременно. Никаких наград за заказ; только разовая польза. Неиспользованные материалы возвращаются после похода.</small>
   {!state?<p role="status">{note||"Сверяем запасы…"}</p>:<>
   {state.active?<article className="orders252-offer">
    <strong>{state.offers.find(o=>o.id===state.active?.code)?.name}</strong>
    <p>{state.active.phase==="reserved"?"Подготовлено. Можно отказаться и вернуть материалы.":"Заказ уже в деле."}</p>
    {state.active.phase==="reserved"&&<GameButton disabled={!state.canOrder||busy||!!retry} onClick={()=>choose("cancel")}>Отказаться · вернуть материалы</GameButton>}
   </article>:state.offers.map(offer=><article key={offer.id} className="orders252-offer" data-order252={offer.id}>
    <strong>{offer.name}</strong><p>{offer.description}</p>
    {offer.id==="spare_wrap"&&state.weapon&&<small>Оружие: {state.weapon.name} · {state.weapon.durability}/{state.weapon.maxDurability}.
      {Object.keys(state.weapon.repairCost).length?" Полный ремонт сейчас: "+Object.entries(state.weapon.repairCost).map(([c,n])=>itemName(c)+" ×"+n).join(", ")+".":" Ремонт сейчас не требуется."}</small>}
    {offer.cost.map(c=><div key={c.code} className="orders252-cost" data-deficit={c.owned<c.required}><Goods code={c.code}/><span><b>{itemName(c.code)}</b><small>Есть {c.owned} / нужно {c.required}{c.owned<c.required?" · Не хватает "+(c.required-c.owned):""}</small></span></div>)}
    {confirm?.id===offer.id?<div className="orders252-confirm"><GameButton tone="primary" disabled={busy||!!retry} onClick={()=>choose("reserve",offer.id)}>Подтвердить</GameButton><GameButton disabled={busy} onClick={()=>setConfirm(null)}>Отказаться</GameButton></div>:
     <GameButton disabled={busy||!!retry||!state.canOrder||offer.cost.some(c=>c.owned<c.required)} onClick={()=>setConfirm(offer)}>Подготовить</GameButton>}
   </article>)}
   {!state.canOrder&&<small>Заказы доступны, когда герой свободен в избе после обучения.</small>}
   {state.last&&<GameNotice>{state.last.message}</GameNotice>}
   </>}
   {note&&<GameNotice>{note}</GameNotice>}
   {retry&&<GameButton disabled={busy} onClick={()=>void mutate(retry)}>Повторить запрос</GameButton>}
  </div>}
 </section>;
}
