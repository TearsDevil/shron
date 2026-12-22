import {useGameStore} from "../store/useGameStore";
import {openEquipment093} from "./modalIntent128";
import type {InventoryItem} from "../types/game";
export type GearWarning160={code:string;label:string;recipeCode:string;action:"craft"|"repair";itemId?:string};
let workbenchFocus:{action:"craft"|"repair";recipeCode?:string;itemId?:string}|undefined;
let bagFocus:string|undefined;
export function pendingWorkbenchFocus160(){const value=workbenchFocus;workbenchFocus=undefined;return value;}
export function pendingBagFocus160(){const value=bagFocus;bagFocus=undefined;return value;}
export function gearWarnings160(items:readonly InventoryItem[]):GearWarning160[]{
 const warnings:GearWarning160[]=[];
 for(const [slot,category,kind,word,recipe] of [["MAIN_HAND","WEAPON","weapon","оружие","knotted_cudgel"],["BODY","ARMOR","armor","нательная броня","hide_coat"]] as const){
  const item=items.find(i=>i.quantity>0&&i.equipped_slot===slot&&i.category===category);
  if(!item)warnings.push({code:kind+"_missing",label:"Не надето: "+word,recipeCode:recipe,action:"craft"});
  else if(item.max_durability>0&&item.durability<=0)warnings.push({code:kind+"_broken",label:"Сломано: "+item.name,recipeCode:item.template_code,action:"repair",itemId:item.id});
 }
 return warnings;
}
export function openGearPrep160(warning:GearWarning160){
 const items=useGameStore.getState().snapshot?.me.inventory??[];
 if(warning.action==="repair"){
  // Repair the exact worn piece, even if another variant has the same canonical code.
  const relevant=items.find(i=>i.quantity>0&&i.id===warning.itemId&&i.max_durability>0&&i.durability<i.max_durability)
    ??(!warning.itemId?items.find(i=>i.quantity>0&&i.template_code===warning.recipeCode&&i.max_durability>0&&i.durability<i.max_durability):undefined);
  workbenchFocus={action:"repair",recipeCode:warning.recipeCode,itemId:relevant?.id};
  useGameStore.getState().setActiveModal("WORKBENCH");
  return;
 }
 const relevant=items.find(i=>i.quantity>0&&i.id===warning.itemId)
   ??items.find(i=>i.quantity>0&&i.template_code===warning.recipeCode&&!i.equipped_slot&&i.durability>0&&["ARMOR","WEAPON"].includes(i.category))
   ??items.find(i=>i.quantity>0&&!i.equipped_slot&&i.durability>0&&(warning.code==="weapon_missing"?i.category==="WEAPON":warning.code==="armor_missing"?i.template_code==="hide_coat":warning.code==="shield_missing"?i.template_code==="bark_buckler":false));
 if(relevant){bagFocus=relevant.id;openEquipment093();return;}
 workbenchFocus={action:warning.action,recipeCode:warning.recipeCode};useGameStore.getState().setActiveModal("WORKBENCH");
}
