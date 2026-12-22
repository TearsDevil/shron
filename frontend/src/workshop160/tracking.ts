import {useEffect,useMemo} from "react";
import {create} from "zustand";
import {useGameStore} from "../store/useGameStore";
import type {InventoryItem} from "../types/game";
import {cleanTrack160,needProgress160,accessibleSources160,type Admission160,type TrackedRecipe160,type SourceIndex160} from "./model";
export type {Need160,TrackedRecipe160,Admission160} from "./model";
export {needProgress160,accessibleSources160} from "./model";
type State={owner:string|null;tracked:TrackedRecipe160|null;admission:Admission160|null;index:SourceIndex160|null;sourceFailed:boolean};
const useStore160=create<State>(()=>({owner:null,tracked:null,admission:null,index:null,sourceFailed:false}));
const emptyInventory:InventoryItem[]=[];
const key160=(owner:string)=>"shron:recipe160:"+owner;
function loadFor160(owner:string|undefined){
 if(!owner||useStore160.getState().owner===owner)return;
 let saved:TrackedRecipe160|null=null;
 try {saved=cleanTrack160(JSON.parse(localStorage.getItem(key160(owner))||"null"));} catch { /* storage may be restricted */ }
 // Source metadata is shared static content; admission is always scoped.
 useStore160.setState({owner,tracked:saved,admission:null});
}
export function trackRecipe160(owner:string,recipe:TrackedRecipe160|null){
 loadFor160(owner);
 const tracked=cleanTrack160(recipe);
 useStore160.setState({tracked});
 try{if(tracked)localStorage.setItem(key160(owner),JSON.stringify(tracked));else localStorage.removeItem(key160(owner));}catch{/* Same session still works. */}
}
export function finishTracked160(owner:string,recipeId:string){
 const state=useStore160.getState();
 if(state.owner===owner&&state.tracked?.recipeId===recipeId)trackRecipe160(owner,null);
}
export function useTrackedRecipe160(){
 const owner=useGameStore(s=>s.snapshot?.me.id);
 const tracked=useStore160(s=>s.owner===owner?s.tracked:null);
 useEffect(()=>loadFor160(owner),[owner]);
 return tracked;
}
export function publishAdmission160(admission:Admission160){
 loadFor160(admission.owner);
 const before=useStore160.getState().admission;
 if(JSON.stringify(admission)!==JSON.stringify(before))useStore160.setState({admission});
}
let loading:Promise<void>|undefined;
function loadIndex160(){
 if(useStore160.getState().index||loading)return;
 // No startup network/JS for somebody who never opens material guidance.
 useStore160.setState({sourceFailed:false});
 loading=import("./sources160.json").then(m=>{useStore160.setState({index:m.default as unknown as SourceIndex160});})
   .catch(()=>{useStore160.setState({sourceFailed:true});}).finally(()=>{loading=undefined});
}
export function useSourceIndex160(active:boolean){
 const index=useStore160(s=>s.index),failed=useStore160(s=>s.sourceFailed);
 useEffect(()=>{if(active&&!index&&!failed)loadIndex160();},[active,index,failed]);
 return {index,failed,retry:loadIndex160};
}
export function useAdmission160(){
 const owner=useGameStore(s=>s.snapshot?.me.id);
 return useStore160(s=>s.admission?.owner===owner?s.admission:null);
}
export function useTrackingProgress160(){
 const tracked=useTrackedRecipe160();
 const items=useGameStore(s=>tracked?s.snapshot?.me.inventory??emptyInventory:emptyInventory);
 const {index}=useSourceIndex160(!!tracked);
 const admission=useAdmission160();
 const offers=useGameStore(s=>tracked?.recipeId.startsWith("trade168:")?s.snapshot?.hut.peddler_stock:undefined);
 const community=tracked?.recipeId.startsWith("needs170:");
 const deposit=useGameStore(s=>tracked?.recipeId.startsWith("trade168:")||community?s.snapshot?.hut.bulk_deposit_materials:undefined);
 const needState=useGameStore(s=>community?s.snapshot?.hut.needs170:undefined);
 useEffect(()=>{
  if(!community||!tracked||!admission?.owner)return;
  if(!needState?.active||needState.id!==tracked.recipeId.slice(9)){finishTracked160(admission.owner,tracked.recipeId);}
 },[community,tracked,needState,admission?.owner]);
 const progress=useMemo(()=>{
  const needs=community&&needState&&needState.id===tracked?.recipeId.slice(9)&&needState.remaining?Object.entries(needState.remaining).filter(([,n])=>n>0).map(([code,quantity])=>({code,quantity})):tracked?.needs??[];
  if(!tracked?.recipeId.startsWith("trade168:")&&!community)return needProgress160(needs,tracked?items:emptyInventory,index?.trophyFoes);
  // Server quote is the exact transactional ordinary-stack count. If the
  // rotating offer has disappeared, use depositable totals, never custom gear.
  const offer=offers?.[tracked!.recipeId.slice(9)];
  const rows=needs.map(part=>{
   const ordinary=items.filter(i=>i.template_code===part.code&&i.category==="RESOURCE"&&!i.equipped_slot&&i.quantity>0
    &&Object.keys(i.genetics??{}).every(k=>k==="custom_name")&&(!i.genetics.custom_name||i.genetics.custom_name===part.code||i.genetics.custom_name===index?.labels[part.code]
       ||part.code==="bast"&&i.genetics.custom_name==="Лыко")).reduce((n,i)=>n+i.quantity,0);
   return {...part,have:offer?.price_code===part.code&&offer.owned!==undefined?offer.owned:deposit?.[part.code]??ordinary};
  });
  const quantity=rows.reduce((n,r)=>n+r.quantity,0),collected=rows.reduce((n,r)=>n+Math.min(r.have,r.quantity),0);
  return {rows,quantity,collected,complete:quantity>0&&quantity===collected};
 },[tracked,items,index,offers,deposit,community,needState]);
 const stops=useMemo(()=>[...new Set(progress.rows.filter(r=>r.have<r.quantity).flatMap(r=>accessibleSources160(index,admission,r.code).map(s=>s.location)))],[index,admission,progress]);
 return {tracked,index,admission,progress,stops};
}
