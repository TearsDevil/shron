// Docker frontend build only: fail closed on missing/unapproved Fate art.
// Local private owner builds continue to use Vite directly, without publishing.
import {readFileSync, readdirSync, statSync, existsSync} from "node:fs";
import {createHash} from "node:crypto";
import {join, relative} from "node:path";
const flag=process.env.VITE_FATE201_PRIVATE_ART??"0";
if(!["0","1"].includes(flag))throw new Error("VITE_FATE201_PRIVATE_ART must be 0 or 1");
const root=process.argv[2]??"public/assets";
const path=process.argv[3]??"/tmp/shron-fate216-art-approval.json";
function leaves(dir){
 if(!existsSync(dir))return [];
 return readdirSync(dir).flatMap(name=>{const p=join(dir,name);return statSync(p).isDirectory()?leaves(p):[p]});
}
const actual=[...leaves(join(root,"fate201-private")),...leaves(join(root,"pilot208"))].sort();
if(flag==="0"){
 if(actual.length)throw new Error("Closed 0.9 art present in default Docker context. Explicit owner approval required.");
 console.log("Closed Fate art absent; default release guard passes.");
}else{
 const approved=JSON.parse(readFileSync(path,"utf8"));
 if(approved.count!==67||approved.fileTypes?.WebP!==63||approved.fileTypes?.manifest!==4||approved.files.length!==67)throw new Error("Unexpected exact Fate art count");
 const expected=new Map(approved.files.map(r=>[r.file,r]));
 if(actual.length!==expected.size)throw new Error("Incomplete/unexpected Fate art files in Docker context.");
 for(const p of actual){
  const key=relative(root,p).replaceAll("\\","/"),entry=expected.get(key),buf=readFileSync(p);
  if(!entry||entry.bytes!==buf.length||createHash("sha256").update(buf).digest("hex")!==entry.sha256)throw new Error("Fate art hash/size/allowlist mismatch: "+key);
 }
 console.log("Exact 63 WebP +4 manifest hashes/bytes verified.");
}
