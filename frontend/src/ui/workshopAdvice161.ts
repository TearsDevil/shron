import type {CraftingBook,InventoryItem} from "../types/game";
import type {EquipmentRecipe160,WorkshopFocus160} from "./Workshop160";

type GearBook={recipes:EquipmentRecipe160[];upgrades?:EquipmentRecipe160[]};
type Pattern=CraftingBook["catalog"][number];
export type Advice161={text:string;action:string;focus?:WorkshopFocus160;equip?:{item:InventoryItem;kind:string}};
export function advice161(items:InventoryItem[],book:CraftingBook|null|undefined,gear:GearBook|null|undefined,bench:number):Advice161|undefined{
 if(!book)return;
 const available=items.filter(i=>i.quantity>0);
 const stock=(code:string)=>available.filter(i=>i.category==="RESOURCE"&&i.template_code===code).reduce((n,i)=>n+i.quantity,0);
 const nativeReady=(r:Pattern)=>r.level<=bench&&(book.jobs.find(j=>j.id===r.job)?.rank??0)>=r.need;
 const recipeKey=(r:Pattern)=>r.code+":"+r.slots.join(",");
 const lack=(r:Pattern)=>[...new Set(r.slots.filter((c):c is string=>!!c))].filter(c=>stock(c)<r.slots.filter(s=>s===c).length);
 const chooseNative=(code:string)=>book.catalog.filter(r=>r.code===code).sort((a,b)=>Number(nativeReady(b))-Number(nativeReady(a))||lack(a).length-lack(b).length)[0];
 const repairable=(i:InventoryItem)=>!!i.equipment160?.repair_cost||book.catalog.some(r=>r.code===i.template_code&&r.cost.length>0);
 const repair=(item:InventoryItem,text:string):Advice161=>({text,action:"Починить",focus:{mode:"repair",repairId:item.id}});
 const equipOrRecipe=(slot:string,kind:string,base:string,text:string):Advice161|undefined=>{
  const item=available.find(i=>i.equipped_slot===slot&&i.category===(slot==="MAIN_HAND"?"WEAPON":"ARMOR"));
  if(item&&item.durability>0)return;
  if(item&&repairable(item))return repair(item,"Сломано: "+item.name+".");
  const spare=available.find(i=>!i.equipped_slot&&i.durability>0&&
    (slot==="MAIN_HAND"?i.category==="WEAPON":i.template_code===base));
  if(spare)return {text:text+" В рюкзаке есть "+spare.name+".",action:"Надеть",equip:{item:spare,kind}};
  const better=gear?.recipes.find(r=>r.ready&&r.slot===slot&&r.category===(slot==="MAIN_HAND"?"WEAPON":"ARMOR"));
  if(better)return {text:text+" Можно собрать: "+better.name+".",action:"К рецепту",focus:{mode:"craft",area:"gear",recipe:better.id}};
  const r=chooseNative(base);
  if(!r)return;
  return {text:text+" Можно собрать: "+r.name+".",action:"К рецепту",focus:{mode:"craft",area:"native",job:r.job,recipe:recipeKey(r)}};
 };
 const weapon=equipOrRecipe("MAIN_HAND","weapon_missing","knotted_cudgel","Нет исправного оружия.");
 if(weapon)return weapon;
 const armor=equipOrRecipe("BODY","armor_missing","hide_coat","Нет исправной нательной брони.");
 if(armor)return armor;
 const worn=available.find(i=>i.equipped_slot&&i.max_durability>0&&i.durability/i.max_durability<=.35&&repairable(i));
 if(worn)return repair(worn,"Снаряжение изношено: "+worn.name+" · "+worn.durability+"/"+worn.max_durability+".");
 const upgrade=gear?.upgrades?.find(r=>r.ready&&r.upgrade_item_id);
 if(upgrade)return {text:"Собраны материалы для улучшения: "+upgrade.name+".",action:"Улучшить",focus:{mode:"upgrade",area:"gear",recipe:upgrade.id+":"+upgrade.upgrade_item_id}};
 const trophy=gear?.recipes.find(r=>!r.lock&&r.workbench_level!==null&&r.cost.filter(m=>m.quantity>m.have).length===1&&r.cost.some(m=>m.code.startsWith("hunt_trophy_")&&m.quantity-m.have===1));
 if(trophy){
   const missing=trophy.cost.find(m=>m.quantity>m.have)!;
   return {text:"До изделия «"+trophy.name+"» не хватает одного трофея: "+missing.name+".",action:"Где добыть",focus:{mode:"craft",area:"gear",recipe:trophy.id,material:missing.code}};
 }
 const ready=gear?.recipes.find(r=>r.ready&&!available.some(i=>i.equipment160?.id===r.id));
 if(ready)return {text:"Материалы собраны: "+ready.name+".",action:"К рецепту",focus:{mode:"craft",area:"gear",recipe:ready.id}};
 return;
}
