import {Outcome084,type OutcomeKind} from "../ui/Outcome084";
import {inventoryTheme} from "../ui/InventoryArt080";
import {JourneyStage,ridgeLand,ridgeWatchArt} from "../ui/Travel081";
import {useCallback,useEffect,useRef,useState} from "react";
import {VoicePoint} from "../voices072/VoicePoint";
import {request} from "../api/client";
import "./ridge.css";
import type {StoryVitals094} from "../ui/StoryVitals094";
import {StoryScene095} from "../ui/StoryScene095";
import {TravelIcon} from "../ui/TrailIcon095";
import {RidgeMapPlate,RidgeTerrain,RidgeTrophy} from "./RidgeArt";

type Choice={id:string;label:string;note?:string;enabled?:boolean;cost?:number};
type Battle={opening:boolean;enemy:{id:string;name:string;hp:number;maxHp:number;phase?:{number:number;label:string};intent:{label:string;tip:string}};player:{hp:number;maxHp:number;stamina:number;maxStamina:number;weaponCondition?:number|null};actions:Choice[];lastEvent?:string};
type Ridge={vitals?:StoryVitals094;encounter?:{id:string;name:string}|null;revision:number;away:boolean;step:string;title:string;text:string;objective?:string;suppliesPreview?:Record<string,number>;clues:string[];note?:string;consequence?:string;reward?:string;outcome?:{kind:OutcomeKind;enemyId?:string};weather:{heat:number;maxHeat:number;wind?:string;windLabel:string;hint:string;route?:string;sheltered?:boolean;visibility?:string;noise?:string};choices:Choice[];battle?:Battle;applied:boolean};

const stops=[
  {x:23,y:126,title:"Изба",steps:["briefing","tracks","supply"]},
  {x:83,y:92,title:"Подъём",steps:["ascent","paused"]},
  {x:144,y:114,title:"Вешки",steps:["markers","witness"]},
  {x:211,y:61,title:"Дозор",steps:["watch"]},
  {x:285,y:47,title:"Звонница",steps:["tower","tower_prep","battle","decision"]},
  {x:240,y:124,title:"Спуск",steps:["return","report","complete"]},
];
const goals:Record<string,string>={briefing:"Поговорить с Бориславом",tracks:"Проверить след сигнальщиков",supply:"Подготовиться к холоду",ascent:"Выбрать путь на Кряж",markers:"Найти две верные вешки",witness:"Узнать, кто дошёл до кряжа",watch:"Проверить старый дозор",tower:"Найти Звонницу",tower_prep:"Подготовиться к Звонарю",battle:"Следить за намерением",decision:"Решить судьбу Звонницы",paused:"Собраться и продолжить",report:"Доложить Бориславу",complete:"Путь разведан",return:"Спуститься по сухой тропе"};
const glyph:Record<string,string>={ridge_high:"⛰",ridge_low:"⌁",ridge_shelter:"⌂",home:"↶",attack:"✦",heavy:"◆",guard:"◈",dodge:"↔",field_wrap:"✚",tonic:"✚"};
const trailMark:Record<string,string>={ridge_high:"/assets/042/tracks.webp",ridge_low:"/assets/042/tracks.webp",ridge_shelter:"/assets/042/palisade.webp",home:"/assets/042/door.webp",face:"/assets/055/knotted_cudgel.png",avoid:"/assets/042/tracks.webp",read_ledger:"/assets/055/crest.png",check_marks:"/assets/042/tracks.webp",trace_tracks:"/assets/042/tracks.webp",inspect_tower:"/assets/042/candle.webp",prepare_boss:"/assets/055/knotted_cudgel.png"};
const visibility:Record<string,string>={concealed:"Скрыт",limited:"Плохой обзор",clear:"На виду"};
const noise:Record<string,string>={quiet:"Тихо",audible:"Слышно",loud:"Шумно"};

