import {createHash} from "node:crypto";
import {readFileSync,readdirSync} from "node:fs";
import {resolve} from "node:path";
const [root,manifest]=process.argv.slice(2);
const m=JSON.parse(readFileSync(manifest,"utf8"));
if (process.env.SHRON_096_ART_RELEASE!=="1" || process.env.VITE_SHRON267_PRIVATE_ART!=="1" || process.env.VITE_SHRON275_PRIVATE_ART!=="1") throw Error("0.9.6 closed derivative build requires explicit opt-in");
if (m.approvedForPublic!==true || m.count!==12 || m.files.length!==12) throw Error("invalid private review manifest");
for(const dir of ["cudgel267-private","road275-private"]){
 const names=readdirSync(resolve(root,dir)).sort();
 const expected=m.files.filter(x=>x.file.startsWith(dir+"/")).map(x=>x.file.split("/").at(-1)).sort();
 if(names.join("|")!==expected.join("|")) throw Error("unexpected derivative set "+dir);
}
for(const r of m.files){
 if(!/^(?:cudgel267-private|road275-private)\/[a-z_]+\.webp$/.test(r.file))throw Error("path");
 const b=readFileSync(resolve(root,r.file));
 if(b.length!==r.bytes || createHash("sha256").update(b).digest("hex")!==r.sha256)throw Error(r.file);
}
console.log("12 exact proposed 096 WebP (owner-authorized exact release)");
