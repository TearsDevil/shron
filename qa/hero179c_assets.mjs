import assert from 'node:assert/strict';
import test from 'node:test';
import {readFile,readdir} from 'node:fs/promises';
import {createHash} from 'node:crypto';

const dir=new URL('../frontend/public/assets/hero179c/',import.meta.url);
const approved={preset_m_wanderer_0:'MALE',preset_f_scout_0:'FEMALE'};
// The neutral bodies must not masquerade as a complete animated wardrobe.
test('only the two approved neutral body derivatives are shipped, with exact saved identity',async()=>{
 const doc=JSON.parse(await readFile(new URL('manifest.json',dir),'utf8'));
 assert.equal(doc.version,1);
 assert.deepEqual(Object.keys(doc).sort(),['bodies','version']);
 assert.deepEqual(Object.keys(doc.bodies).sort(),Object.keys(approved).sort());
 const files=['manifest.json'];
 for(const [key,gender] of Object.entries(approved)){
  const body=doc.bodies[key];assert.equal(body.gender,gender);
  assert.equal(body.src,`body_${key}.webp`);files.push(body.src);
  const bytes=await readFile(new URL(body.src,dir));
  assert.equal(body.bytes,bytes.length);assert.ok(body.bytes<65000);
  assert.equal(createHash('sha256').update(bytes).digest('hex'),body.sha256);
  assert.equal(bytes.subarray(0,4).toString(),'RIFF');assert.equal(bytes.subarray(8,12).toString(),'WEBP');
  // VP8X alpha flag and 24-bit canvas size; actual decode covered in signed browser test.
  assert.equal(bytes.subarray(12,16).toString(),'VP8X');assert.equal(bytes[20]&0x10,0x10);
  assert.equal(1+bytes.readUIntLE(24,3),body.width);
  assert.equal(1+bytes.readUIntLE(27,3),body.height);
  assert.ok(body.width>100&&body.width<=320&&body.height===480);
  assert.ok(body.ground[0]>0&&body.ground[0]<body.width&&body.ground[1]>=body.height-12&&body.ground[1]<body.height);
  assert.ok(!Object.hasOwn(body,'clips')&&!Object.hasOwn(body,'weapon')&&!Object.hasOwn(body,'shield'));
 }
 assert.deepEqual((await readdir(dir)).sort(),files.sort());
});
