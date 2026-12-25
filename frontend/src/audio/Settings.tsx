import React,{useState} from "react";
import {adjust,volume,type Levels} from "./mixer";
import {OwnerReset211A} from "./OwnerReset211A";
import {TutorialReplay211A} from "../ui/TutorialReplay211A";
import {useGameStore} from "../store/useGameStore";

import {version} from "../../package.json";

function Versions(){
  const [server,setServer]=useState("…");
  React.useEffect(()=>{
    let current:AbortController|undefined;
    function check(){
      if(document.hidden)return;
      current?.abort();
      const controller=current=new AbortController();
      fetch("/health",{cache:"no-store",signal:controller.signal})
        .then(r=>r.ok?r.json():Promise.reject())
        .then(data=>{if(!controller.signal.aborted)setServer(typeof data.version==="string"?data.version:"нет связи")})
        .catch(()=>{if(!controller.signal.aborted)setServer("нет связи")});
    }
    check();
    document.addEventListener("visibilitychange",check);
    return ()=>{current?.abort();document.removeEventListener("visibilitychange",check)};
  },[]);
  return <div style={{fontSize:13,lineHeight:1.4}}>
    <div role="status">Клиент {version} · Сервер {server}</div>
    {server!==version && server!=="…" && <button onClick={()=>location.reload()}>Перезагрузить игру</button>}
  </div>;
}

const labels:Record<keyof Levels,string>={music:"Музыка",ambient:"Окружение",effects:"Эффекты",ui:"Интерфейс"};
export function SoundSettings(){
  const [open,show]=useState(false);
  const [values,set]=useState(volume);
  const [replayOpen,setReplayOpen]=useState(false);
  const completed=useGameStore(s=>(s.snapshot?.me.onboarding_step??0)>0);
  return <>
    <button type="button" className="music-key" aria-label="Настроить звук" aria-expanded={open} onClick={()=>show(!open)}>♫</button>
    {open && <section style={{maxHeight:"70dvh",overflowY:"auto"}} className="sound-settings" aria-label="Звук">
      {(Object.keys(labels) as (keyof Levels)[]).map(channel=>
        <label key={channel}>{labels[channel]} · {values[channel]}%
          <input aria-label={labels[channel]} type="range" min="0" max="100" value={values[channel]}
            onChange={e=>{adjust(channel,e.target.valueAsNumber);set(volume())}}/>
        </label>)}
      <Versions/>{completed&&<button type="button" onClick={()=>setReplayOpen(true)}>Повторить обучение</button>}<OwnerReset211A/><button onClick={()=>show(false)}>Готово</button>
    </section>}
    {replayOpen&&<TutorialReplay211A onClose={()=>setReplayOpen(false)}/>}
  </>;
}
