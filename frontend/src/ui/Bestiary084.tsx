import {HuntTrophyMark,type TrophyProgress} from "./HuntTrophy088";
import bog_wraith from "../combat061/art/e3/bog_wraith-idle.webp";
import mavka from "../combat061/art/e3/mavka-idle.webp";
import pilot_leech from "../combat061/art/e3/pilot_leech-idle.webp";
import pilot_marsh_hunter from "../combat061/art/e3/pilot_marsh_hunter-idle.webp";
import story_gatekeeper from "../mire063/art/gatekeeper-portrait.webp";
import slope_wolf from "../ridge067/art/ridge_foe_wolf.webp";
import bell_raven from "../ridge067/art/ridge_foe_raven.webp";
import boundary_guard from "../ridge067/art/ridge_foe_stone_guard.webp";
import frost_wanderer from "../ridge067/art/ridge_foe_frost_wanderer.webp";
import lost_watchman from "../ridge067/art/ridge_foe_lost_sentinel.webp";
import deaf_bellringer from "../ridge067/art/ridge_boss_portrait.webp";
import {useEffect,useRef,useState,type PointerEvent} from "react";
import {request} from "../api/client";
import {Goods} from "./Artwork";
import {GameButton,GameMedallion} from "./GameUi096";
import "./bestiary084.css";
import "./bestiary101.css";
import "./bestiary702.css";
import {Plate681} from "./gameKit681/GameKit681";
import ridgeLandscape from "../ridge067/art/ridge_terrain_main.webp";

type Hunt={encounters:number;wins:number;milestone:number|null;nextMilestone:number|null;milestones:number[];notes?:{at:number;kind:string;text:string}[]};
type Entry={hunt?:Hunt;huntTrophy?:TrophyProgress;id:string;known:boolean;title?:string;lore?:string;guide?:string|readonly string[];encountered?:boolean;victory?:boolean;encounters?:number;wins?:number;studied?:boolean;trophy?:{code:string;name:string;owned:boolean}};
type State={pending:boolean;error:boolean;entries:Entry[]};
const initial:State={pending:true,error:false,entries:[]};
const scrollPrefix="shron084.bestiary.page:";
const getPage=(key:string)=>{try{return localStorage.getItem(key);}catch{return null;}};
const savePage=(key:string,value:string)=>{try{localStorage.setItem(key,value);}catch{}};
const privateArt=import.meta.env.VITE_SHRON_BESTIARY084_ART==="1";
const root="/assets/bestiary084-private/";
// Book UI already shipped in the public SHR-086 release. Keep the existing
// gated portrait variant selection separate from local book artwork.
const publicBookArt=new Set(["01_bestiary_book_closed","02_bestiary_book_open","04_bestiary_enemy_frame",
 "05_bestiary_unknown_silhouette","06_bestiary_studied_wax_seal","08_bestiary_page_next_button","09_bestiary_page_prev_button"]);
// This specific portrait is already public under the SHR-086 release manifest.
const shishiga=root+"encounter_shishiga.webp";
const fallbackPortraits:Record<string,string>={shishiga,bog_wraith,mavka,pilot_leech,pilot_marsh_hunter,story_gatekeeper,slope_wolf,bell_raven,boundary_guard,frost_wanderer,lost_watchman,deaf_bellringer};
const portraits:Record<string,string>={
 shishiga:"encounter_shishiga",bog_wraith:"encounter_bolotnik",mavka:"encounter_mavka",
 slope_wolf:"encounter_ridge_foe_wolf",bell_raven:"encounter_ridge_foe_raven",boundary_guard:"encounter_ridge_foe_stone_guard",
 pilot_leech:"encounter_pilot_leech",pilot_marsh_hunter:"encounter_pilot_marsh_hunter",
 frost_wanderer:"encounter_frost_wanderer",lost_watchman:"encounter_lost_watchman",
};

// Canonical recorded encounter locations, not predictions about future encounters.
const habitats:Readonly<Record<string,string>>={
 shishiga:"Заросшая опушка",
 bog_wraith:"Гнилая Топь",mavka:"Гнилая Топь",pilot_leech:"Гнилая Топь",pilot_marsh_hunter:"Гнилая Топь",
 story_gatekeeper:"Переправа в Гнилой Топи",
 slope_wolf:"Сухой Кряж",bell_raven:"Сухой Кряж",boundary_guard:"Сухой Кряж",
 frost_wanderer:"Сухой Кряж",lost_watchman:"Сухой Кряж",deaf_bellringer:"Колокольня на Сухом Кряже",
};

