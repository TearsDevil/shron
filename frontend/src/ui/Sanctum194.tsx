import {contentAsset147} from "../art/contentAssets147.ts";
import {useState} from "react";
import {createPortal} from "react-dom";
import {GameButton,GameConfirm,GameHeading,GameNotice,GameWindow} from "./GameUi096";
import {HearthSigil171} from "./Campaign171";
import {DecisionMemory196} from "./DecisionMemory196";
import "./sanctum194.css";

export type SanctumState194={enabled:boolean;eligible:boolean;open:boolean;chargeEnabled:boolean;memory196Enabled?:boolean;canOpen:boolean;atGate:boolean;quote?:string;reason?:string;keys?:{id:string;category:string}[];credit?:boolean;shared?:boolean;legacy?:boolean;account276?:{stage:string;art286?:string;speaker?:string;title:string;text:string;previous?:string;atAltar:boolean;choices:{id:string;label:string}[];errand?:string;complete:boolean};altarText?:string;altarActive?:boolean};
export type SanctumPanelMode194="gate"|"altar";

export function SanctumPanel194({mode,data,token,busy,close,send}:{mode:SanctumPanelMode194;data:SanctumState194;token:string;busy:boolean;close:()=>void;send:(id:string,quote?:string,debitConfirm?:string)=>void}){
 const [book,setBook]=useState(false);
 const [confirm,setConfirm]=useState<{id:string;quote:string;description:string}>();
 const part=data.account276;
 const image286=part?.art286&&/^(pipe|cell|raid|river|silan|veksha|bell|blade)$/.test(part.art286)&&import.meta.env.VITE_SHRON286_PRIVATE_ART==="1"?contentAsset147("/assets/banks286-private/"+part.art286+".webp"):undefined;
 const title=mode==="gate"?"Древняя печать":"Каменный алтарь";
 const options:{id:string;text:string;debit?:string}[]=[...(data.legacy?[{id:"legacy",text:"Предъявить запись о прежнем вкладе"}]:[]),
   ...(data.shared?[{id:"shared",text:"Внести ключ из общего ларя",debit:"Из общего ларя будет списан ровно один Рунный ключ."}]:[]),
   ...(data.keys??[]).map((key,i)=>({id:key.id,text:`Внести свой Рунный ключ (${key.category==="QUEST"?"сюжетный":"обычный"})${(data.keys?.length??0)>1?" №"+(i+1):""}`,debit:`Будет списан ровно один выбранный ${key.category==="QUEST"?"сюжетный":"обычный"} Рунный ключ из твоей сумки.`})),
   ...(data.credit?[{id:"credit",text:"Приложить свидетельство"}]:[])];
 return createPortal(<GameWindow label={title} className="floor172-window floor194-window" data-floor194-panel={mode} canClose={!busy} onClose={close}>{dismiss=><>
  <GameHeading title={title} eyebrow="Последний очаг · Запечатанное капище" art={<HearthSigil171/>}>{data.memory196Enabled&&!book&&<button className="ui096-medallion ui096-button" aria-label="Память решений" onClick={()=>setBook(true)} disabled={busy}><img src="/assets/041/book.webp" alt="" width={24} height={24}/></button>}<button className="wax-close" aria-label="Закрыть" disabled={busy} onClick={dismiss}>✕</button></GameHeading>
  {book?<DecisionMemory196 token={token} story="floor194" back={()=>setBook(false)}/>:mode==="altar"&&part?<section className="account276" key={part.stage} aria-live="polite">
   {part.speaker&&<div className="speaker286">{part.speaker}</div>}
   {image286?<img alt="" src={image286} onError={e=>{e.currentTarget.hidden=true}}/>:import.meta.env.VITE_SHRON276_PRIVATE_ART==="1"&&<img alt="" src="/assets/hearth276-private/altar.webp" onError={e=>{e.currentTarget.hidden=true}}/>}
   <h3>{part.title}</h3>
   {part.previous&&<p className="earlier276">{part.previous}</p>}
   <p>{part.text}</p>
   {part.errand&&<GameNotice>{part.errand}</GameNotice>}
   <div className="floor194-options">{part.choices.map(c=><GameButton key={c.id} tone="quiet" disabled={busy||!part.atAltar} onClick={()=>send(c.id)}>{c.label}</GameButton>)}</div>
   {part.complete&&<GameNotice>Запись осталась в книге. Дальняя арка запечатана.</GameNotice>}
  </section>:mode==="altar"?<><p>{data.altarText??"Тяжёлый каменный алтарь хранит следы старых обрядов. Дальний проход запечатан."}</p><GameNotice>{data.altarActive?"Алтарь общины доступен для прежнего ремесла.":"Новые обряды пока недоступны."}</GameNotice></>:<>
   <p>{!data.eligible?"Печать хранит следы старого капища. Сначала заверши расследование «Ключ без замка».":data.open?"Печать снята. Проход открыт для общины, повторный вклад не нужен.":"Под резьбой — узор, похожий на знаки в Разломе. Камень хранит следы старой работы."}</p>
   {data.eligible&&!data.open&&<>
    {!data.chargeEnabled&&!data.legacy&&<GameNotice>Новое внесение пока недоступно. Ни ключи, ни свидетельства сейчас не расходуются.</GameNotice>}
    <div className="floor194-options" aria-label="Способы открыть проход">{options.map(option=><GameButton key={option.id} tone="quiet" disabled={busy||!data.canOpen||!data.atGate||!data.quote||(!data.chargeEnabled&&option.id!=="legacy")} data-floor194-action={option.id} onClick={()=>{if(data.quote){if(option.debit)setConfirm({id:option.id,quote:data.quote,description:option.debit});else send("floor194:open:"+option.id,data.quote);}}}>{option.text}</GameButton>)}</div>
   </>}
   {data.reason&&!data.open&&<p role="status">{data.reason}</p>}
   {data.open&&data.eligible&&<GameButton tone="quiet" disabled={busy} data-floor194-action="down5" onClick={()=>{close();send("down5")}}>Спуститься в капище</GameButton>}
  </>}
  {confirm&&<GameConfirm title="Внести ключ?" description={confirm.description} ok="Внести" busy={busy} onCancel={()=>setConfirm(undefined)} onConfirm={()=>{setConfirm(undefined);send("floor194:open:"+confirm.id,confirm.quote,confirm.id);}}/>}
 </>}</GameWindow>,document.body);
}
