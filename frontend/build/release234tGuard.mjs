// Explicit, private-only derivative gate; does not authorize publication.
import {existsSync,readdirSync,lstatSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const sha=b=>createHash('sha256').update(b).digest('hex');
export const permitted = new Set([
 'watch_hort_tendon','watch_silver_moss','watch_black_fang','watch_burnt_cord',
 'watch_black_pin','watch_spring','watch_moon_hide','watch_bitter_root','watch_field_resin','hunt_trophy_marsh_light',
 '160_night_pin_shield','160_night_cord_belt','160_night_hort_club','160_night_moon_coat','160_night_resin_ward','160_night_moss_boots'
]);
export function verifyRelease234t(root, manifest, env=process.env){
 const mode=env.SHRON_234T_ART_PRIVATE??'0', flag=env.VITE_SHRON234T_PRIVATE_ART??'0';
 if(!['0','1'].includes(mode)||flag!==mode)throw Error('Invalid 234T private build mode');
 const dir=join(root,'night234t');
 if(existsSync(dir)&&(lstatSync(dir).isSymbolicLink()||!lstatSync(dir).isDirectory()))throw Error('Invalid 234T directory');
 const actual=existsSync(dir)?readdirSync(dir).sort():[];
 if(mode==='0'){
  if(actual.length)throw Error('234T art requires explicit private build; publication not authorized');
  return 'No 234T art in source-only build';
 }
 if(manifest?.version!==234||manifest.scope!=='private-candidate-only'||manifest.approvedForPublic!==false||
    !Array.isArray(manifest.files)||manifest.count!==manifest.files.length||actual.length!==manifest.count||manifest.count<1||manifest.count>permitted.size)throw Error('Unexpected private 234T inventory');
 const expected=new Map(manifest.files.map(r=>[r.file,r]));
 if(expected.size!==manifest.count||sha(JSON.stringify(manifest.files.map(r=>[r.file,r.bytes,r.sha256])))!==manifest.filesFingerprint)throw Error('234T fingerprint mismatch');
 let bytes=0;
 for(const name of actual){
  if(!name.endsWith('.webp')||!permitted.has(name.slice(0,-5)))throw Error('Unexpected 234T source file: '+name);
  const p=join(dir,name),s=lstatSync(p);if(!s.isFile()||s.isSymbolicLink())throw Error('Invalid 234T asset');
  const row=expected.get('night234t/'+name),buf=readFileSync(p);
  if(!row||row.bytes!==buf.length||row.sha256!==sha(buf)||buf.subarray(0,4).toString()!=='RIFF'||buf.subarray(8,12).toString()!=='WEBP')throw Error('234T exact format/hash mismatch: '+name);
  bytes+=buf.length;
 }
 if(bytes!==manifest.bytes)throw Error('234T byte count mismatch');
 return 'Exact '+manifest.count+' private 234T WebP verified; NO publication approval';
}
if(process.argv[1]?.endsWith('release234tGuard.mjs'))console.log(verifyRelease234t(process.argv[2],JSON.parse(readFileSync(process.argv[3],'utf8'))));
