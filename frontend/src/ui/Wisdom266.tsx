import {useEffect,useLayoutEffect,useRef,useState} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {useForeground136} from "../lifecycle/foreground136";
import {GameButton,GameHeading,GameNotice} from "./GameUi096";
import {Action681} from "./gameKit681/Action681";
import {interfaceIcon267} from "./itemArt267";
import {DecoArt267} from "./DecoArt267";
import "./wisdom266.css";

type Reading={id:string;title:string;text:string;status?:"read"|"skipped"|"new"};
type Changes={title:string;changed:string;why:string;effect:string;prepare:string;safety:string};
type State={enabled:boolean;version:string;changes:Changes|null;pending:Reading|null;rules:Reading[];history:Reading[];versionStatus:"read"|"skipped"|"new"};
const OPEN="shron:wisdom266-open",SIGNAL="shron:wisdom266-signal";
export const openWisdom266=()=>window.dispatchEvent(new Event(OPEN));
export const signalWisdom266=(signal:string)=>window.dispatchEvent(new CustomEvent(SIGNAL,{detail:signal}));

// No client-derived rule conditions: authoritative facts determine which first
// explanation is pending. Rules remain available on demand in the Chronicle.
export function Wisdom266Host({paused=false}:{paused?:boolean}){
 const token=useGameStore(s=>s.token),activeModal=useGameStore(s=>s.activeModal),home=useGameStore(s=>s.snapshot?.me.in_home&&!s.snapshot.me.on_road&&s.snapshot.me.onboarding_step>=5),signal=useGameStore(s=>s.snapshot?.wisdom266Trigger),foreground=useForeground136();
 const [state,setState]=useState<State>(),[dialog,setDialog]=useState<"rules"|"changes"|null>(null),[tab,setTab]=useState<"rules"|"history"|"changes">("rules"),[note,setNote]=useState(""),[busy,setBusy]=useState(false),[quiet,setQuiet]=useState(false),[tick,setTick]=useState(0);
 const live=useRef(false),working=useRef(false),read=useRef<AbortController>(),dialogRef=useRef<HTMLDialogElement>(null),last=useRef<string>(),shownVersion=useRef<string>();
 useEffect(()=>{live.current=true;return()=>{live.current=false;read.current?.abort();}},[]);
 useEffect(()=>{const onOpen=()=>{setTab("rules");setDialog("rules");setTick(n=>n+1);};const onSignal=(e:Event)=>{const s=(e as CustomEvent<unknown>).detail;if(typeof s==="string"&&s!==last.current){last.current=s;setQuiet(false);setTick(n=>n+1);}};window.addEventListener(OPEN,onOpen);window.addEventListener(SIGNAL,onSignal);return()=>{window.removeEventListener(OPEN,onOpen);window.removeEventListener(SIGNAL,onSignal);};},[]);
 useEffect(()=>{if(signal&&signal!==last.current){last.current=signal;setQuiet(false);setTick(n=>n+1)}},[signal]);
 useEffect(()=>{
  if(!token||!foreground||working.current)return;
  read.current?.abort();const ctrl=new AbortController();read.current=ctrl;
  request<State>("/v030/wisdom266",token,undefined,ctrl.signal).then(result=>{if(live.current&&!ctrl.signal.aborted)setState(result)}).catch((e:Error)=>{if(live.current&&!ctrl.signal.aborted)setNote(e.message)});
  return()=>ctrl.abort();
 },[token,foreground,tick]);
 useEffect(()=>{if(!paused&&foreground&&home&&activeModal==="NONE"&&!dialog&&state?.enabled&&state.changes&&state.versionStatus==="new"&&shownVersion.current!==state.version){shownVersion.current=state.version;setTab("changes");setDialog("changes");}},[state,home,activeModal,paused,foreground,dialog]);
 useEffect(()=>{const el=dialogRef.current;if(!dialog||!el)return;const origin=document.activeElement;el.showModal();return()=>{el.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};},[dialog]);
 async function mark(id:string,disposition:"read"|"skipped"){
  if(!token||working.current)return;working.current=true;read.current?.abort();setBusy(true);setNote("");
  try{const reply=await request<State>("/v030/wisdom266",token,{id,disposition});if(live.current){setState(reply);setQuiet(true);if(id===reply.version&&dialog==="changes")setDialog(null);}}
  catch(e){if(live.current)setNote((e as Error).message)}finally{working.current=false;if(live.current)setBusy(false)}
 }
 function close(){if(busy)return;if(dialog==="changes"&&state?.versionStatus==="new")void mark(state.version,"skipped");else setDialog(null)}
 const pending=state?.enabled&&!dialog&&!quiet&&!paused&&foreground&&activeModal==="NONE"?state.pending:null;
 // On a very short workshop scene the full floating explanation can cover
 // the real workbench. Offer a deliberate expansion instead: the pending
 // server lesson is not marked read or skipped merely by working.
 const room=useGameStore(s=>s.snapshot?.me.room_location);
 const [short,setShort]=useState(()=>window.matchMedia("(max-height: 520px)").matches);
 const [expanded,setExpanded]=useState(false);
 const compact=short&&room==="cellar_1";
 useEffect(()=>{const media=window.matchMedia("(max-height: 520px)");const update=()=>setShort(media.matches);media.addEventListener("change",update);return()=>media.removeEventListener("change",update)},[]);
 useEffect(()=>setExpanded(false),[pending?.id,room,activeModal]);

 // A contextual lesson is non-modal. Its position must follow the actual
 // navigation dock, which grows with system text and short-screen wrapping.
 const [dock,setDock]=useState<{bottom:number;maxHeight:number}>();
 useLayoutEffect(()=>{
  if(!pending){setDock(undefined);return;}
  let footer:HTMLElement|null=null;
  const measure=()=>{
   if(!footer){setDock(undefined);return;}
   const rect=footer.getBoundingClientRect(),height=window.innerHeight;
   if(rect.height<=0||rect.top>=height){setDock(undefined);return;}
   const next={bottom:Math.max(0,height-rect.top+8),maxHeight:Math.max(0,Math.min(height*.38,rect.top-16))};
   setDock(previous=>previous?.bottom===next.bottom&&previous.maxHeight===next.maxHeight?previous:next);
  };
  const observer=new ResizeObserver(measure);
  const findDock=()=>{
   const next=document.querySelector<HTMLElement>("footer.home");
   if(next===footer)return;
   observer.disconnect();footer=next;
   if(footer)observer.observe(footer);
   measure();
  };
  // The home scene is lazy-mounted and can replace its footer; observe the
  // structural change, not game state or lesson data.
  const mounts=new MutationObserver(findDock);
  mounts.observe(document.body,{childList:true,subtree:true});
  findDock();
  window.addEventListener("resize",measure);
  return()=>{mounts.disconnect();observer.disconnect();window.removeEventListener("resize",measure);};
 },[pending?.id,home]);
 const changes=state?.changes;
 const selected=tab==="history"?state?.history:state?.rules;
 return <>
  {pending&&<aside className="wisdom266-toast" style={dock} data-wisdom266-pending={pending.id} data-wisdom702-compact={compact&&!expanded||undefined} aria-label="Мудрость выжившего">
   {compact&&!expanded?<Action681 className="wisdom702-reveal" aria-label={"Совет: "+pending.title} aria-expanded={false} onClick={()=>setExpanded(true)}>Совет</Action681>:<>
    {compact&&<Action681 className="wisdom702-collapse" aria-label="Свернуть подсказку" aria-expanded={true} onClick={()=>setExpanded(false)}>Свернуть</Action681>}
    <strong>{pending.title}</strong><p>{pending.text}</p><div><Action681 tone="primary" disabled={busy} onClick={()=>void mark(pending.id,"read")}>Запомнить</Action681><Action681 disabled={busy} onClick={()=>void mark(pending.id,"skipped")}>Пропустить</Action681></div>{note&&<small role="status">{note}</small>}
   </>}
  </aside>}
  {dialog&&<dialog ref={dialogRef} className="wisdom266" aria-label={dialog==="changes"?"Что изменилось":"Правила мира"} onCancel={e=>{e.preventDefault();e.stopPropagation();close()}}>
   <GameHeading title={dialog==="changes"?"Что изменилось":"Мудрость выжившего"} eyebrow="Летопись" art={<DecoArt267 src={interfaceIcon267("wisdom",import.meta.env.VITE_SHRON267_PRIVATE_ART==="1")} fallback="/assets/041/book.webp"/>}><GameButton aria-label="Закрыть правила" disabled={busy} onClick={close}>✕</GameButton></GameHeading>
   {dialog==="rules"&&<nav aria-label="Страницы правил">{([['rules','Правила мира'],['history','Прочитанное'],['changes','Изменения']] as const).map(([id,label])=><GameButton key={id} aria-pressed={tab===id} onClick={()=>setTab(id)}>{label}</GameButton>)}</nav>}
   <div className="wisdom266-scroll" aria-busy={busy}>
   {!state?<p role="status">{note||"Открываем летопись…"}</p>:tab==="changes"?changes?<article><h3>{changes.title}</h3>{([['changed','Что изменилось'],['why','Зачем'],['effect','Что это значит'],['prepare','Как подготовиться'],['safety','Прежние вещи']] as const).map(([id,label])=><section key={id}><strong>{label}</strong><p>{changes[id]}</p></section>)}</article>:<p>Запись об обновлении пока недоступна.</p>:
    selected?.length?selected.map(row=><details key={row.id} data-wisdom266-topic={row.id}><summary><strong>{row.title}</strong>{row.status&&row.status!=="new"&&<small>{row.status==="read"?"Прочитано":"Пропущено"}</small>}</summary><p>{row.text}</p>{row.status!=="read"&&<GameButton disabled={busy} onClick={()=>void mark(row.id,"read")}>Запомнить</GameButton>}</details>):<p>Здесь появятся прочитанные объяснения.</p>}
   </div>
   {tab==="changes"&&state?.versionStatus==="new"&&<div className="wisdom266-actions"><GameButton tone="primary" disabled={busy} onClick={()=>void mark(state.version,"read")}>Понятно</GameButton><GameButton disabled={busy} onClick={()=>void mark(state.version,"skipped")}>Пропустить</GameButton></div>}
   {note&&<GameNotice>{note}</GameNotice>}
  </dialog>}
 </>;
}
