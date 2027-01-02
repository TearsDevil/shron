import type {Campaign171,Evidence171} from "./objective141";
import {GameButton} from "./GameUi096";
import {NavigationArt217,shron217PrivateArt} from "./NavigationArt217";
import "./campaign171.css";

// A small original vector mark, shared by the existing objective and map.
// No network asset or additional renderer is required.
export function HearthSigil171({className}:{className?:string}){
 return <svg className={className} viewBox="0 0 32 32" aria-hidden="true" focusable="false" fill="none">
   <path d="M16 1.5 30.5 16 16 30.5 1.5 16Z" stroke="currentColor" strokeWidth="1.5"/>
   <path d="M16 5 27 16 16 27 5 16Z" stroke="currentColor" strokeOpacity=".47" strokeWidth=".7"/>
   <path d="M16 7c.8 4 5.2 5.9 5.2 10.1a5.2 5.2 0 0 1-10.4 0c0-2.6 1.6-4.9 3.2-6.3-.4 3.3 1.1 3.6 1.4 3.6C17 12 16 9 16 7Z" fill="currentColor"/>
   <path d="M10 23h12m-9 2h6" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round"/>
 </svg>;
}
export function CampaignProgress171({campaign}:{campaign:Campaign171}){
 const {done,total}=campaign.progress;
 return <span className="campaign171-progress" aria-label={`Прогресс главы: ${done} из ${total}`}>
   <progress value={done} max={Math.max(total,1)} aria-label="Прогресс главы"/>
   <small>{done}/{total}</small>
 </span>;
}
export function evidenceLabel171(row:Evidence171){
 if(row.kind==="fact")return "Подтверждённое сведение";
 if(row.kind==="hypothesis")return row.refutedBy||row.status==="refuted"?"Опровергнутая версия":"Предположение · не факт";
 if(row.kind==="memory")return "Воспоминание · не подтверждено";
}
export function EvidenceBadge175({row}:{row:Evidence171}){
 const label=evidenceLabel171(row);
 return label?<small className="evidence175-label" data-evidence175-kind={row.kind} data-refuted175={!!row.refutedBy||row.status==="refuted"||undefined}>{label}</small>:null;
}
export function RelicRecord175({relic}:{relic:NonNullable<Campaign171["relic"]>}){
 const decisionLabels:Record<string,string>={keep_relic:"Оставить реликвию под защитой плавильни",share_copy:"Передать копию клейма",question_origin:"Продолжить проверку происхождения",keep:"Оставить реликвию под защитой плавильни",share:"Передать копию клейма",question:"Продолжить проверку происхождения"};
 const decision=relic.decision&&decisionLabels[relic.decision];
 return <section className="memory175-relic" data-memory175-relic={relic.id??"record"}><h4>{relic.title??"Сюжетная реликвия"}</h4>
   {(relic.record||relic.text)&&<p>{relic.record??relic.text}</p>}
   {relic.traceKnown&&<p>След скрытой надписи обнаружен.</p>}
   {relic.restoration==="unavailable"&&<p>Восстановление станет доступно только в следующих главах.</p>}
   {decision&&<p><b>Решение:</b> {decision}</p>}</section>;
}
const roman=["","I","II","III","IV","V","VI","VII","VIII","IX","X","XI","XII","XIII"];
const roomChapterLabels:Partial<Record<Campaign171["chapter"]["id"],string>>={
 butchery:"Подземелье · Мясницкий погреб",
 smeltery:"Подземелье · Старая плавильня",
 herbalist:"Подземелье · Знахарский чулан",
};
export function campaignChapterLabel217(chapter:Campaign171["chapter"]){
 return roomChapterLabels[chapter.id]??("Глава "+(roman[chapter.number]??chapter.number)+(chapter.id==="hearth"?"":". "+chapter.title));
}
declare const __DV_REVIEW_309__: boolean;
declare const __DV_REVIEW_298__: boolean;
export function CampaignBook171({campaign,follow,away,bookArt}:{campaign:Campaign171;follow?:()=>void;away?:boolean;bookArt?:string}){
 const c=campaign;
 // Shared chapter numbers (II/IV/V) intentionally also contain room chapters.
 // Projected order, not a guessed chapter index, identifies the last fact.
 const last=c.steps.at(-1), previous=c.steps.at(-2);
 // Compact reading mode does not invent or persist a new chapter state.
 const questions=c.investigation227?.questions?.filter(q=>!bookArt||q.trim()!==c.goal?.why.trim())??[];
 const previousText=[previous,last].filter((step):step is NonNullable<typeof last>=>!!step)
  .map(step=>step.summary??step.title).filter((text,index,rows)=>rows.indexOf(text)===index);
 return <article className="campaign171-book" data-shron217-art={shron217PrivateArt||undefined} aria-label="Последний очаг" data-campaign171-chapter={c.chapter.id} data-complete171={c.complete} data-worldbook702a={!!bookArt||undefined}>
   <header className="campaign171-book-head">
     <NavigationArt217 name="quest" fallback={<HearthSigil171/>}/><div><h2>Последний очаг</h2></div>
   </header>
   {bookArt&&<div className="campaign702a-cover"><img key={bookArt} src={bookArt} alt="" decoding="async" onError={e=>{e.currentTarget.hidden=true;}}/></div>}
   <h3 className="campaign217-chapter">{campaignChapterLabel217(c.chapter)}</h3>
   {typeof __DV_REVIEW_298__!=="undefined"&&__DV_REVIEW_298__&&<a href={typeof __DV_REVIEW_309__!=="undefined"&&__DV_REVIEW_309__?"/review/dv309.html":"/review/dv298.html"} target="_blank" rel="noopener noreferrer" style={{color:"#efce93"}}>Деревня, которой не было · Отдельная сюжетная проба</a>}
   {c.purpose276&&(bookArt?<details className="campaign179ux-notes campaign702a-purpose"><summary>О главе</summary><p className="purpose276">{c.purpose276}</p></details>:<p className="purpose276">{c.purpose276}</p>)}
   {roomChapterLabels[c.chapter.id]&&<p className="campaign217-branch">{c.chapter.id!=="herbalist"?c.chapter.title+" · ":""}Связь с главой {roman[c.chapter.number]??c.chapter.number}</p>}
   <div className="campaign217-progress"><small>Этапы задания</small><CampaignProgress171 campaign={c}/></div>
   <section className="campaign171-task" aria-labelledby="campaign171-task-title">
     <h4 id="campaign171-task-title">{c.complete?"Доступная история завершена":"Что делать дальше"}</h4>
     {c.goal?<><strong className="campaign215-goal-action" data-campaign215-goal>{c.goal.action}</strong><p><b>Куда:</b> {c.goal.where}</p><p>{c.goal.why}</p></>:<p>{c.complete?"Новые сюжетные главы ещё не открыты. Знакомые дороги и побочные занятия остаются доступны.":"Продолжение пока недоступно. Проверь условия текущей главы."}</p>}
     {c.blocked&&<p className="campaign171-condition">{c.blocked}</p>}
     {c.goal&&away&&<p className="campaign171-condition">Текущий поход сохранён. Основная история продолжится, когда вернёшься к её маршруту.</p>}
     {c.goal&&follow&&!away&&<GameButton className="chron097-action" data-goal-chronicle141={c.goal.id} onClick={follow}>К цели</GameButton>}
   </section>
   {c.destination&&<section className="campaign217-destination" aria-labelledby="campaign217-destination-title">
     <h4 id="campaign217-destination-title">Известное место · {c.destination.name}</h4>
     <strong>{c.destination.action}</strong><p>{c.destination.where}. {c.destination.text}</p>
   </section>}
   <section className="campaign207-previous"><h4>Что уже произошло</h4>
     {last?<div data-campaign215-last><strong>Последняя запись: {last.title}</strong><p>{previousText.join(" ")}</p></div>:<p>{c.recap}</p>}
     {c.steps.length>0&&c.recap&&<details className="campaign179ux-notes"><summary>Вспомнить весь путь</summary><p className="campaign171-recap">{c.recap}</p></details>}
   </section>
   {!!c.steps.length&&<details className="campaign179ux-notes"><summary>Записи всех пройденных этапов</summary><ol className="campaign171-steps">{c.steps.map(step=><li key={step.id}><span aria-hidden="true">✓</span><strong>{step.title}</strong>{step.summary&&<p>{step.summary}</p>}</li>)}</ol></details>}
   <section data-investigation227 aria-labelledby="investigation227-title">
    <h4 id="investigation227-title">Что мы знаем</h4>
    {questions.length?<details className="campaign179ux-notes" open><summary>Открытые вопросы</summary><ul>{questions.map(q=><li key={q}>{q}</li>)}</ul></details>:null}
    {!!(c.investigation227?.facts??c.clues).length&&<details className="campaign179ux-notes"><summary>Улики и известные связи</summary><dl>{(c.investigation227?.facts??c.clues).map((a,i)=><div key={a.title+":"+i}><dt>{a.title}<EvidenceBadge175 row={a}/></dt><dd>{a.text}</dd>{a.refutedBy&&<dd className="evidence175-refutation">Опровержение: {a.refutedBy}</dd>}</div>)}</dl></details>}
    {!!(c.investigation227?.characters??c.characters).length&&<details className="campaign179ux-notes"><summary>Известные персонажи</summary><dl>{(c.investigation227?.characters??c.characters).map((a,i)=><div key={a.name+":"+i}><dt>{a.name}</dt><dd>{a.text}</dd></div>)}</dl></details>}
    {!!c.investigation227?.recent.length&&<details className="campaign179ux-notes"><summary>Последние события</summary><dl>{c.investigation227.recent.map((a,i)=><div key={a.title+":"+i}><dt>{a.title}</dt><dd>{a.text}</dd></div>)}</dl></details>}
   </section>
   {c.relic&&<RelicRecord175 relic={c.relic}/>}
   {!!c.decisions.length&&<details className="campaign179ux-notes"><summary>Твои решения · {c.decisions.length}</summary><dl>{c.decisions.map((a,i)=><div key={a.title+":"+i}><dt>{a.title}</dt><dd>{a.text}</dd></div>)}</dl></details>}
 </article>;
}
