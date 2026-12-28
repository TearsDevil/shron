import type {CraftingBook,InventoryItem} from "../types/game";
import {materialRows220,type RecipeMaterial220} from "./presentation220.ts";

export type Replacement249={name:string;rows:RecipeMaterial220[];lock?:string|null};
type GearOffer249={id:string;name:string;cost:RecipeMaterial220[];lock?:string|null};

/** Match maintenance's spendable resource rules; no priced fallback when a quote is absent. */
export function repairQuote249(item:InventoryItem,inventory:readonly InventoryItem[]){
 const stock=new Map<string,number>();
 for(const i of inventory)if(i.category==="RESOURCE"&&!i.equipped_slot&&i.quantity>0)
  stock.set(i.template_code,(stock.get(i.template_code)??0)+i.quantity);
 const rows=Object.entries(item.repair_cost??{}).map(([code,quantity])=>({code,quantity,have:stock.get(code)??0}));
 return {rows,stock,ready:rows.length>0&&rows.every(r=>r.have>=r.quantity)};
}

/** Comparison only: known recipes, not an offer to recreate rolled properties. */
export function replacements249(item:InventoryItem,book:CraftingBook,gear:readonly GearOffer249[],stock:ReadonlyMap<string,number>,bench:number):Replacement249[]{
 const variant=item.equipment160?.id??item.genetics.equipment160;
 if(variant)return gear.filter(r=>r.id===variant&&r.cost.length>0).map(r=>({name:r.name,rows:r.cost,lock:r.lock}));
 return book.catalog.filter(r=>r.code===item.template_code).map(r=>{
  const job=book.jobs.find(j=>j.id===r.job);
  const lock=bench<r.level?"Нужен верстак "+r.level:!job||job.rank<r.need?"Нужно мастерство: "+(job?.name??"ремесло")+" "+r.need:null;
  return {name:r.name,rows:materialRows220(r.slots,stock),lock};
 }).filter(r=>r.rows.length>0);
}
