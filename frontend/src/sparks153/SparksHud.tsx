import {atmosphere227Art,atmosphere227Enabled} from "../game/atmosphere227Model";
import {useEffect,useRef,useState} from "react";
import {createPortal} from "react-dom";
import {request} from "../api/client";
import {contentAsset147} from "../art/contentAssets147";
import {useForeground136} from "../lifecycle/foreground136";
import {useGameStore} from "../store/useGameStore";
import type {HutSnapshot} from "../types/game";
import {Goods} from "../ui/Artwork";
import {GameButton,GameWindow} from "../ui/GameUi096";
import {ready153,rituals153,sparkCount153,timeLeft153,type SparkAction153,type SparksState153} from "./model";
import {art045} from "./art045";
import "./sparks153.css";

const sparkArt="/assets/0.3.0/effects/fire_0.png";

export function SparksHud({cabin=false,explain=false}:{cabin?:boolean;explain?:boolean}){
  const state=useGameStore(s=>s.snapshot?.me.sparks153);
  const [open,show]=useState(false);
  useEffect(()=>{
    if(!open)return;
    document.documentElement.setAttribute("data-sparks227-overlay","");
    window.dispatchEvent(new Event("sparks227-visibility"));
    return ()=>{document.documentElement.removeAttribute("data-sparks227-overlay");window.dispatchEvent(new Event("sparks227-visibility"))};
  },[open]);
  const foreground=useForeground136();
  const attemptedDue=useRef<string>();
  // The backend owns restoration. Refresh only at a server deadline, not
  // every HUD tick; returning to foreground also uses the existing sync.
  useEffect(()=>{
    const due=state?.regenAt;
    if(!foreground||!state?.enabled||due==null)return;
    const game=useGameStore.getState();
    if(!game.token||!game.snapshot)return;
    const key=game.snapshot.me.id+":"+due;
    if(attemptedDue.current===key)return;
    const controller=new AbortController();
    const timer=window.setTimeout(async()=>{
      attemptedDue.current=key;
      const timeout=window.setTimeout(()=>controller.abort(),6000);
      try{
        const snapshot=await request<HutSnapshot>("/hut/snapshot",game.token!,undefined,controller.signal);
        if(!controller.signal.aborted&&useGameStore.getState().snapshot?.me.id===snapshot.me.id)
          useGameStore.getState().publishSnapshot223(snapshot);
      }catch{/* Explicit refresh and the regular reconnect remain available. */}
      finally{window.clearTimeout(timeout);}
    },Math.max(0,(due-state.now+1)*1000));
    return ()=>{window.clearTimeout(timer);controller.abort();};
  },[foreground,state?.enabled,state?.regenAt,state?.now]);
  useEffect(()=>{
    if(!cabin)return;
    const showHere=()=>show(true);
    window.addEventListener("sparks153-open",showHere);
    return ()=>window.removeEventListener("sparks153-open",showHere);
  },[cabin]);
  if(!state?.enabled)return null;
  const count=sparkCount153(state);
  return <>
    <button className="sparks153-hud" type="button" aria-label={`Искры жизни: ${count} из 5${state.spirit?", дух Нави":""}`}
      aria-haspopup="dialog" data-sparks153={count} data-sparks153-spirit={state.spirit||undefined}
      data-sparks153-last={count===1||undefined} onClick={()=>show(true)}>
      <span className="sparks153-icons" aria-hidden="true">
        {[0,1,2,3,4].map(i=><img key={i} alt="" data-lit={i<count} src={art045(i<count?"spark-lit":"spark-empty")??contentAsset147(sparkArt)} data-art045={!!art045(i<count?"spark-lit":"spark-empty")||undefined} width={20} height={20}/>)}
      </span>
      <span className="sparks220-count">{explain&&<span>Искры жизни</span>} {count}/5</span>
      {count<=1&&<span className="sparks153-warning">{state.spirit?"Навь":"Последняя"}</span>}
    </button>
    {open&&<SparkDetails state={state} cabin={cabin} close={()=>show(false)}/>}
  </>;
}

