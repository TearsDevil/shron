// Exact reviewed scoped derivatives. No original atlases, unresolved staff,
// or additional images admitted to this candidate.
import assert from 'node:assert/strict';
import {readFileSync,readdirSync,lstatSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
const sha=raw=>createHash('sha256').update(raw).digest('hex');
const assets=resolve(process.argv[2]||'public/assets','art710-approved');
const manifest=readFileSync(new URL('./art710-manifest.json',import.meta.url));
assert.equal(sha(manifest),'0fa907dcee016ed46d25ed2f3a4fc11dffb23f0680e836b792b364834a3281d8');
const {schema,items}=JSON.parse(manifest);
assert.equal(schema,'art710-reviewed-v1');
const ids=['tikh_dry_boots','c454_021','c454_026','parry'];
assert.deepEqual(items.map(x=>x.id).sort(),[...ids].sort());
assert.deepEqual(readdirSync(assets).sort(),ids.map(x=>x+'.webp').sort());
assert.equal(items.reduce((a,x)=>a+x.bytes,0),238414);
for(const x of items){
 assert.equal(x.path,'frontend/public/assets/art710-approved/'+x.id+'.webp');
 const local=resolve(assets,x.id+'.webp');
 assert.ok(lstatSync(local).isFile());
 const raw=readFileSync(local);
 assert.equal(raw.length,x.bytes);assert.equal(sha(raw),x.sha256);
}
console.log('SHR-ART-710 exactly 4 reviewed derivatives, 238414 bytes; HOLD and masters absent.');
