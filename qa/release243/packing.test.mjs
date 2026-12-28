import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,copyFileSync,readFileSync,writeFileSync,rmSync,symlinkSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
const root=new URL('../../',import.meta.url).pathname;
const manifest=join(root,'qa/release234w/private_assets.json');
const guard=join(root,'frontend/build/release234wGuard.mjs');
const m=JSON.parse(readFileSync(manifest));
const run=(assetRoot,mode,manifestPath=manifest)=>spawnSync(process.execPath,[guard,assetRoot,manifestPath],{encoding:'utf8',env:{...process.env,SHRON_234W_ART_PRIVATE:mode}});
test('243 exact complete candidate manifest and closed defaults',()=>{
 assert.equal(m.count,101);assert.equal(m.count,m.files.length);assert.equal(m.approvedForPublic,false);
 assert.equal(run(join(root,'frontend/public/assets'),'1').status,0);
 assert.notEqual(run(join(root,'frontend/public/assets'),'0').status,0);
 assert.notEqual(run(join(root,'frontend/public/assets'),'unsafe').status,0);
 const x=m.files.filter(r=>r.file.startsWith('art243-scenes-private/'));
 assert.equal(x.length,7);
 const gifts=m.files.filter(r=>r.file.startsWith('items243-private/')&&r.file.includes('marineris'));
 assert.equal(gifts.length,6);
 assert.equal(m.files.filter(r=>r.file.startsWith('items243-private/motif_')).length,24);
 const lines=readFileSync(join(root,'Dockerfile.dockerignore'),'utf8').split(/\r?\n/);
 const newFiles=m.files.filter(r=>/^(art243-scenes-private|items243-private)\//.test(r.file));
 assert.equal(newFiles.length,37);
 assert.deepEqual(new Set(lines.filter(l=>/^!frontend\/public\/assets\/(art243-scenes-private|items243-private)\//.test(l))),new Set(newFiles.map(r=>'!frontend/public/assets/'+r.file)));
});
test('missing, extra, originals, corrupted and symbolic private derivatives denied',()=>{
 const d=mkdtempSync(join(tmpdir(),'shron243-guard-'));
 try {
  for(const row of m.files){const dir=row.file.split('/')[0];mkdirSync(join(d,dir),{recursive:true});copyFileSync(join(root,'frontend/public/assets',row.file),join(d,row.file))}
  assert.equal(run(d,'1').status,0);
  const f=m.files.at(-1).file,p=join(d,f),src=join(root,'frontend/public/assets',f);
  rmSync(p);assert.notEqual(run(d,'1').status,0);
  copyFileSync(src,p);writeFileSync(p,'fake');assert.notEqual(run(d,'1').status,0);
  rmSync(p);symlinkSync(src,p);assert.notEqual(run(d,'1').status,0);rmSync(p);copyFileSync(src,p);
  const extra=join(d,f.split('/')[0],'original.png');writeFileSync(extra,'raw');assert.notEqual(run(d,'1').status,0);rmSync(extra);
  const bad=join(d,'forged.json');writeFileSync(bad,JSON.stringify({...m,approvedForPublic:true}));assert.notEqual(run(d,'1',bad).status,0);
 }finally{rmSync(d,{recursive:true,force:true})}
});
