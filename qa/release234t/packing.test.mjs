import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync, mkdirSync,copyFileSync,writeFileSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {verifyRelease234t} from '../../frontend/build/release234tGuard.mjs';
const root=new URL('../../frontend/public/assets',import.meta.url).pathname;
const m=JSON.parse(readFileSync(new URL('../night234t/manifest.json',import.meta.url)));
const on={SHRON_234T_ART_PRIVATE:'1',VITE_SHRON234T_PRIVATE_ART:'1'};
test('exact private pack; default denied and flags must match',()=>{
 assert.match(verifyRelease234t(root,m,on),/Exact 16 private/);
 assert.throws(()=>verifyRelease234t(root,m,{}),/explicit private/);
 assert.throws(()=>verifyRelease234t(root,m,{SHRON_234T_ART_PRIVATE:'1'}),/Invalid/);
 assert.throws(()=>verifyRelease234t(root,{...m,approvedForPublic:true},on),/Unexpected/);
});
test('missing, corrupted, extra and raw source denied',()=>{
 const d=mkdtempSync(join(tmpdir(),'shron234t-guard-'));
 try{
  mkdirSync(join(d,'night234t'));for(const r of m.files)copyFileSync(join(root,r.file),join(d,r.file));
  const f=m.files[0].file;writeFileSync(join(d,f),'bad');
  assert.throws(()=>verifyRelease234t(d,m,on),/format\/hash mismatch/);
  copyFileSync(join(root,f),join(d,f));rmSync(join(d,f));
  assert.throws(()=>verifyRelease234t(d,m,on),/inventory/);
  copyFileSync(join(root,f),join(d,f));writeFileSync(join(d,'night234t','atlas.png'),'raw');
  assert.throws(()=>verifyRelease234t(d,m,on),/inventory/);
 }finally{rmSync(d,{recursive:true,force:true})}
});
