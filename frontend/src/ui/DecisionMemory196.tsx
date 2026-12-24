import {useEffect,useMemo,useState} from "react";
import {request} from "../api/client";
import {GameButton,GameMedallion} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {readable} from "./Artwork";
import "./decisionMemory196.css";

type Effect={label:string;text:string};
type Observation={id:string;result:string;repeat_count:number;effects:Effect[];first_seen?:string|number;last_seen?:string|number};
type Choice={
 location_id:string;location_label:string;story_id:string;story_label:string;
 stage_id:string;stage_label:string;decision_id:string;decision_label:string;
 observed:Observation[];
};
type MemoryPage={items:Choice[];next_cursor:number|null};

function seenTime(value?:string|number){
 if(value===undefined||value===null)return null;
 const n=typeof value==="number"||/^\d{10,13}$/.test(value);
 const date=n?new Date(Number(value)*(Number(value)<1e11?1000:1)):new Date(value);
 return Number.isNaN(date.valueOf())?null:date;
}
function dateLabel(date:Date){
 return date.toLocaleString("ru-RU",{day:"numeric",month:"short",year:"numeric",hour:"2-digit",minute:"2-digit",timeZone:"Europe/Moscow"});
}
const sortDate=(value?:string|number)=>seenTime(value)?.valueOf()??0;
const ordered=(a:Observation,b:Observation)=>sortDate(a.first_seen)-sortDate(b.first_seen);
function groupChoices(rows:Choice[]){
 const locations=new Map<string,{name:string;stories:Map<string,{name:string;rows:Choice[]}>}>();
 for(const row of rows){
   if(!row.observed?.length)continue;
   if(!locations.has(row.location_id))locations.set(row.location_id,{name:row.location_label,stories:new Map()});
   const location=locations.get(row.location_id)!;
   if(!location.stories.has(row.story_id))location.stories.set(row.story_id,{name:row.story_label,rows:[]});
   location.stories.get(row.story_id)!.rows.push(row);
 }
 const first=(row:Choice)=>Math.min(...row.observed.map(o=>sortDate(o.first_seen)));
 return [...locations].map(([id,location])=>({id,name:location.name,stories:[...location.stories].map(([storyId,story])=>({
    id:storyId,name:story.name,rows:[...story.rows].sort((a,b)=>first(a)-first(b))
 }))}));
}
function MemoryObservation({row}:{row:Observation}){
 const date=seenTime(row.first_seen),last=seenTime(row.last_seen);
 return <article className="memory196-observation" data-memory196-outcome={row.id}>
   <small className="memory196-date">
    {date&&<time dateTime={date.toISOString()}>{dateLabel(date)}</time>}
    {row.repeat_count>0&&<b data-memory196-repeat>Записей: {row.repeat_count}</b>}
   </small>
   <p>{readable(row.result)}</p>
   {!!row.effects?.length&&<dl className="memory196-effects">{row.effects.map((effect,i)=><div key={i}><dt>{readable(effect.label)}</dt><dd>{readable(effect.text)}</dd></div>)}</dl>}
   {last&&date&&last.valueOf()!==date.valueOf()&&row.repeat_count>1&&<small>Последний раз <time dateTime={last.toISOString()}>{dateLabel(last)}</time></small>}
 </article>;
}
const limit=20;
export function DecisionMemory196({token,story,back,all}:{token:string;story?:string;back:()=>void;all?:()=>void}){
 // Only mounted within the personal book's selected page. No fetch during boot or journey.
 const [cursors,setCursors]=useState<(number|null)[]>([null]),[index,setIndex]=useState(0);
 const [data,setData]=useState<MemoryPage>(),[error,setError]=useState(false),[retry,reload]=useState(0);
 const cursor=cursors[index];
 useEffect(()=>{
   setData(undefined);setError(false);
   const abort=new AbortController(),params=new URLSearchParams({limit:String(limit)});
   if(cursor!==null)params.set("before",String(cursor));
   if(story)params.set("story",story);
   void request<MemoryPage>("/chronicle158/memory?"+params.toString(),token,undefined,abort.signal)
     .then(result=>{if(!abort.signal.aborted)setData(result);})
     .catch(()=>{if(!abort.signal.aborted)setError(true);});
   return ()=>abort.abort();
 },[token,story,cursor,retry]);
 const groups=useMemo(()=>groupChoices(data?.items??[]),[data]);
 const jump=(page:number)=>{
   if(page<0||page===index)return;
   if(page>index){
     if(data?.next_cursor===null||data?.next_cursor===undefined)return;
     // Keep cursor history, not every visited result page.
     setCursors(old=>[...old.slice(0,index+1),data.next_cursor]);
   }
   setData(undefined);setIndex(page);
 };
 return <section className="memory196-book" data-memory196-page aria-label="Память решений">
   <nav className="memory196-heading">
      <GameMedallion aria-label="Назад к записям" icon={<TravelIcon name="back"/>} onClick={back}/>
      <h3 className="chron097-section-title">Память решений</h3>
      {story&&all&&<GameButton onClick={all}>Все записи</GameButton>}
   </nav>
   {!data&&!error?<p role="status">Листаем путевые записи…</p>:
    error?<div role="status"><p>Страница не открылась. Попробуй ещё раз.</p><GameButton onClick={()=>reload(v=>v+1)}>Открыть снова</GameButton></div>:
    <>
      {!groups.length?<p className="chronicle-empty">На этой странице пока нет записанных решений.</p>:groups.map(location=><section className="memory196-location" key={location.id}>
       <h4>{readable(location.name)}</h4>
       {location.stories.map(s=><section key={s.id} className="memory196-story" data-memory196-story={s.id}>
         <h5><img src="/assets/041/book.webp" loading="lazy" decoding="async" width={28} height={28} alt=""/>{readable(s.name)}</h5>
         <ol className="memory196-choices">{s.rows.map(row=><li key={row.stage_id+"\0"+row.decision_id} data-memory196-choice={row.decision_id}>
           <small className="memory196-stage">{readable(row.stage_label)}</small>
           <strong>{readable(row.decision_label)}</strong>
           {[...row.observed].sort(ordered).map(o=><MemoryObservation key={o.id} row={o}/>)}
         </li>)}</ol>
       </section>)}
      </section>)}
      <p className="memory196-unknown"><strong aria-label="Неизведанное">???</strong> О том, чего ещё не произошло, книга молчит.</p>
      {(index>0||data?.next_cursor!=null)&&<nav className="chron097-pager" aria-label="Страницы памяти решений">
       <GameMedallion aria-label="Предыдущая страница памяти" disabled={index===0} icon={<TravelIcon name="back"/>} onClick={()=>jump(index-1)}/>
       <span aria-live="polite">{index+1}</span>
       <GameMedallion aria-label="Следующая страница памяти" disabled={data?.next_cursor==null} icon={<TravelIcon name="road"/>} onClick={()=>jump(index+1)}/>
      </nav>}
    </>}
 </section>;
}
