import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,writeFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {verifyRelease228,flags} from '../../frontend/build/release228Guard.mjs';
const hash=x=>createHash('sha256').update(x).digest('hex');
test('unapproved build denies private derivative, wrong flags and approval',()=>{
 const root=mkdtempSync(join(tmpdir(),'qa228-'));try{
  assert.match(verifyRelease228(root,{},{}),/no closed art/);
  const on=Object.fromEntries([['SHRON_228_ART_RELEASE','1'],...flags.map(k=>[k,'1'])]);
  assert.throws(()=>verifyRelease228(root,{version:228},on),/approval missing/);
  mkdirSync(join(root,'shron227-private'));writeFileSync(join(root,'shron227-private','a.webp'),'test');
  assert.throws(()=>verifyRelease228(root,{},{}),/without exact approval/);
 }finally{rmSync(root,{recursive:true,force:true})}
});
test('synthetic approval can only match its exact bytes and flags',()=>{
 const root=mkdtempSync(join(tmpdir(),'qa228-'));try{
  mkdirSync(join(root,'shron227-private'));const file='shron227-private/a.webp',body='synthetic';writeFileSync(join(root,file),body);
  const files=[{file,bytes:body.length,sha256:hash(body)}],fingerprint=hash(JSON.stringify(files.map(r=>[r.file,r.bytes,r.sha256])));
  const m={version:228,approvedForPublic:true,ownerApprovalReference:'SYNTHETIC TEST ONLY',count:1,files,filesFingerprint:fingerprint,approvedFingerprint:fingerprint,bytes:body.length,fileTypes:{WebP:1,manifest:0,originalFoley:0}};
  const on=Object.fromEntries([['SHRON_228_ART_RELEASE','1'],...flags.map(k=>[k,'1'])]);
  assert.match(verifyRelease228(root,m,on),/Exact 1/);
  assert.throws(()=>verifyRelease228(root,{...m,approvedFingerprint:'wrong'},on),/fingerprint/);
  assert.throws(()=>verifyRelease228(root,m,{...on,VITE_SHRON227_PRIVATE_ART:'0'}),/flag/);
  writeFileSync(join(root,file),'tampered!');assert.throws(()=>verifyRelease228(root,m,on),/hash mismatch/);
  writeFileSync(join(root,file),body);writeFileSync(join(root,'shron227-private','master.png'),'source');assert.throws(()=>verifyRelease228(root,m,on),/Unexpected/);
 }finally{rmSync(root,{recursive:true,force:true})}
});
