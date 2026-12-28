import {test} from 'node:test';import assert from 'node:assert/strict';
import {readFileSync,mkdtempSync,cpSync,rmSync,writeFileSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';import {join} from 'node:path';
import {verifyRelease233} from '../../frontend/build/release233Guard.mjs';
const manifest=JSON.parse(readFileSync(new URL('./packaging.json',import.meta.url)));
const src=new URL('../../frontend/public/assets/',import.meta.url).pathname;
const yes={SHRON_233_ART_PRIVATE:'1'};
test('exact 45, default deny, no approval, no source',()=>{
 assert.match(verifyRelease233(src,manifest,yes),/Exact 45/);
 assert.throws(()=>verifyRelease233(src,manifest,{}),/explicit private/);
 assert.equal(manifest.approvedForPublic,false);
 const ignore=readFileSync(new URL('../../Dockerfile.dockerignore',import.meta.url),'utf8').split(/\r?\n/);
 const allow=ignore.filter(x=>x.startsWith('!frontend/public/assets/road233/')).map(x=>x.slice('!frontend/public/assets/'.length)).sort();
 assert.deepEqual(allow,manifest.files.map(x=>x.file).sort());
 assert.ok(ignore.includes('frontend/public/assets/road233/**'));
 assert.ok(ignore.includes('!frontend/build/release233Guard.mjs'));
 assert.ok(!allow.some(x=>!x.endsWith('.webp')));
});
test('reject missing, changed, extra, original, forged permission',()=>{
 const dest=mkdtempSync(join(tmpdir(),'road233-'));
 try{
  assert.match(verifyRelease233(dest,manifest,{}),/No 233/);
  cpSync(join(src,'road233'),join(dest,'road233'),{recursive:true});
  const file=join(dest,manifest.files[0].file);
  const old=readFileSync(file);rmSync(file);
  assert.throws(()=>verifyRelease233(dest,manifest,yes),/inventory/);
  writeFileSync(file,old);
  const bad=Buffer.from(old);bad[bad.length-1]^=1;writeFileSync(file,bad);
  assert.throws(()=>verifyRelease233(dest,manifest,yes),/hash/);writeFileSync(file,old);
  writeFileSync(join(dest,'road233','raw.png'),'raw');
  assert.throws(()=>verifyRelease233(dest,manifest,yes),/inventory/);rmSync(join(dest,'road233','raw.png'));
  assert.throws(()=>verifyRelease233(dest,{...manifest,approvedForPublic:true},yes),/inventory/);
  assert.match(verifyRelease233(dest,manifest,yes),/Exact 45/);
 }finally{rmSync(dest,{recursive:true,force:true})}
});
