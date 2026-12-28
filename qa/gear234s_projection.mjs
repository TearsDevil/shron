import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {wardrobeKit179e,wardrobePreviewSlot179e,wardrobeSupported179e} from '../frontend/src/ui/wardrobe179e.ts';
import {equippedAccessories179d,accessorySpecs179d} from '../frontend/src/combat061/hero179dAccessories.ts';
import {equippedCoatCode179d} from '../frontend/src/combat061/hero179dCoat.ts';
import {equippedShoes179d} from '../frontend/src/combat061/hero179dShoes.ts';
const recipe=JSON.parse(readFileSync('game_data/recipes_riddles.json')).recipes;
const tiers={TRASH:'Хлам',COMMON:'Обычное',FINE:'Добротное',ENCHANTED:'Заговорённое',MYTHIC:'Мифическое'};
const models=['male','female','hunter','fisher','herbalist','guardsman','fisherman','craftsman','leatherworker'];
const fit={rawhide_satchel:'BACK',hide_coat:'BODY',marsh_boots:'BOOTS',whetstone_strap:'BELT',amber_ward_talisman:'NECK',forest_snare:'TRAP',knotted_cudgel:'MAIN_HAND',bark_buckler:'OFF_HAND'};
function row(code,rarity){const r=recipe[code],name=tiers[rarity]+': '+r.name;return {id:code,template_code:code,name,category:r.category,quantity:1,equipped_slot:fit[code],durability:48,max_durability:60,quality_score:80,rarity,genetics:{custom_name:name,stats:r.base_stats,materials:Object.values(r.slots)}}}
for(const model of models)for(const tier of Object.keys(tiers)){
 const rows=Object.keys(fit).map(code=>row(code,tier)),before=JSON.stringify(rows);
 const kit=wardrobeKit179e(rows);
 assert.deepEqual(equippedAccessories179d(kit.visualAccessories).sort(),['amber_ward_talisman','forest_snare','rawhide_satchel','whetstone_strap'].sort());
 assert.equal(equippedCoatCode179d(kit.armor),'hide_coat');assert.equal(equippedShoes179d(kit.armor),'marsh_boots');
 assert.equal(kit.weapon.code,'knotted_cudgel');assert.equal(kit.shield.code,'bark_buckler');
 for(const item of rows){const unworn={...item,equipped_slot:null};assert.equal(wardrobePreviewSlot179e(unworn,fit[item.template_code],model),fit[item.template_code]);}
 assert.equal(JSON.stringify(rows),before);
}
const bag=row('rawhide_satchel','FINE');
for(const invalid of [{...bag,rarity:'COMMON'},{...bag,name:bag.name+'!'}, {...bag,durability:0}, {...bag,quantity:2}, {...bag,category:'TOOL'}, {...bag,genetics:{...bag.genetics,equipment160:'unknown'}}]){
 assert(!wardrobeSupported179e(invalid,'BACK'));assert.deepEqual(wardrobeKit179e([invalid]).visualAccessories,[]);
}
assert.deepEqual(wardrobeKit179e([bag,{...bag,id:'duplicate',durability:0}]).visualAccessories,[]);
assert.deepEqual(wardrobeKit179e([{...bag,equipped_slot:null}]).visualAccessories,[]);
assert.equal(wardrobeKit179e([{...bag,equipped_slot:null}],{id:bag.id,slot:'BACK'}).visualAccessories[0].name,accessorySpecs179d.rawhide_satchel.name);
console.log(JSON.stringify({modelTierCombinations:45,equipment:'eight authentic crafted layers',invalid:'suppressed',preview:'local/read-only',unequip:'removed'}));
