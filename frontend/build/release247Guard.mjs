/** Supplement to the private 246 review pack; publication is never implied. */
import {createHash} from 'node:crypto';
import {lstatSync,readFileSync} from 'node:fs';
import {join} from 'node:path';
const exact=new Set([
 ...['coal','double_mitten','fur','knot','letter','mat','mitten','needle','net','safe_net','seal','service','swallow'].map(id=>'story_buffy_'+id+'.webp'),
 ...['COURT_BRIDGE_DRY','COURT_SUMMONS','FELIX_MARKET_NEUTRAL','ROOT_BEAM'].map(id=>'BUFFY_245_'+id+'.webp'),
]);
export function release247Guard(root,names,manifestPath,mode){
 const supplied=names.filter(name=>exact.has(name));
 if(mode==='0'){
  if(supplied.length)throw Error('247 art is private: explicit local review only');
  return names;
 }
 if(mode!=='1'||supplied.length!==exact.size||!manifestPath)throw Error('247 exact accepted supplement required');
 const raw=readFileSync(manifestPath);
 if(createHash('sha256').update(raw).digest('hex')!=='e1f80281426cd5237cd586ab23bd7a76e3479976453909d2ea1e97d3f646f2ec')throw Error('Unexpected 247 source manifest');
 const m=JSON.parse(raw.toString('utf8'));
 if(m.base!=='06131e3b12392861876057de168b38c60294f6fb'||m.approvedForPublic!==false||m.items.length!==exact.size||new Set(m.items.map(x=>x.file)).size!==exact.size)throw Error('Unexpected 247 scope or count');
 let size=0;
 for(const row of m.items){
  if(!exact.has(row.file)||row.file!==row.id+'.webp')throw Error('Unexpected 247 path');
  const path=join(root,'buffy246',row.file),info=lstatSync(path);
  if(!info.isFile()||info.isSymbolicLink())throw Error('Unexpected 247 asset type');
  const bytes=readFileSync(path);size+=bytes.length;
  if(bytes.length!==row.bytes||bytes.toString('ascii',0,4)!=='RIFF'||bytes.toString('ascii',8,12)!=='WEBP'||createHash('sha256').update(bytes).digest('hex')!==row.sha256)throw Error('Bad 247 asset '+row.file);
 }
 if(size!==621760)throw Error('Bad aggregate 247 size');
 console.log('17 exact private 247 WebP verified');
 return names.filter(name=>!exact.has(name));
}
