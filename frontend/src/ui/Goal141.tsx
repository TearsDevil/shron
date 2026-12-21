import {TravelIcon} from "./TrailIcon095";
import type {Objective141} from "./objective141";
import "./goal141.css";

export function Goal141({goal,disabled,onFollow}:{goal:Objective141;disabled?:boolean;onFollow:()=>void}){
 return <button type="button" className="goal141" data-goal141={goal.id} disabled={disabled}
   aria-label={`Текущая цель: ${goal.action}. ${goal.where}. ${goal.why}`} onClick={onFollow}>
   <span className="goal141-sigil"><TravelIcon name={goal.kind==="map"?"map":goal.kind==="bed"?"home":goal.kind==="elder"?"ear":"road"}/></span>
   <span className="goal141-copy"><small>{goal.where}</small><strong>{goal.action}</strong><em>{goal.why}</em></span>
   <span className="goal141-next" aria-hidden="true">›</span>
 </button>;
}
