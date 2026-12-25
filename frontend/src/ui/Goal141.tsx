import {useState} from "react";
import {TravelIcon} from "./TrailIcon095";
import type {Campaign171,Objective141} from "./objective141";
import {CampaignProgress171,HearthSigil171} from "./Campaign171";
import "./goal141.css";

export function Goal141({goal,campaign,disabled,onFollow,onDetails,compact=false,announcement,defaultFolded=false}:{goal?:Objective141;campaign?:Campaign171;disabled?:boolean;onFollow:()=>void;onDetails?:()=>void;compact?:boolean;announcement?:string;defaultFolded?:boolean}){
 const [foldChoice,setFolded]=useState<boolean>();
 const folded=foldChoice??defaultFolded;
 const hidden=compact||folded;
 const action=goal&&<button type="button" className="goal141" data-goal141={goal.id} disabled={disabled}
   aria-label={`Текущая цель: ${goal.action}. ${goal.where}. ${goal.why}`} onClick={onFollow}>
   <span className="goal141-sigil"><TravelIcon name={goal.kind==="map"?"map":goal.kind==="bed"?"home":goal.kind==="elder"?"ear":"road"}/></span>
   <span className="goal141-copy"><small>{goal.where}</small><strong>{goal.action}</strong>{!campaign&&<em>{goal.why}</em>}</span>
   <span className="goal141-next" aria-hidden="true">›</span>
 </button>;
 if(!campaign||!onDetails)return action??null;
 return <section className="campaign171" data-campaign171-panel data-compact={hidden} data-chapter171={campaign.chapter.id} aria-label="Основная кампания">
   <button type="button" className="campaign171-open" data-campaign171-open onClick={onDetails} aria-label="Открыть книгу «Последний очаг»">
     <HearthSigil171/><span><strong>ПОСЛЕДНИЙ ОЧАГ</strong><small>Глава {campaign.chapter.number} · {campaign.chapter.title}</small>{hidden&&campaign.goal&&<small className="campaign207-goal">{campaign.goal.action}</small>}<CampaignProgress171 campaign={campaign}/></span>
   </button>
   {!compact&&<button type="button" className="campaign171-toggle" aria-expanded={!folded} aria-label={folded?"Развернуть сюжетную цель":"Свернуть сюжетную цель"} onClick={()=>setFolded(!folded)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d={folded?"m5 9 7 7 7-7":"m5 15 7-7 7 7"}/></svg></button>}
   {!hidden&&announcement&&<span className="campaign171-news" role="status">Новая запись: {announcement}</span>}
   {!hidden&&(action??<span className="campaign171-complete">{campaign.complete?"Доступная история завершена":campaign.blocked??"Продолжение пока недоступно"}</span>)}
 </section>;
}
