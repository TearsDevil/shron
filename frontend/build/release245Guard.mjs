/** Default-deny private art. An explicit local-review argument is not release approval. */
import {createHash} from "node:crypto";
import {existsSync,lstatSync,readFileSync,readdirSync} from "node:fs";
import {join} from "node:path";
const [root,manifestPath]=process.argv.slice(2);
const mode=process.env.SHRON_245_ART_PRIVATE??"0";
if(!["0","1"].includes(mode)) throw Error("Invalid closed 245 build mode");
const m=JSON.parse(readFileSync(manifestPath,"utf8"));
const directory=join(root,"buffy245");
const expected=new Set(["buffy","b2r","b3"].flatMap(part=>[0,1,2,3].map(pic=>part+"-"+pic+".webp")));
let names=[];
if(existsSync(directory)){
  if(lstatSync(directory).isSymbolicLink()||!lstatSync(directory).isDirectory())throw Error("Invalid Buffy asset directory");
  names=readdirSync(directory);
}
if(mode==="0"){
  if(names.length) throw Error("245 art is private: explicit local review build only");
}else{
  if(m.scope!=="private-0.9.4-candidate-only"||m.approvedForPublic!==false||m.count!==expected.size||m.files.length!==expected.size||names.length!==expected.size||names.some(n=>!expected.has(n))) throw Error("Unexpected 245 asset count or scope");
  if(new Set(m.files.map(f=>f.file)).size!==expected.size)throw Error("Duplicate 245 manifest path");
  let size=0;
  for(const entry of m.files){
    if(!/^buffy245\/(?:buffy|b2r|b3)-[0-3]\.webp$/.test(entry.file))throw Error("Unexpected asset path");
    const path=join(root,entry.file);const info=lstatSync(path);if(!info.isFile()||info.isSymbolicLink())throw Error("Unexpected asset type");
    const bytes=readFileSync(path);size+=bytes.length;
    if(bytes.length!==entry.bytes||bytes.toString("ascii",0,4)!=="RIFF"||bytes.toString("ascii",8,12)!=="WEBP"||createHash("sha256").update(bytes).digest("hex")!==entry.sha256)throw Error("Bad asset "+entry.file);
  }
  if(size!==m.bytes)throw Error("Bad aggregate 245 size");
  console.log("12 exact private Buffy story WebP verified");
}
