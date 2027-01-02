import React,{useState} from "react";
import {adjust,volume,type Levels} from "./mixer";
import {OwnerReset211A} from "./OwnerReset211A";
import {TutorialReplay211A} from "../ui/TutorialReplay211A";
import {useGameStore} from "../store/useGameStore";

import {isForeground136,useForeground136} from "../lifecycle/foreground136";
import {pendingGameplayWrites702,useGameplayWrites702} from "../lifecycle/gameWrites702";
import {checkVersion702,claimNotice702,clientVersion702,mismatch702,useVersionHealth702,VERSION_NOTICE702,readHealth702} from "../lifecycle/versionHealth702";
import "./version702.css";

// Conservative guard for the few overlays not owned by the game store
// (NPC/Wisdom/help portals): a hidden or unmounted layer is not an action.
function blockedLayer702(){
 return [...document.querySelectorAll<HTMLElement>('dialog[open], [role="dialog"], .modal-backdrop, .ui096-backdrop, .wisdom266-toast, .progress230-notice, [aria-busy="true"]')]
  .some(el=>el.getClientRects().length>0&&getComputedStyle(el).visibility!=="hidden");
}
function mayReload702(safe:boolean){
 const s=useGameStore.getState(),me=s.snapshot?.me;
 return safe&&!!me&&me.in_home===true&&!me.on_road&&me.status==="IDLE"&&!me.sleeping251&&!me.sparks153?.spirit&&!me.fate201_tale_active&&!me.fate201_custody286
  &&!s.isLoading&&s.activeModal==="NONE"&&!s.chroniclePopup&&isForeground136()&&navigator.onLine!==false
  &&pendingGameplayWrites702()===0&&!blockedLayer702();
}

function Versions({safe}:{safe:boolean}){
 const health=useVersionHealth702(),foreground=useForeground136(),writes=useGameplayWrites702();
 const server=health.kind==="known"?health.server:health.kind==="checking"?"Сверяем…":health.kind==="unavailable"?"Нет связи":"Ожидаем связи";
 const mismatch=mismatch702(health),canReload=foreground&&!writes&&!!mismatch&&mayReload702(safe);
 React.useEffect(()=>{if(foreground)checkVersion702()},[foreground]);
 return <div style={{fontSize:13,lineHeight:1.4}} data-versions702={health.kind}>
   <div role="status">Клиент {clientVersion702} · Сервер {server}</div>
   {mismatch&&<><button type="button" style={{minHeight:44}} disabled={!canReload}
    onClick={()=>{if(mismatch702(readHealth702())&&mayReload702(safe))location.reload()}}>Перезагрузить игру</button>
    {!canReload&&<small>Завершите текущее действие и вернитесь в безопасное место.</small>}</>}
 </div>;
}

const labels:Record<keyof Levels,string>={music:"Музыка",ambient:"Окружение",effects:"Эффекты",ui:"Интерфейс"};
export function SoundSettings({reloadSafe702=false}:{reloadSafe702?:boolean}={}){
  const [open,show]=useState(false);
  const [values,set]=useState(volume);
  const [replayOpen,setReplayOpen]=useState(false);
  const completed=useGameStore(s=>(s.snapshot?.me.onboarding_step??0)>0);
  const health=useVersionHealth702(),foreground=useForeground136(),writes=useGameplayWrites702();
  const toast=useGameStore(s=>s.toast),modal=useGameStore(s=>s.activeModal);
  // Exactly one non-modal hint per confirmed client/server mismatch. Let
  // other gameplay notices finish and never interrupt action or battle.
  React.useEffect(()=>{
    const current=useGameStore.getState();
    if(!reloadSafe702||!foreground||writes!==0||open||modal!=="NONE"||!mismatch702(health)){
      if(current.toast===VERSION_NOTICE702)current.clearToast();
      return;
    }
    if(current.toast)return;
    // A closing game window animates briefly after the store's modal state
    // becomes NONE. Recheck actual visibility once after that transition.
    // This is not a health poll and never delays an action.
    const timer=window.setTimeout(()=>{
      const latest=useGameStore.getState(),server=mismatch702(readHealth702());
      if(!latest.toast&&server&&mayReload702(reloadSafe702)&&claimNotice702(server))
        latest.showToast(VERSION_NOTICE702);
    },240);
    return()=>window.clearTimeout(timer);
  },[health,foreground,writes,open,modal,reloadSafe702,toast]);
  React.useEffect(()=>()=>{const current=useGameStore.getState();if(current.toast===VERSION_NOTICE702)current.clearToast()},[]);

  return <>
    <button type="button" className="music-key" data-safe-reload702={reloadSafe702||undefined} aria-label="Настроить звук" aria-expanded={open} onClick={()=>show(!open)}>♫</button>
    {open && <section style={{maxHeight:"70dvh",overflowY:"auto"}} className="sound-settings" aria-label="Звук">
      {(Object.keys(labels) as (keyof Levels)[]).map(channel=>
        <label key={channel}>{labels[channel]} · {values[channel]}%
          <input aria-label={labels[channel]} type="range" min="0" max="100" value={values[channel]}
            onChange={e=>{adjust(channel,e.target.valueAsNumber);set(volume())}}/>
        </label>)}
      <Versions safe={reloadSafe702&&!replayOpen}/>{completed&&<button type="button" onClick={()=>setReplayOpen(true)}>Повторить обучение</button>}<OwnerReset211A/><button onClick={()=>show(false)}>Готово</button>
    </section>}
    {replayOpen&&<TutorialReplay211A onClose={()=>setReplayOpen(false)}/>}
  </>;
}
