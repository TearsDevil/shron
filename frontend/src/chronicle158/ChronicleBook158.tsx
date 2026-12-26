import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {useEffect,useId,useRef,useState} from "react";
import {request} from "../api/client";
import {Art157a} from "../art/Art157a";
import {contentAsset147} from "../art/contentAssets147";
import {residentPreset} from "../community152/presence";
import {useForeground136} from "../lifecycle/foreground136";
import {useLightCombat138} from "../combat061/combatBudget138";
import {useGameStore} from "../store/useGameStore";
import {GameButton,GameHeading,GameMedallion} from "../ui/GameUi096";
import {TrailContour095} from "../ui/TrailIcon095";
import {shippedMarks158} from "./marks";
import {miniature162,significant162} from "./entryArt162";
import "./chronicle158.css";

const kinds={
 arrival:["Новый житель","04_home"],hunt:["Первая победа на охоте","03_blade"],boss:["Победа над предводителем","18_boss_phase"],
 victory:["Совместная победа","19_battle_victory"],rescue:["Спасение товарища","03_rescue"],
 death:["Гибель","20_battle_defeat"],return:["Возвращение из Нави","22_ready"],
 rare:["Редкая находка","20_secret"],adventure:["Совместное приключение","17_partner"],
 craft:["Достижение ремесла","11_hand"],discovery:["Открытие","10_note"],
} as const;
type Kind=keyof typeof kinds;
type Section="history"|"great"|"fallen";
type Actor={id:string;name:string;gender?:"MALE"|"FEMALE";appearance?:{preset?:string};profession?:string};
type Entry={id:string;kind:Kind;subject?:string;text:string;createdAt:string;landmark:boolean;actors:Actor[]};
type Page={hutId:string;startedAt:string;headId:string|null;entries:Entry[];nextCursor:string|null};
const bookmarks=[["history","История общины"],["great","Великие события"],["fallen","Павшие и вернувшиеся"]] as const;
const available=Object.keys(kinds) as Kind[];
const dateFormat=new Intl.DateTimeFormat("ru-RU",{day:"numeric",month:"short",year:"numeric"});
function shortDate(value:string){
 const d=new Date(value);
 return Number.isNaN(d.valueOf())?"":dateFormat.format(d);
}
const compare=(a:Entry,b:Entry)=>
 decimal(a.id)&&decimal(b.id)?(BigInt(a.id)>BigInt(b.id)?-1:BigInt(a.id)<BigInt(b.id)?1:0):
 b.createdAt.localeCompare(a.createdAt)||b.id.localeCompare(a.id);
function decimal(value:string|null):value is string{return !!value&&/^\d{1,24}$/.test(value);}
function isNew(id:string,since:string|null){
 return decimal(id)&&decimal(since)&&BigInt(id)>BigInt(since);
}
function uniq(rows:Entry[]){return [...new Map(rows.map(row=>[row.id,row])).values()].sort(compare);}
function seen(key:string){try{return localStorage.getItem(key);}catch{return null;}}
function remember(key:string,id:string){try{if(!seen(key)||isNew(id,seen(key)))localStorage.setItem(key,id);}catch{/* Private storage can be disabled. */}}

