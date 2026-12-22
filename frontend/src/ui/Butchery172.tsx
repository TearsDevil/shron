import {createPortal} from "react-dom";
import {useState} from "react";
import {Goods} from "./Artwork";
import {GameButton,GameConfirm,GameHeading,GameWindow} from "./GameUi096";
import {HearthSigil171} from "./Campaign171";
import "./butchery172.css";

export type FloorStationId172="table172"|"vat172"|"drying172";
export type FloorPanel172="elder"|"gate"|"ledger";
export type ButcheryState172={
 enabled:boolean;eligible:boolean;open:boolean;visited:boolean;briefed:boolean;marked:boolean;
 ledger:boolean;decision?:string|null;reported:boolean;completed:boolean;reason?:string;
 cost:{code:string;name:string;needed:number;stock:number;owned:number;fromShared:number;fromOwn:number;missing:number;credit?:number}[];canUnlock:boolean;quote?:string;
 title?:string;note?:string;briefText?:string;markText?:string;ledgerText?:string;reportText?:string;decisionText?:string;
 decisions?:{id:string;label:string;text?:string}[];
};

export function ButcheryPanel172({mode,data,busy,send,close,regular}:{
 mode:FloorPanel172;data:ButcheryState172;busy:boolean;send:(id:string,quote?:string)=>void;close:()=>void;regular?:()=>void;
}){
 const [confirm,setConfirm]=useState<{quote:string;cost:ButcheryState172["cost"]}>();
 const title=mode==="elder"?"Борислав":mode==="gate"?(data.marked?"Рунная дверь":"Каменная дверь"):"Старая хозяйственная книга";
 const choices=data.decisions??[];
 const canOpen=data.eligible&&data.briefed&&data.marked&&data.canUnlock&&!!data.quote;
 return createPortal(<GameWindow label={title} className="floor172-window" data-floor172-panel={mode} onClose={close} canClose={!busy}>{dismiss=><>
  <GameHeading title={title} eyebrow="Последний очаг · Под половицами" art={<HearthSigil171/>}>
   <button className="wax-close" aria-label="Закрыть" onClick={dismiss} disabled={busy}>✕</button>
  </GameHeading>
  {mode==="elder"?<>
   <p>{!data.eligible?data.reason??"Рано тревожить нижние ярусы.":!data.briefed?"Расспросить старейшину о нижнем ярусе.":data.reported?data.reportText??"Доклад передан.":data.decision&&!data.reported?"Расскажи, что нашлось под полом.":data.briefText??"Записи сохранились. Сначала разберись со знаками под клетью."}</p>
   {data.eligible&&!data.briefed&&<GameButton tone="primary" data-floor172-action="brief" disabled={busy} onClick={()=>send("floor172:brief")}>Расспросить о нижнем ярусе</GameButton>}
   {data.eligible&&!!data.decision&&!data.reported&&<GameButton tone="primary" data-floor172-action="report" disabled={busy} onClick={()=>send("floor172:report")}>Доложить Бориславу</GameButton>}
   {data.reported&&<p role="status">Доклад сохранён в летописи.</p>}
   {regular&&<GameButton onClick={regular} disabled={busy}>Поговорить о других делах</GameButton>}
  </>:mode==="gate"?<>
   <p>{!data.eligible?"Старейшина ещё не давал поручения об этом проходе. Продолжи основную историю.":!data.briefed?"Сначала расспроси старейшину о нижнем ярусе.":!data.marked?"На камне сохранились старые зарубки. Рассмотри их внимательно.":data.open?"Дорога к погребу открыта. Спустись по каменной лестнице.":data.markText??"Крепления надо восстановить, прежде чем открывать дверь."}</p>
   {data.eligible&&data.briefed&&!data.marked&&<GameButton tone="primary" data-floor172-action="mark" disabled={busy} onClick={()=>send("floor172:mark")}>Осмотреть рунные зарубки</GameButton>}
   {!data.open&&data.eligible&&data.briefed&&data.marked&&!!data.cost?.length&&<ul className="floor172-cost" aria-label="Материалы для открытия">
    {data.cost.map(item=><li key={item.code}><Goods code={item.code} name={item.name}/><span>Нужно {item.needed} · в ларе {item.stock} · у тебя {item.owned}<br/>Будет взято: из ларя {item.fromShared} · из сумки {item.fromOwn}{!!item.credit&&<> · зачтено раньше {item.credit}</>}{item.missing>0&&<> · не хватает {item.missing}</>}</span></li>)}
   </ul>}
   {!data.open&&data.marked&&<GameButton tone="primary" data-floor172-action="unlock" disabled={busy||!canOpen} onClick={()=>data.quote&&setConfirm({quote:data.quote,cost:data.cost})}>Открыть дверь</GameButton>}
   {confirm&&<GameConfirm title="Восстановить крепления?" description={confirm.cost.map(x=>x.name+": из ларя "+x.fromShared+", из сумки "+x.fromOwn+(x.credit?", зачтено ранее "+x.credit:"")).join("; ")+". Материалы будут израсходованы."} ok="Восстановить" busy={busy} onCancel={()=>setConfirm(undefined)} onConfirm={()=>{setConfirm(undefined);send("floor172:unlock",confirm.quote);}}/>}
   {data.open&&data.eligible&&data.briefed&&data.marked&&<GameButton tone="primary" data-floor172-action="down2" disabled={busy} onClick={()=>{close();send("down2");}}>Спуститься в погреб</GameButton>}
   {data.eligible&&(!data.open||!data.marked)&&data.reason&&<p role="status">{data.reason}</p>}
  </>:<>
   <p>{data.ledgerText??(data.ledger?"Ты уже прочёл уцелевшую запись. Сохрани свой вывод и передай его Бориславу.":"На столе лежит старая хозяйственная книга. Часть листов ещё можно разобрать.")}</p>
   {!data.ledger&&<GameButton tone="primary" data-floor172-action="read" disabled={busy} onClick={()=>send("floor172:read")}>Прочитать запись</GameButton>}
   {data.ledger&&!data.decision&&choices.map(choice=><GameButton key={choice.id} tone="primary" data-floor172-action={choice.id} disabled={busy} onClick={()=>send(choice.id.startsWith("floor172:")?choice.id:"floor172:decision:"+choice.id)}>{choice.label}{choice.text&&<small>{choice.text}</small>}</GameButton>)}
   {data.decision&&<p role="status">{data.decisionText&&<><b>{data.decisionText}.</b> </>}Решение сохранено. Вернись к Бориславу, когда будешь готов.</p>}
  </>}
  {data.note&&<p role="status" className="floor172-note">{data.note}</p>}
 </>}</GameWindow>,document.body);
}
