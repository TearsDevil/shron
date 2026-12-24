import assert from 'node:assert/strict';
import {wardrobeKit179e,wardrobeSupported179e,wardrobePreviewSlot179e} from '../frontend/src/ui/wardrobe179e.ts';
import {equippedAccessories179d} from '../frontend/src/combat061/hero179dAccessories.ts';
const specs=[['bark_sign','bark_sign','Берестяной знак',null],['bark_sign','160_bark_ward','Берестяной знак очага','UNCOMMON'],['amber_ward_talisman','160_frost_ward','Оберег последней оттепели','RELIC']];
let tests=0;
for(const model of ['male','female','hunter','fisher','herbalist','guardsman','fisherman','craftsman','leatherworker'])for(const [base,code,name,rarity] of specs){
 const row={id:code,template_code:base,name,category:'ARMOR',quantity:1,durability:50,max_durability:60,equipped_slot:null,genetics:rarity?{equipment160:code,custom_name:name}:{},...(rarity?{equipment160:{id:code,rarity}}:{})};
 const amber={...row,id:'old',template_code:'amber_ward_talisman',name:'Янтарный оберег межи',genetics:{},equipment160:undefined,equipped_slot:'NECK'};
 const rows=[amber,row],before=JSON.stringify(rows);
 assert.equal(wardrobePreviewSlot179e(row,'NECK',model),'NECK');
 assert.deepEqual(equippedAccessories179d(wardrobeKit179e(rows,{id:row.id,slot:'NECK'}).visualAccessories),[code]);assert.deepEqual(equippedAccessories179d(wardrobeKit179e(rows).visualAccessories),['amber_ward_talisman']);assert.equal(JSON.stringify(rows),before);
 const worn={...row,equipped_slot:'NECK'};assert.deepEqual(equippedAccessories179d(wardrobeKit179e([worn]).visualAccessories),[code]);assert.deepEqual(equippedAccessories179d(wardrobeKit179e([worn,amber]).visualAccessories),[]);
 for(const invalid of [{...row,durability:0},{...row,category:'TOOL'},{...row,quantity:2},{...row,name:'Подмена'}])assert(!wardrobeSupported179e(invalid,'NECK'));
 if(rarity)for(const invalid of [{...row,genetics:{custom_name:name}},{...row,equipment160:{id:code,rarity:'RARE'}},{...row,template_code:base==='bark_sign'?'amber_ward_talisman':'bark_sign'}])assert(!wardrobeSupported179e(invalid,'NECK'));
 tests++;
}
console.log(JSON.stringify({exactFittings:tests,previewWrites:0,variantFallback:false}));
