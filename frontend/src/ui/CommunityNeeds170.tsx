import {useCallback,useEffect,useRef,useState} from "react";
import {gameApi,request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {isForeground136,useForeground136} from "../lifecycle/foreground136";
import type {HutSnapshot,NeedState170} from "../types/game";
import {GameButton,GameConfirm,GameMeter,GameNotice} from "./GameUi096";
import {Goods,itemName} from "./Artwork";
import {wantsNeeds170,resetNeeds170} from "./modalIntent128";
import {MapMaterialCard163} from "./MapMaterialCard163";
import {RecipeTracking160} from "./RecipeTracking160";
import {finishTracked160} from "../workshop160/tracking";
import "./communityNeeds170.css";

type Contribution={event_id:string;request_id:string;code:string;quantity:number};
type Reply={state:NeedState170;snapshot:HutSnapshot;result:{message:string}};
const statusText={active:"Общее дело",success:"Справились",partial:"Справились не полностью",failed:"Не успели"};
function timeLeft(end:number,now:number){
 const minutes=Math.max(0,Math.ceil((end-now)/60));
 return minutes===0?"Срок истёк":minutes<60?`${minutes} мин.`:`${Math.floor(minutes/60)} ч. ${minutes%60} мин.`;
}
const time=()=>Date.now()/1000;
export function CommunityNeeds170(){
 const compact=useGameStore(s=>s.snapshot?.hut.needs170);
 const token=useGameStore(s=>s.token),viewer=useGameStore(s=>s.snapshot?.me.id);
 const foreground=useForeground136(),connected=useGameStore(s=>s.wsConnected);
 const [open,setOpen]=useState(wantsNeeds170),[state,setState]=useState<NeedState170>(),[note,setNote]=useState("");
 const [source,setSource]=useState<string|null>(null),[confirm,setConfirm]=useState<Contribution|null>(null);
 const [busy,setBusy]=useState(false),[retry,setRetry]=useState<Contribution|null>(null);
 const [now,setNow]=useState(time),[offset,setOffset]=useState(0);
 const visible=useRef(open);visible.current=open;
 const read=useRef<AbortController|null>(null),revision=useRef(0),working=useRef(false),mounted=useRef(true),refreshAgain=useRef(false);
 useEffect(()=>{resetNeeds170();mounted.current=true;return()=>{mounted.current=false;read.current?.abort();}},[]);
 const accept=useCallback((fresh:NeedState170)=>{
  if(!mounted.current)return;
  setState(fresh);setOffset(fresh.serverTime-time());setNow(time());
 },[]);
 const refresh=useCallback(async()=>{
  if(!token||!open||!foreground||!visible.current||!isForeground136())return;
  if(working.current){refreshAgain.current=true;return;}
  read.current?.abort();const controller=new AbortController();read.current=controller;const rev=++revision.current;
  try{const result=await request<NeedState170>("/hut/needs170",token,undefined,controller.signal);
   if(!controller.signal.aborted&&revision.current===rev)accept(result);
  }catch(e){if(!controller.signal.aborted&&mounted.current)setNote((e as Error).message);}
  finally{if(read.current===controller)read.current=null;}
 },[open,foreground,token,accept]);
 useEffect(()=>{
  if(!open||!foreground)return;
  void refresh();
  const changed=()=>void refresh();
  window.addEventListener("shron:needs170:update",changed);
  const timer=window.setInterval(()=>setNow(time()),30_000);
  return()=>{window.removeEventListener("shron:needs170:update",changed);window.clearInterval(timer);read.current?.abort();};
 },[open,foreground,connected,refresh]);
 const event=state?.event;
 const deadlineKey=event?.status==="active"?event.deadline:null;
 useEffect(()=>{
  if(!open||!foreground||deadlineKey===null||!state)return;
  // One deadline wake, not a polling loop. The server decides the outcome.
  const expiry=window.setTimeout(()=>void refresh(),Math.max(500,(deadlineKey-state.serverTime)*1000+500));
  return()=>clearTimeout(expiry);
 },[open,foreground,deadlineKey,state?.serverTime,refresh]);
 async function mutate(path:string,body:Contribution|{event_id:string}){
  if(!token||working.current)return;
  const prior=useGameStore.getState().snapshot;
  working.current=true;setBusy(true);setNote("");read.current?.abort();++revision.current;
  try{
   const reply=await request<Reply>(path,token,body);
   const store=useGameStore.getState();
   if(store.token===token&&store.snapshot?.me.id===reply.snapshot.me.id){
    if(store.snapshot===prior)useGameStore.setState({snapshot:reply.snapshot});
    else {
     // A concurrent peer message may have refreshed the community while we
     // wrote. Reconcile from the signed server, never replace newer state.
     const before=store.snapshot;
     const current=await gameApi.getSnapshot(token).catch(()=>null);
     if(current&&useGameStore.getState().snapshot===before&&useGameStore.getState().token===token)useGameStore.setState({snapshot:current});
     refreshAgain.current=true;
    }
   }
   if(!mounted.current)return;
   accept(reply.state);setRetry(null);setNote(reply.result.message);
   if(reply.state.event?.status!=="active"&&viewer)finishTracked160(viewer,"needs170:"+body.event_id);
  }catch(e){
   if(!mounted.current)return;
   setNote((e as Error).message);if("request_id" in body)setRetry(body);
  }finally{
   working.current=false;if(mounted.current){setBusy(false);if(refreshAgain.current){refreshAgain.current=false;void refresh();}}
  }
 }
 function propose(code:string,quantity:number){
  if(!event||!state?.canContribute||busy||retry||quantity<1)return;
  const body={event_id:event.id,code,quantity,request_id:crypto.randomUUID()};
  if(quantity>1)setConfirm(body);else void mutate("/hut/needs170/contribute",body);
 }
 if(compact?.enabled===false||(!compact&&!state?.enabled))return null;
 const total=event?.needs.reduce((n,r)=>n+r.target,0)??0,done=event?.needs.reduce((n,r)=>n+r.collected,0)??0;
 const needs=event?.needs.filter(r=>r.target>r.collected).map(r=>({code:r.code,quantity:r.target-r.collected}))??[];
 const ended=!!event&&event.status!=="active";
 return <section className="needs170" aria-label="Общие потребности" data-needs170-status={event?.status??(compact?.active?"active":"quiet")}>
  <GameButton className="needs170-summary" aria-expanded={open} onClick={()=>setOpen(v=>!v)}>
   <img src="/assets/042/basket.webp" alt=""/>
   <span><small>{compact?.active?"Общине нужна помощь"+(compact.remaining?" · осталось "+Object.values(compact.remaining).reduce((a,b)=>a+b,0):""):"Общие потребности"}</small><strong>{compact?.title??event?.title??"Спокойные дни"}</strong></span>
   <span aria-hidden="true">{open?"⌄":"›"}</span>
  </GameButton>
  {open&&<div className="needs170-detail" aria-busy={busy}>
   {!state?<p role="status">Сверяем список нужд…</p>:!state.enabled?<p>Пока спокойно.</p>:!event?
    <p>Поселение отдыхает. {state.nextAt?`Следующие вести — не раньше чем через ${timeLeft(state.nextAt,now+offset)}.`:"Новых нужд нет."}</p>:
    <>
     <div className="needs170-heading"><b>{statusText[event.status]}</b>{!ended&&<span data-needs170-time>Осталось: {timeLeft(event.deadline,now+offset)}</span>}</div>
     <GameMeter label="Общий вклад" value={done} max={total} kind="energy"/>
     <small data-needs170-total>Собрано {done} из {total} · Осталось {total-done}</small>
     <small>Цель рассчитана на {event.activeCount} активных участников.</small>
     {ended?<GameNotice tone={event.status==="failed"?"danger":"quiet"}>{event.status==="success"?event.successText:event.status==="partial"?event.partialText:event.failureText}</GameNotice>:
      <p className="needs170-voluntary">Сначала оставь запас на оружие, ремонт и лечение. Помощь добровольна.</p>}
     <details className="hut-fold needs170-story"><summary><strong>Что случилось?</strong><small>{event.npc}</small></summary>
      <p>{event.description}</p><p className="needs170-cause">Причина: {event.cause}</p>
      <blockquote><strong>{event.npc}</strong><br/>«{event.npcLine}»</blockquote>
     </details>
     <div className="needs170-resources">{event.needs.map(row=>{
      const remaining=Math.max(0,row.target-row.collected),amount=Math.min(remaining,row.owned),disabled=busy||!!retry||ended||!state.canContribute;
      return <article className="needs170-resource" key={row.code} data-needs170-code={row.code}>
       <GameButton className="needs170-material" aria-label={`Где добыть: ${row.name}`} onClick={()=>setSource(row.code)}>
        <Goods code={row.code} name={row.name}/><span><b>{row.name}</b><small>Собрано {row.collected}/{row.target} · осталось {remaining}</small><small>В сумке {row.owned} · твой вклад {row.mine}</small></span>
       </GameButton>
       {!ended&&<div className="needs170-choices">
        <GameButton disabled={disabled||amount<1} onClick={()=>propose(row.code,1)}>Передать 1</GameButton>
        <GameButton disabled={disabled||amount<5} onClick={()=>propose(row.code,5)}>Передать 5</GameButton>
        <GameButton tone="primary" disabled={disabled||amount<remaining||!remaining} onClick={()=>propose(row.code,remaining)} aria-label={`Передать необходимое количество: ${remaining}`}>Всё нужное · {remaining}</GameButton>
       </div>}
      </article>;
     })}</div>
     {!ended&&needs.length>0&&<RecipeTracking160 recipeId={"needs170:"+event.id} name={event.title} needs={needs}/>}
     {!ended&&!state.canContribute&&state.reason&&<GameNotice>{state.reason}</GameNotice>}
     <details className="hut-fold needs170-participants"><summary><strong>Участники · {event.participants.length}</strong><small>Твой вклад · {event.myContribution}</small></summary>
      <ul>{event.participants.map(actor=><li key={actor.id}><span>{actor.name}</span><b>{actor.quantity}</b></li>)}</ul>
      {!event.participants.length&&<p>Пока никто не помог.</p>}
     </details>
     {!ended&&<details className="hut-fold"><summary><strong>Что изменится?</strong></summary><p>Успех: {event.successText}</p><p>Частично: {event.partialText}</p><p>Неудача: {event.failureText}</p></details>}
     {event.effect&&<p className="needs170-effect" data-needs170-effect>{event.effect.text} · {timeLeft(event.effect.until,now+offset)}</p>}
     {ended&&event.reward.text&&<p>{event.reward.text}</p>}
     {ended&&event.reward.eligible&&!event.reward.claimed&&<GameButton tone="primary" disabled={busy} onClick={()=>void mutate("/hut/needs170/reward",{event_id:event.id})}>Получить благодарность</GameButton>}
     {event.reward.claimed&&<small>Благодарность получена.</small>}
    </>}
   {!!state?.pendingRewards?.length&&<div className="needs170-pending"><small>Прежние дела · памятных записей: {state.pendingRewards.length}</small><p>{state.pendingRewards[0].title}: {state.pendingRewards[0].text}</p><GameButton tone="primary" disabled={busy} onClick={()=>void mutate("/hut/needs170/reward",{event_id:state.pendingRewards![0].eventId})}>Забрать памятную запись</GameButton></div>}
   {note&&<GameNotice>{note}</GameNotice>}
   {retry&&<><p>Проверить предыдущую передачу безопасно: повторная команда не спишет её дважды.</p><GameButton disabled={busy} onClick={()=>void mutate("/hut/needs170/contribute",retry)}>Проверить передачу</GameButton><GameButton disabled={busy} onClick={()=>{setRetry(null);void refresh();}}>Сверить актуальный вклад</GameButton></>}
   {!state&&note&&<GameButton onClick={()=>void refresh()}>Повторить загрузку</GameButton>}
  </div>}
  {source&&<MapMaterialCard163 item={{code:source,name:itemName(source)}} location="Общие потребности" context="community" close={()=>setSource(null)}/>}
  {confirm&&<GameConfirm title="Передать общине?" description={`Из рюкзака уйдёт ${itemName(confirm.code)} ×${confirm.quantity}. Вклад нельзя забрать назад.`} ok="Передать" busy={busy} onCancel={()=>setConfirm(null)} onConfirm={()=>{setConfirm(null);void mutate("/hut/needs170/contribute",confirm);}}/>}
 </section>;
}
