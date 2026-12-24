import {useState} from "react";
import {createPortal} from "react-dom";
import {GameButton,GameConfirm,GameHeading,GameNotice,GameWindow} from "./GameUi096";
import {HearthSigil171} from "./Campaign171";
import {Goods} from "./Artwork";
import "./sanctum194.css";

export type SanctumState194={enabled:boolean;eligible:boolean;open:boolean;chargeEnabled:boolean;method?:string|null;canOpen:boolean;atGate:boolean;quote?:string;reason?:string;keys?:{id:string;category:string}[];credit?:boolean;shared?:boolean;legacy?:boolean;altarText?:string;altarActive?:boolean};
export type SanctumPanelMode194="gate"|"altar";

export function SanctumPanel194({mode,data,busy,close,send}:{mode:SanctumPanelMode194;data:SanctumState194;busy:boolean;close:()=>void;send:(id:string,quote?:string)=>void}){
 const [confirm,setConfirm]=useState<{method:string;quote:string;description:string}>();
 const title=mode==="gate"?"Древняя печать":"Каменный алтарь";
 const options=[...(data.legacy?[{id:"legacy",text:"Зачесть прежний вклад",description:"Прежняя оплата будет признана. Новых расходов нет."}]:[]),...(data.shared?[{id:"shared",text:"Внести ключ из общего ларя",description:"Будет израсходован один Рунный ключ из общего ларя."}]:[]),...(data.keys??[]).map((key,i)=>({id:key.id,text:`Внести свой Рунный ключ${(data.keys?.length??0)>1?" №"+(i+1):""}`,description:"Будет израсходован один выбранный ключ из твоей сумки."})),...(data.credit?[{id:"credit",text:"Открыть по свидетельству",description:"Будет зачтено твоё свидетельство из Разлома. Предметы и припасы не расходуются."}]:[])];
 const preferred=options.find(o=>o.id===data.method);const ordered=preferred?[preferred,...options.filter(o=>o!==preferred)]:options;
 return createPortal(<GameWindow label={title} className="floor172-window floor194-window" data-floor194-panel={mode} canClose={!busy} onClose={close}>{dismiss=><>
  <GameHeading title={title} eyebrow="Последний очаг · Запечатанное капище" art={<HearthSigil171/>}><button className="wax-close" aria-label="Закрыть" disabled={busy} onClick={dismiss}>✕</button></GameHeading>
  {mode==="altar"?<><p>{data.altarText??"Тяжёлый каменный алтарь хранит следы старых обрядов. Дальний проход запечатан."}</p><GameNotice>{data.altarActive?"Алтарь общины доступен для прежнего ремесла.":"Новые обряды пока недоступны."}</GameNotice></>:<>
   <p>{!data.eligible?"Печать хранит следы старого капища. Сначала заверши расследование «Ключ без замка».":data.open?"Печать снята. Проход открыт для общины, повторный вклад не нужен.":"Под резьбой — узор, похожий на знаки в Разломе. Открыть спуск помогает Рунный ключ или подтверждённое свидетельство."}</p>
   {data.eligible&&!data.open&&<>
    {!data.chargeEnabled&&<GameNotice>Условия открытия ещё не утверждены. Ни ключи, ни свидетельства сейчас не расходуются.</GameNotice>}
    <div className="floor194-options" aria-label="Способы открыть проход">{ordered.map(option=><GameButton key={option.id} tone={option.id===data.method?"primary":"quiet"} disabled={busy||!data.canOpen||!data.atGate||!data.quote||!data.chargeEnabled} data-floor194-action={option.id} onClick={()=>data.quote&&setConfirm({method:option.id,quote:data.quote,description:option.description})}>{option.id!=="credit"&&option.id!=="legacy"&&<Goods code="rune_key"/>}{option.text}</GameButton>)}</div>
   </>}
   {data.reason&&!data.open&&<p role="status">{data.reason}</p>}
   {data.open&&data.eligible&&<GameButton tone="primary" disabled={busy} data-floor194-action="down5" onClick={()=>{close();send("down5")}}>Спуститься в капище</GameButton>}
  </>}
  {confirm&&<GameConfirm title="Открыть проход?" description={confirm.description} ok="Открыть" busy={busy} onCancel={()=>setConfirm(undefined)} onConfirm={()=>{setConfirm(undefined);send("floor194:open:"+confirm.method,confirm.quote);}}/>}
 </>}</GameWindow>,document.body);
}
