import {useEffect,useRef,useState} from "react";
import {createPortal} from "react-dom";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {HutSnapshot} from "../types/game";
import {useForeground136,isForeground136} from "../lifecycle/foreground136";
import {useLightCombat138} from "../combat061/combatBudget138";
import {contentAsset147} from "../art/contentAssets147";
import {GameButton,GameWindow} from "./GameUi096";
import {DecisionResult163,type DecisionResult163Data,type DecisionDelta163} from "./DecisionResult163";
import {approvedBuffyAtlas245,buffyAtlasReady245,buffyActivityText245,buffyPlaceText245,type BuffyProjection245,type BuffyOffer245,type BuffyAction245,type BuffyNightReceipt246} from "../game/buffy245Model";
import {Buffy245Actor} from "../game/Buffy245Actor";
import {Buffy246StillActor} from "../game/Buffy246StillActor";
import {buffyStill246,buffyStillSrc246} from "../game/buffy246Visual";
import {buffy246ArtEnabled,knownBuffyNight246,BuffyPortrait246} from "./Buffy246Adornments";
import "./buffy245.css";

// Deadline supplied by server. No local hunger or relationship timer and no
// polling loop. A failed read is not retried until the regular app sync or
// a new server pose. Existing projection clock rejects stale changes.
export function useBuffyPoseRefresh245(cat:BuffyProjection245|null|undefined,visible:boolean,serverTime?:number){
 const foreground=useForeground136(),attempted=useRef<string>();
 useEffect(()=>{
  const due=cat?.activityEndsAt,game=useGameStore.getState();
  if(!foreground||!visible||!due||!Number.isFinite(due)||!game.snapshot)return;
  const key=game.snapshot.me.id+":"+due;
  if(attempted.current===key)return;
  const delay=Math.max(300,(due*1000-(serverTime??Date.now()))+350);
  const timer=window.setTimeout(()=>{
   if(!isForeground136()||!navigator.onLine)return;
   attempted.current=key;void useGameStore.getState().refreshSnapshot223();
  },Math.min(delay,2_147_483_647));
  return ()=>window.clearTimeout(timer);
 },[cat?.activityEndsAt,visible,foreground,serverTime]);
}

/** Contextual world action, not an adventure selection menu. A first-meet
 * offer comes from the current v030 projection, never guessed client-side.
 * Approved static cutouts are real hit targets, or use a concrete text
 * cue if not built/decoded. No static pose is passed off as an animated gait. */
export function Buffy245Presence({cat,offer,staged,covered,disabled,open,start}:{cat?:BuffyProjection245|null;offer?:BuffyOffer245;staged:boolean;covered:boolean;disabled?:boolean;open:()=>void;start:(offer:BuffyOffer245)=>void}){
 const light=useLightCombat138(),foreground=useForeground136();
 const [atlasMissing,setAtlasMissing]=useState(false),[stillMissing,setStillMissing]=useState(false);
 const [spriteReady,setSpriteReady]=useState(false),[stillReady,setStillReady]=useState<string>();
 const stillKey=cat?.activity??"";
 const sprite=!!cat&&foreground&&!light&&!atlasMissing&&buffyAtlasReady245(approvedBuffyAtlas245);
 const still=!!cat&&foreground&&!sprite&&!stillMissing&&buffy246ArtEnabled;
 if(covered||!foreground||(!cat&&!offer))return null;
 return <>{sprite&&cat&&<Buffy245Actor cat={cat} staged={staged} covered={covered} onOpen={()=>{if(!disabled)open()}} onReady={setSpriteReady} onMissing={()=>setAtlasMissing(true)}/>}
 {still&&cat&&<Buffy246StillActor cat={cat} staged={staged} covered={covered} disabled={disabled} cue={offer?.name} open={open} onReady={v=>setStillReady(v?stillKey:undefined)} onMissing={()=>setStillMissing(true)}/>}
 {(!sprite||!spriteReady)&&(!still||stillReady!==stillKey)&&<div className="buffy245-presence" data-buffy245-presence onClick={e=>e.stopPropagation()}>
  {cat?<GameButton type="button" className="buffy245-cue" disabled={disabled} onClick={open} aria-haspopup="dialog">
   <span>{offer?.name??(cat.night246?.offer||cat.night246?.opened?"Разговоры у печи":("Баффи "+(buffyActivityText245[cat.activity]??"здесь")))}</span>{!offer&&<small>{buffyPlaceText245[cat.place]??"в избе"}</small>}
  </GameButton>:offer&&<GameButton tone="primary" disabled={disabled} data-buffy245-offer onClick={()=>start(offer)}>{offer.name}</GameButton>}
 </div>}</>;
}

