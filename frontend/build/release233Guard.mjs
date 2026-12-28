// Private 233B packing guard. Public publication remains a separate approval.
import {readdirSync,lstatSync,existsSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
export function verifyRelease233(root,manifest,env=process.env){
 const mode=env.SHRON_233_ART_PRIVATE??'0';
 if(!['0','1'].includes(mode))throw Error('Invalid 233 private build mode');
 const dir=join(root,'road233');
 const actual=existsSync(dir)?readdirSync(dir).sort():[];
 if(mode==='0'){
  if(actual.length)throw Error('233 art requires explicit private build mode; publication is not authorized');
  return 'No 233 art in source-only build';
 }
 if(manifest?.version!==234||manifest.scope!=='private-candidate-only'||manifest.approvedForPublic!==false||
    !Array.isArray(manifest.files)||manifest.count!==45||manifest.count!==manifest.files.length||actual.length!==manifest.count)throw Error('Unexpected private 233 inventory');
 if(existsSync(dir)&&(lstatSync(dir).isSymbolicLink()||!lstatSync(dir).isDirectory()))throw Error('Invalid 233 directory');
 const expected=new Map(manifest.files.map(row=>[row.file,row]));
 if(expected.size!==manifest.count||sha(JSON.stringify(manifest.files.map(r=>[r.file,r.bytes,r.sha256])))!==manifest.filesFingerprint)throw Error('233 manifest fingerprint mismatch');
 let bytes=0;
 for(const name of actual){
  if(!/^(?:[a-z]+_\d{2}|motif_[a-z]+)\.webp$/.test(name))throw Error('Unexpected 233 source file: '+name);
  const p=join(dir,name);if(!lstatSync(p).isFile()||lstatSync(p).isSymbolicLink())throw Error('Invalid 233 asset');
  const row=expected.get('road233/'+name),buf=readFileSync(p);
  if(!row||row.bytes!==buf.length||row.sha256!==sha(buf)||buf.subarray(0,4).toString()!=='RIFF'||buf.subarray(8,12).toString()!=='WEBP')throw Error('233 exact hash or format mismatch: '+name);
  bytes+=buf.length;
 }
 if(bytes!==manifest.bytes)throw Error('233 byte count mismatch');
 return 'Exact '+manifest.count+' private 233 WebP verified; not approved for public release';
}
if(process.argv[1]?.endsWith('release233Guard.mjs'))console.log(verifyRelease233(process.argv[2],JSON.parse(readFileSync(process.argv[3],'utf8'))));