function ChronicleSigil({kind,fallback,size=52}:{kind:string;fallback:React.ReactNode;size?:number}){
 const [state,setState]=useState<"waiting"|"loaded"|"failed">("waiting");
 if(state==="failed"||!shippedMarks158.includes(kind))return <>{fallback}</>;
 return <span className="chron158-sigil-frame" style={{width:size,height:size}} aria-hidden="true">
  {state!=="loaded"&&size>18&&<TrailContour095 name="note"/>}
  <img alt="" className="chron158-sigil-art" width={size} height={size} loading="lazy" decoding="async"
   style={{visibility:state==="loaded"?"visible":"hidden"}} src={contentAsset147("/assets/art158/"+kind+".webp")} onLoad={()=>setState("loaded")} onError={()=>setState("failed")}/>
 </span>;
}
function Mark({kind,size=43}:{kind:Kind;size?:number}){
 const reused=<Art157a name={kinds[kind]?.[1]??"10_note"} fallback={<TrailContour095 name="note"/>}/>;
 return <ChronicleSigil key={kind} kind={kind} fallback={reused} size={size}/>;
}
function ChronicleFilter({value,options,onChange}:{value:Kind|"";options:Kind[];onChange:(value:Kind|"")=>void}){
 const [open,setOpen]=useState(false),id=useId(),trigger=useRef<HTMLButtonElement>(null);
 const label=value?kinds[value][0]:"Все записи";
 const close=()=>{setOpen(false);trigger.current?.focus({preventScroll:true});};
 const select=(kind:Kind|"")=>{onChange(kind);close();};
 return <div className="chron158-filter" onKeyDown={e=>{
    if(e.key==="Escape"&&open){e.preventDefault();e.stopPropagation();close();}
   }} onBlur={e=>{if(e.relatedTarget instanceof Node&&!e.currentTarget.contains(e.relatedTarget))setOpen(false);}}>
  <span className="chron158-filter-label">Род событий</span>
  <GameButton ref={trigger} className="chron158-filter-trigger" data-chron158-filter-trigger
    aria-label={"Род событий: "+label} aria-expanded={open} aria-controls={open?id:undefined}
    onClick={()=>setOpen(v=>!v)} icon={<TrailContour095 name="note"/>}>
   <span className="chron158-filter-choice">{label}</span>
   <span className="chron158-filter-arrow" aria-hidden="true"/>
  </GameButton>
  {open&&<div id={id} role="group" aria-label="Род событий" className="chron158-filter-options">
    {(["",...options] as (Kind|"")[]).map(kind=><button type="button" className="chron158-filter-option" key={kind}
      data-chron158-filter-kind={kind} aria-pressed={kind===value} onClick={()=>select(kind)}>
      <span>{kind?kinds[kind][0]:"Все записи"}</span><span className="chron158-filter-selection" aria-hidden="true">{kind===value?"✓":""}</span>
    </button>)}
  </div>}
 </div>;
}
function Portrait({actor}:{actor:Actor}){
 const preset=residentPreset(actor);
 return <span aria-hidden="true" className="chron158-portrait"><TrailContour095 name="eye"/>
  {preset&&<img alt="" src={contentAsset147(savedHeroPortrait180(preset)??("/assets/0.3.0/portraits/portrait_"+preset.slice(7,-2)+".png"))}
   width={36} height={36} loading="lazy" decoding="async" onError={e=>{e.currentTarget.hidden=true;}}/>}
 </span>;
}
function Profile({actor,token,close}:{actor:Actor;token:string;close:()=>void}){
 const ref=useRef<HTMLDialogElement>(null);
 const [profile,setProfile]=useState<Actor|null|undefined>();
 useEffect(()=>{
  const dialog=ref.current,origin=document.activeElement,abort=new AbortController();
  if(dialog&&!dialog.open)dialog.showModal();
  void request<Actor>("/chronicle158/profiles/"+encodeURIComponent(actor.id),token,undefined,abort.signal)
   .then(found=>{if(!abort.signal.aborted)setProfile(found);})
   .catch(()=>{if(!abort.signal.aborted)setProfile(null);});
  return()=>{abort.abort();if(dialog?.open)dialog.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};
 },[actor.id,token]);
 return <dialog ref={ref} className="chron158-profile" aria-label="Публичный профиль"
  onCancel={e=>{e.preventDefault();e.stopPropagation();close();}} onClick={e=>{if(e.target===e.currentTarget)close();}}>
  <GameHeading title={profile?.name??actor.name} eyebrow="Публичный профиль" art={<Portrait actor={profile??actor}/>}>
   <GameMedallion autoFocus aria-label="Закрыть профиль" onClick={close} icon={<TrailContour095 name="close"/>}/>
  </GameHeading>
  {profile===undefined?<p role="status">Летописец ищет имя…</p>:
    profile===null?<p>Сейчас открыта только запись летописи. Профиль недоступен.</p>:
    <p>{profile.gender==="FEMALE"?"Героиня общины":profile.gender==="MALE"?"Герой общины":"Житель общины"}
      {typeof profile.profession==="string"&&profile.profession?" · "+profile.profession:""}</p>}
 </dialog>;
}

