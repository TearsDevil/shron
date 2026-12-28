import {test} from 'node:test';
import {strict as assert} from 'node:assert';
import {cpSync,mkdtempSync,rmSync,writeFileSync,appendFileSync,readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
import {indexAssets147,contentAssets147} from '../../frontend/build/contentAssets147.mjs';
import {buffyIcon246,buffyItemNames246} from '../../frontend/src/ui/itemArt246.ts';
const root=resolve(import.meta.dirname,'../..');
const assets=join(root,'frontend/public/assets'),guard=join(root,'frontend/build/release246Guard.mjs'),manifest=join(root,'qa/art246/manifest.json');
const atlasManifest=join(root,'qa/art245d/manifest.json');
const supplement=join(root,'qa/art247/manifest.json');
const run=(dir,mode='0',atlas='1')=>spawnSync(process.execPath,[guard,dir,manifest,atlasManifest,supplement],{env:{...process.env,SHRON_246_ART_PRIVATE:mode,SHRON_245D_ART_PRIVATE:atlas},encoding:'utf8'});
test('246 closed build requires explicit exact opt-in',()=>{
  assert.equal(run(assets,'1').status,0);
  assert.notEqual(run(assets).status,0);
  assert.notEqual(run(assets,'yes').status,0);
});
test('reject demo walk SVG, held source, changed derivative and missing derivative',()=>{
  const tmp=mkdtempSync(join(tmpdir(),'art246-'));
  try{
    cpSync(join(assets,'buffy246'),join(tmp,'buffy246'),{recursive:true});assert.equal(run(tmp,'1').status,0);
    for(const n of ["BM_walk.svg","02_BUFFY_GOLDEN_THREAD.webp","pose_master.png"]){
      writeFileSync(join(tmp,'buffy246',n),'unapproved');assert.notEqual(run(tmp,'1').status,0);rmSync(join(tmp,'buffy246',n));
    }
    appendFileSync(join(tmp,'buffy246/pose-0.webp'),'x');assert.notEqual(run(tmp,'1').status,0);
    rmSync(join(tmp,'buffy246/pose-0.webp'));assert.notEqual(run(tmp,'1').status,0);
  }finally{rmSync(tmp,{force:true,recursive:true})}
});
test('all 54 immutable WebP urls, 1 layout indexed, previous 245 still indexed',()=>{
  const all=indexAssets147(join(root,'frontend/public'));
  const allBuffy=Object.keys(all).filter(k=>k.startsWith('assets/buffy246/'));
  assert.equal(allBuffy.length,55);
  const baseBuffy=allBuffy.filter(k=>!k.endsWith('/sprite-layout.json'));
  const c=contentAssets147().config({root:join(root,'frontend')},{command:'build'});
  const dynamic=JSON.parse(c.define.__SHRON_CONTENT_ASSETS147__);
  assert.deepEqual(Object.keys(dynamic).filter(k=>k.startsWith('assets/buffy246/')).sort(),baseBuffy.sort());
  for(const key of baseBuffy)assert.equal(dynamic[key],all[key]);
  assert.equal(Object.keys(dynamic).filter(k=>k.startsWith('assets/buffy245/')).length,12);
});
test('all 17 actual item identities, motifs cannot become goods',()=>{
  const manifestData=JSON.parse(readFileSync(manifest,'utf8'));
  const genes=JSON.parse(readFileSync(join(root,'game_data/materials_genes.json'),'utf8')).materials;
  const supplemental=JSON.parse(readFileSync(supplement,'utf8')).items.filter(x=>x.id.startsWith('story_buffy_')).map(x=>x.id);
  const codes=[...manifestData.itemCodes,...supplemental];
  assert.equal(new Set(codes).size,17);
  for(const code of codes){
    // The swallow is the real NECK equipment, not a material gene.
    assert.ok(genes[code]||code==='story_buffy_swallow');
    assert.ok(buffyItemNames246[code]);
    assert.equal(buffyIcon246(code,false),null);
    assert.equal(buffyIcon246(code,true),'/assets/buffy246/'+code+'.webp');
  }
  for(const code of ["story_marineris_brooch","golden-thread-r2","ninth-life","story_buffy_whisker","story_buffy_house_deed","story_buffy_broom"])
    assert.equal(buffyIcon246(code,true),null);
});
