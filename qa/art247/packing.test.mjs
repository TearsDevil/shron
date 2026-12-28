import {test} from 'node:test';
import {strict as assert} from 'node:assert';
import {cpSync,mkdtempSync,rmSync,readFileSync,writeFileSync,appendFileSync,symlinkSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {spawnSync} from 'node:child_process';
const root=resolve(import.meta.dirname,'../..');
const assets=join(root,'frontend/public/assets'),guard=join(root,'frontend/build/release246Guard.mjs'),base=join(root,'qa/art246/manifest.json'),atlas=join(root,'qa/art245d/manifest.json'),supplement=join(root,'qa/art247/manifest.json');
const m=JSON.parse(readFileSync(supplement,'utf8'));const run=(dir,mode='1',manifest=supplement)=>spawnSync(process.execPath,[guard,dir,base,atlas,manifest],{env:{...process.env,SHRON_246_ART_PRIVATE:mode,SHRON_245D_ART_PRIVATE:'1'},encoding:'utf8'});
test('247 supplement exact hash, no publication opt-in, exact Docker allow-list',()=>{
 assert.equal(run(assets).status,0);assert.notEqual(run(assets,'0').status,0);
 const docker=readFileSync(join(root,'Dockerfile'),'utf8'),ignore=readFileSync(join(root,'Dockerfile.dockerignore'),'utf8');
 assert.ok(docker.includes('COPY qa/art247/manifest.json /tmp/shron-247-private-art.json'));
 assert.equal(m.approvedForPublic,false);assert.equal(m.items.length,17);
 for(const row of m.items)assert.ok(ignore.split('\n').includes('!frontend/public/assets/buffy246/'+row.file));
});
test('247 wrong file, symlink, missing file, mutation and forged manifest all reject',()=>{
 const tmp=mkdtempSync(join(tmpdir(),'art247-'));
 try{
  const dest=join(tmp,'buffy246');cpSync(join(assets,'buffy246'),dest,{recursive:true});assert.equal(run(tmp).status,0);
  const image=join(dest,m.items[0].file),bytes=readFileSync(image);appendFileSync(image,'x');assert.notEqual(run(tmp).status,0);
  rmSync(image);assert.notEqual(run(tmp).status,0);symlinkSync(join(assets,'buffy246',m.items[0].file),image);assert.notEqual(run(tmp).status,0);
  rmSync(image);writeFileSync(image,bytes);assert.equal(run(tmp).status,0);
  writeFileSync(join(dest,'BUFFY_245_UNAPPROVED.webp'),bytes);assert.notEqual(run(tmp).status,0);rmSync(join(dest,'BUFFY_245_UNAPPROVED.webp'));
  const forged=join(tmp,'manifest.json');writeFileSync(forged,JSON.stringify({...m,approvedForPublic:true}));assert.notEqual(run(tmp,'1',forged).status,0);
 }finally{rmSync(tmp,{force:true,recursive:true})}
});
