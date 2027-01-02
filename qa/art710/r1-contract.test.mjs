import {test} from 'node:test';
import assert from 'node:assert/strict';
import {exactItemArt710R1} from '../../frontend/src/ui/art710R1.ts';
import {exactItemArt710} from '../../frontend/src/ui/art710.ts';
import {equipmentBase234s,materialProxy234s} from '../../frontend/src/ui/itemArt234s.ts';
test('exact canonical staff only, no alias or unapproved artwork hint',()=>{
 const path='/assets/art710-r1-approved/ember_brand.webp';
 assert.equal(exactItemArt710R1('ember_brand'),path);
 assert.equal(exactItemArt710R1('ember_brand','ember_brand','ember_brand'),path);
 for(const id of ['tikh_dry_boots','209_last_bank_oar','hunter_spear','polearm_pike','other','prototype','constructor','__proto__'])assert.equal(exactItemArt710R1(id),undefined);
 assert.equal(exactItemArt710R1('ember_brand','209_last_bank_oar'),undefined);
 assert.equal(exactItemArt710R1('ember_brand',undefined,'209_last_bank_oar'),undefined);
 assert.equal(exactItemArt710R1('hunter_spear',undefined,'ember_brand'),undefined);
 for(const [id,base] of Object.entries({...equipmentBase234s,...materialProxy234s})){
  assert.equal(exactItemArt710R1(id),undefined);
  assert.equal(exactItemArt710R1(base,id,base),undefined);
  assert.equal(exactItemArt710R1(base,undefined,id),undefined);
 }
 assert.equal(exactItemArt710('tikh_dry_boots'),'/assets/art710-approved/tikh_dry_boots.webp');
 assert.equal(exactItemArt710('ember_brand'),undefined);
});