const entryTitle=(entry:Entry)=>entry.kind==="boss"&&entry.subject?"Победа · "+entry.subject:
   entry.kind==="victory"&&entry.subject?"Совместная победа · "+entry.subject:kinds[entry.kind]?.[0]??"Запись";
const chronArt162=(stem:string)=>contentAsset147("/assets/162-chronicle/"+stem+".webp");
function ChronicleDecoration162({stem,className}:{stem:string;className:string}){
 const [failed,setFailed]=useState(false);
 if(failed)return null;
 return <img alt="" aria-hidden="true" className={className} src={chronArt162(stem)} loading="lazy"
    decoding="async" fetchPriority="low" onError={()=>setFailed(true)}/>;
}
function Candle162(){
 const [failed,setFailed]=useState(false);
 if(failed)return null;
 return <span className="chron162-candle" aria-hidden="true">
  <span className="chron162-candle-glow"/>
  <img alt="" src={contentAsset147("/assets/042/candle.webp")} width={38} height={46} loading="lazy"
    decoding="async" fetchPriority="low" onError={()=>setFailed(true)}/>
  <span className="chron162-candle-flame"/>
 </span>;
}
function ChronicleDate162({value}:{value:string}){
 return <div className="chron162-date-strip">
  <p className="chron158-since">Записи с {shortDate(value)}</p>
  <div className="chron162-desk" aria-hidden="true">
   <img alt="" className="chron162-herbs" src={contentAsset147("/assets/042/herbs.webp")}
      width={26} height={34} loading="lazy" decoding="async" fetchPriority="low" onError={e=>{e.currentTarget.hidden=true;}}/>
   <Candle162/>
  </div>
 </div>;
}
function Quill162(){
 const [ready,setReady]=useState(false),[failed,setFailed]=useState(false);
 return <span className="chron162-write" aria-hidden="true" data-chron162-new-write data-ready={ready||failed||undefined}>
  {!failed&&<img alt="" className="chron162-quill" src={chronArt162("21_quill")} loading="lazy"
    decoding="async" fetchPriority="low" onLoad={()=>setReady(true)} onError={()=>setFailed(true)}/>}
  <span className="chron162-ink-drop"/>
 </span>;
}
function Gold162({detail=false}:{detail?:boolean}){
 return <ChronicleDecoration162 stem="30_legend_gold_ornament" className={detail?"chron162-gold chron162-gold-detail":"chron162-gold"}/>;
}
function EntryMiniature162({entry}:{entry:Entry}){
 const art=miniature162(entry);
 const [failed,setFailed]=useState(false),[ready,setReady]=useState(false);
 if(!art||failed)return <div className="chron162-miniature-fallback" data-chron162-miniature-fallback>
  <Mark kind={entry.kind} size={92}/></div>;
 return <figure className="chron162-miniature" data-chron162-miniature={art} data-ready={ready||undefined}>
  {!ready&&<span className="chron162-miniature-placeholder"><Mark kind={entry.kind} size={72}/></span>}
  <img alt="" src={chronArt162(art)} loading="lazy" decoding="async"
    onLoad={()=>setReady(true)} onError={()=>setFailed(true)} />
 </figure>;
}
function EntryDetail162({entry,close,onProfile}:{entry:Entry;close:()=>void;onProfile:(actor:Actor)=>void}){
 const ref=useRef<HTMLDialogElement>(null);
 useEffect(()=>{
  const dialog=ref.current,origin=document.activeElement;
  if(dialog&&!dialog.open)dialog.showModal();
  return()=>{if(dialog?.open)dialog.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};
 },[]);
 return <dialog ref={ref} className="chron162-detail" data-chron162-detail={entry.id} data-great={entry.landmark||undefined}
    aria-label="Запись летописи" onCancel={e=>{e.preventDefault();e.stopPropagation();close();}}
    onClick={e=>{if(e.target===e.currentTarget)close();}}>
  <article className="chron162-detail-paper">
   {entry.landmark&&<Gold162 detail/>}
   <header className="chron162-detail-header">
    <div><small>{entry.landmark?"Великое событие":"Запись летописца"}</small><h2>{entryTitle(entry)}</h2>
      <time dateTime={entry.createdAt}>{shortDate(entry.createdAt)}</time></div>
    <GameMedallion autoFocus aria-label="Закрыть запись" onClick={close} icon={<TrailContour095 name="close"/>}/>
   </header>
   <EntryMiniature162 key={entry.id} entry={entry}/>
   <p className="chron162-detail-text">{entry.text}</p>
   {entry.actors.length>0&&<section aria-label="Участники" className="chron162-detail-participants">
    <h3>Участники</h3>
    <div className="chron158-actors">{entry.actors.map(actor=><button type="button" className="chron158-actor" key={actor.id}
      onClick={()=>onProfile(actor)} aria-label={"Публичный профиль: "+actor.name}><Portrait actor={actor}/><span>{actor.name}</span></button>)}</div>
   </section>}
   {entry.landmark&&<footer className="chron162-detail-seal"><ChronicleDecoration162 stem="25_wax_seal" className="chron162-seal-art"/>
    <span>Печать великого события</span></footer>}
  </article>
 </dialog>;
}

