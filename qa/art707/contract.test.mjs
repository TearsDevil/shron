import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {exactItemArt707} from '../../frontend/src/ui/art707.ts';
import {equipmentBase234s,materialProxy234s} from '../../frontend/src/ui/itemArt234s.ts';
const rows=JSON.parse(readFileSync(new URL('./runtime-assets.json',import.meta.url))).items;
for(const r of rows){const src='/assets/art707-approved/'+r.id+'.webp';assert.equal(exactItemArt707(r.id),src);assert.equal(exactItemArt707(r.id,r.id,r.id),src);assert.equal(exactItemArt707(r.id,'other',r.id),undefined);assert.equal(exactItemArt707(r.id,undefined,'other'),undefined);assert.equal(exactItemArt707('other',undefined,r.id),undefined);}
for(const [id,base] of Object.entries({...equipmentBase234s,...materialProxy234s})){assert.equal(exactItemArt707(id),undefined);assert.equal(exactItemArt707(base,id,base),undefined);assert.equal(exactItemArt707(base,undefined,id),undefined);}
for(const id of ['tikh_dry_boots','ember_brand','209_last_bank_oar','iron_strip','knotted_cudgel','rags','marsh_crusher','284_bell','284_blade','Проволока','__proto__','constructor'])assert.equal(exactItemArt707(id),undefined);
console.log('Six exact mappings only, no aliases, variants, HOLD or arbitrary hints; PASS.');