type Result={text:string;changes:DecisionDelta163[];id?:string;choice?:string};
export function Buffy245Window({cat,offer,close,start,refreshStory}:{cat:BuffyProjection245;offer?:BuffyOffer245;close:()=>void;start:(offer:BuffyOffer245)=>void;refreshStory:()=>void}){
 const lock=useRef(false), mounted=useRef(true),flight=useRef<AbortController>();
 const [nightView,showNight]=useState(false);
 const [busy,wait]=useState(false),[error,setError]=useState(""),[result,setResult]=useState<DecisionResult163Data>(),[resultRevision,setResultRevision]=useState<number>(),[artFailed,failArt]=useState(false),[uncertain,setUncertain]=useState(false);
 useEffect(()=>{mounted.current=true;return()=>{mounted.current=false;flight.current?.abort();}},[]);
 const stillPose=buffyStill246(cat.activity),night=cat.night246;
 useEffect(()=>failArt(false),[stillPose]);
 useEffect(()=>{if(!night)showNight(false)},[!!night]);
 useEffect(()=>{if(nightView)document.querySelector<HTMLElement>("[data-buffy245-window]")?.scrollTo(0,0)},[nightView,night?.revision]);
 async function act(action:BuffyAction245,label:string){
  const game=useGameStore.getState(),current=game.snapshot?.hut.buffy245;
  if(lock.current||!isForeground136()||!game.snapshot||!game.token||!current||current.revision!==cat.revision||!current.actions.some(a=>a.id===action))return;
  lock.current=true;wait(true);setError("");setUncertain(false);
  const token=game.token, id=game.snapshot.me.id, controller=flight.current=new AbortController();
  const timeout=window.setTimeout(()=>controller.abort(),9000);
  try{
   const answer=await request<{result:Result;snapshot:HutSnapshot}>("/hut/buffy/action",token,{action,revision:current.revision},controller.signal);
   const live=useGameStore.getState();
   if(live.snapshot?.me.id!==id||live.token!==token)return;
   if(!live.publishSnapshot223(answer.snapshot))void live.refreshSnapshot223();
   if(mounted.current){
    const r=answer.result;
    setResultRevision(current.revision+1);setResult({id:r.id??`${id}:buffy:${current.revision}:${action}`,title:"Баффи",choice:r.choice??label,text:r.text,changes:Array.isArray(r.changes)?r.changes:[]});
    refreshStory();
   }
  }catch(err){
   if(!mounted.current)return;
   // A timed-out POST may have committed; refresh instead of resending.
   setUncertain(true);setError(controller.signal.aborted?"Ответ не пришёл. Сверьте состояние перед новым действием.":err instanceof Error?err.message:"Действие не подтверждено.");
   void useGameStore.getState().refreshSnapshot223().then(ok=>{if(ok&&mounted.current){setUncertain(false);refreshStory();}});
  }finally{window.clearTimeout(timeout);if(flight.current===controller)flight.current=undefined;lock.current=false;if(mounted.current)wait(false);}
 }
 async function resolveNight(kind:"open"|"choice"|"visit",choice?:string){
  const game=useGameStore.getState(),current=game.snapshot?.hut.buffy245?.night246;
  if(lock.current||!isForeground136()||!game.snapshot||!game.token||!current||current.revision!==night?.revision)return;
  if(kind==="open"&&(!current.offer||current.opened)||kind==="choice"&&(!current.opened||!choice||!current.choices.some(c=>c.id===choice))||kind==="visit"&&!current.shadowOffer)return;
  lock.current=true;wait(true);setError("");setUncertain(false);
  const token=game.token,id=game.snapshot.me.id,controller=flight.current=new AbortController();const timeout=window.setTimeout(()=>controller.abort(),9000);
  try{
   const answer=await request<{result:unknown;snapshot:HutSnapshot}>(`/hut/buffy/night246/${kind}`,token,{revision:current.revision,...(kind==="choice"?{night:current.night,choice}:{})},controller.signal);
   const live=useGameStore.getState();if(live.snapshot?.me.id!==id||live.token!==token)return;
   if(!live.publishSnapshot223(answer.snapshot))void live.refreshSnapshot223();
   if(mounted.current){showNight(true);refreshStory();}
  }catch(err){
   if(!mounted.current)return;
   setUncertain(true);setError(controller.signal.aborted?"Ответ не пришёл. Сверьте состояние перед новым решением.":err instanceof Error?err.message:"Действие не подтверждено.");
   void useGameStore.getState().refreshSnapshot223().then(ok=>{if(ok&&mounted.current){setUncertain(false);refreshStory();}});
  }finally{window.clearTimeout(timeout);if(flight.current===controller)flight.current=undefined;lock.current=false;if(mounted.current)wait(false);}
 }
 async function refresh(){
  if(lock.current)return;lock.current=true;wait(true);setError("");
  try{const ok=await useGameStore.getState().refreshSnapshot223();if(!mounted.current)return;
   if(ok){setUncertain(false);refreshStory();}else setError("Не удалось сверить состояние. Проверьте связь.");
  }finally{lock.current=false;if(mounted.current)wait(false);}
 }
 function nightReceipt(receipt:BuffyNightReceipt246,kind:string){return <div key={kind+":"+night?.revision} className="buffy246-night-receipt">
   {!night?.opened&&kind==="night"&&<BuffyNightPainting246 art={receipt.art} title={receipt.title??"У печи"}/>}
   <DecisionResult163 result={{id:receipt.id??`buffy:night246:${kind}:${night?.revision}`,title:receipt.title??"У печи",text:[receipt.text,receipt.note].filter(Boolean).join("\n"),choice:receipt.choice??"Ночной разговор",changes:receipt.changes??[]}} hideArt fullText/>
   {receipt.ending&&<section aria-label="Развязка"><h3>{receipt.ending.title}</h3><p className="buffy246-night-scene">{receipt.ending.text}</p></section>}
  </div>}
 const showChapter=nightView&&!!night;
 return createPortal(<GameWindow label={showChapter?"Семь ночей у печи":"Баффи"} onClose={close} canClose={!busy} className="buffy245-window" data-buffy245-window>{dismiss=><>
  <GameButton className="wax-close" aria-label="Закрыть" disabled={busy} onClick={dismiss}>✕</GameButton>
  {showChapter&&night?<section className="buffy246-night-card" data-buffy246-night={night.night}>
   <h2>Семь ночей у печи <small>{night.opened?`Ночь ${night.night+1} из ${night.total}`:night.ended||night.night>=night.total?"История завершена":"Последний разговор"}</small></h2>
   {night.opened&&<>
    <h3>{night.title}</h3>
    <BuffyNightPainting246 art={night.art} title={night.title??"У печи"}/>
    <div className="buffy246-night-body">
      <BuffyPortrait246 key={night.portrait245?.src} portrait={night.portrait245}/>
      <p className="buffy246-night-scene">{night.text}</p>
    </div>
   </>}
   {night.receipt&&(night.opened?<details><summary>Предыдущий разговор</summary>{nightReceipt(night.receipt,"night")}</details>:nightReceipt(night.receipt,"night"))}
   {night.shadowReceipt&&nightReceipt(night.shadowReceipt,"shadow")}
   {night.visit&&<p className="buffy246-night-scene">{night.visit}</p>}
   {night.relations?.length?<div className="buffy246-night-relations" aria-label="Отношения">{night.relations.map(r=><p key={r.name}><span>{r.name}</span><b>{r.relation}</b></p>)}</div>:null}
   {error&&<p role="alert" className="buffy245-error">{error}</p>}
   {uncertain&&<GameButton disabled={busy} onClick={()=>void refresh()}>Сверить состояние</GameButton>}
   {night.opened?<div className="buffy246-night-choices">{night.choices.map(c=><GameButton key={c.id} data-buffy246-night-choice={c.id} disabled={busy||uncertain} onClick={()=>void resolveNight("choice",c.id)}>{c.label}</GameButton>)}</div>:night.offer&&<GameButton data-buffy246-night-open tone="primary" disabled={busy||uncertain} onClick={()=>void resolveNight("open")}>Прислушаться к печи</GameButton>}
   {!night.opened&&night.shadowOffer&&<GameButton data-buffy246-night-visit disabled={busy||uncertain} onClick={()=>void resolveNight("visit")}>Послушать голос у очага</GameButton>}
   {!night.opened&&!night.offer&&!night.ended&&night.night<night.total&&<p className="buffy245-note">К этому разговору можно вернуться другой ночью.</p>}
   <GameButton disabled={busy} onClick={()=>showNight(false)}>К Баффи</GameButton>
  </section>:<>
  <h2>Баффи <small>Хозяйка Схрона</small></h2>
  {!artFailed&&<img className={"buffy245-portrait"+(buffy246ArtEnabled?" buffy246-personal-pose":"")} src={contentAsset147(buffy246ArtEnabled?buffyStillSrc246(stillPose):"/assets/buffy245/buffy-0.webp")} alt="Баффи" decoding="async" onError={()=>failArt(true)}/>}
  {night&&(night.offer||night.opened||night.receipt||night.shadowOffer||night.shadowReceipt)&&<GameButton className="buffy246-night-entry" data-buffy246-night-entry tone={night.offer||night.opened||night.shadowOffer?"primary":"quiet"} disabled={busy||uncertain} onClick={()=>{if(night.offer&&!night.opened)void resolveNight("open");else if(night.shadowOffer&&!night.opened&&!night.offer)void resolveNight("visit");else showNight(true)}}>{night.opened?"Продолжить разговор у печи":night.offer?"Прислушаться к печи":night.shadowOffer?"У очага слышен голос":"Последний разговор у печи"}</GameButton>}
  <p className="buffy245-posture">{buffyActivityText245[cat.activity]??"В избе"} {buffyPlaceText245[cat.place]??""}.</p>
  <dl className="buffy245-facts"><div><dt>Настроение</dt><dd>{cat.mood}</dd></div><div><dt>Отношение</dt><dd>{cat.relation}</dd></div><div><dt>Аппетит</dt><dd>{cat.hunger}</dd></div></dl>
  {cat.instruction&&<p>{cat.instruction}</p>}
  {result&&cat.revision<=(resultRevision??cat.revision)?<DecisionResult163 result={result} hideArt fullText/>:cat.lastResult&&<DecisionResult163 hideArt fullText result={{
   id:`buffy:stored:${cat.revision}:${cat.lastAction??""}`, title:"Баффи", text:cat.lastResult,
   choice:({feed:"Угостить",pet:"Погладить",play:"Поиграть",observe:"Понаблюдать"} as Record<BuffyAction245,string>)[cat.lastAction??"observe"],changes:cat.lastChanges??[]}}/>}
  {error&&<p role="alert" className="buffy245-error">{error}</p>}
  {uncertain&&<GameButton disabled={busy} onClick={()=>void refresh()}>Сверить состояние</GameButton>}
  {offer&&<GameButton data-buffy245-offer tone="primary" disabled={busy||uncertain} onClick={()=>start(offer)}>{offer.name}</GameButton>}
  <div className="buffy245-actions">{cat.actions.map(action=><GameButton key={action.id} disabled={busy||uncertain} data-buffy245-action={action.id} onClick={()=>void act(action.id,action.label)}>{action.label}</GameButton>)}</div>
  <p className="buffy245-note">Можно оставить Баффи в покое. Она сама знает, чем заняться.</p>
 </>}</> }</GameWindow>,document.body);
}

function BuffyNightPainting246({art,title}:{art?:string;title:string}){
 const foreground=useForeground136(),[failed,setFailed]=useState(false);useEffect(()=>setFailed(false),[art]);
 if(!foreground||failed||!knownBuffyNight246(art))return null;
 return <img className="buffy246-night-art" data-buffy246-night-art src={contentAsset147(art)} alt={title} width={758} height={502} decoding="async" onError={()=>setFailed(true)}/>;
}
