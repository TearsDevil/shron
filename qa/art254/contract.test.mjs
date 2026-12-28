import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,cpSync,writeFileSync,readFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {itemBases250,itemCode250,itemIcon250} from '../../frontend/src/ui/itemArt250.ts';
import {equipmentBase234s} from '../../frontend/src/ui/itemArt234s.ts';
import {allowed254,verifyRelease254} from '../../frontend/build/release254Guard.mjs';
const m=readFileSync(new URL('./manifest.json',import.meta.url));
const root=new URL('../../frontend/public/assets',import.meta.url).pathname;
const on={SHRON_250_ART_PRIVATE:'1',VITE_SHRON250_PRIVATE_ART:'1'};
test('every one of ten exact identities, code-only and real variant/base, never arbitrary art hint',()=>{
 assert.deepEqual(Object.keys(itemBases250).sort(),[...allowed254]);
 for(const [id,base] of Object.entries(itemBases250)){
  assert.equal(equipmentBase234s[id],base);
  const src='/assets/items250-private/'+id+'.webp';
  assert.equal(itemIcon250(id,undefined,true),src);
  assert.equal(itemIcon250(base,id,true),src);
  assert.equal(itemIcon250(id,undefined,false),undefined);
  assert.equal(itemIcon250(base,id,false),undefined);
  assert.equal(itemIcon250('wrong_base',id,true),undefined);
  assert.equal(itemCode250(id,'250_ward'),id);
 }
 assert.equal(itemIcon250('__proto__','constructor',true),undefined);
 assert.equal(itemIcon250('amber_ward_talisman','../250_ward',true),undefined);
});
test('private gate exact inventory accepts only explicit mode and validated path/content',()=>{
 assert.match(verifyRelease254(root,m,on),/Exact 10/);
 assert.throws(()=>verifyRelease254(root,m,{}),/explicit private/);
 assert.throws(()=>verifyRelease254(root,m,{SHRON_250_ART_PRIVATE:'1'}),/build mode/);
 const tmp=mkdtempSync(join(tmpdir(),'art254-guard-'));
 try{
  assert.match(verifyRelease254(tmp,m,{}),/No 250 art/);
  assert.throws(()=>verifyRelease254(tmp,m,on),/inventory/);
  const dir=join(tmp,'items250-private');cpSync(join(root,'items250-private'),dir,{recursive:true});
  assert.match(verifyRelease254(tmp,m,on),/Exact 10/);
  const extra=join(dir,'not-permitted.webp');writeFileSync(extra,'x');
  assert.throws(()=>verifyRelease254(tmp,m,on),/inventory/);rmSync(extra);
  assert.throws(()=>verifyRelease254(tmp,Buffer.concat([m,Buffer.from(' ')]),on),/manifest/);
  writeFileSync(join(dir,'250_axe.webp'),'not the accepted bytes');
  assert.throws(()=>verifyRelease254(tmp,m,on),/hash or format/);
  rmSync(join(dir,'250_axe.webp'));
  assert.throws(()=>verifyRelease254(tmp,m,on),/inventory/);
 }finally{rmSync(tmp,{recursive:true,force:true});}
});
