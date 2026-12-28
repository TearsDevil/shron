import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import ts from '../../frontend/node_modules/typescript/lib/typescript.js';
const read=path=>JSON.parse(readFileSync(new URL('../../'+path,import.meta.url),'utf8'));
const source=readFileSync(new URL('../../frontend/src/ui/itemArt234s.ts',import.meta.url),'utf8');
const converted=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {artKeys234s,fallbackIcon234s,materialProxy234s,equipmentBase234s,fallbackCategory234s}=await import('data:text/javascript;base64,'+Buffer.from(converted).toString('base64'));
const materials=read('game_data/materials_genes.json').materials;
const recipes=read('game_data/recipes_riddles.json').recipes;
const recipes125=read('game_data/workshop_125.json').recipes;
const gear=read('game_data/equipment160.json').items;
const names=read('frontend/src/ui/items041.json');
const aliases={riddle_cudgel:'riddle_knotted_cudgel',...Object.fromEntries(Object.entries(names).map(([key,name])=>[name,key]))};
test('nine watch material DTOs, dropped receipts, crafted output and invalid old art_code use same known proxy',()=>{
 const watch=Object.keys(materials).filter(k=>k.startsWith('watch_'));
 assert.equal(watch.length,9);
 for(const code of watch){
  const path=materialProxy234s[code];assert.ok(path);
  for(const artCode of [undefined,code,'unknown_legacy'])assert.ok(artKeys234s(code,artCode,aliases).includes(path),code);
  const recipeId='watch_prepare_'+code.slice(6);assert.equal(recipes125[recipeId].out,code);
  assert.ok(artKeys234s(recipeId,recipeId,aliases).includes(path));
 }
 assert.equal(materialProxy234s.watch_black_pin,'forged_spike');
});
test('all exact variants have known base; six night gear use canonical artwork not unknown filenames',()=>{
 assert.equal(gear.length,24);
 for(const row of gear){assert.equal(equipmentBase234s[row.id],row.base);assert.ok(artKeys234s(row.id,row.id,aliases).includes(row.base));}
 assert.equal(gear.filter(r=>r.id.startsWith('160_night_')).length,6);
});
test('all configured material and recipe choices have normalized keys and semantic fallbacks, unknown names never become filenames',()=>{
 assert.equal(Object.keys(materials).filter(k=>!k.startsWith('story_marineris_')&&!k.startsWith('story_buffy_')).length,31); assert.equal(Object.keys(materials).filter(k=>k.startsWith('story_buffy_')).length,16); assert.equal(Object.keys(recipes).length,25);
 assert.deepEqual(Object.keys(materials).filter(k=>k.startsWith('story_marineris_')).sort(),['brooch','flower','fur','saltgift','spool','thread'].map(k=>'story_marineris_'+k));
 for(const [code,row] of Object.entries({...materials,...recipes})){
  assert.ok(artKeys234s(code,'unmapped_old_code',aliases).includes(code));
  assert.match(fallbackIcon234s(code,row.category),/^data:image\/svg\+xml,/);
 }
 assert.equal(fallbackCategory234s('new_weapon','WEAPON'),'WEAPON');
 assert.equal(fallbackCategory234s('160_night_pin_shield'),'ARMOR');
 assert.equal(fallbackCategory234s('riddle_unpublished'),'RIDDLE');
 assert.equal(fallbackCategory234s('hunt_trophy_marsh_light'),'HUNT_TROPHY');
 assert.equal(fallbackCategory234s('__proto__'),'RESOURCE');
 assert.notEqual(fallbackIcon234s('future_weapon','WEAPON'),fallbackIcon234s('future_herb','RESOURCE'));
});

test('250A/B retain individual identity when exact art is disabled or fails',()=>{
 const pending={"160_quiet_step":"bast_lapti","160_second_voice":"bark_sign","160_gate_knocker":"spiked_club","160_last_thaw":"amber_ward_talisman","160_third_rooster":"bark_buckler","160_reed_coat":"hide_coat","250_axe":"iron_cleaver","250_shield":"bark_buckler","250_boots":"marsh_boots","250_ward":"amber_ward_talisman"};
 for(const [code,base] of Object.entries(pending)){
  assert.equal(equipmentBase234s[code],base);
  assert.deepEqual(artKeys234s(code,undefined,aliases),[code,base]);
  assert.deepEqual(artKeys234s(base,base,aliases,code),[code,base]);
  assert.deepEqual(artKeys234s(code,'legacy_without_art',aliases,code),[code,base,'legacy_without_art']);
  assert.match(fallbackIcon234s(code),/^data:image\/svg\+xml,/);
 }
 assert.deepEqual(artKeys234s('spiked_club','spiked_club',aliases,'never_accepted_variant'),['spiked_club']);
});
