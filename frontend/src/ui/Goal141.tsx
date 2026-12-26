import {TravelIcon} from "./TrailIcon095";
import type {Campaign171,Objective141} from "./objective141";
import {HearthSigil171} from "./Campaign171";
import {NavigationArt217} from "./NavigationArt217";
import "./goal141.css";

/** Keep one actionable line in the scene. The scroll opens the same campaign
 * book as the chronicle; progress and context never compete with the HUD.
 * Both buttons are deliberate targets: follow the present objective or read. */
export function Goal141({goal,campaign,disabled,onFollow,onDetails,compact=false,announcement,walking=false}:{goal?:Objective141;campaign?:Campaign171;disabled?:boolean;onFollow:()=>void;onDetails?:()=>void;compact?:boolean;announcement?:string;defaultFolded?:boolean;walking?:boolean}){
 if(!campaign||!onDetails)return goal?<button type="button" className="goal141" data-goal141={goal.id} disabled={disabled}
   aria-label={`Текущая цель: ${goal.action}. ${goal.where}. ${goal.why}`} onClick={onFollow}>
   <span className="goal141-sigil"><TravelIcon name={goal.kind==="map"?"map":goal.kind==="bed"?"home":goal.kind==="elder"?"ear":"road"}/></span>
   <span className="goal141-copy"><small>{goal.where}</small><strong>{goal.action}</strong></span>
   <span className="goal141-next" aria-hidden="true">›</span>
 </button>:null;
 const action=walking?"Идёшь к месту…":goal?.action??campaign.destination?.action??(campaign.complete?"Доступный сюжет пройден":"Путь пока закрыт");
 return <section className="campaign171 campaign217-rail" data-campaign171-panel data-compact="true" data-chapter171={campaign.chapter.id} aria-label="Основная кампания">
   <button type="button" className="campaign171-open campaign217-scroll" data-campaign171-open onClick={onDetails} aria-label="Открыть книгу «Последний очаг»">
     <NavigationArt217 name="quest" fallback={<HearthSigil171/>}/>
   </button>
   {goal&&!compact?<button type="button" className="campaign217-current" data-goal141={goal.id} disabled={disabled}
      onClick={onFollow} aria-label={walking?action:`Текущая цель: ${goal.action}. ${goal.where}. ${goal.why}`}>
      <span data-campaign215-compact>{action}</span>
   </button>:<button type="button" className="campaign217-current" onClick={onDetails} aria-label={action+". Открыть задание"}>
      <span data-campaign215-compact>{action}</span>
   </button>}
   {announcement&&<span className="campaign217-news" role="status" aria-label={"Новая запись: "+announcement}>✦</span>}
 </section>;
}
