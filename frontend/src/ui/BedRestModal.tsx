import {useForeground136} from "../lifecycle/foreground136";
import "../styles/bed-rest-065.css";
import { useEffect,useRef,useState } from "react";
import { Gauge } from "./Artwork";
import type { CharacterSelf } from "../types/game";

export type BedRestState={sleepUntil:number;sleepSeconds:number;cooldown:number;interrupted:boolean;duration?:number|null;buffyNote245?:string};
export type Injury261={code:string;name:string;detail:string;severe:boolean};
export type InjuryCare261={id:string;label:string};
type Props={injuries261?:Injury261[];care261?:InjuryCare261[];careWait261?:number;notice261?:string;onCare261?:(id:string)=>void;received251?:number;player:CharacterSelf; warm:boolean; hearth?:{seconds:number;sleepThermal?:boolean;sleepSeconds?:number}; recovery:number; busy:boolean; result:string;bedRest?:BedRestState;
  onClose:()=>void; onRest:()=>void;onNap:()=>void;onSleep:()=>void;onCollect:()=>void};
function clock(seconds:number){return `${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,"0")}`;}

export function BedRestModal({injuries261,care261,careWait261,notice261,onCare261,received251,player,warm,hearth,recovery,busy,result,bedRest,onClose,onRest,onNap,onSleep,onCollect}:Props){
  const [now,time]=useState(0);
  const foreground=useForeground136();
  const base=useRef({snapshot:bedRest,recovery,started:performance.now()});
  if(base.current.snapshot!==bedRest||base.current.recovery!==recovery)base.current={snapshot:bedRest,recovery,started:performance.now()};
  const elapsed=Math.max(0,Math.floor((now-base.current.started)/1000));
  const sleepUntil=bedRest?.sleepUntil??0;
  const wait=Math.max(0,(bedRest?.sleepSeconds??0)-Math.max(0,Math.floor((Math.max(now,performance.now())-(received251??base.current.started))/1000)));
  const cooldown=Math.max(0,(bedRest?.cooldown??0)-elapsed);
  const full=player.hp>=player.max_hp&&player.stamina>=player.max_stamina;
  const fatigue261=injuries261?.some(i=>i.code==="exhaustion"||i.code==="fear");
  const recoveryLeft=Math.max(0,recovery-elapsed);
  const heatOrigin=useRef({snapshot:hearth,started:performance.now()});
  if(heatOrigin.current.snapshot!==hearth)heatOrigin.current={snapshot:hearth,started:performance.now()};
  const heatLeft=Math.max(0,(hearth?.seconds??0)-Math.max(0,Math.floor((now-heatOrigin.current.started)/1000)));
  const forecast=hearth?.sleepThermal?480-Math.floor(3*Math.min(300,heatLeft)/5):(hearth?.sleepSeconds??300);
  const duration=Math.max(forecast,recoveryLeft);
  const ticking=wait>0||cooldown>0||recoveryLeft>0||!!hearth?.sleepThermal&&heatLeft>0&&heatLeft<=300;
  useEffect(()=>{
    if(!foreground||!ticking)return;
    time(performance.now());
    const timer=window.setInterval(()=>time(performance.now()),1000);
    return ()=>window.clearInterval(timer);
  },[foreground,ticking]);

  return <div className="modal-backdrop" onClick={onClose}>
    <section className="oak-modal bed-rest" role="dialog" aria-modal="true" aria-label="Лежанка" onClick={e=>e.stopPropagation()} onKeyDown={e=>{if(e.key==="Escape")onClose()}}>
      <button className="wax-close" type="button" aria-label="Закрыть" autoFocus onClick={onClose}>✕</button>
      <div className="birch-card">
        <h2 className="modal-title">Лежанка</h2>
        <div className="bed-rest-scene"><img src="/assets/052/bed.png" alt="Деревянная лежанка с одеялом" /></div>
        <p>{warm&&(!hearth?.sleepThermal||heatLeft>0)?"В тепле здоровье и силы возвращаются быстрее.":"Даже без огня здесь можно восстановиться."}</p>
        <div className="bed-rest-vitals"><Gauge type="heart" value={player.hp} max={player.max_hp}/>
          <Gauge type="energy" value={player.stamina} max={player.max_stamina}/></div>
        {recoveryLeft>0 && <small>До окончания восстановления после ранения: {clock(recoveryLeft)}.</small>}
        <small>Выносливость и проклятия меняют темп восстановления сил. Искры возвращаются отдельно.</small>
        {bedRest?.interrupted && <p className="bed-rest-result">Поход прервал сон.</p>}
        {result && <p className="bed-rest-result" role="status">{result}</p>}
        {bedRest?.buffyNote245&&<p className="bed-rest-result">{bedRest.buffyNote245}</p>}
        {!!(injuries261?.length||notice261)&&<section className="bed-rest-options" aria-label="Травмы и лечение">
          <h3>Травмы и лечение</h3>
          {injuries261?.map(i=><p key={i.code}><strong>{i.name}{i.severe?" · тяжёлая":""}</strong><br/><small>{i.detail}</small></p>)}
          {notice261&&<p className="bed-rest-result" role="status">{notice261}</p>}
          {!!injuries261?.length&&<small>Сон снимает усталость, но не заменяет лечение серьёзных травм.</small>}
          {!!careWait261&&<small>Следующий бесплатный уход через {clock(careWait261)}. Открой лежанку заново после ожидания.</small>}
          {!sleepUntil&&care261?.map(c=><button className="iron-btn" key={c.id} type="button" disabled={busy} onClick={()=>onCare261?.(c.id)}>{c.label}</button>)}
        </section>}
        {sleepUntil>0?<div className="bed-rest-options"><p>{wait?`До пробуждения · ${clock(wait)}. Пока герой спит, можно менять снаряжение, распределять очки и читать летопись.`:"Сон окончен. Подтверди пробуждение."}</p>
          {!!bedRest?.duration&&<small>Назначенный отдых · {clock(bedRest.duration)}.</small>}
          {!wait&&<button className="iron-btn" type="button" disabled={busy} onClick={onCollect}>Проснуться</button>}</div>:
          <div className="bed-rest-options">
            {cooldown>0&&<p>Следующий сон через {clock(cooldown)}.</p>}
            <button className="iron-btn" type="button" disabled={busy||!!cooldown||(full&&!fatigue261)} onClick={onSleep}>{injuries261?.length?"Спать и восстановить силы":"Спать до полного выздоровления"}</button>
            <small>Сейчас · {clock(duration)}. {hearth?.sleepThermal?"В тепле 5 минут, в холоде 8; остаточное тепло учитывается при начале сна.":"Продолжительность определяется в избе."} Проклятия могут ограничить возвращение сил.</small>
            <button className="iron-btn" type="button" disabled={busy||!!cooldown||full} onClick={onNap}>Вздремнуть</button>
            <small>Сразу до +10 здоровья и +20 сил. Пауза между снами 5 минут.</small>
          </div>}
        {!sleepUntil&&<button className="iron-btn" type="button" disabled={busy} onClick={onRest}>Отдохнуть</button>}
      </div>
    </section>
  </div>;
}
