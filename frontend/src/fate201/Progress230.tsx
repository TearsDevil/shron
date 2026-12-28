import {useEffect,useRef,useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {useForeground136} from "../lifecycle/foreground136";
import type {CharacterSelf} from "../types/game";
import {freePointForm201} from "./profile201";
import {guideKnown230,observe230,restoreObserved230,restoreNotices230,serializeNotices230,type Observed230,type ProgressNotice230} from "./progress230Model";
import "./progress230.css";

type Progress=NonNullable<CharacterSelf["fate230_progress"]>;
export function FreePoints230({progress}:{progress?:Progress}){
 if(!progress?.unspent)return null;
 return <b className="free230-badge" data-free230-points={progress.unspent}
  aria-label={progress.unspent+" "+freePointForm201(progress.unspent)}>{progress.unspent}</b>;
}

/** Independent visual receipt, no interruption, no network polling. The
 * durable guide completion lives on the server; local high-water marks only
 * avoid redundant decorative announcements after a reload.
 */
export function ProgressNotices230({paused=false}:{paused?:boolean}={}){
 const player=useGameStore(s=>s.snapshot?.me),modal=useGameStore(s=>s.activeModal),toast=useGameStore(s=>s.toast);
 const foreground=useForeground136();
 const [queue,setQueue]=useState<ProgressNotice230[]>([]);
 const observed=useRef<Observed230>(),viewer=useRef<string>(),reminded=useRef(false);
 const pending=useRef<ProgressNotice230[]>([]),restore=useRef<unknown>();
 const progress=player?.fate230_progress,known=player?.fate230_knownTales;
 const guideEligible=!!progress&&!progress.guideSeen&&!guideKnown230(player?.id)&&progress.unspent>0;
 function persist(){
  if(!observed.current||!viewer.current)return;
  try{localStorage.setItem("shron:progress230:"+viewer.current,JSON.stringify(serializeNotices230(observed.current,pending.current)))}catch{}
 }
 function replaceQueue(next:ProgressNotice230[],save=true){
  pending.current=next;setQueue(next);if(save)persist();
 }
 useEffect(()=>{
  if(!player?.id)return;
  if(viewer.current!==player.id){
   viewer.current=player.id;observed.current=undefined;reminded.current=false;restore.current=undefined;replaceQueue([],false);
   try{
    restore.current=JSON.parse(localStorage.getItem("shron:progress230:"+player.id)??"null");
    observed.current=restoreObserved230(restore.current);
   }catch{}
  }
  if(!progress||player.onboarding_step<5)return;
  const restored=restore.current===undefined?[]:restoreNotices230(restore.current,progress,known??[]);
  restore.current=undefined;
  const prior=observed.current;
  const {next,notices}=observe230(prior,progress,known??[]);
  observed.current=next;
  if(guideEligible&&!reminded.current){
   reminded.current=true;
   notices.unshift({kind:"guide",title:"Герой стал опытнее",text:"Свободные очки усиливают характеристики. Коснись имени героя или открой «Сумка → Герой»."});
  }
  if(restored.length||notices.length)replaceQueue([...pending.current,...restored,...notices].slice(-6));
  else if(prior!==next)persist();
 },[player?.id,player?.onboarding_step,progress,known,guideEligible]);
 const item=queue[0];
 const show=!paused&&!!item&&(item.kind!=="guide"||guideEligible)&&viewer.current===player?.id&&foreground&&modal==="NONE"&&!toast&&!!player?.in_home&&player.onboarding_step>=5;
 useEffect(()=>{
  if(!show)return;
  // A hidden window or modal pauses the notice, and a reload restores it
  // unless the full visible interval was actually presented.
  const timer=window.setTimeout(()=>{if(pending.current[0]===item)replaceQueue(pending.current.slice(1));},5200);
  return()=>window.clearTimeout(timer);
 },[show,item]);
 useEffect(()=>{
  if(!guideEligible&&pending.current.some(n=>n.kind==="guide"))replaceQueue(pending.current.filter(n=>n.kind!=="guide"));
 },[guideEligible]);
 if(!show)return null;
 return <aside className="progress230-notice" data-progress230-notice={item.kind} role="status">
   <span aria-hidden="true" className="progress230-sigil">{item.kind==="tale"?"✧":"✦"}</span>
   <div><strong>{item.title}</strong><small>{item.kind==="level"&&item.gain>0&&progress?.unspent===0?"Новый уровень достигнут. Свободные очки уже распределены.":item.text}</small></div>
 </aside>;
}
