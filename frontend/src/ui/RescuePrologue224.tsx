import {useEffect,useState,useRef} from "react";
import {createPortal} from "react-dom";
import {contentAsset147} from "../art/contentAssets147";
import {scene,cue} from "../audio/mixer";
import {SoundSettings} from "../audio/Settings";
import {useForeground136} from "../lifecycle/foreground136";
import "../styles/rescue224.css";

export type RescuePage224={id:string;title?:string;text:string};
export type RescueIntro224={pages:RescuePage224[]};
type Props={intro:RescueIntro224;viewer?:string;busy?:boolean;onComplete:()=>void;prepareNext?:()=>void|(()=>void);replay?:boolean;error?:string;onRetry?:()=>void};
type Visual={background:string;symbol?:string;ambient:string};
type Beat=RescuePage224&{visual:Visual;canonical:string;effect?:string};
export const PRIVATE_PROLOGUE225=import.meta.env.VITE_SHRON225_PRIVATE_ART==="1";
const asset=(file:string)=>"/assets/shron225-private/prologue/"+file+".webp";
const art:Record<string,Visual> = {
 road:{background:"/assets/travel081-private/travel_forest_edge.webp",ambient:"forest"},
 rescue:{background:"/assets/art157a/28_fallen_forest.webp",symbol:"/assets/art157a/03_rescue.webp",ambient:"forest"},
 wake:{background:import.meta.env.VITE_SHRON217_PRIVATE_ART==="1"?"/assets/shron217-private/backgrounds/izba.webp":"/assets/052/day.jpg",ambient:"campfire"},
};
function beats(intro:RescueIntro224):Beat[]{
 const basic=intro.pages.map(p=>({...p,canonical:p.id,visual:art[p.id]??art.road,effect:p.id==="wake"?"door-open":undefined}));
 if(!PRIVATE_PROLOGUE225||!["road","rescue","wake"].every(id=>basic.some(p=>p.id===id)))return basic;
 const b=(id:string,canonical:string,title:string,text:string,file:string,ambient:string,effect?:string):Beat=>({id,canonical,title,text,visual:{background:asset(file),ambient},effect});
 return [
  b("road","road","Чёрный Мор","Дома опустели. Чёрный Мор оставил дороги без голосов.","01_black_plague","rain"),
  b("road02","road","Последняя дорога","Туман затянул лесную дорогу. За деревьями звенел колокол.","02_last_road","rain"),
  b("road03","road","Мор близко","Туман густел. Перед глазами начало темнеть.","03_the_mor_approaches","forest"),
  b("road04","road","Больше нет сил","Ноги подкосились. Земля оказалась совсем близко.","04_collapse","forest","intro225-breath"),
  b("rescue","rescue","Чужая рука","Последнее, что помню, — чьи-то шаги и руки, подхватившие меня у тропы.","05_lantern","forest"),
  b("rescue06","rescue","Под корнями","Сквозь мглу на мгновение проступила крыша.","06_hidden_shelter","forest"),
  b("rescue07","rescue","У порога","Скрипнул засов. Пахнуло дымом.","07_open_door","campfire","door-open"),
  b("wake","wake","Последний очаг","Прошло несколько часов. Холод тянул из-под половиц. Чей-то голос позвал к огню. Я в схроне — и ещё живу.","08_awakening","campfire"),
 ];
}
const storageKey=(viewer:string)=>"shron.rescue224.page."+viewer;
function initialPage(viewer:string|undefined,pages:Beat[]){
 if(!viewer)return 0;
 try{const stored=localStorage.getItem(storageKey(viewer));const index=pages.findIndex(p=>p.id===stored);return Math.max(0,index<0?pages.findIndex(p=>p.canonical===stored):index);}catch{return 0;}
}
export function RescuePrologue224({intro,viewer,busy=false,onComplete,prepareNext,replay=false,error,onRetry}:Props){
 const pages=beats(intro);
 const cinematic=pages.length===8;
 const [page,setPage]=useState(()=>initialPage(replay?undefined:viewer,pages));
 const current=pages[Math.min(page,Math.max(0,pages.length-1))];
 const visual=current?.visual??art.road;
 const title=useRef<HTMLHeadingElement>(null);
 const foreground=useForeground136();
 const [paused,setPaused]=useState(false);
 const [loaded,setLoaded]=useState("");
 const elapsed=useRef(0);
 const last=page>=pages.length-1;
 const [completeBeat,setCompleteBeat]=useState(false);
 // The last illustrated beat has enough reading time for a single exact
 // rig download. It never starts work on all nine looks.
 const prepareRef=useRef(prepareNext);prepareRef.current=prepareNext;
 useEffect(()=>{if(foreground&&last&&!replay)return prepareRef.current?.();},[foreground,last,replay]);
 useEffect(()=>{
  if(!replay&&viewer&&current)try{localStorage.setItem(storageKey(viewer),current.id);}catch{}
 },[current?.id,viewer,replay]);
 useEffect(()=>{
  elapsed.current=0;
  setCompleteBeat(false);
  if(!replay&&current){
   scene("",visual.ambient);
   if(current.effect)cue(current.effect);
  }
  // One beat owns elapsed time, the keyed image and any cue.
 },[current?.id,replay]);
 useEffect(()=>{
  if(!foreground||!cinematic||page>=pages.length-1)return;
  const controller=new AbortController();
  void fetch(contentAsset147(pages[page+1].visual.background),{credentials:"same-origin",signal:controller.signal}).then(async response=>{
   if(!response.ok||!response.body)return;
   const reader=response.body.getReader();
   try{while(!(await reader.read()).done){/* encoded HTTP cache only */}}
   finally{reader.releaseLock();}
  }).catch(()=>{});
  return()=>controller.abort();
 },[current?.id,foreground,cinematic]);
 useEffect(()=>{
  if(!cinematic||!foreground||paused||busy||loaded!==current?.id||completeBeat)return;
  const start=performance.now();
  const timer=window.setTimeout(()=>{
   elapsed.current=4500;
   if(last)setCompleteBeat(true);
   else setPage(value=>Math.min(value+1,pages.length-1));
  },Math.max(0,4500-elapsed.current));
  return()=>{window.clearTimeout(timer);elapsed.current=Math.min(4500,elapsed.current+performance.now()-start);};
 },[current?.id,cinematic,foreground,paused,busy,loaded,completeBeat,last]);
 function change(next:number){
  if(busy)return;
  setPage(next);
  title.current?.focus({preventScroll:true});
 }
 if(!current)return <button type="button" onClick={onComplete} disabled={busy}>Продолжить</button>;
 return <main className="rescue224" data-rescue224={current.id} data-cinematic225={cinematic||undefined} data-cinematic225-paused={paused||!foreground||undefined} aria-label="Первый вечер. Пролог" aria-busy={busy}>
  <div className="rescue224-picture" key={current.id}>
    <img className="rescue224-bg" src={contentAsset147(visual.background)} alt="" decoding="async" onLoad={()=>setLoaded(current.id)} onError={e=>{const fallback=contentAsset147((art[current.canonical]??art.road).background);if(!e.currentTarget.src.endsWith(fallback))e.currentTarget.src=fallback;else setLoaded(current.id);}}/>
  </div>
  <header className="rescue224-head">
   <div><span>С Х Р О Н</span><small>Последний очаг · Пролог</small></div>
   {replay?<button type="button" className="rescue224-skip" aria-label="Закрыть пролог" onClick={onComplete}>Закрыть</button>:<SoundSettings/>}
  </header>
  <section className="rescue224-copy">
   <div className="rescue224-dots" aria-label={`Сцена ${page+1} из ${pages.length}`}>{pages.map((p,i)=><span key={p.id} data-current={i===page||undefined}/>)}</div>
   <div className="rescue224-words" key={current.id} aria-live="polite">
    <h1 ref={title} tabIndex={-1}>{visual.symbol&&<img className="rescue224-sigil" src={contentAsset147(visual.symbol)} alt="" decoding="async"/>}{current.title??"Первый вечер"}</h1><p>{current.text}</p>
   </div>
   {error&&<p className="rescue224-error" role="alert">{error} {onRetry&&<button type="button" onClick={onRetry} disabled={busy}>Сверить</button>}</p>}
   <div className="rescue224-actions">
    {page>0&&<button type="button" aria-label="Предыдущая сцена" onClick={()=>change(page-1)} disabled={busy}>‹</button>}
    {cinematic&&<button type="button" aria-label={paused?"Продолжить показ":"Остановить показ"} aria-pressed={paused} onClick={()=>setPaused(v=>!v)}>{paused?"▶":"Ⅱ"}</button>}
    <button type="button" className="rescue224-primary" data-rescue224-next onClick={last?onComplete:()=>change(page+1)} disabled={busy}>{busy?"Сохраняем…":last?(replay?"Закрыть рассказ":"Создать героя"):"Далее"}</button>
   </div>
   {!replay&&<button type="button" data-rescue224-skip className="rescue224-skip" onClick={onComplete} disabled={busy}>Пропустить вступление</button>}
  </section>
 </main>;
}
export type HearthKind225="embers"|"burning"|"lit";
export function HearthBeat225({kind,onClose}:{kind:HearthKind225;onClose:()=>void}){
 const dialog=useRef<HTMLDialogElement>(null);
 const foreground=useForeground136();
 const [ready,setReady]=useState(false);
 useEffect(()=>{const node=dialog.current,origin=document.activeElement;node?.showModal();return()=>{if(node?.open)node.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};},[]);
 useEffect(()=>{if(!foreground||!ready)return;const timeout=window.setTimeout(onClose,3000);return()=>window.clearTimeout(timeout);},[foreground,ready,onClose]);
 return createPortal(<dialog className="rescue224-replay hearth-beat225" ref={dialog} aria-label="Очаг" data-hearth-beat225={kind} onCancel={e=>{e.preventDefault();onClose();}}>
   <div className="rescue224-picture"><img className="rescue224-bg" alt="" src={contentAsset147(asset(kind==="embers"?"09_last_embers":"10_first_flame"))} onLoad={()=>setReady(true)} onError={()=>setReady(true)}/></div>
   <section><h2>{kind==="embers"?"Последние угли":kind==="lit"?"Первый огонь":"Живой огонь"}</h2><p>{kind==="embers"?"Угли затихают. Печи нужно топливо.":kind==="lit"?"Пламя поднимается. В избе становится теплее.":"Пламя всё ещё горит."}</p><button type="button" onClick={onClose}>Продолжить</button></section>
 </dialog>,document.body);
}
export function RescueReplay224({intro,onClose}:{intro:RescueIntro224;onClose:()=>void}){
 const dialog=useRef<HTMLDialogElement>(null);
 useEffect(()=>{const node=dialog.current,origin=document.activeElement;node?.showModal();return()=>{if(node?.open)node.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};},[]);
 return createPortal(<dialog className="rescue224-replay" ref={dialog} aria-label="Повтор пролога" onCancel={e=>{e.preventDefault();onClose();}}><RescuePrologue224 replay intro={intro} onComplete={onClose}/></dialog>,document.body);
}
