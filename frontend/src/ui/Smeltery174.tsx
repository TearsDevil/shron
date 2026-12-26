import {createPortal} from "react-dom";
import {useState} from "react";
import {Goods} from "./Artwork";
import {GameButton,GameConfirm,GameHeading,GameWindow} from "./GameUi096";
import {HearthSigil171} from "./Campaign171";
import "./smeltery174.css";

export type FloorStationId174="forge174"|"anvil174"|"grind174";
export type FloorPanel174="elder"|"gate"|"forge"|"anvil";
export type Cost174={code:string;name:string;needed:number;stock:number;owned:number;fromShared:number;fromOwn:number;missing:number;credit?:number};
export type SmelteryState174={
 enabled:boolean;eligible:boolean;open:boolean;canUnlock:boolean;cost:Cost174[];quote?:string;
 restored:boolean;canRestore:boolean;restoreCost:Cost174[];restoreQuote?:string;reason?:string;
 briefed:boolean;inspected:boolean;marked:boolean;visited:boolean;surveyed:boolean;fired:boolean;produced:boolean;clue:boolean;
 decision?:string|null;reported:boolean;completed:boolean;
 briefText?:string;inspectText?:string;markText?:string;surveyText?:string;fireText?:string;clueText?:string;decisions?:{id:string;label:string;text?:string}[];
 decisionText?:string;reportText?:string;note?:string;
};
function Costs({rows}:{rows:Cost174[]}){
 return <ul className="floor172-cost" aria-label="Материалы">{rows.map(item=><li key={item.code}><Goods code={item.code} name={item.name}/>
 <span>Нужно {item.needed} · в ларе {item.stock} · у тебя {item.owned}<br/>Будет взято: из ларя {item.fromShared} · из сумки {item.fromOwn}{!!item.credit&&<> · зачтено ранее {item.credit}</>}{item.missing>0&&<> · не хватает {item.missing}</>}</span></li>)}</ul>;
}
export function SmelteryPanel174({mode,data,busy,send,close,regular,station}:{mode:FloorPanel174;data:SmelteryState174;busy:boolean;
 send:(id:string,quote?:string)=>void;close:()=>void;regular?:()=>void;station:(id:FloorStationId174)=>void;}){
 const [confirm,setConfirm]=useState<{action:string;quote:string;rows:Cost174[]}>();
 const title=mode==="elder"?"Борислав":mode==="gate"?"Запечатанный спуск":mode==="forge"?"Кузнечный горн":"Наковальня";
 const action=(id:string,caption:string,disabled=false)=><GameButton tone="primary" data-floor174-action={id} disabled={busy||disabled} onClick={()=>send("floor174:"+id)}>{caption}</GameButton>;
 const canOpen=data.eligible&&data.briefed&&data.inspected&&data.marked&&data.canUnlock&&!!data.quote;
 return createPortal(<GameWindow label={title} className="floor172-window floor174-window" data-floor174-panel={mode} canClose={!busy} onClose={close}>{dismiss=><>
 <GameHeading title={title} eyebrow="Последний очаг · Дым старого горна" art={<HearthSigil171/>}><button className="wax-close" aria-label="Закрыть" onClick={dismiss} disabled={busy}>✕</button></GameHeading>
 {mode==="elder"?<>
  <p>{!data.eligible?data.reason??"Продолжи расследование Погоста.":!data.briefed?"Расскажи Бориславу о запечатанной плавильне.":data.reported?data.reportText??"Доклад сохранён.":data.decision?"Расскажи старику, что нашлось на наковальне.":data.briefText??"Ищи клеймо на старом спуске."}</p>
  {data.eligible&&!data.briefed&&action("brief","Расспросить Борислава")}
  {data.eligible&&!!data.decision&&!data.reported&&action("report","Доложить о клейме")}
  {data.reported&&<p role="status">Доклад сохранён в летописи.</p>}
  {regular&&<GameButton disabled={busy} onClick={regular}>Поговорить о других делах</GameButton>}
 </>:mode==="gate"?<>
  <p>{!data.eligible?data.reason??"Нижняя печать не поддаётся.":!data.briefed?"Сначала поговори с Бориславом.":!data.inspected?"Подойди к плите.":!data.marked?data.inspectText??"На ободе сохранилось кузнечное клеймо.":data.open?(data.markText?data.markText+" Спуск открыт. Оплата не повторяется.":"Спуск открыт. Оплата не повторяется."):data.markText??"Восстанови крепления прохода, прежде чем спускаться."}</p>
  {data.eligible&&data.briefed&&data.inspected&&!data.marked&&action("mark","Осмотреть кузнечное клеймо")}
  {!data.open&&data.marked&&!!data.cost?.length&&<Costs rows={data.cost}/>}
  {!data.open&&data.marked&&<GameButton tone="primary" data-floor174-action="unlock" disabled={busy||!canOpen} onClick={()=>data.quote&&setConfirm({action:"unlock",quote:data.quote,rows:data.cost})}>Открыть проход</GameButton>}
  {data.open&&data.eligible&&data.briefed&&data.marked&&<GameButton tone="primary" data-floor174-action="down3" disabled={busy} onClick={()=>{close();send("down3");}}>Спуститься в плавильню</GameButton>}
  {data.reason&&(!data.open||!data.marked)&&<p role="status">{data.reason}</p>}
 </>:mode==="forge"?<>
  <p className="room-object-purpose">Здесь выплавляют металл и подготавливают заготовки для кузницы.</p>
  <p>{data.fired?data.fireText??"Горн разожжён.":data.surveyed?data.surveyText??"Горн ждёт работы.": "Под слоем золы уцелел каменный горн. Осмотри мехи и кладку."}</p>
  {!data.surveyed&&action("survey","Осмотреть заброшенный горн")}
  {data.surveyed&&!data.fired&&<>
   {data.restored?<p>Община уже восстановила горн. Повторной оплаты не нужно.</p>:<><p>Восстановление горна — работа всей общины. Материалы расходуются только один раз.</p><Costs rows={data.restoreCost??[]}/></>}
   <GameButton tone="primary" data-floor174-action="restore" disabled={busy||!data.canRestore||!data.restoreQuote} onClick={()=>data.restoreQuote&&setConfirm({action:"restore",quote:data.restoreQuote,rows:data.restoreCost??[]})}>{data.restored?"Проверить розжиг":"Восстановить и разжечь"}</GameButton>
  </>}
  {data.surveyed&&data.fired&&data.restored&&<GameButton tone="primary" data-floor174-action="forge-book" disabled={busy} onClick={()=>station("forge174")}>Выплавка и ковка</GameButton>}
  {data.produced&&<p role="status">Первая производственная операция отмечена. Можно осмотреть наковальню.</p>}
 </>:<>
  <p className="room-object-purpose">На наковальне из металла куют оружие и снаряжение.</p>
  <p>{!data.produced?"На наковальне лежит незавершённое изделие. Пока горн молчит, клеймо не разобрать.":data.clue?data.clueText??"На заготовке сохранился знак.": "Теперь свет из горна позволяет разглядеть выбитый знак."}</p>
  {data.produced&&!data.clue&&action("clue","Рассмотреть клинок и клеймо")}
  {data.clue&&!data.decision&&data.decisions?.map(choice=><GameButton key={choice.id} tone="primary" disabled={busy} data-floor174-action={choice.id} onClick={()=>send(choice.id.startsWith("floor174:")?choice.id:"floor174:decision:"+choice.id)}>{choice.label}</GameButton>)}
  {data.decision&&<p role="status">{data.decisionText&&<><b>{data.decisionText}</b> </>}Решение сохранено. Вернись к Бориславу.</p>}
  {data.surveyed&&data.fired&&data.restored&&<GameButton data-floor174-action="anvil-book" disabled={busy} onClick={()=>station("anvil174")}>Открыть кузнечные рецепты</GameButton>}
 </>}
 {data.note&&<p role="status" className="floor172-note">{data.note}</p>}
 {confirm&&<GameConfirm title={confirm.action==="unlock"?"Открыть нижний проход?":"Восстановить горн?"} description={confirm.rows.length?confirm.rows.map(x=>x.name+": из ларя "+x.fromShared+", из сумки "+x.fromOwn+(x.credit?", зачтено ранее "+x.credit:"")).join("; ")+". Материалы будут израсходованы.":"Дополнительных затрат нет."} ok={confirm.action==="unlock"?"Открыть":"Восстановить"} busy={busy} onCancel={()=>setConfirm(undefined)} onConfirm={()=>{setConfirm(undefined);send("floor174:"+confirm.action,confirm.quote);}}/>}
 </>}</GameWindow>,document.body);
}
