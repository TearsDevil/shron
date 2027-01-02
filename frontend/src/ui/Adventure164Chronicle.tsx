import {useState} from "react";
import {GameMedallion} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {storyMotif243} from "./itemArt243";
import {contentAsset147} from "../art/contentAssets147";
import {readable} from "./Artwork";
import "./adventure164.css";

export type Adventure164Record={
 id:string;title:string;description:string;firstSeenAt?:string|number;lastSeenAt?:string|number;
 decisions:{stage:string;choice:string;result:string}[];
 ending?:{id:string;title:string;text:string}|null;endings?:{id:string;title:string;text:string}[];
 returnPossible227?:boolean;attempts227?:{ending:string;decisions:{stage:string;choice:string;result:string}[]}[];
 motifs233?:{src:string;label:string}[];
 openedEndings:number;resume?:{place:string;stage:string}|null;
};
function Motifs233({motifs}:{motifs:NonNullable<Adventure164Record["motifs233"]>}){
 return <div className="chron233-motifs" aria-label="Иллюстрации летописи">{motifs.filter(m=>/^\/assets\/road233\/motif_[a-z]+\.webp$/.test(m.src)||storyMotif243(m.src)).map(m=><figure key={m.src}><img src={contentAsset147(m.src)} alt="" decoding="async" loading="lazy"/><figcaption>{m.label}</figcaption></figure>)}</div>;
}
function seenDate(value?:string|number){
 if(value===undefined||value===null||value==="")return undefined;
 const numeric=typeof value==="number"||/^\d{10,13}$/.test(value);
 const date=numeric?new Date(Number(value)*(Number(value)<1e11?1000:1)):new Date(value);
 return Number.isNaN(date.valueOf())?undefined:{iso:date.toISOString(),text:new Intl.DateTimeFormat("ru-RU",{day:"numeric",month:"long",year:"numeric",timeZone:"Europe/Moscow"}).format(date)};
}

export function Adventure164Chronicle({records,finished=false}:{records:Adventure164Record[];finished?:boolean}){
 const [page,setPage]=useState(0);
 const [open,setOpen]=useState<Record<string,boolean>>({});
 const known=(finished?records.filter(row=>row.openedEndings>0):records);
 const size=4,maxPage=Math.max(0,Math.ceil(known.length/size)-1),index=Math.min(page,maxPage);
 if(!known.length)return null;
 return <section className="chron164-collection" data-adventure164-chronicle aria-label="Летопись приключений">
  <h3 className="chron097-section-title">Цена пути · {finished?"Завершённые приключения":"Открытые приключения"}</h3>
  {known.slice(index*size,(index+1)*size).map(row=>{
   const date=seenDate(row.firstSeenAt);
   return <details className="chron164-entry" key={row.id} data-adventure164-record={row.id} onToggle={e=>{const opened=e.currentTarget.open;setOpen(o=>o[row.id]===opened?o:{...o,[row.id]:opened})}}>
    <summary><span><strong>{readable(row.title)}</strong><small>{date&&<>Встречено <time dateTime={date.iso}>{date.text}</time> · </>}{row.resume?"Есть продолжение":row.returnPossible227?"След ещё может встретиться":row.ending?"Есть развязка":"История продолжается"}</small>{row.resume&&<small className="chron702a-resume"><b>Где продолжить:</b> {row.resume.place} · {row.resume.stage}</small>}</span>
      </summary>
    <p>{readable(row.description)}</p>
    {open[row.id]&&!!row.motifs233?.length&&<Motifs233 motifs={row.motifs233}/>}
    {row.ending&&<div className="chron164-end"><h4>Последняя развязка · {readable(row.ending.title)}</h4><p>{readable(row.ending.text)}</p></div>}
    {!!row.endings?.some(ending=>ending.id!==row.ending?.id)&&<details className="chron164-endings"><summary><span><strong>Другие открытые развязки</strong></span></summary>{row.endings.filter(ending=>ending.id!==row.ending?.id).map(ending=><div key={ending.id} className="chron164-end"><h4>{readable(ending.title)}</h4><p>{readable(ending.text)}</p></div>)}</details>}
    {!!row.attempts227?.length&&<details className="chron164-endings"><summary>Предыдущие встречи</summary>{row.attempts227.map((attempt,i)=><div key={i}><h4>Встреча {i+1}</h4>{attempt.decisions.map((d,j)=><p key={j}><b>{readable(d.choice)}</b><br/>{readable(d.result)}</p>)}</div>)}</details>}
    {!!row.decisions?.length&&<><h4>Ключевые решения</h4><ol className="chron164-decisions">{row.decisions.map((decision,i)=><li key={i}>
      <details><summary><span><small>{readable(decision.stage)}</small><strong>{readable(decision.choice)}</strong></span></summary><p>{readable(decision.result)}</p></details>
    </li>)}</ol></>}

   </details>;
  })}
  {!!maxPage&&<nav className="chron097-pager" aria-label="Страницы приключений"><GameMedallion aria-label="Предыдущая страница приключений" disabled={index===0} icon={<TravelIcon name="back"/>} onClick={()=>{setOpen({});setPage(index-1)}}/><span aria-live="polite">{index+1} / {maxPage+1}</span><GameMedallion aria-label="Следующая страница приключений" disabled={index===maxPage} icon={<TravelIcon name="road"/>} onClick={()=>{setOpen({});setPage(index+1)}}/></nav>}
 </section>;
}