function SparkDetails({state,cabin,close}:{state:SparksState153;cabin:boolean;close:()=>void}){
  const anchor=useRef({state,stamp:performance.now()});
  if(anchor.current.state!==state)anchor.current={state,stamp:performance.now()};
  const [tick,check]=useState(()=>performance.now());
  const foreground=useForeground136();
  const [pending,wait]=useState<SparkAction153>();
  const [error,setError]=useState("");
  const [riteLight,glow]=useState(0);
  const flight=useRef<AbortController>();
  const gate=useRef(false);
  const now=state.now+Math.max(0,Math.floor((Math.max(tick,anchor.current.stamp)-anchor.current.stamp)/1000));
  const hasTimers=state.returnAt!=null||state.regenAt!=null||state.heavyWoundUntil!=null;
  useEffect(()=>{
    if(!hasTimers||!foreground)return;
    check(performance.now());
    const timer=window.setInterval(()=>check(performance.now()),2000);
    return ()=>window.clearInterval(timer);
  },[foreground,hasTimers,state]);
  useEffect(()=>()=>flight.current?.abort(),[]);
  const count=sparkCount153(state);
  const returned=ready153(state.returnAt,now);
  async function act(action:SparkAction153){
    const game=useGameStore.getState();
    if(gate.current||!game.token||!game.snapshot||!cabin)return;
    gate.current=true;wait(action);setError("");
    const id=game.snapshot.me.id, controller=flight.current=new AbortController();
    const timeout=window.setTimeout(()=>controller.abort(),9000);
    try{
      const answer=await request<{snapshot:HutSnapshot;applied?:boolean}>("/sparks153/action",game.token,{action,revision:state.commandRev??0},controller.signal);
      const current=useGameStore.getState().snapshot;
      if(current?.me.id!==id)return;
      if(!useGameStore.getState().publishSnapshot223(answer.snapshot))window.dispatchEvent(new Event("workshop-sync"));
      if(!answer.applied){
        const reason=(answer as {reason?:string}).reason;
        if(reason==="too_early")setError("Время возвращения ещё не пришло.");
        else if(reason==="stale")setError("Состояние уже изменилось. Проверьте обновлённые искры.");
        else if(reason==="ritual_unavailable")setError("Этот обряд сейчас недоступен.");
      }
      if(answer.applied&&(action==="resurrect"||action.startsWith("ritual")))glow(n=>n+1);
    }catch(err){
      if(flight.current!==controller)return;
      setError(controller.signal.aborted?"Ответ не получен. Сверьте состояние перед повтором.":err instanceof Error?err.message:"Действие не подтверждено.");
    }finally{
      window.clearTimeout(timeout);
      if(flight.current===controller){flight.current=undefined;gate.current=false;wait(undefined);}
    }
  }
  async function refresh(){
    if(gate.current)return;
    const game=useGameStore.getState();
    if(!game.token||!game.snapshot)return;
    gate.current=true;setError("");
    const id=game.snapshot.me.id,controller=flight.current=new AbortController();
    const timeout=window.setTimeout(()=>controller.abort(),6000);
    try{
      const snapshot=await request<HutSnapshot>("/hut/snapshot",game.token,undefined,controller.signal);
      const current=useGameStore.getState().snapshot;
      if(current?.me.id===id){
        useGameStore.getState().publishSnapshot223(snapshot);
      }
    }catch{setError("Не удалось сверить состояние. Проверьте связь.");}
    finally{window.clearTimeout(timeout);if(flight.current===controller){flight.current=undefined;gate.current=false;}}
  }
  return createPortal(<div onClick={e=>e.stopPropagation()}>
    {riteLight>0&&art045("rite-glow")&&<img className="sparks153-rite-glow" key={riteLight} src={art045("rite-glow")} alt=""/>}
    <GameWindow label="Пять искр" className="sparks153-details" data-sparks153-dialog onClose={close} canClose={!pending}>{dismiss=><>
      <GameButton className="wax-close" aria-label="Закрыть" onClick={dismiss} disabled={!!pending}>✕</GameButton>
      <h2>Пять искр <small>{count} / 5</small></h2>
      {atmosphere227Enabled&&<img className="sparks227-carving" src={contentAsset147(atmosphere227Art("five_sparks_ritual"))} alt="" decoding="async" onError={e=>{e.currentTarget.hidden=true}}/>}
      {state.spirit?<><p>Ты в Нави. Возвращение через {state.returnHours??24} ч после гибели. Помощь очагу сокращает ожидание до {state.minimumReturnHours??12} ч.</p>
        {!cabin&&<p>Для возвращения поднимись в общий сруб к очагу.</p>}
        <p><b>Возвращение:</b> {state.returnAt===null?"ожидает подтверждения":timeLeft153(state.returnAt,now)}</p>
        {cabin&&<div className="sparks153-actions">
          {state.actions.map(task=><GameButton key={task.id} data-sparks153-action={task.id} disabled={!!pending||task.done||returned}
            onClick={()=>void act(task.id)}>{task.label}<small>{task.done?"Сделано":`−${task.hours} ч`}</small></GameButton>)}
          <GameButton data-sparks153-action="resurrect" tone="primary" disabled={!returned||!!pending} onClick={()=>void act("resurrect")}>Вернуться у очага</GameButton>
        </div>}
      </>:<>
        <p>Искры — запас жизней, отдельно от здоровья и сил. Поражение может оставить рану, а смерть гасит одну искру. Одна возвращается каждые {state.naturalRegenHours??48} ч, до {state.naturalRegenCap??3} искр.</p>
        {count>=(state.naturalRegenCap??3)&&count<5&&<p>Четвёртая и пятая искры возвращаются обрядами у очага, не ожиданием.</p>}
        {count===5&&<p>Все искры горят.</p>}
        {!cabin&&count<5&&<p>Обряды доступны в общем срубе у очага.</p>}
        {state.heavyWoundUntil&&state.heavyWoundUntil>now&&<p><b>Тяжёлая рана:</b> следующее поражение смертельно. До выздоровления: {timeLeft153(state.heavyWoundUntil,now)}.</p>}
        {count===1&&<p><b>Последняя искра.</b> После гибели ты окажешься в Нави.</p>}
        {state.regenAt!==null&&<p><b>До следующей искры:</b> {timeLeft153(state.regenAt,now)}
          {ready153(state.regenAt,now)&&<> <GameButton onClick={()=>void refresh()}>Сверить восстановление</GameButton></>}</p>}
        {cabin&&rituals153(state.rituals).filter(r=>count<r.target).map(r=><section className="sparks153-ritual" key={r.target}>
          <div>{Object.entries(r.cost).map(([code,n])=><span key={code}><Goods code={code}/> ×{n}</span>)}</div>
          <GameButton data-sparks153-action={`ritual${r.target}`} disabled={!!pending||count!==r.target-1||r.available===false}
            onClick={()=>void act(r.target===4?"ritual4":"ritual5")}>{r.target===4?"Обряд четвёртой искры":"Обряд пятой искры"}</GameButton>
        </section>)}
      </>}
      <GameButton onClick={()=>void refresh()} disabled={!!pending}>Сверить с очагом</GameButton>
      {state.lastOutcome?.message&&<p className="sparks153-last">{state.lastOutcome.message}</p>}
      {error&&<p role="alert">{error} <GameButton onClick={()=>void refresh()}>Сверить</GameButton></p>}
    </>}</GameWindow>
  </div>,document.body);
}
