import type {ProfessionProgress132} from "../types/game";
import {GameMeter} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import "./professionCard132.css";

export function ProfessionCard132({rows}:{rows?:ProfessionProgress132[]}){
  if(!rows?.length)return null;
  return <details className="profession132" data-professions-132>
    <summary><TravelIcon name="note"/><strong>Мастерство</strong></summary>
    <ul className="profession132-list">
      {rows.map(row=><li key={row.id} data-profession-132={row.id}>
        <div className="profession132-head"><strong>{row.name}</strong><span>{row.stage} · {row.rank} ур.</span></div>
        {row.target===null?<small>Предел мастерства · {row.xp} опыта</small>:<>
          <div className="profession132-progress">
            <GameMeter label={row.name+": до следующего уровня"} value={row.xp-row.base} max={row.target-row.base} compact/>
            <small>{row.xp}/{row.target} опыта</small>
          </div>
        </>}
        <small>{row.benefit}</small>
      </li>)}
    </ul>
  </details>;
}
