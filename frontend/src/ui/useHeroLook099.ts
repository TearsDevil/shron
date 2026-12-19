import {useCallback,useLayoutEffect,useMemo,useState} from "react";
import type {Battle} from "../combat061/api";
import {equipped099,type Look099,type Pose099,type Loadout099} from "../hero099/rig099";
import {hasApprovedHero099} from "../hero099/HeroRig099";
import {useGameStore} from "../store/useGameStore";
import type {InventoryItem} from "../types/game";

const empty:InventoryItem[]=[];
const visualSlots=["BODY","FEET","MAIN_HAND","OFF_HAND"] as const;

export function useHeroLook099(battle?:Battle,weaponCondition?:number|null):Look099|undefined{
 const preset=useGameStore(s=>s.snapshot?.me.appearance?.preset);
 const gender=useGameStore(s=>s.snapshot?.me.gender);
 const headgear=useGameStore(s=>s.snapshot?.me.appearance?.headgear);
 const items=useGameStore(s=>s.snapshot?.me.inventory??empty);
 const confirmed=battle?.loadout;
 const confirmedModel=battle?.hero?.model;
 const condition=battle?.player.condition?.weapon??weaponCondition;
 return useMemo(()=>{
  if(!preset||!gender||(confirmedModel&&confirmedModel!==(gender==="FEMALE"?"female":"male")))return;
  // Actual inventory has BOOTS and legacy FEET keys; normalize only for art.
  const list=items.filter(i=>i.quantity>0).map(i=>i.equipped_slot==="BOOTS"?{...i,equipped_slot:"FEET"}:i);
  if(visualSlots.some(slot=>list.filter(i=>i.equipped_slot===slot).length>1))return;
  const loadout:Loadout099=equipped099(list,headgear);
  const knownHeadgear=headgear===undefined||headgear==="none"||headgear===loadout.HEADWEAR;
  if(!knownHeadgear)return;
  // A combat projection takes precedence over a stale cabin snapshot.
  if(confirmed){
   const keep=(slot:typeof visualSlots[number],gear:{code:string;condition?:number|null}|null|undefined,wear?:number|null)=>{
    delete loadout[slot];
    if(!gear||(wear??gear.condition)===0)return true;
    const valid=equipped099([{equipped_slot:slot,template_code:gear.code,quantity:1,durability:1,max_durability:1}])[slot];
    if(valid)loadout[slot]=valid;
    return !!valid;
   };
   if(!keep("MAIN_HAND",confirmed.weapon,condition)||!keep("OFF_HAND",confirmed.shield))return;
   delete loadout.BODY;delete loadout.FEET;
   for(const g of confirmed.armor??[]){
    if(g.condition===0)continue;
    const projected=(g as typeof g & {slot?:string}).slot;
    if(projected==="OFF_HAND"&&g.code===confirmed.shield?.code)continue;
    const recorded=projected??list.find(i=>i.template_code===g.code)?.equipped_slot;
    const slot=recorded==="BOOTS"?"FEET":recorded;
    if((slot!=="BODY"&&slot!=="FEET")||loadout[slot]||!keep(slot,g))return;
   }
  }else{
   if(condition===0)delete loadout.MAIN_HAND;
   for(const slot of visualSlots){
    const actual=list.find(i=>i.equipped_slot===slot);
    if(actual&&(actual.max_durability<=0||actual.durability>0)&&!(slot==="MAIN_HAND"&&condition===0)&&!loadout[slot])return;
    if(!actual&&slot==="MAIN_HAND"&&typeof condition==="number"&&condition>0)return;
   }
  }
  return {preset,gender,loadout};
 },[preset,gender,headgear,items,confirmed,confirmedModel,condition]);
}

export function useVisualRig099(look:Look099|undefined,pose:Pose099){
 const valid=look&&hasApprovedHero099(look,pose);
 const key=valid?JSON.stringify([look.preset,look.gender,pose,look.loadout]):undefined;
 const [loaded,setLoaded]=useState<string>();
 useLayoutEffect(()=>{setLoaded(undefined)},[key]);
 const onReady=useCallback((ok:boolean)=>{
  if(key)setLoaded(previous=>ok?key:previous===key?undefined:previous);
 },[key]);
 return {key,shown:!!key&&loaded===key,onReady};
}
