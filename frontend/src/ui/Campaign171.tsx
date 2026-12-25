import type {Campaign171,Evidence171} from "./objective141";
import {GameButton} from "./GameUi096";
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
const roman=["","I","II","III","IV","V","VI","VII","VIII","IX"];
export function CampaignBook171({campaign,follow,away}:{campaign:Campaign171;follow?:()=>void;away?:boolean}){
 const c=campaign;
 return <article className="campaign171-book" aria-label="Последний очаг" data-campaign171-chapter={c.chapter.id} data-complete171={c.complete}>
   <header className="campaign171-book-head">
     <HearthSigil171/><div><small>Основная кампания</small><h2>Последний очаг</h2></div>
   </header>
   <h3>Глава {roman[c.chapter.number]??c.chapter.number}. {c.chapter.title}</h3>
   <CampaignProgress171 campaign={c}/>
   <section className="campaign171-task" aria-labelledby="campaign171-task-title">
     <h4 id="campaign171-task-title">{c.complete?"Доступная история завершена":"Что делать дальше"}</h4>
     {c.goal?<><strong>{c.goal.action}</strong><p>{c.goal.why}</p><p><b>Куда:</b> {c.goal.where}</p></>:<p>{c.complete?"Новые сюжетные главы ещё не открыты. Знакомые дороги и побочные занятия остаются доступны.":"Продолжение пока недоступно. Проверь условия текущей главы."}</p>}
     {c.blocked&&<p className="campaign171-condition">{c.blocked}</p>}
     {c.goal&&away&&<p className="campaign171-condition">Текущий поход сохранён. Основная история продолжится, когда вернёшься к её маршруту.</p>}
     {c.goal&&follow&&!away&&<GameButton className="chron097-action" data-goal-chronicle141={c.goal.id} onClick={follow}>К цели</GameButton>}
   </section>
   <section className="campaign207-previous"><h4>Что уже произошло</h4>
     {c.steps.length>0?<p>{c.steps.slice(-2).map(step=>step.summary??step.title).join(" ")}</p>:<p>{c.recap}</p>}
     {c.steps.length>0&&c.recap&&<details className="campaign179ux-notes"><summary>Вспомнить весь путь</summary><p className="campaign171-recap">{c.recap}</p></details>}
   </section>
   {!!c.steps.length&&<details className="campaign179ux-notes"><summary>Пройденные этапы · {c.steps.length}</summary><ol className="campaign171-steps">{c.steps.map(step=><li key={step.id}><span aria-hidden="true">✓</span><strong>{step.title}</strong>{step.summary&&<p>{step.summary}</p>}</li>)}</ol></details>}
   {!!c.clues.length&&<details className="campaign179ux-notes"><summary>Собранные улики · {c.clues.length}</summary><dl>{c.clues.map((a,i)=><div key={a.title+":"+i}><dt>{a.title}<EvidenceBadge175 row={a}/></dt><dd>{a.text}</dd>{a.refutedBy&&<dd className="evidence175-refutation">Опровержение: {a.refutedBy}</dd>}</div>)}</dl></details>}
   {!!c.characters.length&&<details className="campaign179ux-notes"><summary>Известные персонажи · {c.characters.length}</summary><dl>{c.characters.map(a=><div key={a.name}><dt>{a.name}</dt><dd>{a.text}</dd></div>)}</dl></details>}
   {c.relic&&<RelicRecord175 relic={c.relic}/>}
   {!!c.decisions.length&&<details className="campaign179ux-notes"><summary>Твои решения · {c.decisions.length}</summary><dl>{c.decisions.map((a,i)=><div key={a.title+":"+i}><dt>{a.title}</dt><dd>{a.text}</dd></div>)}</dl></details>}
 </article>;
}
