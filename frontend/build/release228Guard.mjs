// Final 0.9 publication guard. Approval is external, explicit and exact.
// Never stages, uploads, approves or mutates a file.
import {existsSync,readdirSync,readFileSync,lstatSync} from "node:fs";
import {join,relative} from "node:path";
import {createHash} from "node:crypto";
export const roots=["fate201-private","pilot208","shron217-private","shron218-private","shron219-private","shron220-private","shron221-private","shron225-private","shron226-private","shron227-private"];
export const flags=["VITE_FATE201_PRIVATE_ART","VITE_SHRON217_PRIVATE_ART","VITE_SHRON218_PRIVATE_ART","VITE_SHRON219_PRIVATE_ART","VITE_SHRON220_PRIVATE_ART","VITE_SHRON221_PRIVATE_ART","VITE_SHRON225_PRIVATE_ART","VITE_SHRON227_PRIVATE_ART"];
const hash=b=>createHash("sha256").update(b).digest("hex");
function leaves(dir){
 if(!existsSync(dir))return [];
 if(lstatSync(dir).isSymbolicLink()||!lstatSync(dir).isDirectory())throw Error("Invalid closed asset root");
 return readdirSync(dir).flatMap(n=>{const p=join(dir,n),s=lstatSync(p);if(s.isSymbolicLink())throw Error("No symlinks in release art");return s.isDirectory()?leaves(p):[p]});
}
export function verifyRelease228(root,manifest,env=process.env){
 const mode=env.SHRON_228_ART_RELEASE??"0";
 if(!["0","1"].includes(mode)||flags.some(k=>!["0","1"].includes(env[k]??"0")))throw Error("Invalid release flag");
 const actual=roots.flatMap(n=>leaves(join(root,n))).map(p=>({p,file:relative(root,p).replaceAll("\\","/")}));
 if(mode==="0"){
  if(actual.length||flags.some(k=>env[k]==="1"))throw Error("Closed 0.9 art or flags present without exact approval");
  return "Default build contains no closed art";
 }
 if(manifest?.version!==228||manifest.approvedForPublic!==true||typeof manifest.ownerApprovalReference!=="string"||!manifest.ownerApprovalReference.trim())throw Error("Explicit exact owner publication approval missing");
 if(flags.some(k=>env[k]!=="1"))throw Error("Missing required private art flag");
 if(!Array.isArray(manifest.files)||manifest.count!==manifest.files.length||manifest.count!==actual.length)throw Error("Unexpected release art files");
 const expected=new Map(manifest.files.map(row=>[row.file,row]));
 if(expected.size!==manifest.count)throw Error("Duplicate release art entry");
 // Fingerprint exact ordered entries (including sizes) so approval is
 // constrained to the manifest the owner was shown, not just file count.
 const fingerprint=hash(JSON.stringify(manifest.files.map(r=>[r.file,r.bytes,r.sha256])));
 if(fingerprint!==manifest.filesFingerprint||manifest.approvedFingerprint!==fingerprint)throw Error("Approval fingerprint mismatch");
 const counts={WebP:0,manifest:0,originalFoley:0};let bytes=0;
 for(const {p,file} of actual){
  const valid=/^[A-Za-z0-9._/-]+\.(webp|json)$/.test(file)||file==="shron225-private/prologue/breath.mp3";
  if(!valid||file.split("/").includes(".."))throw Error("Unexpected source or audio file");
  const row=expected.get(file),buf=readFileSync(p);
  if(!row||row.bytes!==buf.length||hash(buf)!==row.sha256)throw Error("Exact release art hash mismatch: "+file);
  bytes+=buf.length;counts[file.endsWith(".webp")?"WebP":file.endsWith(".json")?"manifest":"originalFoley"]++;
 }
 if(bytes!==manifest.bytes||Object.keys(counts).some(k=>counts[k]!==manifest.fileTypes?.[k]))throw Error("Unexpected release art totals");
 return "Exact "+manifest.count+" approved runtime files verified";
}
if(process.argv[1]?.endsWith("release228Guard.mjs"))console.log(verifyRelease228(process.argv[2]??"public/assets",JSON.parse(readFileSync(process.argv[3],"utf8"))));
