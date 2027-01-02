import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {exactItemArt041,stationArt041} from '../../frontend/src/ui/art041.ts';
import {equipmentBase234s,materialProxy234s} from '../../frontend/src/ui/itemArt234s.ts';
import {itemBases250} from '../../frontend/src/ui/itemArt250.ts';
const m=JSON.parse(readFileSync(new URL('./runtime-assets.json',import.meta.url))).cells;
const assets=new URL('../../frontend/public/assets/art041-approved/',import.meta.url);
assert.equal(m.length,18);assert.equal(readdirSync(assets).length,19);
for(const r of m){
 const raw=readFileSync(new URL(r.code+'.webp',assets));assert.equal(raw.length,r.bytes);assert.equal(createHash('sha256').update(raw).digest('hex'),r.sha256);
 if(r.code===r.canonical_id){assert.equal(exactItemArt041(r.code),'/assets/art041-approved/'+r.code+'.webp');assert.equal(exactItemArt041(r.code,r.code,r.code),'/assets/art041-approved/'+r.code+'.webp');assert.equal(exactItemArt041(r.code,undefined,'other_item'),undefined);}
 else{assert.equal(stationArt041(r.canonical_id),'/assets/art041-approved/'+r.code+'.webp');assert.equal(exactItemArt041(r.code),undefined);}
}
for(const [id,base] of Object.entries({...equipmentBase234s,...materialProxy234s,...itemBases250})){
 assert.equal(exactItemArt041(id),undefined,id);
 assert.equal(exactItemArt041(base,id,base),undefined,id);
 assert.equal(exactItemArt041(base,undefined,id),undefined,id);
}
for(const id of ['wild_game','marsh_crusher','riddle_night_ward','rags','ui_item_history','ui_item_inspect','wire','284_bell','284_blade','Волчья жила','__proto__'])assert.equal(exactItemArt041(id),undefined,id);
assert.equal(stationArt041('ui_item_inspect'),undefined);assert.equal(stationArt041('__proto__'),undefined);
console.log('18 exact cells; all prior named variant/art-hint/proxy exclusions, private HOLD/reserve and rags scope PASS');
