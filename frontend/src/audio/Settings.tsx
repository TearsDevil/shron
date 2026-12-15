import React,{useState} from "react";
import {adjust,volume,type Levels} from "./mixer";

const labels:Record<keyof Levels,string>={music:"Музыка",ambient:"Окружение",effects:"Эффекты",ui:"Интерфейс"};
export function SoundSettings(){
  const [open,show]=useState(false);
  const [values,set]=useState(volume);
  return <>
    <button type="button" className="music-key" aria-label="Настроить звук" aria-expanded={open} onClick={()=>show(!open)}>♫</button>
    {open && <section className="sound-settings" aria-label="Звук">
      {(Object.keys(labels) as (keyof Levels)[]).map(channel=>
        <label key={channel}>{labels[channel]} · {values[channel]}%
          <input aria-label={labels[channel]} type="range" min="0" max="100" value={values[channel]}
            onChange={e=>{adjust(channel,e.target.valueAsNumber);set(volume())}}/>
        </label>)}
      <button onClick={()=>show(false)}>Готово</button>
    </section>}
  </>;
}
