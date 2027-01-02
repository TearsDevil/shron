import {readFileSync,readdirSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {resolve} from 'node:path';
import assert from 'node:assert/strict';
const dir=resolve(process.argv[2],'art703-approved');
const rows=JSON.parse(readFileSync(process.argv[3])).items;
assert.equal(rows.length,12);assert.equal(new Set(rows.map(x=>x.id)).size,12);
assert.equal(rows.reduce((a,x)=>a+x.bytes,0),488102);
assert.deepEqual(readdirSync(dir).sort(),rows.map(x=>x.id+'.webp').sort());
for(const x of rows){
 assert.match(x.id,/^[a-z0-9_]+$/);assert.equal(x.path,'frontend/public/assets/art703-approved/'+x.id+'.webp');
 const raw=readFileSync(resolve(dir,x.id+'.webp'));assert.equal(raw.length,x.bytes);assert.equal(createHash('sha256').update(raw).digest('hex'),x.sha256);
}
console.log('SHR-703 exactly 12 authorised derivatives, 488102 B, no extra files.');