function DetailArt({asset,fallback,className}:{asset:string;fallback?:string;className?:string}){
 const [failed,fail]=useState(false);
 const url=(privateArt||publicBookArt.has(asset))&&!failed?root+asset+".webp":fallback;
 return url?<img className={className} src={url} alt="" decoding="async" onError={()=>fail(true)}/>:null;
}

function Shape(){
 return <svg className="b084-shape" aria-hidden="true" viewBox="0 0 160 148">
  <path d="M75 132l-46-3 7-30 9-16-3-18 17-11 5-23 11 8 6-14 8 12 13-9 5 24 11 10-1 16 11 14 9 23-26 8-24-3-10 6z" fill="#231c16"/>
  <path d="M21 136h118" stroke="#674a32" strokeWidth="2"/>
 </svg>;
}
function Picture({entry}:{entry:Entry}){
 const portrait=entry.known&&Object.hasOwn(portraits,entry.id)?portraits[entry.id]:null;
 const decorated=privateArt&&portrait?root+portrait+".webp":null;
 const [failed,fail]=useState(false),[fallbackFailed,failFallback]=useState(false);
 if(!entry.known) return <Shape/>;
 const fallback=Object.hasOwn(fallbackPortraits,entry.id)?fallbackPortraits[entry.id]:null;
 if(!decorated||failed)return fallback&&!fallbackFailed&&!(failed&&fallback===decorated)?
   <div className="b084-portrait-frame"><DetailArt asset="04_bestiary_enemy_frame" className="b084-border-art"/><img className="b084-portrait" alt="" src={fallback} decoding="async" onError={()=>failFallback(true)}/></div>:<Shape/>;
 return <div className="b084-portrait-frame"><DetailArt asset="04_bestiary_enemy_frame" className="b084-border-art"/><img className="b084-portrait" src={decorated} alt="" decoding="async" onError={()=>fail(true)}/></div>;
}

function Thumbnail({entry}:{entry:Entry}){
 const [failed,fail]=useState(false);
 const src=!failed&&entry.known&&Object.hasOwn(fallbackPortraits,entry.id)?fallbackPortraits[entry.id]:null;
 return src?<img src={src} alt="" loading="lazy" decoding="async" onError={()=>fail(true)}/>:<Shape/>;
}

const huntStages:Record<number,string>={
 1:"Знакомство",3:"Повадки",5:"Тактика",10:"Редкая добыча",25:"Мастер охоты",
};
const normalizeNote=(text:string)=>text.trim().replace(/\s+/gu," ").replace(/[.!?…]+$/u,"").toLocaleLowerCase("ru");
function HuntProgress({hunt,guide,lore,foundTrophy}:{hunt:Hunt;guide?:Entry["guide"];lore?:string;foundTrophy:boolean}){
 const passed=hunt.milestone??0;
 const next=hunt.nextMilestone;
 const chapterNotes=new Set([lore??"",...(typeof guide==="string"?[guide]:guide??[])].map(normalizeNote));
 const seen=new Set<string>();
 const notes=(hunt.notes??[]).filter(note=>{
  const normalized=normalizeNote(note.text);
  if(!normalized||note.at>passed||(!foundTrophy&&note.kind==="loot")||chapterNotes.has(normalized)||seen.has(normalized))return false;
  seen.add(normalized);return true;
 });
 const nextText=next===null?"Все рубежи достигнуты":`${hunt.wins} / ${next} до следующего рубежа`;
 return <section className="b087-hunt" aria-label="Прогресс охоты">
  <h5>Охота</h5>
  <dl className="b087-counts"><div><dt>Встречи</dt><dd>{hunt.encounters}</dd></div><div><dt>Победы</dt><dd>{hunt.wins}</dd></div></dl>
  <p>{nextText}</p>
  <ul className="b087-rungs" aria-label="Рубежи побед">{hunt.milestones.map(n=>{
   const done=n<=passed,active=n===next;
   return <li key={n} data-reached={done} data-next={active} aria-current={active?"step":undefined}>
    <strong>{n}{done?" ✓":""}</strong><span>{huntStages[n]??"Рубеж"}</span><span className="b087-sr">{done?"достигнуто":active?"следующий рубеж":"впереди"}</span>
   </li>;
  })}</ul>
  {!!notes.length&&<div className="b087-notes"><h6>Записи об охоте</h6>
   {notes.map(note=><p key={note.at+":"+note.kind}><strong>{huntStages[note.at]??"Наблюдение"}</strong>{note.text}</p>)}
  </div>}
 </section>;
}

