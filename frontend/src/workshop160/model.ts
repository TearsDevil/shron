import type {InventoryItem} from "../types/game";
import type {HuntEnemy} from "../hunt087/api";

export type Need160={code:string;quantity:number};
export type TrackedRecipe160={recipeId:string;name:string;needs:Need160[]};
export type Admission160={owner:string;roads:string[];trails:string[];foes:HuntEnemy[];completed:number};
export type Source160={
 location:string;kind:"road"|"trail"|"success"|"rareSearch"|"forage"|"hunt"|"huntTrack"|"trophy";
 title?:string;time?:string[];completed?:number;stamina?:number;cost?:Record<string,number>;tool?:string;foe?:string;
};
export type SourceIndex160={
 labels:Record<string,string>;locations:Record<string,string>;sources:Record<string,Source160[]>;
 trophyFoes:Record<string,string>;salvage:Record<string,boolean>;
};

export function cleanTrack160(value:unknown):TrackedRecipe160|null{
 if(!value||typeof value!=="object")return null;
 const row=value as Partial<TrackedRecipe160>;
 if(typeof row.recipeId!=="string"||!row.recipeId||row.recipeId.length>240
   ||typeof row.name!=="string"||!row.name||row.name.length>150||!Array.isArray(row.needs)||!row.needs.length||row.needs.length>24)return null;
 const totals=new Map<string,number>();
 for(const part of row.needs){
   if(!part||typeof part.code!=="string"||!/^[-_A-Za-z0-9]{1,90}$/.test(part.code)||!Number.isInteger(part.quantity)||part.quantity<=0||part.quantity>1000)return null;
   totals.set(part.code,(totals.get(part.code)??0)+part.quantity);
   if(totals.get(part.code)!>1000)return null;
 }
 return {recipeId:row.recipeId,name:row.name,needs:Array.from(totals,([code,quantity])=>({code,quantity}))};
}
export function needProgress160(needs:Need160[],items:InventoryItem[],trophyFoes:Record<string,string>={}){
 const totals=new Map<string,number>();
 for(const item of items){
   if(item.equipped_slot||!Number.isFinite(item.quantity)||item.quantity<=0)continue;
   if(item.category!=="RESOURCE"&&(item.category!=="QUEST"||!trophyFoes[item.template_code]||item.genetics.huntTrophy!==trophyFoes[item.template_code]))continue;
   // Trophies are quest-category held items with exact server provenance.
   if(item.template_code.startsWith("hunt_trophy_")&&(item.category!=="QUEST"||!trophyFoes[item.template_code]
      ||item.genetics.huntTrophy!==trophyFoes[item.template_code]))continue;
   totals.set(item.template_code,(totals.get(item.template_code)??0)+item.quantity);
 }
 const rows=needs.map(part=>({...part,have:totals.get(part.code)??0}));
 const quantity=rows.reduce((n,r)=>n+r.quantity,0),collected=rows.reduce((n,r)=>n+Math.min(r.have,r.quantity),0);
 return {rows,quantity,collected,complete:quantity>0&&quantity===collected};
}
export function accessibleSources160(index:SourceIndex160|null,admission:Admission160|null,code:string){
 if(!index||!admission)return [];
 const foes=admission.foes??[];
 return (index.sources[code]??[]).filter(row=>{
   if(row.kind==="road")return admission.roads.includes(row.location)&&(row.completed??0)<=admission.completed;
   if(row.kind==="hunt"||row.kind==="trophy")return foes.some(f=>f.id===row.foe&&(f.region==="mire"?"swamp_gate":"belltower")===row.location);
   if(row.kind==="huntTrack")return foes.some(f=>(f.region==="mire"?"swamp_gate":"belltower")===row.location);
   return admission.trails.includes(row.location);
 });
}
