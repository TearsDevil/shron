import {test} from 'node:test';
import {strict as assert} from 'node:assert';
import {cpSync,mkdtempSync,rmSync,writeFileSync,appendFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
import {indexAssets147,contentAssets147} from '../../frontend/build/contentAssets147.mjs';
const root=resolve(import.meta.dirname,'../..');
const assets=join(root,'frontend/public/assets'),guard=join(root,'frontend/build/release245Guard.mjs'),manifest=join(root,'qa/art245/manifest.json');
const run=(dir,mode='0')=>spawnSync(process.execPath,[guard,dir,manifest],{env:{...process.env,SHRON_245_ART_PRIVATE:mode},encoding:'utf8'});
test('closed build requires explicit exact opt-in',()=>{
  assert.equal(run(assets,'1').status,0);
  assert.notEqual(run(assets).status,0);
  assert.notEqual(run(assets,'yes').status,0);
});
test('reject raw masters, changed derivative and missing derivative',()=>{
  const tmp=mkdtempSync(join(tmpdir(),'art245-'));
  try{
    cpSync(join(assets,'buffy245'),join(tmp,'buffy245'),{recursive:true});
    assert.equal(run(tmp,'1').status,0);
    writeFileSync(join(tmp,'buffy245/source.png'),'unapproved');
    assert.notEqual(run(tmp,'1').status,0);
    rmSync(join(tmp,'buffy245/source.png'));
    appendFileSync(join(tmp,'buffy245/buffy-0.webp'),'x');
    assert.notEqual(run(tmp,'1').status,0);
    rmSync(join(tmp,'buffy245/buffy-0.webp'));
    assert.notEqual(run(tmp,'1').status,0);
  }finally{rmSync(tmp,{force:true,recursive:true})}
});
test('native asset index contains exactly 12 immutable Buffy URLs',()=>{
  const all=indexAssets147(join(root,'frontend/public'));
  const allBuffy=Object.keys(all).filter(k=>k.startsWith('assets/buffy245/'));
  assert.equal(allBuffy.length,12);
  const c=contentAssets147().config({root:join(root,'frontend')},{command:'build'});
  const dynamic=JSON.parse(c.define.__SHRON_CONTENT_ASSETS147__);
  assert.deepEqual(Object.keys(dynamic).filter(k=>k.startsWith('assets/buffy245/')).sort(),allBuffy.sort());
  for(const key of allBuffy)assert.equal(dynamic[key],all[key]);
});