function RidgeMap({current,route,hideFuture=false}:{current:number;route?:string;hideFuture?:boolean}) {
  return <svg className="ridge-map" viewBox="0 0 310 158" role="img" aria-label={"Тропа · сейчас: "+stops[current].title}>
    <path d="M23 126 Q60 108 83 92 T144 114 Q177 98 211 61 Q246 47 285 47 Q276 91 240 124" className="ridge-trail"/>
    <path d="M83 92 Q119 58 211 61" className={"ridge-trail ridge-shortcut "+(route==="high"?"selected":"")}/>
    {stops.map((stop,index)=><g key={stop.title} className={index===current?"current":index<current?"passed":""} transform={`translate(${stop.x} ${stop.y})`}>
      <circle r={index===current?9:5}/><text dx={index===4?-2:0} dy={index===0?-10:18} textAnchor={index===4?"end":"middle"}>{hideFuture&&index>current?"":stop.title}</text>
    </g>)}
  </svg>;
}

export default function RidgeEntry({token,onClose,forced,heroPreset}:{token:string;onClose:()=>void;forced:boolean;heroPreset?:string}){
  const [s,set]=useState<Ridge>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const [mapOpen,setMapOpen]=useState(false);
  const lock=useRef(false);
  const revision=useRef(-1);
  const load=useCallback(async(signal?:AbortSignal)=>{
    try{
      const latest=await request<Ridge>("/v067/ridge",token,undefined,signal);
      if(!lock.current&&latest.revision>=revision.current){revision.current=latest.revision;set(latest);setError("");}
    }catch(e){if(!signal?.aborted&&!lock.current)setError(e instanceof Error?e.message:"Не удалось сверить путь.");}
  },[token]);
  useEffect(()=>{
    const work=new AbortController();
    const resync=()=>{if(!document.hidden&&!lock.current)void load(work.signal);};
    resync();
    window.addEventListener("online",resync);
    document.addEventListener("visibilitychange",resync);
    return()=>{work.abort();window.removeEventListener("online",resync);document.removeEventListener("visibilitychange",resync);};
  },[load]);
  async function send(action:string){
    if(lock.current||!s)return;
    lock.current=true;setBusy(true);setError("");
    try{
      const updated=await request<Ridge>("/v067/ridge/command",token,{action,revision:s.revision});
      if(updated.revision>=revision.current){revision.current=updated.revision;set(updated);}
    }catch(e){setError(e instanceof Error?e.message:"Команда не подтверждена.");}
    finally{lock.current=false;setBusy(false);}
  }
  const b=s?.battle;
  const routeIndex=Math.max(0, stops.findIndex(stop=>stop.steps.includes(s?.step??"briefing")));
  const goal=s?.objective??goals[s?.step??"briefing"]??s?.title??"Найти сухую тропу";
  const list=b?.actions??s?.choices??[];
  const landscape=s?.away&&!b?(s.step==="return"?"ridge-foot":ridgeLand(s.step)):undefined;
  const showTravel=!!landscape&&s?.step!=="decision";
  const visibleChoices=showTravel?list.filter(c=>c.id!=="home"):list;
  const back=showTravel?list.find(c=>c.id==="home"):undefined;
  const actionNotes=showTravel?visibleChoices.filter(choice=>choice.note):[];
  // Weather reports heat costs in its existing presentation text, not the
  // combat stamina field. Keep that actual number on the command itself.
  const heatCost=(note?:string)=>note?.match(/[+−]\d+ тепла|тепло −\d+|тепло не тратится/iu)?.[0];
  const actions=<div className="ridge-actions" aria-busy={busy}>{visibleChoices.map(choice=><button type="button" key={choice.id}
    data-ridge-action={choice.id} disabled={busy||choice.enabled===false} onClick={()=>void send(choice.id)}>
    {showTravel?<span className="story095-art" aria-hidden="true"><img src={trailMark[choice.id]??"/assets/042/tracks.webp"} alt="" decoding="async"/></span>:<i aria-hidden="true">{glyph[choice.id]??"◇"}</i>}<span>{choice.label}</span>
    {choice.cost!=null&&choice.cost>0&&<small>{choice.cost} сил</small>}
    {(showTravel?(heatCost(choice.note)??(choice.enabled===false?choice.note:undefined)):choice.note)&&<small>{showTravel?heatCost(choice.note)??choice.note:choice.note}</small>}
  </button>)}</div>;
  if(showTravel&&s)return <main className="ridge-journey story-travel094" data-art095="trail" data-chapter094="trail" data-combat={false} data-travel081-mode="story">
   <JourneyStage land={landscape} scene="night_thicket" preset={heroPreset} move={busy}/>
   <StoryScene095 region="Сухой Кряж" title={s.encounter?.name??s.title} description={s.text} note={s.outcome?.kind==="defeat"?"Поражение · "+(s.note??"Пора в избу"):s.outcome?.kind==="retreat"?"Отступление · "+(s.note??"Пора в избу"):s.note} vitals={s.vitals}
    weather={<div className="ridge-weather" aria-label="Условия на кряжу"><span>☀ Тепло <b>{s.weather.heat}/{s.weather.maxHeat}</b></span>
     {s.weather.sheltered&&<span>⌂ Под укрытием</span>}</div>}
    scene={<>{s.step==="watch"&&ridgeWatchArt&&<img className="story095-watch" src={ridgeWatchArt} alt="" decoding="async" onError={e=>e.currentTarget.hidden=true}/>}
     {s.encounter&&<RidgeTerrain step={s.step} enemy={s.encounter} sheltered={s.weather.sheltered} strongWind={false}/>}</>}
    pressure={error&&<div className="story095-sync"><span role="alert">{error}</span> <button type="button" onClick={()=>void load()} disabled={busy}>Сверить</button></div>}
    actions={actions}
    exit={back&&<button type="button" className="story095-medal story095-exit" data-ridge-action="home" disabled={busy||back.enabled===false} aria-label={back.label} title={back.label} onClick={()=>void send(back.id)}><TravelIcon name="home"/></button>}
    pockets={[
     {id:"map",label:"Открыть рисунок карты",content:<><RidgeMap current={routeIndex} route={s.weather.route} hideFuture/>{routeIndex>=4&&<RidgeMapPlate current={routeIndex}/>}</>},
     {id:"read",label:"Прочитать об этом месте",content:<><h3>{s.encounter?.name??s.title}</h3><p>{s.text}</p>{s.note&&<p>{s.note}</p>}<p><b>Цель:</b> {goal}</p>{s.outcome&&<Outcome084 kind={s.outcome.kind} region="ridge" enemyId={s.outcome.enemyId}/> }
       <VoicePoint token={token} ids={["ridge_witness_note"]} version={s.revision} notices/>
       {s.clues.length>0&&<><h3>Свидетельства</h3><ul>{s.clues.map(clue=><li key={clue}>{clue}</li>)}</ul></>}</>},
     {id:"weather",label:"Погода и тропа",content:<><p>Тепло {s.weather.heat}/{s.weather.maxHeat} · {s.weather.windLabel}</p>
       {s.weather.hint&&<p>{s.weather.hint}</p>}
       {s.weather.visibility&&visibility[s.weather.visibility]&&<p>Обзор: {visibility[s.weather.visibility]}</p>}
       {s.weather.noise&&noise[s.weather.noise]&&<p>Звук: {noise[s.weather.noise]}</p>}
       {actionNotes.map(choice=><p key={choice.id}><b>{choice.label}</b> · {choice.note}</p>)}</>},
    ]}/>
  </main>;
  return <main className="ridge-journey story-travel094" data-chapter094={showTravel?"trail":!b&&s?.outcome?"resolution":undefined} data-combat={!!b} data-travel081-mode={landscape?"story":undefined}>
    {landscape&&<JourneyStage land={landscape} scene="night_thicket" preset={heroPreset} move={busy}/>}
    <header><div><small>СХРОН · ГЛАВА II</small><h1>Сухой Кряж</h1></div>
      {(s?!s.away:!forced)&&<button type="button" onClick={onClose} disabled={busy}>Закрыть</button>}
    </header>
    <div className="ridge-body">
      {!s&&!error&&<p role="status">Ищем сухую тропу…</p>}
      {error&&<p role="alert">{error} <button type="button" onClick={()=>void load()} disabled={busy}>Сверить</button></p>}
      {s&&<>
        {s.away&&<div className="ridge-weather" aria-label="Условия на кряжу">
          <span>☀ Тепло <b>{s.weather.heat}/{s.weather.maxHeat}</b></span><span>≋ {s.weather.windLabel}</span>
          {s.weather.sheltered&&<span>⌂ Под укрытием</span>}
          {!b&&s.weather.visibility&&visibility[s.weather.visibility]&&<span>◉ {visibility[s.weather.visibility]}</span>}
          {!b&&s.weather.noise&&noise[s.weather.noise]&&<span>◖ {noise[s.weather.noise]}</span>}
        </div>}
        <section className="ridge-frame" key={b?"battle":s.step+":"+(s.encounter?.id??"")} data-watch={!b&&s.step==="watch"&&!!ridgeWatchArt||undefined} data-encounter={!!s.encounter||undefined}>
          <div className="ridge-landscape" aria-hidden="true">{s.step==="watch"&&!b&&ridgeWatchArt&&<img className="event081-watch-art" src={ridgeWatchArt} alt="" decoding="async" onError={e=>e.currentTarget.hidden=true}/>}</div>
          <RidgeTerrain step={s.step} enemy={b?.enemy??s.encounter??undefined} sheltered={s.weather.sheltered} strongWind={s.weather.wind==="gust"&&!s.weather.sheltered}/>
          {!b&&<RidgeMap current={routeIndex} route={s.weather.route} hideFuture/>}
          <div className="ridge-caption">
            {!b&&<small>ТЕКУЩАЯ ЦЕЛЬ · {goal}</small>}
            <h2>{b?.enemy.name??s.encounter?.name??s.title}</h2>
            {b?<>
              {b.enemy.phase&&<small>Фаза {b.enemy.phase.number} · {b.enemy.phase.label}</small>}
              <div className="ridge-vitals" aria-label="Состояние боя">
                <label>Герой {b.player.hp}/{b.player.maxHp}<progress max={b.player.maxHp} value={b.player.hp}/></label>
                <label>Противник {b.enemy.hp}/{b.enemy.maxHp}<progress max={b.enemy.maxHp} value={b.enemy.hp}/></label>
                <small>Силы {b.player.stamina}/{b.player.maxStamina}</small>
                {b.player.weaponCondition!=null&&<small>{b.player.weaponCondition===0?"Оружие сломано · можно драться без него":`Прочность оружия: ${b.player.weaponCondition}`}</small>}
              </div>
              <p className="ridge-intent"><b>⚠ {b.enemy.intent.label}</b><span>{b.enemy.intent.tip}{b.opening&&" · Брешь открыта."}</span></p>
            </>:<p>{s.text}</p>}
          </div>
        </section>
        {!b&&s.outcome&&<Outcome084 kind={s.outcome.kind} region="ridge" enemyId={s.outcome.enemyId}/>}
        {!b&&!s.outcome&&s.step==="decision"&&<Outcome084 kind="victory" region="ridge" enemyId="deaf_bellringer"/>}
        {s.suppliesPreview&&<p className="ridge-hint">✚ К бою: повязок {s.suppliesPreview.field_wrap??0}, настоев {s.suppliesPreview.tonic??0}.</p>}
        <p className="ridge-feedback" aria-live="polite">{b?.lastEvent??s.note}</p>
        {actions}
        {!b&&<details className="ridge-clues ridge-map-details story094-context" onToggle={e=>setMapOpen(e.currentTarget.open)}>
          <summary>Открыть рисунок карты</summary>{mapOpen&&<RidgeMapPlate current={routeIndex}/>}
        </details>}
        {s.away&&!b&&(s.weather.hint||actionNotes.length>0)&&<details className="story094-context"><summary>Погода и тропа</summary>
          {s.weather.hint&&<p className="ridge-hint">≋ {s.weather.hint}</p>}
          {actionNotes.map(choice=><p key={choice.id} className="ridge-hint"><b>{choice.label}</b> · {choice.note}</p>)}
        </details>}
        {!b && <VoicePoint token={token} ids={["ridge_witness_note"]} version={s.revision} notices/>}
        {s.clues.length>0&&<details className="ridge-clues story094-context"><summary>Свидетельства · {s.clues.length}</summary><ul>{s.clues.map(clue=><li key={clue}>{clue}</li>)}</ul></details>}
        {s.consequence&&<p>{s.consequence}</p>}{s.reward&&<p className="ridge-reward inv080 inv080-story-trophy" data-inventory-art={inventoryTheme} data-granted={s.step==="complete"}><RidgeTrophy/><span><small>ТРОФЕЙ{s.step==="complete"?" · ×1":""}</small>{s.reward}</span></p>}
      </>}
    </div>
  </main>
}
