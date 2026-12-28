import {test} from 'node:test';
import {strict as assert} from 'node:assert';
import {cpSync,mkdtempSync,rmSync,writeFileSync,appendFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
const root=resolve(import.meta.dirname,'../..');
const assets=join(root,'frontend/public/assets'),guard=join(root,'frontend/build/release246Guard.mjs'),manifest=join(root,'qa/art246/manifest.json'),atlas=join(root,'qa/art245d/manifest.json'),supplement=join(root,'qa/art247/manifest.json');
const run=(dir,mode='1',atlasMode='0')=>spawnSync(process.execPath,[guard,dir,manifest,atlas,supplement],{env:{...process.env,SHRON_246_ART_PRIVATE:mode,SHRON_245D_ART_PRIVATE:atlasMode},encoding:'utf8'});
test('245D atlas separately default denied even when 246 art allowed',()=>{
 assert.notEqual(run(assets).status,0);
 assert.equal(run(assets,'1','1').status,0);
 assert.notEqual(run(assets,'0','1').status,0);
 assert.notEqual(run(assets,'1','yes').status,0);
});
test('245D exact sprite/layout, no raw masters and no missing or altered bytes',()=>{
 const tmp=mkdtempSync(join(tmpdir(),'art245d-'));
 try{
  cpSync(join(assets,'buffy246'),join(tmp,'buffy246'),{recursive:true});
  assert.equal(run(tmp,'1','1').status,0);
  for(const name of ["BUFFY_245_SPRITE_MASTER.png","cat.cpp","Buffy-Walk.mp4","preview.patch"]){
   writeFileSync(join(tmp,'buffy246',name),'unapproved');assert.notEqual(run(tmp,'1','1').status,0);rmSync(join(tmp,'buffy246',name));
  }
  appendFileSync(join(tmp,'buffy246/sprite-layout.json'),' ');assert.notEqual(run(tmp,'1','1').status,0);rmSync(join(tmp,'buffy246/sprite-layout.json'));
  assert.notEqual(run(tmp,'1','1').status,0);rmSync(join(tmp,'buffy246/sprite.webp'));
  assert.equal(run(tmp,'1','0').status,0);assert.notEqual(run(tmp,'1','1').status,0);
 }finally{rmSync(tmp,{force:true,recursive:true})}
});
