import type {Moment} from "./engine.ts";

type Edge={
 mire?:string;chapter?:string;regionId?:string;area?:string;scene?:string;enemy?:number;
 phase?:string;energy:number;hp:number;curse?:number;bleed?:boolean;sick?:boolean;
 bag:Record<string,{qty:number}>;gear?:{name:string;now:number;maximum:number}[];
 event?:{id?:string;clueId?:string};
};
type Return={revision:number;defeated:boolean;injured?:boolean;mireOutcome?:string;loot:readonly {quantity:number}[]};
// Reviewed low-stakes discoveries only: never layer a joke on a survivor,
// funeral, omen, ritual or quest clue just because it has no HP loss.
const everyday=new Set([
 "PROP_042_EVT_OE_04", "PROP_042_EVT_OE_07", "PROP_042_EVT_OE_10", "PROP_042_EVT_OE_12",
 "PROP_042_EVT_OE_16", "PROP_042_EVT_RM_05", "PROP_042_EVT_RM_06", "PROP_042_EVT_RM_09",
 "PROP_042_EVT_BG_07",
]);
const plain=(e?:Edge)=>!e?.mire&&!e?.chapter&&!e?.event?.clueId&&(!e?.event||everyday.has(e.event.id??""));
const search=new Set(["PROP_042_EVT_OE_04:c1","PROP_042_EVT_OE_04:c2","PROP_042_EVT_OE_10:c1"]);
function path(e:Edge):Moment {
 const place=e.regionId??e.area;
 const pool=place==="REG_045_BLACKWOODS"||place==="overgrown_edge"?"travel_forest":
  place==="REG_045_ROTTEN_MIRE"||place==="rotting_marsh"?"travel_swamp":
  place==="REG_045_ABANDONED_GRAVEYARD"||place==="burnt_graveyard"?"travel_cemetery":"travel_other";
 return {pool,rare:e.phase?.toLowerCase()==="night"?"rare_night_path":undefined};
}
export function excursionMoment({action,old,next,returned,maxEnergy,revision}:{action:string;old?:Edge;next?:Edge;returned?:Return;maxEnergy:number;revision:number}):Moment|undefined{
 if(!plain(old)||!plain(next)||/^(side123:|aside129:|weather130:|secret131:|mire146:|mire:|tale:)/.test(action))return;
 if(!next){
  if(!old||returned?.revision!==revision||returned.mireOutcome)return;
  if(returned.defeated)return old.enemy ? {pool:"battle_defeat"}:undefined;
  if(!returned.injured&&action==="home"&&old.energy<=maxEnergy*.25&&!returned.loot.some(i=>i.quantity>0))return {rare:"rare_empty_return_low_energy"};
  return;
 }
 if(next.event||next.enemy)return;
 if(old?.enemy){
  if(action==="strike")return {pool:"battle_win"};
  if(action==="retreat")return {pool:"battle_retreat"};
  return;
 }
 if(old&&(next.hp<old.hp||(!old.sick&&next.sick)||(!old.bleed&&next.bleed)||(next.curse??0)>(old.curse??0)))return;
 if(old){
  if(next.gear?.some(g=>{
   const same=old.gear?.filter(x=>x.name===g.name&&x.maximum===g.maximum);
   return g.now===0&&same?.length===1&&same[0].now>0&&next.gear?.filter(x=>x.name===g.name&&x.maximum===g.maximum).length===1;
  }))return {pool:"gear_broken"};
  const gained=Object.entries(next.bag).some(([id,item])=>item.qty>(old.bag[id]?.qty??0));
  if(search.has((old.event?.id??"")+":"+action))return {pool:gained?"loot_found":"loot_empty"};
  if(gained&&old.event)return {pool:"loot_resource"};
  if(old.event&&/^c\d+$/.test(action))return path(next);
 }
 if(!old&&action.startsWith("depart:"))return path(next);
 if(action==="explore"||action.startsWith("path:"))return path(next);
}
type Hunt={
 status:string;region?:string;applied?:boolean;revision:number;
 combat?:{player:{hp:number;maxHp:number};turnEvents?:readonly {type:string;target:string;before?:number;after?:number;revision:number}[];revision:number};
 receipt?:{loot:readonly {quantity:number}[]};
};
export function huntMoment(old:Hunt,next:Hunt):Moment|undefined {
 if(!next.applied||next.revision!==old.revision+1)return;
 if(old.status==="idle"&&next.status==="tracks"){
  if(next.region==="ridge")return {pool:"travel_ridge"};
  if(next.region==="mire")return {pool:"travel_swamp"};
 }
 if(old.status==="tracks"&&next.status==="found"&&next.receipt?.loot.some(x=>x.quantity>0))return {pool:"loot_resource"};
 if(old.status!=="active")return;
 if(next.status==="victory"){
  const p=next.combat?.player;
  return {pool:"battle_win",rare:p&&p.hp>0&&p.maxHp>0&&p.hp<=p.maxHp*.25?"rare_win_low_hp":undefined};
 }
 if(next.status==="defeat")return {pool:"battle_defeat"};
 if(next.status==="retreated")return {pool:"battle_retreat"};
 if(next.status==="active"&&next.combat?.turnEvents?.some(e=>e.revision===next.combat?.revision&&e.type==="wear"&&e.target==="item"&&(e.before??0)>0&&e.after===0))return {pool:"gear_broken"};
}
