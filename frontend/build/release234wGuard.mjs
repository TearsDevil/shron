import {readFileSync,readdirSync,existsSync,lstatSync} from 'node:fs';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
const root=process.argv[2], m=JSON.parse(readFileSync(process.argv[3],'utf8'));
const dirs=["art239-private","art243-scenes-private","items243-private","marineris234w","road235236","storyaudit234w-private"];
const mode=process.env.SHRON_234W_ART_PRIVATE??'0';
if(!['0','1'].includes(mode))throw Error('Invalid closed 234W build mode');
const files=[];
for(const dir of dirs){
 const path=join(root,dir);
 if(!existsSync(path))continue;
 if(!lstatSync(path).isDirectory()||lstatSync(path).isSymbolicLink())throw Error('Invalid directory');
 for(const name of readdirSync(path))files.push(dir+'/'+name);
}
if(mode==='0'){
 if(files.length)throw Error('234W art is private: explicit local review build only');
}else{
 if(m.scope!=='private-0.9.3-candidate-only'||m.approvedForPublic!==false||m.count!==101||m.files.length!==101||files.length!==101)throw Error('Bad private manifest');
 const listed=new Set(m.files.map(x=>x.file));
 if(listed.size!==101||files.some(x=>!listed.has(x)))throw Error('Unexpected art');
 for(const f of m.files){const path=join(root,f.file),stat=lstatSync(path),b=readFileSync(path);
 if(!stat.isFile()||stat.isSymbolicLink()||!f.file.endsWith('.webp')||b.length!==f.bytes||b.toString('ascii',0,4)!=='RIFF'||b.toString('ascii',8,12)!=='WEBP'||createHash('sha256').update(b).digest('hex')!==f.sha256)throw Error('Bad asset '+f.file)}
 console.log('101 exact private WebP verified');
}
