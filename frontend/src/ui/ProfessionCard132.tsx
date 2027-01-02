import type {ProfessionProgress132} from "../types/game";
import {useState} from "react";
import {Frame681,Meter681,Plate681} from "./gameKit681/GameKit681";
import {TravelIcon} from "./TrailIcon095";
import "./professionCard132.css";

export function ProfessionCard132({rows,expanded702=false}:{rows?:ProfessionProgress132[];expanded702?:boolean}){
  const [open,setOpen]=useState(expanded702);
  if(!rows?.length)return null;
  return <details className="profession132" data-professions-132 open={open} onToggle={e=>setOpen(e.currentTarget.open)}>
    <summary><span className="profession702-mark"><img src="/assets/shron220-private/ui/craft.webp" alt="" decoding="async"/></span><strong>Мастерство</strong><Plate681>{rows.length}</Plate681></summary>
    <div role="list" className="profession132-list">
      {rows.map(row=><Frame681 as="div" tone="wood" role="listitem" key={row.id} data-profession-132={row.id}>
        <div className="profession132-head"><strong>{row.name}</strong><span>{row.stage} · {row.rank} ур.</span></div>
        {row.target===null?<small>Предел мастерства · {row.xp} опыта</small>:<>
          <div className="profession132-progress">
            <Meter681 label="Прогресс ранга" current={row.xp-row.base} max={row.target-row.base} kind="wear"/>
            <small>{row.xp}/{row.target} опыта</small>
          </div>
        </>}
        <small>{row.benefit}</small>
      </Frame681>)}
    </div>
  </details>;
}
