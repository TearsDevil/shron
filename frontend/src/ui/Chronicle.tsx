import {Frame681,Action681,Nav681} from "./gameKit681/GameKit681";
import "./storage682.css";
import "./visual668.css";
import {Personal337} from "./Personal337";
import {Village299} from "./Village299";
import {openWisdom266} from "./Wisdom266";
import {telegramWebApp} from "../telegram";
import {ChapterGoal145,ChapterNotes145} from "../mire063/MireChapter145";
import {lazy,Suspense,useEffect,useRef,useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {Goods,readable} from "./Artwork";
import type {TraitCode} from "../types/game";
import {MireClueIcon} from "./MireArt";
import "../styles/chronicle.css";
import {GameButton,GameMedallion,GameHeading} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {useChronicle097,takeRecords141,type ChronicleProjection097} from "./chronicle097Data";
import "../styles/chronicle097.css";
import "../styles/chronicle101.css";
import "./worldBook702.css";
import {takeCampaign171} from "./campaignIntent171";
import {CampaignBook171} from "./Campaign171";
import {Adventure164Chronicle} from "./Adventure164Chronicle";
import {DecisionMemory196} from "./DecisionMemory196";
import {takeMemory196} from "./memoryIntent196";
import {RescueReplay224} from "./RescuePrologue224";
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

const bookmarks=[
 ["goal","Очаг","Последний очаг","road"],["chapters","Главы","Сюжетные главы","story"],
 ["records","Записи","Записи","craft"],["fate","Нити","Нити судьбы","spark"],["finished","Итоги","Завершённые истории","watch"],
] as const;
const tools=[["traits","Характер","spark"],["recipes","Чертежи","craft"],["bestiary","Бестиарий","watch"]] as const;
type Page=typeof bookmarks[number][0]|typeof tools[number][0]|"memory";
const marks={
 hearth:{title:"Последний очаг",mark:"I",art:"/assets/01_izba_day.jpg",open:"Начало истории у очага.",done:"Первая ночь пережита."},
 mire:{title:"Гнилая Топь",mark:"II",art:"/assets/042/bg_rotting_marsh.webp",open:"Расследование на старой гати.",done:"История старой гати завершена."},
 ridge:{title:"Сухой Кряж",mark:"III",art:"/assets/travel081-private/travel_ridge_foot.webp",open:"Следы ведут по тропам Кряжа.",done:"История Сухого Кряжа завершена."},
} as const;
// Artwork is restricted to the already-projected chapter; never a coming boss or hidden room.
const chapterArtwork702A:Record<string,string>={
 mire:"/assets/042/bg_rotting_marsh.webp",ridge:"/assets/travel081-private/travel_ridge_foot.webp",
 graveyard:"/assets/042/bg_burnt_graveyard.webp",
 shrine:"/assets/042/bg_ancient_sanctum.webp",
};
const goals:Record<ChronicleProjection097["objective"],[string,string,string]> = {
 forest:["Разведать Чернолесье","Поручение Борислава. Выбери путь на карте избы.","hearth"],
 recover:["Набраться сил","Отдохни в избе перед следующим выходом.","hearth"],
 mire_talk:["Поговорить с Бориславом","Он ждёт тебя в избе.","mire"],
 mire_legacy:["Собраться к старой гати","Подготовься и выбери дорогу на карте.","mire"],
 mire_report:["Доложить Бориславу","Заверши разговор о найденном.","mire"],
 mire_claim:["Получить награду","Вернись к последнему разговору в избе.","mire"],
 mire:["Расследовать следы у старой гати","Открой знакомый маршрут через Борислава или карту.","mire"],
 mire_resume:["Продолжить расследование в Топи","Глава уже начата; начатые шаги сохранены.","mire"],
 ridge:["Исследовать Сухой Кряж","Продолжи открытую главу на карте.","ridge"],
 ridge_resume:["Продолжить путь на Сухом Кряже","Глава уже начата; начатые шаги сохранены.","ridge"],
 ridge_report:["Доложить о Кряже","Расскажи Бориславу о том, что удалось узнать.","ridge"],
 return:["Вернуться в избу","Заверши начатый маршрут.","hearth"],
 travelling:["Продолжить поход","Путь уже начат.","hearth"],
 free:["Новой сюжетной цели нет","Путевые записи и знакомые дороги остаются доступны.","hearth"],
};
function Leaf({entries,title,per=4}:{entries:Entry[];title:string;per?:number}){
 const [index,turn]=useState(0);
 const total=Math.max(1,Math.ceil(entries.length/per)),shown=Math.min(index,total-1);
 return <>
  <h3 className="chron097-section-title">{title}</h3>
  <Timeline key={shown} entries={entries.slice(shown*per,(shown+1)*per)}/>
  {total>1&&<nav className="chron097-pager" aria-label="Страницы записей">
   <GameMedallion aria-label="Предыдущая страница записей" disabled={shown===0} icon={<TravelIcon name="back"/>} onClick={()=>turn(shown-1)}/>
   <span aria-live="polite">{shown+1} / {total}</span>
   <GameMedallion aria-label="Следующая страница записей" disabled={shown>=total-1} icon={<TravelIcon name="road"/>} onClick={()=>turn(shown+1)}/>
  </nav>}
 </>;
}
function ChapterLeaf({rows,finished=false}:{rows:ChronicleProjection097["chapters"];finished?:boolean}){
 if(!rows.length)return <p className="chronicle-empty">{finished?"Завершённых глав пока нет.":"Новые главы появятся по ходу сюжета."}</p>;
 return <ul className="chron097-chapters">{rows.map(row=>{
  const mark=marks[row.id];
  return <li key={row.id} data-complete={row.state==="complete"}>
    <img alt="" src={mark.art} width="190" height="100" loading="lazy" decoding="async"/>
    <div><small>{row.state==="complete"?"Завершена":"Открыта"} · {mark.mark}</small><strong>{mark.title}</strong>
      <p>{row.state==="complete"?mark.done:mark.open}</p></div>
  </li>;
 })}</ul>;
}

export function ChronicleBookModal(){
 const wisdom266Enabled=useGameStore(s=>!!s.snapshot?.wisdom266Enabled);
 const token=useGameStore(s=>s.token);
 const me=useGameStore(s=>s.snapshot?.me);
 const book=useGameStore(s=>s.craftingBook);
 const setActiveModal=useGameStore(s=>s.setActiveModal);
 const facts=useChronicle097(me?.id);
 const [chapter,setChapter]=useState<Page>("goal");
 const [rescueReplay224,setRescueReplay224]=useState(false);
 const previous=useRef<Page>("goal");
 const [memoryStory,setMemoryStory]=useState<string>();
 const [enemy,chooseEnemy]=useState<string|null>();
 useEffect(()=>{
  const memory=takeMemory196(me?.id);
  const campaign=takeCampaign171(me?.id);
  const records=takeRecords141(me?.id);
  const linked=takeBestiaryLink();
  if(memory){setMemoryStory(memory);setChapter("memory");}
  else if(campaign)setChapter("goal");
  else if(linked!==undefined){chooseEnemy(linked);setChapter("bestiary");}
  else if(records)setChapter("records");
 },[me?.id]);
 const ref=useRef<HTMLDialogElement>(null);
 const page=useRef<HTMLElement>(null);
 const appendices=useRef<HTMLDivElement>(null);
 useEffect(()=>{
   const el=ref.current,origin=document.activeElement;
   if(el&&!el.open)el.showModal();
   return ()=>{if(el?.open)el.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};
 },[!!me]);
 useEffect(()=>{if(page.current)page.current.scrollTop=0;},[chapter]);
 if(!me)return null;
 const recipes=book?.unlocked_recipes??[];
 const entries=me.biography_log.slice(-40).reverse();
 const close=()=>setActiveModal("NONE");
 const known=facts?.projection.chapters??[];
 const actual=facts?.projection.objective;
 const [goal,context,chapterId]=actual?goals[actual]:
  me.onboarding_step<5?["Продолжить обучение","Вернись к текущему поручению в избе.","hearth"]:
    ["Цель уточняется","Летопись получает сведения о текущем пути.","hearth"];
 const cover=actual==="forest"?"/assets/042/bg_forest_camp.webp":marks[chapterId as keyof typeof marks]?.art??marks.hearth.art;
 const pageName=chapter==="memory"?"Память решений":bookmarks.find(([id])=>id===chapter)?.[2]??tools.find(([id])=>id===chapter)?.[1]??"Летопись";
 const count=entries.length;
 const feedback=document.querySelector<HTMLMetaElement>('meta[name="shron-feedback"]')?.content;
 const entryNoun=count%10===1&&count%100!==11?"запись":count%10>=2&&count%10<=4&&!(count%100>=12&&count%100<=14)?"записи":"записей";
 function turn(id:Page){if(id==="bestiary"){previous.current=chapter;chooseEnemy(undefined);}setChapter(id);}
 return <dialog ref={ref} className="chronicle-book chron097-book" data-kit682="chronicle" data-art101="chronicle" data-visual668="true" data-book702="true" data-full-bestiary={chapter==="bestiary"} aria-label={chapter==="bestiary"?"Бестиарий":"Летопись"}
   onCancel={e=>{e.preventDefault();close()}} onClick={e=>{if(e.target===e.currentTarget)close()}}>
  {chapter==="bestiary"?<Suspense fallback={<div className="b085-opening" role="status"><p>Открываем книгу…</p><GameMedallion className="wax-close" aria-label="Закрыть" icon={<TravelIcon name="close"/>} onClick={close}/></div>}>
   {token&&<Bestiary084 token={token} viewer={me.id} requested={enemy} back={()=>{chooseEnemy(undefined);setChapter(previous.current);}} close={close}/>}
  </Suspense>:<Frame681 tone="wood" as="article" className="chronicle-binding chron097-binding">
   <GameHeading className="chronicle-cover chron097-cover" title="Летопись" eyebrow="Книга путешественника"
    art={<img src="/assets/041/book.webp" alt="" width={65} height={59} decoding="async"/>}>
     <GameMedallion className="wax-close" aria-label="Закрыть" autoFocus icon={<TravelIcon name="close"/>} onClick={close}/>
   </GameHeading>
   <Nav681 className="chronicle-tabs chron097-tabs" aria-label="Разделы летописи">
    {bookmarks.map(([id,label,full,icon])=><Action681 key={id} data-campaign171-tab={id==="goal"&&!!facts?.campaign171||undefined} aria-label={full} aria-pressed={id===chapter||(chapter==="memory"&&id==="records")}
      onClick={()=>turn(id)} icon={<Sigil kind={icon}/>}>{label}</Action681>)}
    <Action681 aria-label="Перейти к приложениям летописи" onClick={()=>appendices.current?.scrollIntoView({block:"start"})} icon={<img src="/assets/shron217-private/icons/chronicle.webp" alt=""/>}>Ещё</Action681>
   </Nav681>
   <section ref={page} className="chronicle-pages chron097-pages" aria-label={pageName}>
    {facts?.intro224&&rescueReplay224&&<RescueReplay224 intro={facts.intro224} onClose={()=>setRescueReplay224(false)}/>}
    {chapter==="goal"?<>
      {token&&<Village299 key={me.id} token={token}/>}
      {facts?.campaign171?<CampaignBook171 campaign={facts.campaign171} bookArt={chapterArtwork702A[facts.campaign171.chapter.id]} away={facts.campaignAway171??!!facts.place} follow={facts.followGoal?()=>{close();facts.followGoal?.();}:undefined}/>:<section className="chron097-front" aria-label="Текущая цель">
       <img key={cover} src={cover} alt="" width={440} height={160} decoding="async"/>
       <div><small>Сейчас</small>{facts?.navigation&&facts.followGoal
        ?<><h3>{facts.navigation.action}</h3><p>{facts.navigation.where} · {facts.projection.detail??facts.navigation.why}</p>
          <GameButton className="chron097-action" data-goal-chronicle141={facts.navigation.id}
            onClick={()=>{close();facts.followGoal?.();}}>К цели</GameButton></>
        :<><h3>{goal}</h3><p>{facts?.place&&actual==="travelling"?facts.place+" · ":""}{facts?.projection.detail??context}</p></>}</div>
      </section>}
      {facts?.projection.adventure164?.some(row=>row.resume)&&<section className="campaign207-resume" aria-label="Прерванные приключения"><h3>Прерванные приключения</h3>{facts.projection.adventure164.filter(row=>row.resume).map(row=><p key={row.id}><b>{row.title}</b><br/>{row.resume?.place} · {row.resume?.stage}</p>)}<p>Вернись в указанную местность и продолжи начатый рассказ.</p></section>}
      {feedback&&/^https:\/\/t\.me\/\+[A-Za-z0-9_-]{8,64}$/.test(feedback)&&
       <GameButton className="chron097-action" data-feedback151 onClick={()=>{
        const app=telegramWebApp();
        if(app?.openTelegramLink) app.openTelegramLink(feedback);
        else window.open(feedback,"_blank","noopener,noreferrer");
       }}>Оставить отзыв в Telegram</GameButton>}
      <section className={facts?.campaign171?"campaign171-other-records":undefined} aria-label="Личные записи и поручения">
      {facts?.campaign171&&<h3 className="chron097-section-title">Личные записи и поручения</h3>}
      {facts?.projection.discovery&&<div className="chron097-latest-fate" data-story-discovery-122><Sigil kind="spark"/><span>{facts.projection.discovery}</span></div>}
      {!!facts?.projection.relationships?.length&&<div className="chron097-latest-fate" data-resident-relations-124>
       <Sigil kind="spark"/><details><summary>Отношения в избе</summary>
        {facts.projection.relationships.map(r=><p key={r.name}><b>{r.name} · {r.relation}</b><br/>{r.task}</p>)}
       </details>
      </div>}
      {entries.length?<Leaf entries={entries.slice(0,2)} title="Последние события" per={2}/>:<p className="chronicle-empty">Первые важные события появятся после твоих действий.</p>}
      {facts?.last&&<div className="chron097-latest-fate"><Sigil kind="spark"/><span>{readable(facts.last)}</span><GameButton aria-label="Открыть нити судьбы" onClick={()=>turn("fate")}>К нитям</GameButton></div>}
      </section>
    </>:chapter==="chapters"?<>
      <h3 className="chron097-section-title">Сюжетные главы</h3><ChapterLeaf rows={known}/>
    </>:chapter==="memory"?token&&<DecisionMemory196 key={me.id+"-"+(memoryStory??"all")} token={token} story={memoryStory}
      back={()=>{setMemoryStory(undefined);turn("records");}} all={()=>setMemoryStory(undefined)}/>:chapter==="records"?<>
      {token&&<Personal337 token={token} viewer={me.id}/>}
      {!!facts?.intro224?.pages.length&&<GameButton data-rescue224-replay icon={<Sigil kind="story"/>} onClick={()=>setRescueReplay224(true)}>Пролог · Первый вечер</GameButton>}
      {facts?.projection.memory196Enabled&&<GameButton className="memory196-access" data-memory196-open icon={<Sigil kind="story"/>} onClick={()=>{setMemoryStory(undefined);turn("memory");}}>Память решений</GameButton>}
      {!!facts?.projection.voicesRead217?.length&&<details className="chron097-latest-fate" data-voices-read217><summary>Разговоры у очага</summary>{facts.projection.voicesRead217.map(note=><div key={note.id}><h4>{note.title}</h4><p>{note.choice}</p><p>{note.response}</p></div>)}</details>}
      {!!facts?.projection.adventure164?.length&&<Adventure164Chronicle records={facts.projection.adventure164}/>}
      {facts?.projection.chapter145&&<details className="chron097-latest-fate" data-mire145-chronicle>
        <summary>Тайны Гнилой Топи</summary>
        <ChapterGoal145 chapter={facts.projection.chapter145}/>
        <ChapterNotes145 chapter={facts.projection.chapter145} completed={!!facts.projection.chapter145.completed}/>
      </details>}
      {facts?.projection.mire146&&<details className="chron097-latest-fate" data-mire146-chronicle>
       <summary>Болотные истории · {facts.projection.mire146.points.length}/12 мест</summary>
       {facts.projection.mire146.quests.map(q=><details key={q.id}>
        <summary>{q.title} · {q.done?"завершено":"есть продолжение"}</summary>
        <p><small>{q.place}</small><br/>{q.result}</p>{q.followup&&<p>{q.followup}</p>}
       </details>)}
       <Leaf title="Записки и легенды" entries={[...facts.projection.mire146.records].reverse().map(r=>({text:r.title+" · "+r.result+(r.followup?" "+r.followup:"")}))}/>
       {!facts.projection.mire146.records.length&&!facts.projection.mire146.quests.length&&<p>В обычном походе в Топь можно осмотреть окрестности или отметить место на карте пути.</p>}
      </details>}
      {!!facts?.projection.secrets131?.length&&<div data-chronicle-secrets-131>
        <Leaf title="Следы прошлого" entries={[...facts.projection.secrets131].reverse().map(find=>({text:find.title+" · "+find.history}))}/>
      </div>}
      <Leaf entries={entries} title={"Найденные записи · "+count+" "+entryNoun}/>
    </>:
    chapter==="fate"?<>
      <h3 className="chron097-section-title">Нити судьбы</h3><div data-travel-notes-093/>
    </>:chapter==="finished"?<>
      <h3 className="chron097-section-title">Завершённые истории</h3>
      <ChapterLeaf rows={known.filter(row=>row.state==="complete")} finished/>
      {!!facts?.projection.adventure164?.length&&<Adventure164Chronicle records={facts.projection.adventure164} finished/>}
      {!!facts?.finished.length&&<Leaf title="Завершённые нити" entries={facts.finished.map(text=>({text}))}/>}
    </>:chapter==="traits"?<dl className="chronicle-traits">
      {traits.map(([code,label,icon])=><div key={code}><dt><Sigil kind={icon}/>{label}</dt><dd>{me.traits?.[code]??0}</dd></div>)}
    </dl>:recipes.length?<ul className="chronicle-recipes">{recipes.map(r=><li key={r.recipe_code}><Goods code={r.recipe_code} name={r.name}/></li>)}</ul>:
      <p className="chronicle-empty">Разгаданных чертежей пока нет.</p>}
    <div className="chron702-index" ref={appendices}><h3 className="chron097-section-title">Приложения</h3>
   <Nav681 className="chron097-tools" aria-label="Приложения к летописи">
    <Action681 data-chron158-open aria-label="Летопись общины" icon={<img src="/assets/shron217-private/icons/community.webp" alt=""/>} onClick={()=>setActiveModal("COMMUNITY_CHRONICLE")}>Общины</Action681>
    {wisdom266Enabled&&<Action681 data-wisdom266-open icon={<Sigil kind="story"/>} onClick={openWisdom266}>Правила мира</Action681>}
    {tools.map(([id,label,icon])=><Action681 key={id} aria-pressed={chapter===id} icon={<Sigil kind={icon}/>} onClick={()=>turn(id)}>{label}</Action681>)}
   </Nav681></div>
   </section>
  </Frame681>}
 </dialog>;
}
