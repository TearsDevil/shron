import assert from "node:assert/strict";
import {test} from "node:test";
import {readFileSync} from "node:fs";
import {wardrobeKit179e,wardrobeSupported179e,wardrobePreviewSlot179e} from "../../frontend/src/ui/wardrobe179e.ts";
import {baseSilhouetteNames252,equipmentBase234s} from "../../frontend/src/ui/itemArt234s.ts";
import {coatNames179d,equippedCoatCode179d} from "../../frontend/src/combat061/hero179dCoat.ts";
import {shoeNames179d,equippedShoes179d} from "../../frontend/src/combat061/hero179dShoes.ts";
import {accessorySpecs179d,equippedAccessories179d} from "../../frontend/src/combat061/hero179dAccessories.ts";
import {rigModel179d} from "../../frontend/src/combat061/hero179dModel.ts";
const names={...coatNames179d,...shoeNames179d,...Object.fromEntries(Object.entries(accessorySpecs179d).map(([c,o])=>[c,o.name]))};
const slots={bast_lapti:"BOOTS",marsh_boots:"BOOTS",hide_coat:"BODY",bark_sign:"NECK",amber_ward_talisman:"NECK",whetstone_strap:"BELT",spiked_club:"MAIN_HAND",iron_cleaver:"MAIN_HAND",bark_buckler:"OFF_HAND"};
const char=JSON.parse(readFileSync(new URL("../../game_data/characters_030.json",import.meta.url),"utf8")).starter_presets;
for(const [id,[name,rarity]] of Object.entries(baseSilhouetteNames252)){
 test(id+": preview and worn canonical base",()=>{
  const base=equipmentBase234s[id],slot=slots[base];
  const row={id,template_code:base,name,category:slot==="MAIN_HAND"?"WEAPON":"ARMOR",quantity:1,durability:40,max_durability:80,quality_score:70,rarity:rarity==="RARE"?"FINE":"ENCHANTED",genetics:{equipment160:id,custom_name:name},equipment160:{id,rarity},equipped_slot:null};
  const prior=JSON.stringify(row);
  assert(wardrobeSupported179e(row,slot));
  for(const p of char){
   const model=rigModel179d(p.gender==="M"?"MALE":"FEMALE",p.id);
   assert(model);
   assert.equal(wardrobePreviewSlot179e(row,slot,model),slot);
  }
  const preview=wardrobeKit179e([row],{id,slot});
  const worn=wardrobeKit179e([{...row,equipped_slot:slot}]);
  assert.deepEqual(preview,worn);
  if(slot==="MAIN_HAND")assert.equal(preview.weapon.code,base);
  if(slot==="OFF_HAND")assert.equal(preview.shield.code,base);
  if(slot==="BODY")assert.equal(equippedCoatCode179d(preview.armor),base);
  if(slot==="BOOTS")assert.equal(equippedShoes179d(preview.armor),base);
  if(slot==="NECK"||slot==="BELT")assert.deepEqual(equippedAccessories179d(preview.visualAccessories),[base]);
  const all=[preview.weapon,preview.shield,...preview.armor,...preview.visualAccessories].filter(Boolean);
  assert.equal(all.length,1);if(names[base])assert.equal(all[0].name,names[base]);
  assert(!wardrobeSupported179e({...row,durability:0},slot));
  if(names[base])for(const bad of [{...row,name:"Иное имя"},{...row,equipment160:{id,rarity:"COMMON"}},{...row,equipment160:undefined}]){
   assert(!wardrobeSupported179e(bad,slot));
  }
  assert.equal(JSON.stringify(row),prior);
 });
}
test("all real variant metadata agrees with the exact catalogue contract",()=>{
 const eq=JSON.parse(readFileSync(new URL("../../game_data/equipment160.json",import.meta.url),"utf8")).items;
 for(const [id,[name,rarity]] of Object.entries(baseSilhouetteNames252)){
  if(id.startsWith("250_"))continue;
  const row=eq.find(x=>x.id===id);
  assert(row);assert.deepEqual([row.base,row.name,row.rarity],[equipmentBase234s[id],name,rarity]);
 }
});
