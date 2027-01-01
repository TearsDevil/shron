// Closed C candidate derivative integrity only; not publication authorization.
import {createHash} from 'node:crypto';
import {readFileSync,readdirSync} from 'node:fs';
import {resolve} from 'node:path';
const dir=resolve(process.argv[2],'village315-private');
const manifest={
 'clasp.webp':[92934,'ec5bba12a7d194173f0e081a7ff6fc4c3c2a2aec33e1ee7c6c7c60d1f098bb49'],
 'flute.webp':[88018,'f5c690384bfaa27c5e3d2e29818a46a051efc3ad0faed567ab7e6e3edb80dfbd'],
 'steed.webp':[95096,'c8488dbb34d62f534d99cfa6e6eb25d0df4d2ab72c214bb2c98d723bec1e3814'],
 'discs.webp':[88126,'0de2c95dfca1219a3c02c2df9bec4d9aa14eff377070f0bf595be57bd5620973']
};
if(readdirSync(dir).sort().join('|')!==Object.keys(manifest).sort().join('|'))throw Error('unexpected C derivative set');
for(const [name,[bytes,sha]] of Object.entries(manifest)){
 const raw=readFileSync(resolve(dir,name));if(raw.length!==bytes||createHash('sha256').update(raw).digest('hex')!==sha)throw Error('C derivative mismatch: '+name);
}
console.log('4/4 exact C previously accepted WebP; private candidate only');
