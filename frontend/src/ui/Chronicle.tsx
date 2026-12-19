import {lazy,Suspense,useEffect,useRef,useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {Goods,readable} from "./Artwork";
import type {TraitCode} from "../types/game";
import {MireClueIcon} from "./MireArt";
import "../styles/chronicle.css";
import {takeBestiaryLink} from "./bestiary084Link";
const Bestiary084=lazy(()=>import("./Bestiary084"));

const paths={
  story:"M3 19V5c4-2 7-1 9 2 2-3 5-4 9-2v14c-4-1-7-1-9 2-2-3-5-3-9-2Zm9-12v14M6 9c2-.2 3 .3 4 1M14 10c1-.7 2-1.2 4-1",
  road:"M2 19 8 8l3 5 4-9 7 15M4 22c1-3 4-4 7-4s4-2 3-4",
  watch:"M12 2 4 6v6c0 4 3 7 8 10 5-3 8-6 8-10V6Zm0 4v11m-4-6h8",
  craft:"M3 18c5 0 5 3 8 3h7a3 3 0 0 0 0-6h-6L3 5Z M6 16l2-2m0 4 2-2M14 9l4-5 2 2-4 5",
  spark:"m12 2 2 7 7 3-7 2-2 8-2-8-7-2 7-3Z M19 2v4m-2-2h4",
};
function Sigil({kind}:{kind:keyof typeof paths}){
 return <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d={paths[kind]}/></svg>;
}

const traits:ReadonlyArray<[TraitCode,string,keyof typeof paths]>=[
 ["DARING","Лихой","road"],["FOLKSY","Свой в доску","story"],["CAUTIOUS","Осторожный","watch"],["SEER","Ведун","spark"]
];

function eventParts(raw:string, shared=false){
 const text=readable(raw).trim();
 const watch=/^(?:Дозор|Ночь)(?:\s|$)/i.test(text);
 const road=/(?:Маршрут пройден|Возвращение\.)/i.test(text);
 const delimiter=text.search(/ · |\.\s/u);
 const title=delimiter>0&&delimiter<=64?text.slice(0,delimiter):text;
 return {text,title,kind:(watch?"watch":road?"road":shared?"story":"spark") as keyof typeof paths};
}

function gameDate(ts:string){
 if(/^\d{1,4}\/\d{1,2}$/.test(ts)){
   const [day,hour]=ts.split("/");return `Ночь ${day} · ${hour.padStart(2,"0")}:00`;
 }
 if(!/^\d{10}$|^\d{4}-\d{2}-\d{2}T/.test(ts))return "";
 const d=/^\d{10}$/.test(ts)?new Date(Number(ts)*1000):new Date(ts);
 return Number.isNaN(d.getTime())?"":new Intl.DateTimeFormat("ru-RU",{day:"numeric",month:"short",timeZone:"Europe/Moscow"}).format(d);
}

type Entry={text:string;ts?:string;clueId?:string};
function Timeline({entries,shared=false}:{entries:Entry[];shared?:boolean}){
 if(!entries.length)return <p className="chronicle-empty">Первая страница ещё чиста.</p>;
 return <ol className="chronicle-timeline">{entries.map((entry,i)=>{
   const {text,title,kind}=eventParts(entry.text,shared);
   const date=entry.ts?gameDate(entry.ts):"";
   const reveal=title!==text||text.length>62;
   return <li key={i}>
    <span className="chronicle-mark" data-kind={kind}>{entry.clueId?<MireClueIcon id={entry.clueId}/>:<Sigil kind={kind}/>}</span>
    {reveal?<details className="chronicle-entry">
      <summary><span><strong>{title}</strong>{date&&<small>{date}</small>}</span><i aria-hidden="true"/></summary>
      <p>{text}</p>
    </details>:<div className="chronicle-entry chronicle-short"><strong>{text}</strong>{date&&<small>{date}</small>}</div>}
   </li>;
 })}</ol>;
}

export function HutChronicle({lines}:{lines:string[]}){
 const latest=lines[0]?eventParts(lines[0],true).title:"Пока записей нет";
 return <details className="chronicle-hut">
  <summary>
   <img src="/assets/041/book.webp" alt=""/>
   <span><strong>Летопись избы</strong><small>{latest}</small></span>
   <span className="chronicle-count" aria-label={`Записей: ${lines.length}`}>{lines.length}<i aria-hidden="true"/></span>
  </summary>
  <div className="chronicle-hut-pages"><Timeline shared entries={lines.map(text=>({text}))}/></div>
 </details>;
}

const chapters=[["Записи","story"],["Характер","spark"],["Чертежи","craft"],["Бестиарий","watch"]] as const;
export function ChronicleBookModal(){
 const token=useGameStore(s=>s.token);
 const snapshot=useGameStore(s=>s.snapshot);
 const book=useGameStore(s=>s.craftingBook);
 const setActiveModal=useGameStore(s=>s.setActiveModal);
 const [chapter,setChapter]=useState(0);
 const [enemy,chooseEnemy]=useState<string|null>();
 useEffect(()=>{const linked=takeBestiaryLink();if(linked!==undefined){chooseEnemy(linked);setChapter(3);}},[]);
 const ref=useRef<HTMLDialogElement>(null);
 const page=useRef<HTMLElement>(null);
 useEffect(()=>{
   const el=ref.current;
   if(el&&!el.open)el.showModal();
   return ()=>{if(el?.open)el.close()};
 },[!!snapshot]);
 useEffect(()=>{if(page.current)page.current.scrollTop=0;},[chapter]);
 if(!snapshot)return null;
 const {me}=snapshot;
 const recipes=book?.unlocked_recipes??[];
 const entries=me.biography_log.slice(-40).reverse();
 const close=()=>setActiveModal("NONE");
 const count=entries.length;
 const entryNoun=count%10===1&&count%100!==11?"запись":count%10>=2&&count%10<=4&&!(count%100>=12&&count%100<=14)?"записи":"записей";
 return <dialog ref={ref} className="chronicle-book" data-full-bestiary={chapter===3} aria-label={chapter===3?"Бестиарий":"Летопись"} onCancel={e=>{e.preventDefault();close()}}
   onClick={e=>{if(e.target===e.currentTarget)close()}}>
  {chapter===3?<Suspense fallback={<div className="b085-opening" role="status"><p>Открываем книгу…</p><button type="button" className="wax-close" aria-label="Закрыть" onClick={close}>✕</button></div>}>
   {token&&<Bestiary084 token={token} viewer={me.id} requested={enemy} back={()=>{chooseEnemy(undefined);setChapter(0);}} close={close}/>}
  </Suspense>:<article className="chronicle-binding">
   <header className="chronicle-cover">
    <img src="/assets/041/book.webp" alt=""/>
    <div><small>Память героя</small><h2>Летопись</h2><p>{count} {entryNoun}</p></div>
    <button type="button" className="wax-close" aria-label="Закрыть" autoFocus onClick={close}>✕</button>
   </header>
   <nav className="chronicle-tabs b084-tabs" style={{gridTemplateColumns:"repeat(4,minmax(0,1fr))"}} aria-label="Разделы летописи">
    {chapters.map(([name,icon],i)=><button key={name} type="button" aria-pressed={i===chapter}
      onClick={()=>setChapter(i)}><Sigil kind={icon}/>{name}</button>)}
   </nav>
   <section ref={page} className="chronicle-pages" aria-label={chapters[chapter][0]}>
   {chapter===0?<><Timeline entries={entries}/><div data-travel-notes-093/></>:chapter===1?<dl className="chronicle-traits">
      {traits.map(([code,label,icon])=><div key={code}><dt><Sigil kind={icon}/>{label}</dt><dd>{me.traits?.[code]??0}</dd></div>)}
    </dl>:recipes.length?<ul className="chronicle-recipes">{recipes.map(r=><li key={r.recipe_code}><Goods code={r.recipe_code} name={r.name}/></li>)}</ul>:
      <p className="chronicle-empty">Разгаданных чертежей пока нет.</p>}
   </section>
  </article>}
 </dialog>;
}