export default function Bestiary084({token,viewer,requested,back,close}:{token:string;viewer:string;requested?:string|null;back:()=>void;close:()=>void}){
 const [state,set]=useState(initial),[attempt,retry]=useState(0),[index,setIndex]=useState(0);
 const start=useRef<{x:number;y:number}>();
 const activeList=useRef<HTMLElement>(null),returnButton=useRef<HTMLButtonElement>(null);
 const direction=useRef<"next"|"previous">("next");
 useEffect(()=>returnButton.current?.focus({preventScroll:true}),[]);
 const leaf=useRef<HTMLElement>(null);
 const key=scrollPrefix+viewer;
 useEffect(()=>{
  const signal=new AbortController();
  set(initial);
  void request<{entries:Entry[]}>("/v084/bestiary",token,undefined,signal.signal).then(result=>{
   if(signal.signal.aborted)return;
   const entries=Array.isArray(result.entries)?result.entries:[];
   const preferred=requested??getPage(key);
   const target=preferred?.startsWith("page:")?Math.min(entries.length-1,Number(preferred.slice(5))||0):preferred?entries.findIndex(e=>e.id===preferred):-1;
   setIndex(Math.max(0,target));set({pending:false,error:false,entries});
  }).catch(()=>{if(!signal.signal.aborted)set({pending:false,error:true,entries:[]});});
  return()=>signal.abort();
 },[token,key,attempt,requested]);
 useEffect(()=>{const e=state.entries[index];if(e){savePage(key,"page:"+index);leaf.current?.scrollTo(0,0);}
  const rail=activeList.current,selected=rail?.querySelector<HTMLButtonElement>("[aria-current=page]");
  if(rail&&selected){const box=rail.getBoundingClientRect(),tab=selected.getBoundingClientRect();if(tab.left<box.left)rail.scrollLeft-=box.left-tab.left;if(tab.right>box.right)rail.scrollLeft+=tab.right-box.right;}
 },[index,state.entries,key]);
 const page=state.entries[index];
 const known=page?.known===true;
 const habitat=known&&Object.hasOwn(habitats,page.id)?habitats[page.id]:undefined;
 const landscape=habitat?.includes("Топи")||habitat==="Гнилая Топь"?"/assets/042/bg_rotting_marsh.webp":habitat?.includes("Кряже")||habitat==="Сухой Кряж"?ridgeLandscape:habitat==="Заросшая опушка"?"/assets/042/bg_forest_camp.webp":undefined;
 const lore=known?(page.lore??page.hunt?.notes?.find(note=>note.kind==="behavior"&&note.at<=(page.hunt?.milestone??0))?.text):undefined;
 const foundHuntTrophy=known&&page.huntTrophy&&page.huntTrophy.owned>0?page.huntTrophy:undefined;
 const turn=(i:number)=>{if(!state.entries.length)return;direction.current=i<index?"previous":"next";setIndex(Math.max(0,Math.min(state.entries.length-1,i)));};
 const swipeStart=(e:PointerEvent<HTMLElement>)=>{if(e.pointerType==="touch")start.current={x:e.clientX,y:e.clientY};};
 const swipeEnd=(e:PointerEvent<HTMLElement>)=>{
  const p=start.current;start.current=undefined;if(!p)return;
  const dx=e.clientX-p.x,dy=e.clientY-p.y;
  if(Math.abs(dx)>=45&&Math.abs(dx)>Math.abs(dy)*1.25)turn(index+(dx<0?1:-1));
 };
 return <div className="b084-book b085-full b097-book b702-book" data-art101="bestiary" data-art={privateArt?"private":"public"} aria-label="Бестиарий">
  <header className="b084-cover">
   <GameMedallion ref={returnButton} className="b085-head-button" onClick={back} aria-label="Вернуться в летопись">‹</GameMedallion>
   <DetailArt key={state.pending?"cover":"open"} asset={state.pending?"01_bestiary_book_closed":"02_bestiary_book_open"} fallback="/assets/041/book.webp"/>
   <div><small>Летопись выжившего</small><h2>Бестиарий</h2></div>
   <GameMedallion className="b085-head-button" onClick={close} aria-label="Закрыть бестиарий">×</GameMedallion>
  </header>
  {state.pending?<p role="status" className="b084-folio">Открываем книгу…</p>:
   state.error?<div className="b084-folio"><p>Не удалось открыть книгу.</p><GameButton onClick={()=>retry(x=>x+1)}>Попробовать ещё раз</GameButton></div>:
   !page?<p className="b084-folio">Пока нет записей.</p>:<>
   <article ref={leaf} className="b084-folio b084-entry" data-known={page.known} aria-live="polite"
    onPointerDown={swipeStart} onPointerUp={swipeEnd} onPointerCancel={()=>{start.current=undefined;}}>
    <div key={page.id} className="b084-leaf" data-direction={direction.current}>
     <figure className="b097-plate b702-specimen" data-landscape={!!landscape} style={landscape?{backgroundImage:"linear-gradient(180deg,#101a1666,#0f151041 50%,#18140ebf),url("+landscape+")"}:undefined}>
      <div className="b084-seal" data-victory={!!page.victory}>{(page.studied)&&<DetailArt className="b084-wax-art" asset="06_bestiary_studied_wax_seal"/>}{page.studied?"Изучен":page.victory?"Побеждён":page.encountered?"Встречен":known?"Открыт":"Запечатано"}</div>
      <Picture key={page.id} entry={page}/>
      <figcaption className="b097-specimen">
       <Plate681 className="b702-name"><h4>{known?(page.title||"Обитатель"):"Неизвестный обитатель"}</h4></Plate681>
       {habitat&&<p className="b097-habitat"><span aria-hidden="true">⌖</span> <b>Места обитания:</b> {habitat}</p>}
      </figcaption>
     </figure>
     <div className="b702-record">
     {known?<><p className="b084-progress">Сюжет · Встречи: {page.encounters??0} · Победы: {page.wins??0}</p>
      {lore&&<section className="b097-annotation" aria-label="История и повадки"><h5>Наблюдения</h5><p>{lore}</p></section>}
      {page.guide&&<section className="b087-guide b097-annotation" aria-label="Открытые сведения"><h5>Особенности</h5>
       {(typeof page.guide==="string"?[page.guide]:page.guide).map((note,i)=><p className="b084-guide" key={i}>{note}</p>)}
      </section>}
      {(foundHuntTrophy||page.trophy?.owned)&&<section className="b097-annotation" aria-label="Найденные трофеи">
       <h5>Найденные трофеи</h5>
       {foundHuntTrophy&&<div className="b084-trophy" data-hunt-trophy="owned">
        <HuntTrophyMark key={foundHuntTrophy.code} code={foundHuntTrophy.code} name={foundHuntTrophy.name}/><span>×{foundHuntTrophy.owned}</span>
       </div>}
       {page.trophy?.owned&&<div className="b084-trophy" data-owned="true"><Goods code={page.trophy.code} name={page.trophy.name}/></div>}
      </section>}
      {page.hunt&&<HuntProgress hunt={page.hunt} guide={page.guide} lore={lore} foundTrophy={!!foundHuntTrophy}/>}</>:
      <p className="b097-unwritten">Лист пока пуст. Запись появится после знакомства с обитателем.</p>}
     </div>
    </div>
   </article>
   <nav ref={activeList} className="b084-bookmarks b702-specimen-rail" aria-label="Закладки">{state.entries.map((e,i)=><button type="button" key={e.id} aria-current={i===index?"page":undefined}
    aria-label={e.known?(e.title||"Запись "+(i+1)):"Закрытая страница "+(i+1)} data-known={e.known} onClick={()=>turn(i)}><Thumbnail entry={e}/><span aria-hidden="true">{e.victory?"◆":e.known?"✧":"?"} {i+1}</span></button>)}</nav>
   <nav className="b084-pages" aria-label="Перелистнуть страницу">
    <GameMedallion aria-label="Предыдущая страница" onClick={()=>turn(index-1)} disabled={index===0}><DetailArt asset="09_bestiary_page_prev_button"/>‹</GameMedallion>
    <output>{index+1} / {state.entries.length}</output>
    <GameMedallion aria-label="Следующая страница" onClick={()=>turn(index+1)} disabled={index===state.entries.length-1}><DetailArt asset="08_bestiary_page_next_button"/>›</GameMedallion>
   </nav>
   </>}
 </div>;
}
