import {useForeground136} from "../lifecycle/foreground136";
import "../styles/bed-rest-065.css";
import { useEffect,useRef,useState } from "react";
import { Gauge } from "./Artwork";
import type { CharacterSelf } from "../types/game";

export type BedRestState={sleepUntil:number;sleepSeconds:number;cooldown:number;interrupted:boolean};
type Props={player:CharacterSelf; warm:boolean; recovery:number; busy:boolean; result:string;bedRest?:BedRestState;
  onClose:()=>void; onRest:()=>void;onNap:()=>void;onSleep:()=>void;onCollect:()=>void};
function clock(seconds:number){return `${Math.floor(seconds/60)}:${String(seconds%60).padStart(2,"0")}`;}

export function BedRestModal({player,warm,recovery,busy,result,bedRest,onClose,onRest,onNap,onSleep,onCollect}:Props){
  const [now,time]=useState(0);
  const foreground=useForeground136();
  const base=useRef({snapshot:bedRest,started:performance.now()});
  if(base.current.snapshot!==bedRest)base.current={snapshot:bedRest,started:performance.now()};
  const attempted=useRef<number>();
  const elapsed=Math.max(0,Math.floor((now-base.current.started)/1000));
  const sleepUntil=bedRest?.sleepUntil??0;
  const wait=Math.max(0,(bedRest?.sleepSeconds??0)-elapsed);
  const cooldown=Math.max(0,(bedRest?.cooldown??0)-elapsed);
  const full=player.hp>=player.max_hp&&player.stamina>=player.max_stamina;
  const ticking=wait>0||cooldown>0;
  useEffect(()=>{
    if(!foreground||!ticking)return;
    time(performance.now());
    const timer=window.setInterval(()=>time(performance.now()),1000);
    return ()=>window.clearInterval(timer);
  },[foreground,ticking]);
  useEffect(()=>{
    if(!foreground||!sleepUntil||wait||busy||attempted.current===sleepUntil)return;
    attempted.current=sleepUntil;onCollect();
  },[foreground,sleepUntil,wait,busy,onCollect]);
  return <div className="modal-backdrop" onClick={onClose}>
    <section className="oak-modal bed-rest" role="dialog" aria-modal="true" aria-label="Лежанка" onClick={e=>e.stopPropagation()} onKeyDown={e=>{if(e.key==="Escape")onClose()}}>
      <button className="wax-close" type="button" aria-label="Закрыть" autoFocus onClick={onClose}>✕</button>
      <div className="birch-card">
        <h2 className="modal-title">Лежанка</h2>
        <div className="bed-rest-scene"><img src="/assets/052/bed.png" alt="Деревянная лежанка с одеялом" /></div>
        <p>{warm?"В тепле здоровье и силы возвращаются быстрее.":"Здоровье и силы восстанавливаются со временем."}</p>
        <div className="bed-rest-vitals"><Gauge type="heart" value={player.hp} max={player.max_hp}/>
          <Gauge type="energy" value={player.stamina} max={player.max_stamina}/></div>
        {recovery>0 && <small>Перед следующей вылазкой нужно восстановиться после ранения.</small>}
        {bedRest?.interrupted && <p className="bed-rest-result">Поход прервал сон.</p>}
        {result && <p className="bed-rest-result" role="status">{result}</p>}
        {sleepUntil>0?<div className="bed-rest-options"><p>{wait?`До пробуждения · ${clock(wait)}. Можно закрыть окно, но выход в поход прервёт сон.`:"Сон окончен. Сверяем восстановление."}</p>
          {!wait&&<button className="iron-btn" type="button" disabled={busy} onClick={onCollect}>Проснуться</button>}</div>:
          <div className="bed-rest-options">
            {cooldown>0&&<p>Следующий сон через {clock(cooldown)}.</p>}
            <button className="iron-btn" type="button" disabled={busy||!!cooldown||full} onClick={onSleep}>Спать до полного выздоровления</button>
            <small>Около 5 минут реального времени в избе.</small>
            <button className="iron-btn" type="button" disabled={busy||!!cooldown||full} onClick={onNap}>Вздремнуть</button>
            <small>Сразу до +10 здоровья и +20 сил. Пауза между снами 5 минут.</small>
          </div>}
        <button className="iron-btn" type="button" disabled={busy} onClick={onRest}>Отдохнуть</button>
      </div>
    </section>
  </div>;
}
