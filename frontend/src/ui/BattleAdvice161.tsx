import {useEffect} from "react";
import {create} from "zustand";
import {GameButton} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {useGameStore} from "../store/useGameStore";
import {openGearPrep160} from "./gearPrepIntent160";
import type {CharacterSelf} from "../types/game";
import {battleTrigger161,homeAdvice161,outcomeAdvice161,rememberResult161,readyResultAtHome161,dismissResult161,type Pending161,type AdviceState161,type Advice161,type Outcome161,type ProjectedGear161} from "./battleAdviceModel161";
import "./battleAdvice161.css";

const useAdvice161=create<AdviceState161>(()=>({}));
export const useBattleAdvice161=(viewer:string)=>useAdvice161(s=>s.pending?.viewer===viewer?s.pending:undefined);
export function rememberAdvice161(viewer:string,key:string){
 const current=useAdvice161.getState(),next=rememberResult161(current,viewer,key);
 if(next!==current)useAdvice161.setState(next);
}
export function readyAdviceAtHome161(me:Pick<CharacterSelf,"id"|"in_home"|"on_road"|"status">){
 const current=useAdvice161.getState(),next=readyResultAtHome161(current,me);
 if(next!==current)useAdvice161.setState(next);
}
export function dismissAdvice161(pending:Pending161){
 const current=useAdvice161.getState(),next=dismissResult161(current,pending);
 if(next!==current)useAdvice161.setState(next);
}

export function BattleAdvice161({resultKey,result,vitals,gear,damaged}:{resultKey:string;result:Outcome161;vitals?:{hp?:number;maxHp?:number};gear?:ProjectedGear161|null;damaged?:boolean}){
 const viewer=useGameStore(s=>s.snapshot?.me.id);
 const reason=battleTrigger161(result,vitals);
 useEffect(()=>{if(viewer&&reason)rememberAdvice161(viewer,resultKey)},[viewer,reason,resultKey]);
 if(!reason)return null;
 return <aside className="battle161-tip" data-battle-advice161={reason}><TravelIcon name="note"/><p><strong>Совет мастера</strong> {outcomeAdvice161(reason,gear,damaged)}</p></aside>;
}

/** Home-only panel. Parent owns safe-return and modal visibility gates. Advice does not submit a command. */
export function HomeAdvice161({pending,advice,disabled,onOpen}:{pending:Pending161;advice:Advice161;disabled:boolean;onOpen:()=>void}){
 return <aside className="home161-tip" aria-label="Совет мастера после боя" data-battle-advice161="home">
  <GameButton className="home161-action" disabled={disabled} onClick={onOpen} icon={<TravelIcon name="note"/>}>
   <small>Совет мастера</small><span>{advice.label}{!disabled?<b> {advice.actionLabel} ›</b>:<b> После отдыха.</b>}</span>
  </GameButton>
  <button type="button" className="home161-dismiss" aria-label="Скрыть совет мастера" onClick={()=>dismissAdvice161(pending)}>✕</button>
 </aside>;
}
export function currentHomeAdvice161(){return homeAdvice161(useGameStore.getState().snapshot?.me.inventory??[]);}
export function openCurrentHomeAdvice161(){
 const me=useGameStore.getState().snapshot?.me;
 if(!me||me.in_home!==true||me.on_road===true||me.status!=="IDLE"||me.sparks153?.spirit)return;
 const advice=currentHomeAdvice161();
 if(advice.warning)openGearPrep160(advice.warning);
 else useGameStore.getState().setActiveModal("BAG");
}
