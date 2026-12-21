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

export function SparksHud({cabin=false}:{cabin?:boolean}){
  const state=useGameStore(s=>s.snapshot?.me.sparks153);
  const [open,show]=useState(false);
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
      if(useGameStore.getState().snapshot?.me.id!==id)return;
      useGameStore.setState({snapshot:answer.snapshot});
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
      if(useGameStore.getState().snapshot?.me.id===id)useGameStore.setState({snapshot});
    }catch{setError("Не удалось сверить состояние. Проверьте связь.");}
    finally{window.clearTimeout(timeout);if(flight.current===controller){flight.current=undefined;gate.current=false;}}
  }
  return createPortal(<div onClick={e=>e.stopPropagation()}>
    {riteLight>0&&art045("rite-glow")&&<img className="sparks153-rite-glow" key={riteLight} src={art045("rite-glow")} alt=""/>}
    <GameWindow label="Пять искр" className="sparks153-details" data-sparks153-dialog onClose={close} canClose={!pending}>{dismiss=><>
      <GameButton className="wax-close" aria-label="Закрыть" onClick={dismiss} disabled={!!pending}>✕</GameButton>
      <h2>Пять искр <small>{count} / 5</small></h2>
      {state.spirit?<><p>Ты в Нави. Очаг удерживает твою связь со схроном.</p>
        <p><b>Возвращение:</b> {state.returnAt===null?"ожидает подтверждения":timeLeft153(state.returnAt,now)}</p>
        {cabin&&<div className="sparks153-actions">
          {state.actions.map(task=><GameButton key={task.id} data-sparks153-action={task.id} disabled={!!pending||task.done||returned}
            onClick={()=>void act(task.id)}>{task.label}<small>{task.done?"Сделано":`−${task.hours} ч`}</small></GameButton>)}
          <GameButton data-sparks153-action="resurrect" tone="primary" disabled={!returned||!!pending} onClick={()=>void act("resurrect")}>Вернуться у очага</GameButton>
        </div>}
      </>:<>
        <p>Поражение не всегда означает смерть. Искра гаснет только при гибели.</p>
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
      {state.lastOutcome?.message&&<p className="sparks153-last">{state.lastOutcome.message}</p>}
      {error&&<p role="alert">{error} <GameButton onClick={()=>void refresh()}>Сверить</GameButton></p>}
    </>}</GameWindow>
  </div>,document.body);
}
