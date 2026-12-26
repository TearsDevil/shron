import {createPortal} from "react-dom";
import {useState} from "react";
import {Goods} from "./Artwork";
import {GameButton,GameConfirm,GameHeading,GameNotice,GameWindow} from "./GameUi096";
import {HearthSigil171} from "./Campaign171";
import {MaterialSource160} from "./RecipeTracking160";
import type {Cost174} from "./Smeltery174";
import "./herbalist176.css";

export type FloorStationId176="healer"|"cauldron"|"shelf";
export type FloorPanel176="elder"|"gate"|"credit"|"healer"|"cauldron"|"shelf"|"ledger";
export type HerbalistState176={
 enabled:boolean;eligible:boolean;open:boolean;canUnlock:boolean;cost:Cost174[];quote?:string;
 canCredit:boolean;creditCost:Cost174[];creditQuote?:string;creditUnits?:number;
 restored:boolean;canRestore:boolean;restoreCost:Cost174[];restoreQuote?:string;
 canTreat:boolean;treatmentCost:Cost174[];treatmentQuote?:string;treatmentEffect?:string;treatmentReason?:string;reason?:string;
 briefed:boolean;inspected:boolean;marked:boolean;visited:boolean;surveyed:boolean;fired:boolean;produced:boolean;archived:boolean;clue:boolean;
 decision?:string|null;reported:boolean;completed:boolean;
 briefText?:string;inspectText?:string;markText?:string;surveyText?:string;fireText?:string;archiveText?:string;clueText?:string;
 decisions?:{id:string;label:string;text?:string}[];decisionText?:string;reportText?:string;note?:string;
};
function Costs({rows,sources=false}:{rows:(Cost174&{source?:string})[];sources?:boolean}){
 return <ul className="floor172-cost" aria-label="Материалы">{rows.map(item=><li key={item.code}><Goods code={item.code} name={item.name}/>
 <span>Нужно {item.needed} · в ларе {item.stock} · у тебя {item.owned}<br/>
 Будет взято: из ларя {item.fromShared} · из сумки {item.fromOwn}{!!item.credit&&<> · зачтено ранее {item.credit}</>}{item.missing>0&&<> · не хватает {item.missing}</>}
 {sources&&item.missing>0&&<>{item.source&&<small>{item.source}</small>}<MaterialSource160 code={item.code}/></>}</span></li>)}</ul>;
}
const decisions:{id:string;label:string;text?:string}[]=[{id:"trust",label:"Довериться Бориславу"},{id:"question",label:"Потребовать объяснений"},{id:"hide",label:"Не показывать личную запись"},{id:"investigate",label:"Продолжить расследование самостоятельно"}];
export function HerbalistPanel176({mode,data,busy,send,close,regular,station}:{mode:FloorPanel176;data:HerbalistState176;busy:boolean;send:(id:string,quote?:string)=>void;close:()=>void;regular?:()=>void;station:(id:FloorStationId176)=>void;}){
 const [confirm,setConfirm]=useState<{action:string;quote:string;rows:Cost174[];title:string;caption:string;effect?:string}>();
 const title=({elder:"Борислав",gate:"Знахарская печать",credit:"Работа у горна",healer:"Лекарский стол",cauldron:"Знахарский котёл",shelf:"Лекарская полка",ledger:"Журнал знахаря"})[mode];
 const action=(id:string,label:string,disabled=false)=><GameButton tone="primary" data-floor176-action={id} disabled={busy||disabled} onClick={()=>send("floor176:"+id)}>{label}</GameButton>;
 const pay=(id:string,caption:string,quote:string|undefined,rows:Cost174[]|undefined,allowed:boolean,effect?:string)=>
  <GameButton tone="primary" data-floor176-action={id} disabled={busy||!allowed||!quote} onClick={()=>quote&&setConfirm({action:id,quote,rows:rows??[],title:caption+"?",caption,effect})}>{caption}</GameButton>;
 const work=(id:FloorStationId176,caption:string)=><GameButton data-floor176-action={id+"-book"} disabled={busy} onClick={()=>station(id)}>{caption}</GameButton>;
 const operational=!!(data.surveyed&&data.fired&&data.restored);
 return createPortal(<GameWindow label={title} className="floor172-window floor176-window" data-floor176-panel={mode} canClose={!busy} onClose={close}>{dismiss=><>
 <GameHeading title={title} eyebrow="Последний очаг · Знахарский чулан" art={<HearthSigil171/>}><button className="wax-close" aria-label="Закрыть" onClick={dismiss} disabled={busy}>✕</button></GameHeading>
 {mode==="elder"?<>
  <p>{!data.eligible?data.reason??"Заверши поиски чужой памяти.":!data.briefed?"Лечебный след ведёт к запечатанному помещению. Расскажи Бориславу о том, что узнал.":data.reported?data.reportText??"Доклад сохранён в сюжетной книге.":data.decision?"Вернись к разговору о найденной записи.":data.briefText??"Осмотри нижний проход в плавильне."}</p>
  {data.eligible&&!data.briefed&&action("brief","Обсудить лечебный след")}
  {data.eligible&&!!data.decision&&!data.reported&&action("report","Рассказать Бориславу")}
  {regular&&<GameButton disabled={busy} onClick={regular}>Поговорить о других делах</GameButton>}
 </>:mode==="gate"?<>
  <p>{!data.eligible?data.reason??"Печать пока не поддаётся.":!data.briefed?"Сначала поговори с Бориславом.":!data.inspected?"Подойди к запечатанному спуску.":!data.marked?data.inspectText??"У печати сохранились знакомые знаки.":data.open?"Спуск открыт. Вторая оплата не нужна.":data.markText??"Проверь смету, прежде чем расчищать проход."}</p>
  {data.eligible&&data.briefed&&data.inspected&&!data.marked&&action("mark","Изучить знахарскую печать")}
  {data.marked&&!data.open&&<>
    <Costs rows={data.cost??[]} sources/>
    {data.cost?.some(x=>x.code==="eternal_ember"&&x.missing>0)&&<p className="floor176-stage">Недостающий зачёт углей можно получить работой у восстановленного горна. Он относится только к этому проходу, уголь в рюкзак не выдаётся.</p>}
    {data.cost?.some(x=>x.code==="marsh_slime"&&x.missing>0)&&<p>Болотная слизь — в том числе добыча за победу над Пиявочником.</p>}
    {pay("unlock","Открыть проход",data.quote,data.cost,!!data.canUnlock)}
  </>}
  {data.open&&data.eligible&&data.briefed&&data.marked&&<GameButton tone="primary" data-floor176-action="down4" disabled={busy} onClick={()=>{close();send("down4");}}>Спуститься в Знахарский чулан</GameButton>}
  {data.reason&&(!data.open||!data.marked)&&<p role="status">{data.reason}</p>}
 </>:mode==="credit"?<>
  <p>Под слоем золы у старого горна остались куски лечебного топлива. Расчистка и обработка требуют растопки. Эта работа засчитывает только недостающую долю общей сметы, не добавляя уголь в инвентарь.</p>
  {!!data.creditUnits&&<p>Зачёт углей: {data.creditUnits}.</p>}{!!data.creditCost?.length&&<Costs rows={data.creditCost} sources/>}
  {pay("credit","Подготовить лечебный уголь",data.creditQuote,data.creditCost,!!data.canCredit,"Зачёт применится только к открытию чулана.")}
  {!data.canCredit&&<GameNotice tone="quiet">Сверь условия и смету прохода. Повторный зачёт не выдаётся.</GameNotice>}
  {regular&&<GameButton disabled={busy} onClick={regular}>К прежним кузнечным работам</GameButton>}
 </>:mode==="healer"?<>
  <p className="room-object-purpose">Здесь готовят перевязи и обрабатывают травмы.</p>
  <p>{data.surveyed?data.surveyText??"Лекарское место готово к работе.":"Осмотри стол. Под пылью и корнями уцелели сосуды, перевязочный материал и ступка."}</p>
  {!data.surveyed&&action("survey","Восстановить рабочее место")}
  {data.surveyed&&!data.fired&&<p>Проверь розжиг котла, прежде чем приступать к приготовлению.</p>}
  {operational&&<>
    {work("healer","Открыть рецепты перевязей")}
    {data.treatmentEffect&&<><h3>Комплексная перевязка</h3><p>{data.treatmentEffect}</p><Costs rows={data.treatmentCost??[]}/>
      {data.treatmentReason&&<p role="status">{data.treatmentReason}</p>}{pay("treat","Обработать травму",data.treatmentQuote,data.treatmentCost,!!data.canTreat,data.treatmentEffect)}</>}
  </>}
 </>:mode==="cauldron"?<>
  <p className="room-object-purpose">В котле готовят отвары, лечебные смеси и фильтры.</p>
  <p>{data.fired?data.fireText??"Котёл готов к приготовлению.":data.surveyed?"Осмотри старую треногу и восстанови розжиг.":"Сначала проверь лекарский стол."}</p>
  {data.surveyed&&!data.fired&&<>
    {data.restored?<p>Котёл уже восстановлен общиной. Повторно платить не нужно.</p>:<Costs rows={data.restoreCost??[]}/>}
    {pay("restore",data.restored?"Проверить розжиг":"Разжечь котёл",data.restoreQuote,data.restoreCost,!!data.canRestore)}
  </>}
  {operational&&work("cauldron","Открыть лекарские рецепты")}
  {data.produced&&<p role="status">Приготовление отмечено в личной книге. Можно искать архив знахаря.</p>}
 </>:mode==="shelf"?<>
  <p className="room-object-purpose">Здесь хранят травы, старые записи и материалы для оберегов.</p>
  <p>{data.archived?data.archiveText??"Архив осмотрен.":data.produced?"Между склянками и свёртками сохранились старые лекарские записи.":"В полумраке трудно читать старые записи. Начни с приготовления."}</p>
  {data.produced&&!data.archived&&action("archive","Исследовать архив")}
  {operational&&work("shelf","Открыть рецепт оберега")}
 </>:<>
  <p>{!data.archived?"Сначала исследуй архив на лекарской полке.":data.clue?data.clueText??"Личная запись найдена.": "В старом журнале отмечены даты, имена и знак пациента. Прочти сохранившиеся строки."}</p>
  {data.archived&&!data.clue&&action("clue","Прочитать личную запись")}
  {data.clue&&!data.decision&&(data.decisions??decisions).map(choice=><GameButton key={choice.id} tone="primary" disabled={busy} data-floor176-action={choice.id} onClick={()=>send(choice.id.startsWith("floor176:")?choice.id:"floor176:decision:"+choice.id)}>{choice.label}</GameButton>)}
  {data.decision&&<p role="status">{data.decisionText&&<><b>{data.decisionText}</b> </>}Решение сохранено. Вернись к Бориславу.</p>}
 </>}
 {data.note&&<p role="status" className="floor172-note">{data.note}</p>}
 {confirm&&<GameConfirm title={confirm.title} description={(confirm.rows.length?confirm.rows.map(x=>x.name+": из ларя "+x.fromShared+", из сумки "+x.fromOwn+(x.credit?", зачтено ранее "+x.credit:"")).join("; ")+". Материалы будут израсходованы.":"Дополнительных затрат нет.")+(confirm.effect?" "+confirm.effect:"")} ok={confirm.caption} busy={busy} onCancel={()=>setConfirm(undefined)} onConfirm={()=>{setConfirm(undefined);send("floor176:"+confirm.action,confirm.quote);}}/>}
 </>}</GameWindow>,document.body);
}
