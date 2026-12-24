import {useState} from "react";
import {createPortal} from "react-dom";
import {GameButton,GameHeading,GameNotice,GameWindow} from "./GameUi096";
import {HearthSigil171} from "./Campaign171";
import {DecisionMemory196} from "./DecisionMemory196";
import "./sanctum194.css";

export type SanctumState194={enabled:boolean;eligible:boolean;open:boolean;chargeEnabled:boolean;memory196Enabled?:boolean;canOpen:boolean;atGate:boolean;quote?:string;reason?:string;keys?:{id:string;category:string}[];credit?:boolean;shared?:boolean;legacy?:boolean;altarText?:string;altarActive?:boolean};
export type SanctumPanelMode194="gate"|"altar";

export function SanctumPanel194({mode,data,token,busy,close,send}:{mode:SanctumPanelMode194;data:SanctumState194;token:string;busy:boolean;close:()=>void;send:(id:string,quote?:string)=>void}){
 const [book,setBook]=useState(false);
 const title=mode==="gate"?"Древняя печать":"Каменный алтарь";
 const options=[...(data.legacy?[{id:"legacy",text:"Предъявить запись о прежнем вкладе"}]:[]),
   ...(data.shared?[{id:"shared",text:"Внести ключ из общего ларя"}]:[]),
   ...(data.keys??[]).map((key,i)=>({id:key.id,text:`Внести свой Рунный ключ (${key.category==="QUEST"?"сюжетный":"обычный"})${(data.keys?.length??0)>1?" №"+(i+1):""}`})),
   ...(data.credit?[{id:"credit",text:"Приложить свидетельство"}]:[])];
 return createPortal(<GameWindow label={title} className="floor172-window floor194-window" data-floor194-panel={mode} canClose={!busy} onClose={close}>{dismiss=><>
  <GameHeading title={title} eyebrow="Последний очаг · Запечатанное капище" art={<HearthSigil171/>}>{data.memory196Enabled&&!book&&<button className="ui096-medallion ui096-button" aria-label="Память решений" onClick={()=>setBook(true)} disabled={busy}><img src="/assets/041/book.webp" alt="" width={24} height={24}/></button>}<button className="wax-close" aria-label="Закрыть" disabled={busy} onClick={dismiss}>✕</button></GameHeading>
  {book?<DecisionMemory196 token={token} story="floor194" back={()=>setBook(false)}/>:mode==="altar"?<><p>{data.altarText??"Тяжёлый каменный алтарь хранит следы старых обрядов. Дальний проход запечатан."}</p><GameNotice>{data.altarActive?"Алтарь общины доступен для прежнего ремесла.":"Новые обряды пока недоступны."}</GameNotice></>:<>
   <p>{!data.eligible?"Печать хранит следы старого капища. Сначала заверши расследование «Ключ без замка».":data.open?"Печать снята. Проход открыт для общины, повторный вклад не нужен.":"Под резьбой — узор, похожий на знаки в Разломе. Камень хранит следы старой работы."}</p>
   {data.eligible&&!data.open&&<>
    {!data.chargeEnabled&&<GameNotice>Условия открытия ещё не утверждены. Ни ключи, ни свидетельства сейчас не расходуются.</GameNotice>}
    <div className="floor194-options" aria-label="Способы открыть проход">{options.map(option=><GameButton key={option.id} tone="quiet" disabled={busy||!data.canOpen||!data.atGate||!data.quote||!data.chargeEnabled} data-floor194-action={option.id} onClick={()=>data.quote&&send("floor194:open:"+option.id,data.quote)}>{option.text}</GameButton>)}</div>
   </>}
   {data.reason&&!data.open&&<p role="status">{data.reason}</p>}
   {data.open&&data.eligible&&<GameButton tone="quiet" disabled={busy} data-floor194-action="down5" onClick={()=>{close();send("down5")}}>Спуститься в капище</GameButton>}
  </>}

 </>}</GameWindow>,document.body);
}
