import {useEffect,useRef,useState,type PointerEvent} from "react";
import {request} from "../api/client";
import {Goods} from "./Artwork";
import "./bestiary084.css";

type Entry={id:string;known:boolean;title?:string;lore?:string;guide?:string|readonly string[];encountered?:boolean;victory?:boolean;trophy?:{code:string;name:string;owned:boolean}};
type State={pending:boolean;error:boolean;entries:Entry[]};
const initial:State={pending:true,error:false,entries:[]};
const scrollPrefix="shron084.bestiary.page:";
const getPage=(key:string)=>{try{return localStorage.getItem(key);}catch{return null;}};
const savePage=(key:string,value:string)=>{try{localStorage.setItem(key,value);}catch{}};
const privateArt=import.meta.env.VITE_BESTIARY084_PRIVATE_ART==="1";

function Shape(){
 return <svg className="b084-shape" aria-hidden="true" viewBox="0 0 160 148">
  <path d="M75 132l-46-3 7-30 9-16-3-18 17-11 5-23 11 8 6-14 8 12 13-9 5 24 11 10-1 16 11 14 9 23-26 8-24-3-10 6z" fill="#231c16"/>
  <path d="M21 136h118" stroke="#674a32" strokeWidth="2"/>
 </svg>;
}
function Picture({entry}:{entry:Entry}){
 const can=privateArt&&entry.known&&/^[a-z0-9_]{1,60}$/.test(entry.id);
 const [failed,fail]=useState(false);
 if(!can||failed)return <Shape/>;
 return <img className="b084-portrait" src={"/assets/bestiary084-private/"+entry.id+".webp"} alt="" onError={()=>fail(true)}/>;
}

export default function Bestiary084({token,viewer,requested}:{token:string;viewer:string;requested?:string|null}){
 const [state,set]=useState(initial),[attempt,retry]=useState(0),[index,setIndex]=useState(0);
 const start=useRef<{x:number;y:number}>();
 const leaf=useRef<HTMLElement>(null);
 const key=scrollPrefix+viewer;
 useEffect(()=>{
  const signal=new AbortController();
  set(initial);
  void request<{entries:Entry[]}>("/v084/bestiary",token,undefined,signal.signal).then(result=>{
   if(signal.signal.aborted)return;
   const entries=Array.isArray(result.entries)?result.entries:[];
   const preferred=requested??getPage(key);
   const target=preferred?entries.findIndex(e=>e.id===preferred):-1;
   setIndex(Math.max(0,target));set({pending:false,error:false,entries});
  }).catch(()=>{if(!signal.signal.aborted)set({pending:false,error:true,entries:[]});});
  return()=>signal.abort();
 },[token,key,attempt,requested]);
 useEffect(()=>{const e=state.entries[index];if(e){savePage(key,e.id);leaf.current?.scrollTo(0,0);}},[index,state.entries,key]);
 const page=state.entries[index];
 const turn=(i:number)=>{if(!state.entries.length)return;setIndex(Math.max(0,Math.min(state.entries.length-1,i)));};
 const swipeStart=(e:PointerEvent<HTMLElement>)=>{if(e.pointerType==="touch")start.current={x:e.clientX,y:e.clientY};};
 const swipeEnd=(e:PointerEvent<HTMLElement>)=>{
  const p=start.current;start.current=undefined;if(!p)return;
  const dx=e.clientX-p.x,dy=e.clientY-p.y;
  if(Math.abs(dx)>=45&&Math.abs(dx)>Math.abs(dy)*1.25)turn(index+(dx<0?1:-1));
 };
 return <div className="b084-book" aria-label="Бестиарий">
  <header className="b084-cover"><img src="/assets/041/book.webp" alt=""/><div><h3>Бестиарий</h3><small>Полевые записи о встреченных обитателях</small></div></header>
  {state.pending?<p role="status" className="b084-folio">Открываем книгу…</p>:
   state.error?<div className="b084-folio"><p>Не удалось открыть книгу.</p><button type="button" onClick={()=>retry(x=>x+1)}>Попробовать ещё раз</button></div>:
   !page?<p className="b084-folio">Пока нет записей.</p>:<>
   <nav className="b084-bookmarks" aria-label="Закладки">{state.entries.map((e,i)=><button type="button" key={e.id} aria-current={i===index?"page":undefined}
    aria-label={e.known?(e.title||"Запись "+(i+1)):"Закрытая страница "+(i+1)} data-known={e.known} onClick={()=>turn(i)}>{e.victory?"◆":e.known?"✧":"·"} {i+1}</button>)}</nav>
   <article ref={leaf} className="b084-folio b084-entry" data-known={page.known} aria-live="polite"
    onPointerDown={swipeStart} onPointerUp={swipeEnd} onPointerCancel={()=>{start.current=undefined;}}>
    <div key={page.id} className="b084-leaf">
     <div className="b084-seal" data-victory={!!page.victory}>{page.victory?"Победа":page.encountered?"Встречен":page.known?"Открыт":"Запечатано"}</div>
     <Picture key={page.id} entry={page}/>
     <h4>{page.known?(page.title||"Обитатель"):"Неизвестный обитатель"}</h4>
     {page.known?<>{page.lore&&<p>{page.lore}</p>}{page.guide&&<p className="b084-guide">{typeof page.guide==="string"?page.guide:page.guide.join(" · ")}</p>}
      {page.trophy&&<div className="b084-trophy" data-owned={page.trophy.owned}><span>Трофей · {page.trophy.owned?"получен":"не получен"}</span><Goods code={page.trophy.code} name={page.trophy.name}/></div>}</>:
      <p>Лист пока пуст. Запись появится после знакомства с обитателем.</p>}
    </div>
   </article>
   <nav className="b084-pages" aria-label="Перелистнуть страницу">
    <button type="button" aria-label="Предыдущая страница" onClick={()=>turn(index-1)} disabled={index===0}>‹</button>
    <output>{index+1} / {state.entries.length}</output>
    <button type="button" aria-label="Следующая страница" onClick={()=>turn(index+1)} disabled={index===state.entries.length-1}>›</button>
   </nav>
   </>}
 </div>;
}
