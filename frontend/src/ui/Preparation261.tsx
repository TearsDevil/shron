import {useEffect,useRef,useState} from "react";
import {request,ApiResponseError} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {useForeground136} from "../lifecycle/foreground136";
import type {HutSnapshot} from "../types/game";
import {operation201} from "../fate201/profile201";
import {Goods} from "./Artwork";
import {GameButton,GameHeading,GameNotice} from "./GameUi096";
import "./preparation261.css";

type Supply={id:string;code:string;name:string};
type Maintenance={id:string;name:string;description:string;cost:{code:string;quantity:number;owned:number}[];available:boolean;reason?:string};
export type PreparationState261={enabled:boolean;packEnabled?:boolean;cityOnly?:boolean;maintenanceEnabled?:boolean;canPrepare?:boolean;revision:number;capacity:number;selected:string[];items:Supply[];maintenance:Maintenance[]};
type Command={revision:number;request_id:string;action:"pack"|"maintain";items?:string[];code?:string};
type Reply={state:PreparationState261;snapshot:HutSnapshot};

// Selection is explicit, never a debit. Only acknowledged server revisions and
// exact held item UUIDs are used. Retrying an uncertain mutation reuses its ID.
export function Preparation261({token,close}:{token:string;close:()=>void}){
 const foreground=useForeground136();
 const [state,setState]=useState<PreparationState261>();
 const [selected,setSelected]=useState<string[]>([]),[tab,setTab]=useState<"pack"|"maintenance">("pack");
 const [busy,setBusy]=useState(false),[note,setNote]=useState(""),[retry,setRetry]=useState<Command>();
 const [confirm,setConfirm]=useState<string>(),[reload,setReload]=useState(0);
 const ref=useRef<HTMLDialogElement>(null),alive=useRef(false),working=useRef(false),read=useRef<AbortController>();
 useEffect(()=>{
  alive.current=true;const el=ref.current,origin=document.activeElement;
  el?.showModal();return()=>{alive.current=false;read.current?.abort();el?.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};
 },[]);
 function accept(next:PreparationState261){if(next.packEnabled===false&&next.maintenanceEnabled)setTab("maintenance");setState(next);setSelected(next.selected??[]);setConfirm(undefined);setRetry(undefined);}
 useEffect(()=>{
  if(!foreground||working.current||retry)return;
  const ctrl=new AbortController();read.current=ctrl;
  request<PreparationState261>("/hut/preparation261",token,undefined,ctrl.signal).then(result=>{
   if(alive.current&&!ctrl.signal.aborted)accept(result);
  }).catch((e:Error)=>{if(alive.current&&!ctrl.signal.aborted)setNote(e.message);});
  return()=>ctrl.abort();
 },[token,foreground,reload]);
 async function mutate(body:Command){
  if(working.current)return;
  working.current=true;read.current?.abort();setBusy(true);setNote("");
  try{
   const reply=await request<Reply>("/hut/preparation261",token,body);
   const store=useGameStore.getState();
   if(store.token===token&&store.snapshot?.me.id===reply.snapshot.me.id)store.publishSnapshot223(reply.snapshot);
   if(alive.current){accept(reply.state);setNote(body.action==="pack"?"Походный комплект подготовлен.":"Работа завершена. Запасы обновлены.");}
  }catch(e){if(alive.current){setNote((e as Error).message);if(e instanceof ApiResponseError&&[400,403,409,422].includes(e.status)){setRetry(undefined);setReload(n=>n+1);}else setRetry(body);}}
  finally{working.current=false;if(alive.current)setBusy(false);}
 }
 const locked=busy||!!retry||!state?.canPrepare;
 const groups=new Map<string,Supply[]>();
 for(const row of state?.items??[])groups.set(row.code,[...(groups.get(row.code)??[]),row]);
 const count=selected.length,changed=JSON.stringify([...selected].sort())!==JSON.stringify([...(state?.selected??[])].sort());
 function add(rows:Supply[]){const next=rows.find(x=>!selected.includes(x.id));if(next&&count<(state?.capacity??0))setSelected(old=>[...old,next.id]);}
 function remove(rows:Supply[]){const found=rows.find(x=>selected.includes(x.id));if(found)setSelected(old=>old.filter(x=>x!==found.id));}
 function submit(action:Command["action"],code?:string){if(state&&!locked)void mutate({revision:state.revision,request_id:operation201(),action,...(action==="pack"?{items:selected}:{code})});}
 return <dialog ref={ref} className="preparation261" aria-label="Подготовка к походу" onCancel={e=>{e.preventDefault();e.stopPropagation();if(!working.current)close()}}>
  <GameHeading title="Подготовка к походу" eyebrow="У очага" art={<img alt="" src="/assets/041/bag.webp"/>}><GameButton aria-label="Закрыть подготовку" disabled={busy} onClick={close}>✕</GameButton></GameHeading>
  {!state?<p role="status">{note||"Сверяем запасы…"}</p>:!state.enabled?<p>Походный комплект пока недоступен.</p>:<>
   <nav aria-label="Раздел подготовки">{state.packEnabled!==false&&<GameButton aria-pressed={tab==="pack"} onClick={()=>setTab("pack")}>Припасы</GameButton>}{state.maintenanceEnabled!==false&&<GameButton aria-pressed={tab==="maintenance"} onClick={()=>setTab("maintenance")}>Изба</GameButton>}</nav>
   <div className="preparation261-scroll" aria-busy={busy}>
   {tab==="pack"?<>
    <div className="preparation261-slots"><strong>{count} / {state.capacity} мест</strong><progress value={count} max={Math.max(1,state.capacity)} aria-label="Места в походном комплекте"/></div>
    <p>Выбери расходники, которые возьмёшь с собой. Остальные останутся в сохранности; запас расходуется только при применении.</p>
    {state.cityOnly&&<p>Этот комплект используется в новой длинной встрече и открытой ею области. Остальные дороги сохраняют прежние правила.</p>}
    {!groups.size&&<p>Расходников пока нет. Можно собирать простые припасы и вернуться к очагу.</p>}
    {[...groups.entries()].map(([code,rows])=>{const n=rows.filter(x=>selected.includes(x.id)).length;return <article key={code} className="preparation261-row">
     <Goods code={code} name={rows[0].name}/><div className="preparation261-stepper"><GameButton aria-label={"Убрать: "+rows[0].name} disabled={locked||!n} onClick={()=>remove(rows)}>−</GameButton><b>{n}/{rows.length}</b><GameButton aria-label={"Взять: "+rows[0].name} disabled={locked||n>=rows.length||count>=state.capacity} onClick={()=>add(rows)}>+</GameButton></div>
    </article>})}
   </>:<>
    <p>Поддерживай избу, когда это полезно. В отсутствие героя материалы не списываются.</p>
    {(state.maintenance??[]).map(row=><article key={row.id} className="preparation261-maintenance"><strong>{row.name}</strong><p>{row.description}</p>
     <div className="preparation261-cost">{row.cost.map(c=><span key={c.code}><Goods code={c.code}/><small>{c.owned} / {c.quantity}</small></span>)}</div>
     {!!row.reason&&<small>{row.reason}</small>}
     {confirm===row.id?<div className="preparation261-confirm"><GameButton tone="primary" disabled={locked||!row.available} onClick={()=>submit("maintain",row.id)}>Выполнить</GameButton><GameButton disabled={busy} onClick={()=>setConfirm(undefined)}>Отмена</GameButton></div>:<GameButton disabled={locked||!row.available} onClick={()=>setConfirm(row.id)}>Подготовить</GameButton>}
    </article>)}
   </>}
   {!state.canPrepare&&<p>Подготовка доступна, когда герой свободен в избе после обучения.</p>}
   </div>
   {tab==="pack"&&<GameButton tone="primary" disabled={locked||!changed} onClick={()=>submit("pack")}>Сохранить комплект</GameButton>}
  </>}
  {!!note&&<GameNotice>{note}</GameNotice>}
  {retry&&<GameButton disabled={busy} onClick={()=>void mutate(retry)}>Повторить запрос</GameButton>}
 </dialog>;
}
