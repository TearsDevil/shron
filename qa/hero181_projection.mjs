import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {wardrobePreviewSlot179e,wardrobeKit179e,wardrobeSupported179e} from "../frontend/src/ui/wardrobe179e.ts";
import {accessorySpecs179d,equippedAccessories179d} from "../frontend/src/combat061/hero179dAccessories.ts";
import {rigItem179d} from "../frontend/src/combat061/hero179dModel.ts";
const recipes=JSON.parse(readFileSync("game_data/recipes_riddles.json")).recipes;
const codes=["smith_hammer","amber_ward_talisman","forest_snare"];
function row(code,slot=null,extra={}){const recipe=recipes[code]??{name:accessorySpecs179d[code].name,category:accessorySpecs179d[code].category};return {id:code,template_code:code,name:recipe.name,category:recipe.category,quantity:1,durability:62,max_durability:80,equipped_slot:slot,genetics:{},...extra};}
let checks=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"]){
 for(const code of codes){
  const spec=accessorySpecs179d[code], item=row(code);assert(rigItem179d(model,code));assert.equal(item.category,spec.category);
  const other=row("whetstone_strap","BELT");const data=[other,item];const before=JSON.stringify(data);
  assert.equal(wardrobePreviewSlot179e(item,spec.slot,model),spec.slot);
  assert.equal(wardrobePreviewSlot179e(item,"MAIN_HAND",model),undefined);
  const kit=wardrobeKit179e(data,{id:item.id,slot:spec.slot});
  assert(kit.visualAccessories.some(x=>x.code===code));assert.equal(kit.weapon,null);assert.equal(kit.shield,null);
  assert.equal(kit.visualAccessories.some(x=>x.code==="whetstone_strap"),code!=="smith_hammer");
  assert.deepEqual(wardrobeKit179e(data).visualAccessories.map(x=>x.code),["whetstone_strap"]);
  assert.equal(JSON.stringify(data),before);
  const worn=row(code,spec.slot);assert.deepEqual(equippedAccessories179d(wardrobeKit179e([worn]).visualAccessories),[code]);
  for(const invalid of [{...item,category:spec.category==="TOOL"?"ARMOR":"TOOL"},{...item,durability:0},{...item,max_durability:0},{...item,quantity:2},{...item,genetics:{equipment160:"variant"}},{...item,name:"Чужое имя"}]){
   assert.equal(wardrobeSupported179e(invalid,spec.slot),false);
   assert.equal(wardrobePreviewSlot179e(invalid,spec.slot,model),undefined);
  }
  assert.deepEqual(wardrobeKit179e([worn,{...worn,id:"broken",durability:0}]).visualAccessories,[]);
  assert.deepEqual(equippedAccessories179d([{code,name:spec.name,slot:spec.slot,condition:62},{code:"unknown",name:"Другой",slot:spec.slot,condition:0}]),[]);
  checks++;
 }
}
assert(!rigItem179d("male","bark_sign"));assert(!rigItem179d("male","160_frost_ward"));assert(!rigItem179d("male","160_bark_ward"));
console.log(JSON.stringify({checks,exactModels:9,previewMutation:false,duplicateSlots:"suppressed",toolSlots:"BELT/TRAP not hands",variant:"not substituted"}));
