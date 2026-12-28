/** Exact private 246 assets; local opt-in is not publication permission. */
import {createHash} from "node:crypto";
import {existsSync,lstatSync,readFileSync,readdirSync} from "node:fs";
import {join} from "node:path";
import {release245dGuard} from "./release245dGuard.mjs";
import {release247Guard} from "./release247Guard.mjs";
const [root,manifestPath,atlasManifestPath,supplementManifestPath]=process.argv.slice(2);
const mode=process.env.SHRON_246_ART_PRIVATE??"0",atlasMode=process.env.SHRON_245D_ART_PRIVATE??"0";
if(!["0","1"].includes(mode)) throw Error("Invalid closed 246 build mode");
const m=JSON.parse(readFileSync(manifestPath,"utf8"));
const directory=join(root,"buffy246");
const expected=new Set([
 ...["marineris","night"].flatMap(p=>[0,1,2,3].map(i=>p+"-"+i+".webp")),
 ...[0,1,2].map(i=>"pose-"+i+".webp"),
 ...["angry","begging","belly-trap","fish","grooming","mouse","nav","protector","standing","stretch"].map(p=>"cat-"+p+".webp"),
 ...["kuzmich","ustinya","pustodom","pelageya","savva","mouse-lawyer","luka","tikhon","ulyana"].map(p=>"npc-"+p+".webp"),
 ...["knife","warmer","whistle","yarn"].map(p=>"story_buffy_"+p+".webp"),
 "golden-thread-r2.webp","ninth-life.webp",
]);
let names=[];
if(existsSync(directory)){
 if(lstatSync(directory).isSymbolicLink()||!lstatSync(directory).isDirectory())throw Error("Invalid Buffy 246 asset directory");
 names=readdirSync(directory);
}
release245dGuard(root,names,atlasManifestPath,atlasMode);
if(atlasMode==="1"){
 if(mode!=="1")throw Error("245D requires base private 246 review");
 names=names.filter(n=>n!=="sprite.webp"&&n!=="sprite-layout.json");
}
names=release247Guard(root,names,supplementManifestPath,mode);
if(mode==="0"){
 if(names.length) throw Error("246 art is private: explicit local review build only");
}else{
 if(m.scope!=="private-0.9.4-246-candidate-only"||m.approvedForPublic!==false||m.count!==expected.size||m.files.length!==expected.size||names.length!==expected.size||names.some(n=>!expected.has(n))) throw Error("Unexpected 246 asset count or scope");
 if(new Set(m.files.map(f=>f.file)).size!==expected.size)throw Error("Duplicate 246 manifest path");
 let size=0;
 for(const entry of m.files){
  if(!entry.file.startsWith("buffy246/")||!expected.has(entry.file.slice(9)))throw Error("Unexpected asset path");
  const path=join(root,entry.file);const info=lstatSync(path);if(!info.isFile()||info.isSymbolicLink())throw Error("Unexpected asset type");
  const bytes=readFileSync(path);size+=bytes.length;
  if(bytes.length!==entry.bytes||bytes.toString("ascii",0,4)!=="RIFF"||bytes.toString("ascii",8,12)!=="WEBP"||createHash("sha256").update(bytes).digest("hex")!==entry.sha256)throw Error("Bad asset "+entry.file);
 }
 if(size!==m.bytes)throw Error("Bad aggregate 246 size");
 console.log("36 exact private Buffy 246 WebP verified");
}
