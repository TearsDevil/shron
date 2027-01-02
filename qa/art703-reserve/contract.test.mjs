import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {exactItemArt703} from '../../frontend/src/ui/art703.ts';
import {materialProxy234s,equipmentBase234s} from '../../frontend/src/ui/itemArt234s.ts';
const rows=JSON.parse(readFileSync(new URL('./runtime-assets.json',import.meta.url))).items;
for(const x of rows){
 const img='/assets/art703-approved/'+x.id+'.webp';
 if(x.id===x.base){assert.equal(exactItemArt703(x.id),img);assert.equal(exactItemArt703(x.id,x.id,x.id),img);assert.equal(exactItemArt703(x.id,'other',x.id),undefined);assert.equal(exactItemArt703(x.id,undefined,'other'),undefined);}
 else{assert.equal(exactItemArt703(x.base,x.id,x.base),img);assert.equal(exactItemArt703(x.id,x.id),img);assert.equal(exactItemArt703(x.base,undefined,x.id),undefined);assert.equal(exactItemArt703(x.id),undefined);assert.equal(exactItemArt703('wrong',x.id,x.id),undefined);assert.equal(exactItemArt703(x.base),undefined);}
}
for(const [id,base] of Object.entries({...equipmentBase234s,...materialProxy234s})){assert.equal(exactItemArt703(id),undefined);assert.equal(exactItemArt703(base,undefined,id),undefined);}
for(const id of ['rags','wire','ember_brand','marsh_crusher','riddle_night_ward','cudgel_binding266','tikh_dry_boots','tikh_iron','tikh_alder','tikh_wax','rope','__proto__','prototype','constructor','Проволока'])assert.equal(exactItemArt703(id),undefined);
assert.equal(exactItemArt703('amber_ward_talisman','284_blade'),undefined);assert.equal(exactItemArt703('iron_cleaver','284_bell'),undefined);
console.log('12 exact resolver mappings + variant disclosure/no aliases, no unstated artwork, PASS');
