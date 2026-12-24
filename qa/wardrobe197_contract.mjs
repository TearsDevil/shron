/** Integrated 190+191 equipment identity contract: all 33 items × 9 heroes.
 * Uses catalog/real manifest and published derivatives; no generated graphics. */
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {rigModel179d,rigItem179d,normalizeRig179d} from "../frontend/src/combat061/hero179dModel.ts";
import {coatNames179d,coatFilename179d,normalizeCoat179d,equippedCoatCode179d} from "../frontend/src/combat061/hero179dCoat.ts";
import {shoeNames179d,normalizeShoe179d,equippedShoes179d} from "../frontend/src/combat061/hero179dShoes.ts";
import {accessorySpecs179d,normalizeAccessory179d,equippedAccessories179d} from "../frontend/src/combat061/hero179dAccessories.ts";
import {propVariants189,visualProp189} from "../frontend/src/combat061/prop189.ts";
import {wardrobeKit179e,wardrobePreviewSlot179e} from "../frontend/src/ui/wardrobe179e.ts";
const json=p=>JSON.parse(readFileSync(p,"utf8"));
const root="frontend/public/assets";
const names={male:"preset_m_wanderer_0",female:"preset_f_scout_0",hunter:"preset_m_hunter_0",fisher:"preset_f_fisher_0",herbalist:"preset_f_herbalist_0",guardsman:"preset_m_guardsman_0",fisherman:"preset_m_fisherman_0",craftsman:"preset_f_craftsman_0",leatherworker:"preset_f_leatherworker_0"};
const base=json("game_data/recipes_riddles.json").recipes;
base.ridge_wind_cloak={name:"Ветровая накидка",category:"ARMOR",equipped_slot:"CLOAK"};
const catalog=[...Object.entries(base).filter(([,v])=>v.equipped_slot).map(([id,r])=>({id,name:r.name,base:id,slot:r.equipped_slot,category:r.category})),...json("game_data/equipment160.json").items.map(r=>({id:r.id,name:r.name,base:r.base,slot:base[r.base].equipped_slot,category:base[r.base].category,rarity:r.rarity}))];
assert.equal(catalog.length,33);assert.equal(new Set(catalog.map(r=>r.id)).size,33);
const sha=(path)=>createHash("sha256").update(readFileSync(path)).digest("hex");
const baseProps={knotted_cudgel:"043/knotted_cudgel.webp",spiked_club:"043/spiked_club.webp",iron_cleaver:"043/iron_cleaver.webp",marsh_crusher:"../src/combat061/art/gear062/marsh_crusher.webp",hunter_spear:"../src/combat061/art/gear062/hunter_spear.webp",bark_buckler:"../src/combat061/art/gear062/bark_buckler.webp",polearm_pike:"041/polearm_pike.webp",ember_brand:"hero183/ember_brand.webp",bone_fishing_rod:"041/bone_fishing_rod.webp",hearth_torch:"041/hearth_torch.webp",iron_pick_axe:"041/iron_pick_axe.webp"};
const fileForBase=p=>p.startsWith("../src/")?"frontend/"+p.slice(3):root+"/"+p;
const results=[];
for(const [model,preset] of Object.entries(names)){
 assert.equal(rigModel179d(model,preset),model);
 const rig=normalizeRig179d(json(root+"/hero179d/"+model+".json"),model);assert(rig,model);
 assert.equal(sha(root+"/hero179d/"+rig.atlas.src),rig.atlas.sha256);
 const visualHashes=new Set();
 for(const r of catalog){
  const isProp=Object.hasOwn(propVariants189,r.id);
  const code=r.rarity&&!isProp?r.id:r.base;
  assert(rigItem179d(model,code),model+":"+r.id);
  const row={id:r.id,template_code:r.base,name:r.name,category:r.category,quantity:1,durability:30,max_durability:40,equipped_slot:null,genetics:r.rarity?{equipment160:r.id,custom_name:r.name}:{},equipment160:r.rarity?{id:r.id,rarity:r.rarity}:undefined};
  const original=JSON.stringify(row);
  assert.equal(wardrobePreviewSlot179e(row,r.slot,model),r.slot,r.id);
  const preview=wardrobeKit179e([row],{id:r.id,slot:r.slot});
  assert.equal(JSON.stringify(row),original);
  const worn=wardrobeKit179e([{...row,equipped_slot:r.slot}]);assert.deepEqual(preview,worn);
  let hash,type;
  if(Object.hasOwn(coatNames179d,r.id)){
   assert.equal(equippedCoatCode179d(worn.armor),r.id);
   const folder=root+"/hero179r1-coat/",data=normalizeCoat179d(json(folder+coatFilename179d(model,r.id)+".json"),rig,r.id);assert(data,r.id+model);
   hash=sha(folder+data.atlas.src);assert.equal(hash,data.atlas.sha256);type="coat";
  }else if(Object.hasOwn(shoeNames179d,r.id)){
   assert.equal(equippedShoes179d(worn.armor),r.id);
   const folder=root+"/hero179r1-shoes/",data=normalizeShoe179d(json(folder+model+"-"+r.id+".json"),rig,r.id);assert(data,r.id+model);
   hash=sha(folder+data.atlas.src);assert.equal(hash,data.atlas.sha256);type="shoe";
  }else if(Object.hasOwn(accessorySpecs179d,r.id)){
   assert(equippedAccessories179d(worn.visualAccessories).includes(r.id));
   const folder=root+"/hero179r1-accessories/",data=normalizeAccessory179d(json(folder+model+"-"+r.id+".json"),rig,r.id);assert(data,r.id+model);
   hash=sha(folder+data.atlas.src);assert.equal(hash,data.atlas.sha256);type="accessory";
  }else if(isProp){
   const held=r.slot==="MAIN_HAND"?worn.weapon:worn.shield;assert.equal(visualProp189(held,r.slot==="OFF_HAND"),r.id);
   const v=propVariants189[r.id];hash=sha("frontend/public"+v.url);assert.equal(hash,v.sha256);type="variant prop";
  }else{
   const tool=r.category==="TOOL";const held=tool?(r.slot==="MAIN_HAND"?worn.wardrobeProps?.main:worn.wardrobeProps?.off):(r.slot==="MAIN_HAND"?worn.weapon:worn.shield);
   assert.equal(held?.code,r.id);hash=sha(fileForBase(baseProps[r.id]));type=tool?"peace only":"base prop";
  }
  assert(!visualHashes.has(hash),model+" duplicate physical artwork: "+r.id);visualHashes.add(hash);
  results.push({model,preset,id:r.id,type,artHash:hash});
 }
 assert.equal(visualHashes.size,33);
}
assert.equal(results.length,297);
console.log(JSON.stringify({status:"pass",presets:9,items:33,individualHashPerPreset:33,combinations:297,counts:Object.fromEntries([...new Set(results.map(x=>x.type))].map(t=>[t,results.filter(x=>x.type===t).length])),results},null,2));
