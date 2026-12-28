import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import ts from '../../frontend/node_modules/typescript/lib/typescript.js';
const root=new URL('../../',import.meta.url), read=path=>JSON.parse(readFileSync(new URL(path,root),'utf8'));
const source=readFileSync(new URL('frontend/src/ui/itemArt234s.ts',root),'utf8');
const converted=ts.transpileModule(source,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {nightIcon234t,nightIconIds234t,artKeys234s}=await import('data:text/javascript;base64,'+Buffer.from(converted).toString('base64'));
const manifest=read('qa/night234t/manifest.json'), gear=read('game_data/equipment160.json').items, recipes=read('game_data/workshop_125.json').recipes;
const hash=b=>createHash('sha256').update(b).digest('hex');
test('exact private 16-art list, unique bytes/checksums, no originals or drift',()=>{
 assert.equal(manifest.scope,'private-candidate-only');assert.equal(manifest.approvedForPublic,false);assert.equal(manifest.count,16);
 const actual=readdirSync(new URL('frontend/public/assets/night234t/',root)).sort();
 assert.deepEqual(actual,manifest.files.map(r=>r.file.split('/').at(-1)));
 assert.deepEqual([...nightIconIds234t].sort(),manifest.files.map(r=>r.id));
 assert.equal(manifest.filesFingerprint,hash(JSON.stringify(manifest.files.map(r=>[r.file,r.bytes,r.sha256]))));assert.equal(manifest.bytes,manifest.files.reduce((n,r)=>n+r.bytes,0));
 const shas=[];
 for(const row of manifest.files){const b=readFileSync(new URL('frontend/public/assets/'+row.file,root));assert.equal(b.length,row.bytes);assert.equal(hash(b),row.sha256);assert.equal(b.subarray(0,4).toString(),'RIFF');assert.equal(b.subarray(8,12).toString(),'WEBP');shas.push(row.sha256);}
 assert.equal(new Set(shas).size,16);
});
test('nine materials from server DTO/alternative recipe/legacy source prefer new exact own icon, opt-in off retains previous fallback',()=>{
 for(const code of nightIconIds234t.filter(k=>k.startsWith('watch_'))){
  const exact='/assets/night234t/'+code+'.webp';
  const recipe='watch_prepare_'+code.slice(6);assert.equal(recipes[recipe].out,code);
  for(const artCode of [undefined,code,'legacy_junk'])assert.equal(nightIcon234t(code,artCode,undefined,true),exact);
  assert.equal(nightIcon234t(recipe,undefined,undefined,true),exact);assert.equal(nightIcon234t(code,code,undefined,false),undefined);
  assert.ok(artKeys234s(code,code,{}).length>=2); // 234S proxy remains on error.
 }
});
test('six exact variants override ordinary equipment template art; basic equipment unchanged',()=>{
 for(const item of gear.filter(r=>r.id.startsWith('160_night_'))){
  const exact='/assets/night234t/'+item.id+'.webp';
  assert.equal(nightIcon234t(item.base,item.base,item.id,true),exact);
  assert.equal(nightIcon234t(item.id,item.base,undefined,true),exact);
  assert.equal(nightIcon234t(item.base,item.base,undefined,true),undefined);
  assert.ok(artKeys234s(item.id,item.base,{}).includes(item.base));
 }
 assert.equal(nightIcon234t('hunt_trophy_marsh_light',undefined,undefined,true),'/assets/night234t/hunt_trophy_marsh_light.webp');
 assert.equal(nightIcon234t('213_scribe_quill',undefined,undefined,true),undefined);
 assert.equal(nightIcon234t('watch_unknown/../../mire',undefined,undefined,true),undefined);
});
