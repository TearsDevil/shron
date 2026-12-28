// Exact closed 257 asset packaging. This is not a grant to publish.
import { existsSync,readdirSync,lstatSync,readFileSync } from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
// Digest constants are pinned against the accepted derivative manifests.
const manifests=Object.freeze([
 ['relic-story257-private','6d5003d56f3e9fefd3a9c76d2cbd2321e55d3584da63e33a3e95e3109b63204c'],['ui257-private','3d8033ad0220a94936a8a37c6c14cbe944913de070eb91a6043135e226029bc9']
]);
export function verifyRelease257(root,raws,env=process.env){
 const mode=env.SHRON_257_ART_PRIVATE??'0';
 if(!['0','1'].includes(mode)||[env.VITE_SHRON256_PRIVATE_ART??'0',env.VITE_SHRON257_PRIVATE_ART??'0'].some(v=>v!==mode))throw Error('Invalid 257 private build mode');
 let count=0;
 for(const [i,[name,digest]] of manifests.entries()){
  const dir=join(root,name);
  if(existsSync(dir)&&(!lstatSync(dir).isDirectory()||lstatSync(dir).isSymbolicLink()))throw Error('Invalid 257 directory');
  const actual=existsSync(dir)?readdirSync(dir).sort():[];
  if(mode==='0'){if(actual.length)throw Error('257 requires explicit private build');continue;}
  const raw=raws[i];if(sha(raw)!==digest)throw Error('Unexpected 257 manifest '+name);
  const m=JSON.parse(raw), rows=m.files;
  if(m.approvedForPublic!==false||m.count!==rows.length||actual.length!==rows.length||!rows.length)throw Error('Invalid 257 inventory '+name);
  const expected=new Map(rows.map(r=>[r.file,r]));
  if(expected.size!==rows.length)throw Error('duplicate 257 path');
  for(const file of actual){
   if(!/^[A-Za-z0-9_-]+\.webp$/.test(file))throw Error('Unexpected 257 asset '+file);
   const p=join(dir,file),s=lstatSync(p),r=expected.get(name+'/'+file);
   if(!r||!s.isFile()||s.isSymbolicLink())throw Error('Invalid asset '+p);
   const b=readFileSync(p);if(b.length!==r.bytes||sha(b)!==r.sha256||b.toString('ascii',0,4)!=='RIFF'||b.toString('ascii',8,12)!=='WEBP')throw Error('Invalid 257 hash/format '+p);
   count++;
  }
 }
 return `Exact ${count} 257 private WebP verified; NO publication approval`;
}
if(process.argv[1]?.endsWith('release257Guard.mjs'))console.log(verifyRelease257(process.argv[2],process.argv.slice(3).map(p=>readFileSync(p))));
