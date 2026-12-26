// Closed release art remains fail-closed. This guard does not grant consent:
// the operator must receive exact owner approval and set the separate manifest
// field before staging only the allowlisted runtime derivatives.
import {existsSync,readdirSync,readFileSync,lstatSync} from "node:fs";
import {join,relative} from "node:path";
import {createHash} from "node:crypto";
export const roots=["fate201-private","pilot208","shron217-private","shron218-private","shron219-private","shron220-private","shron221-private"];
export const flags=["VITE_FATE201_PRIVATE_ART","VITE_SHRON217_PRIVATE_ART","VITE_SHRON218_PRIVATE_ART","VITE_SHRON219_PRIVATE_ART","VITE_SHRON220_PRIVATE_ART","VITE_SHRON221_PRIVATE_ART"];
function leaves(dir){
 if(!existsSync(dir))return [];
 if(lstatSync(dir).isSymbolicLink())throw new Error("Closed art paths cannot be symlinks");
 if(!lstatSync(dir).isDirectory())throw new Error("Closed art root is not a directory");
 return readdirSync(dir).flatMap(n=>{const p=join(dir,n),s=lstatSync(p);if(s.isSymbolicLink())throw new Error("Closed art paths cannot be symlinks");return s.isDirectory()?leaves(p):[p]});
}
export function verifyRelease221(root,manifest,env=process.env){
 const mode=env.SHRON_221_ART_RELEASE??"0";
 if(!["0","1"].includes(mode)||flags.some(k=>!["0","1"].includes(env[k]??"0")))throw new Error("Invalid private release flag");
 const actual=roots.flatMap(n=>leaves(join(root,n))).map(p=>({p,file:relative(root,p).replaceAll("\\","/")}));
 if(mode==="0"){
  if(actual.length||flags.some(k=>env[k]==="1"))throw new Error("Closed 0.9 art or flags present without release approval");
  return "Default build has no closed art";
 }
 if(manifest?.version!==221||manifest.approvedForPublic!==true||typeof manifest.ownerApprovalReference!=="string"||!manifest.ownerApprovalReference.trim())throw new Error("Explicit exact owner publication approval missing");
 if(flags.some(k=>env[k]!=="1"))throw new Error("Full 0.9 art release requires all exact flags");
 if(manifest.count!==184||manifest.fileTypes?.WebP!==172||manifest.fileTypes?.manifest!==12||!Array.isArray(manifest.files)||manifest.files.length!==manifest.count)throw new Error("Unexpected 221 allowlist count");
 const expected=new Map(manifest.files.map(row=>[row.file,row]));
 if(expected.size!==manifest.count||actual.length!==manifest.count)throw new Error("Unexpected/duplicate/incomplete files in release art");
 let bytes=0,webp=0,json=0;
 for(const {p,file} of actual){
  if(!/^[A-Za-z0-9._/-]+\.(webp|json)$/.test(file)||file.split("/").includes(".."))throw new Error("Unexpected file type");
  const row=expected.get(file),buf=readFileSync(p);
  if(!row||row.bytes!==buf.length||createHash("sha256").update(buf).digest("hex")!==row.sha256)throw new Error("Exact release art hash mismatch: "+file);
  bytes+=buf.length;if(file.endsWith(".webp"))webp++;else json++;
 }
 if(bytes!==manifest.bytes||webp!==172||json!==12)throw new Error("Unexpected release art totals");
 return "Exact 184 approved runtime files verified";
}
if(process.argv[1]?.endsWith("release221Guard.mjs")){
 const root=process.argv[2]??"public/assets",path=process.argv[3]??"/tmp/shron-221-art-approval.json";
 const manifest=JSON.parse(readFileSync(path,"utf8"));
 console.log(verifyRelease221(root,manifest));
}