export default function ChronicleBook158(){
 const token=useGameStore(s=>s.token), hut=useGameStore(s=>s.snapshot?.hut.id), me=useGameStore(s=>s.snapshot?.me.id);
 const setModal=useGameStore(s=>s.setActiveModal);
 const foreground=useForeground136(),light=useLightCombat138();
 const [section,setSection]=useState<Section>("history"),[filter,setFilter]=useState<Kind|"">("");
 const [stamp,setStamp]=useState(0),[profile,setProfile]=useState<Actor>(),[detail,setDetail]=useState<Entry>();
 const dialog=useRef<HTMLDialogElement>(null),paper=useRef<HTMLElement>(null);
 useEffect(()=>{
  const elm=dialog.current,origin=document.activeElement;
  if(elm&&!elm.open)elm.showModal();
  const update=()=>setStamp(n=>n+1);
  window.addEventListener("shron:chronicle158:update",update);
  return()=>{window.removeEventListener("shron:chronicle158:update",update);if(elm?.open)elm.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};
 },[]);
 const key=[hut,me,section,filter].join("/");
 const close=()=>setModal("NONE");
 const input=section==="fallen"?available.filter(k=>k==="death"||k==="return"):available;
 return <dialog ref={dialog} className="chron158-dialog" data-chron158-section={section} data-chron162-motion={!foreground?"paused":light?"reduced":"full"} aria-label="Летопись общины" onCancel={e=>{e.preventDefault();close();}}
   onClick={e=>{if(e.target===e.currentTarget)close();}}>
  <article className="chron158-book">
   <GameHeading className="chron158-cover" title="Летопись общины" eyebrow="Общий сруб"
    art={<img alt="" src={contentAsset147("/assets/bestiary084-private/01_bestiary_book_closed.webp")} width={58} height={53} decoding="async"/>}>
    <GameMedallion autoFocus aria-label="Закрыть летопись общины" onClick={close} icon={<TrailContour095 name="close"/>}/>
   </GameHeading>
   <nav className="chron217-scope" aria-label="Чья летопись">
    <GameButton data-chron158-tab="personal" aria-label="Моя летопись" onClick={()=>setModal("CHRONICLE")}>Моя</GameButton>
    <GameButton disabled aria-pressed={true} aria-label="Летопись общины">Общины</GameButton>
   </nav>
   <nav className="chron158-tabs" aria-label="Разделы летописи общины">
    {bookmarks.map(([id,label])=><GameButton key={id} data-chron158-tab={id} aria-pressed={section===id} onClick={()=>{
      if(id===section)return;
      setSection(id);setFilter("");paper.current?.scrollTo(0,0);
    }}>{label}</GameButton>)}
   </nav>
   <section ref={paper} className="chron158-paper" aria-label={bookmarks.find(([id])=>id===section)?.[1]}>
    <ChronicleFilter key={section} value={filter} options={input} onChange={next=>{
       setFilter(next);paper.current?.scrollTo(0,0);
    }}/>
    {token&&hut&&me?<ChroniclePage key={key} token={token} hut={hut} me={me} section={section} filter={filter}
      sync={stamp} foreground={foreground} motion={!light} onProfile={setProfile} onDetail={setDetail} scroll={paper}/>:
      <p className="chron158-empty">Книга ещё не связана с твоей общиной.</p>}
   </section>
  </article>
  {detail&&<EntryDetail162 key={detail.id} entry={detail} close={()=>setDetail(undefined)} onProfile={setProfile}/>}
  {profile&&token&&<Profile key={profile.id} token={token} actor={profile} close={()=>setProfile(undefined)}/>}
 </dialog>;
}

