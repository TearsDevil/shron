import {lazy,Suspense,useEffect,useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {commandCoop157,hideCoop157,inviteCoop157,isCoopOpen157,refreshCoop157,reopenCoop157,useCoop157,type CoopAction} from "./session";
import "./duo.css";
const Stage=lazy(()=>import("./DuoStage157"));
const labels:Record<CoopAction,string>={accept:"Принять бой",decline:"Отказаться",cancel:"Отозвать зов",attack:"Ударить",defend:"Защищаться",cover:"Прикрыть",distract:"Отвлечь",aid:"Помочь",retreat:"Отступить"};
const intents:Record<string,string>={heavy:"Тяжёлый замах",strike:"Быстрый выпад",brace:"Защитная стойка"};
export function DuoInvite157({disabled}:{disabled:boolean}){
 const token=useGameStore(s=>s.token), {enabled,peers,session,busy,error}=useCoop157();
 const [open,setOpen]=useState(false);
 useEffect(()=>{if(token)void refreshCoop157(token)},[token]);
 if(!token||!enabled)return null;
 return <section className="duo157-invite">
 <button type="button" data-coop157-invite-open disabled={disabled||busy} onClick={()=>{if(isCoopOpen157(session)){reopenCoop157();return;}setOpen(!open);if(!open)void refreshCoop157(token)}}>Позвать напарника</button>
 {open&&!isCoopOpen157(session)&&<><p>Поражение может стоить искры. Напарник сам подтверждает участие.</p>
 {peers?.length?peers.map(p=><button type="button" key={p.id} data-coop157-invite={p.id} disabled={disabled||busy} onClick={()=>void inviteCoop157(token,p.id)}>{p.name}</button>):<p>Пока нет доступных напарников.</p>}
 {error&&<p role="alert">{error}</p>}</>}
 </section>;
}
export function DuoHost157(){
 const token=useGameStore(s=>s.token);
 const {session,visible,busy,error}=useCoop157();
 const [retreat,setRetreat]=useState(false);
 useEffect(()=>setRetreat(false),[session?.id,session?.round]);
 if(!token||!session)return null;
 if(!visible)return isCoopOpen157(session)?<button type="button" className="duo157-open" onClick={reopenCoop157}>Совместный бой</button>:null;
 const pending=session.status==="invited", live=session.status==="active";
 const actions:CoopAction[]=pending?(session.role==="recipient"?["accept","decline"]:["cancel"]): live&&!session.ownReady?session.canAct??[]:[];
 return <section className="duo157" role="dialog" aria-modal="true" aria-label="Совместный бой" data-coop157-status={session.status}>
 <header><span>{session.name}</span><button aria-label="Свернуть" onClick={hideCoop157}>×</button></header>
 {pending?<p>{session.role==="recipient"?"Тебя зовут на помощь.":"Ждём подтверждения напарника."} Поражение может стоить искры.</p>:<>
 <div className="duo157-meters">{session.heroes.map((h,i)=><div key={h.id}><b>{h.name}</b> {i===session.heroIndex?"(ты)":""}<small>{h.defeated?"Повержен":h.down?"Нужна помощь":h.retreated?"Отступил":`Здоровье ${h.hp}/${h.maxHp} · Силы ${h.stamina}/${h.maxStamina}`}</small></div>)}</div>
 <Suspense fallback={<div className="duo157-field"/>}><Stage session={session}/></Suspense>
 <small>{live?`Раунд ${session.round} · ${intents[session.intent]??session.intent} · ${session.enemyHp}/${session.enemyMaxHp}`:({active:"",invited:"",victory:"Победа",defeat:"Поражение",retreated:"Отступление",expired:"Бой завершён по таймауту",declined:"Приглашение отклонено",cancelled:"Приглашение отменено"}[session.status]??"Бой завершён")}</small>
 </>}
 {live&&<p data-coop157-own-ready={String(session.ownReady)} data-coop157-partner-online={String(session.partnerOnline)}>{!session.partnerOnline?"Связь с напарником прервалась.":session.ownReady?"Ход принят. Ждём напарника.":"Выбери действие."}</p>}
 {error&&<p role="alert">{error} <button type="button" onClick={()=>void refreshCoop157(token,true)}>Сверить бой</button></p>}
 <footer>{actions.map(action=><button type="button" data-coop157-action={action} key={action} disabled={busy} onClick={()=>{if(action==="retreat"&&!retreat){setRetreat(true);return;}void commandCoop157(token,session,action)}}>{action==="retreat"&&retreat?"Подтвердить отступление":labels[action]}</button>)}
 {!pending&&!live&&<button type="button" data-coop157-continue onClick={()=>{hideCoop157();window.dispatchEvent(new Event("shron:duo157-finish"))}}>Продолжить</button>}</footer>
 </section>;
}
