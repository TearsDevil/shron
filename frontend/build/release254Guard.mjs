// 250 closed-candidate derivatives: nothing here authorizes publication.
import {existsSync,readdirSync,lstatSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
export const allowed254=Object.freeze(['160_gate_knocker','160_last_thaw','160_quiet_step','160_reed_coat','160_second_voice','160_third_rooster','250_axe','250_boots','250_shield','250_ward']);
const expectedManifest='0b6e76c7b2625359af657754d9643fcd08a134fb4cacc1c61f9bcb9939acddf6';
export function verifyRelease254(root,raw,env=process.env){
 const mode=env.SHRON_250_ART_PRIVATE??'0', flag=env.VITE_SHRON250_PRIVATE_ART??'0';
 if(!['0','1'].includes(mode)||flag!==mode)throw Error('Invalid 250 private build mode');
 const dir=join(root,'items250-private');
 if(existsSync(dir)&&(lstatSync(dir).isSymbolicLink()||!lstatSync(dir).isDirectory()))throw Error('Invalid 250 directory');
 const actual=existsSync(dir)?readdirSync(dir).sort():[];
 if(mode==='0'){
  if(actual.length)throw Error('250 art requires explicit private build; publication not authorized');
  return 'No 250 art in source-only build';
 }
 if(sha(raw)!==expectedManifest)throw Error('Unexpected 250 manifest');
 const m=JSON.parse(raw);
 if(m?.version!==254||m.artBatch!=='SHR-ART-250'||m.scope!=='private-candidate-only'||m.approvedForPublic!==false||
   m.count!==allowed254.length||m.files.length!==allowed254.length||actual.length!==allowed254.length)throw Error('Invalid 250 inventory');
 const expected=new Map(m.files.map(r=>[r.file,r]));
 if(expected.size!==allowed254.length||sha(JSON.stringify(m.files.map(r=>[r.file,r.bytes,r.sha256])))!==m.filesFingerprint)throw Error('250 fingerprint mismatch');
 let bytes=0;
 for(const [i,name] of actual.entries()){
  if(name!==allowed254[i]+'.webp')throw Error('Unexpected source or path '+name);
  const p=join(dir,name),s=lstatSync(p);if(!s.isFile()||s.isSymbolicLink())throw Error('Invalid 250 asset');
  const row=expected.get('items250-private/'+name),buf=readFileSync(p);
  if(!row||row.id!==allowed254[i]||row.bytes!==buf.length||row.sha256!==sha(buf)||buf.toString('ascii',0,4)!=='RIFF'||buf.toString('ascii',8,12)!=='WEBP')throw Error('250 asset hash or format mismatch: '+name);
  bytes+=buf.length;
 }
 if(bytes!==m.bytes)throw Error('250 total byte count mismatch');
 return 'Exact 10 private 250 WebP verified; NO publication approval';
}
if(process.argv[1]?.endsWith('release254Guard.mjs'))console.log(verifyRelease254(process.argv[2],readFileSync(process.argv[3])));