function ChroniclePage({token,hut,me,section,filter,sync,foreground,motion,onProfile,onDetail,scroll}:{
 token:string;hut:string;me:string;section:Section;filter:Kind|"";sync:number;foreground:boolean;motion:boolean;
 onProfile:(actor:Actor)=>void;onDetail:(entry:Entry)=>void;scroll:React.RefObject<HTMLElement>;
}){
 const storageKey="shron:chronicle158:"+hut+":"+me;
 const [openingSeen,snapshotSeen]=useState(()=>seen(storageKey));
 const [page,setPage]=useState<Page>();
 const [pending,setPending]=useState<Page>();
 const [busy,setBusy]=useState(false),[error,setError]=useState(false),[retry,setRetry]=useState(0);
 const current=useRef<Page>();
 const more=useRef<AbortController>();
 const query=useRef<AbortController>();
 const url=(before?:string)=>{
  const params=new URLSearchParams({section});
  if(filter)params.set("kind",filter);
  if(before)params.set("before",before);
  return "/chronicle158?"+params.toString();
 };
 function install(value:Page){
  current.current=value;setPage(value);
  if(section==="history"&&!filter&&value.headId)remember(storageKey,value.headId);
 }
 useEffect(()=>{
  if(!foreground)return;
  more.current?.abort();more.current=undefined;
  const abort=query.current=new AbortController();
  setBusy(true);setError(false);
  void request<Page>(url(),token,undefined,abort.signal).then(result=>{
   if(abort.signal.aborted||result.hutId!==hut)return;
   const previous=current.current;
   if(!previous){snapshotSeen(old=>old??result.headId??"0");install(result);return;}
   if(previous.headId===result.headId){
    // Visibility of a boss subject can change after a server-confirmed encounter.
    // Prefer the newest signed projection, not a stale previously redacted row.
    const latest=new Map(result.entries.map(row=>[row.id,row]));
    if(previous.entries.some(row=>latest.has(row.id)&&latest.get(row.id)?.subject!==row.subject)){
     install({...previous,entries:previous.entries.map(row=>latest.get(row.id)??row)});
    }
    return;
   }
   if((scroll.current?.scrollTop??0)>80){
    setPending(result);return;
   }
   const headIds=new Set(result.entries.map(e=>e.id));
   const last=previous.entries.at(-1);
   const continuous=previous.entries.some(row=>headIds.has(row.id));
   // Preserve the cursor only when both pages actually intersect and we keep
   // the visible oldest row. Otherwise restart rather than leave a hole.
   const rows=continuous?uniq([...previous.entries,...result.entries]):result.entries;
   const capped=rows.slice(0,200);
   install({...result,entries:capped,nextCursor:capped.length!==rows.length?capped.at(-1)!.id:
      continuous&&last?.id===capped.at(-1)?.id?previous.nextCursor:result.nextCursor});
   setPending(undefined);
  }).catch(()=>{if(!abort.signal.aborted)setError(true);}).finally(()=>{if(query.current===abort)query.current=undefined;if(!abort.signal.aborted)setBusy(false);});
  return()=>{abort.abort();if(query.current===abort)query.current=undefined;};
 },[token,hut,section,filter,sync,foreground,retry]);
 useEffect(()=>()=>{more.current?.abort();},[]);
 const append=()=>{
  const cursor=current.current?.nextCursor;
  if(!cursor||more.current||query.current||!foreground||busy)return;
  const abort=more.current=new AbortController();
  setBusy(true);setError(false);
  void request<Page>(url(cursor),token,undefined,abort.signal).then(result=>{
   if(abort.signal.aborted||result.hutId!==hut||!current.current)return;
   const previous=current.current;
   install({...previous,entries:uniq([...previous.entries,...result.entries]),nextCursor:result.nextCursor});
  }).catch(()=>{if(!abort.signal.aborted)setError(true);}).finally(()=>{
   if(more.current===abort){more.current=undefined;setBusy(false);}
  });
 };
 const showPending=()=>{
  if(!pending)return;
  more.current?.abort();more.current=undefined;
  setBusy(false);install(pending);setPending(undefined);scroll.current?.scrollTo(0,0);
 };
 const freshId=page?.entries.find(entry=>isNew(entry.id,openingSeen))?.id;
 return <div className="chron162-page" data-chron162-page>
  {page?.startedAt&&<ChronicleDate162 value={page.startedAt}/>}
  {pending&&<GameButton className="chron158-new" tone="primary" data-chron158-refresh onClick={showPending}>Показать новые записи</GameButton>}
  {!page&&busy&&<p className="chron158-empty" role="status">Раскрываем книгу…</p>}
  {page&&!page.entries.length&&<p className="chron158-empty">{section==="great"?"Печати великих событий ещё не поставлены.":section==="fallen"?"На этой странице пока нет имён.":"На этой странице ещё нет записей."}</p>}
  <ol className="chron158-entries" aria-label="Записи летописца">
   {page?.entries.map(e=><li key={e.id} className="chron158-entry" data-chron158-entry={e.id} data-kind={e.kind} data-great={e.landmark||undefined} data-new={isNew(e.id,openingSeen)||undefined}
    data-chron162-significant={significant162(e)||undefined} onClick={significant162(e)?event=>{
      if(!(event.target as Element).closest("button,a,summary"))onDetail(e);
    }:undefined}>
    {e.landmark&&<Gold162/>}
    <div className="chron158-mark" aria-hidden="true"><Mark key={e.kind} kind={e.kind}/></div>
    <div className="chron158-entry-copy">
     <header><h3>{significant162(e)?<button type="button" className="chron162-entry-open" data-chron162-open={e.id}
       aria-label={"Открыть запись: "+entryTitle(e)} onClick={()=>onDetail(e)}>{entryTitle(e)}<span aria-hidden="true"> ›</span></button>:entryTitle(e)}</h3>
       <time dateTime={e.createdAt}>{shortDate(e.createdAt)}{e.landmark&&<ChronicleSigil kind="legend" size={18} fallback={null}/>}</time></header>
     {isNew(e.id,openingSeen)&&<span className="chron158-fresh">Новая запись{motion&&e.id===freshId&&<Quill162 key={freshId}/>}</span>}
     <p>{e.text}</p>
     {e.actors.length>0&&<div className="chron158-actors" aria-label="Участники">
      {e.actors.map(actor=><button type="button" className="chron158-actor" key={actor.id} onClick={()=>onProfile(actor)}
       aria-label={"Публичный профиль: "+actor.name}><Portrait actor={actor}/><span>{actor.name}</span></button>)}
     </div>}
    </div>
   </li>)}
  </ol>
  {error&&<div className="chron158-empty" role="status"><p>Страница не загрузилась.</p><GameButton onClick={()=>setRetry(n=>n+1)}>Попробовать снова</GameButton></div>}
  {page?.nextCursor&&<GameButton data-chron158-older className="chron158-more" onClick={append} disabled={busy}
     icon={<img src={contentAsset147("/assets/bestiary084-private/08_bestiary_page_next_button.webp")} alt=""/>}>Прежние записи</GameButton>}
  {busy&&page&&<p className="chron158-since" role="status">Перелистываем…</p>}
 </div>;
}
