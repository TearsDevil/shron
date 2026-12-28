/** Separate optional branch of the exact 246 art allowlist. */
import {createHash} from "node:crypto";
import {lstatSync,readFileSync} from "node:fs";
import {join} from "node:path";
const exactNames=["sprite.webp","sprite-layout.json"];
const hash=b=>createHash("sha256").update(b).digest("hex");
export function release245dGuard(root,names,manifestPath,mode){
  const supplied=names.filter(n=>exactNames.includes(n));
  if(!["0","1"].includes(mode))throw Error("Invalid closed 245D atlas build mode");
  if(mode==="0"){
    if(supplied.length)throw Error("245D atlas is private: explicit local review build only");
    return;
  }
  if(supplied.length!==2||!manifestPath)throw Error("245D exact sprite and layout required");
  const m=JSON.parse(readFileSync(manifestPath,"utf8"));
  if(m.scope!=="private-0.9.4-245D-atlas-review-only"||m.approvedForPublic!==false||m.count!==2||m.webpCount!==1||m.layoutCount!==1||m.files.length!==2||new Set(m.files.map(f=>f.file)).size!==2)throw Error("Bad 245D manifest");
  let size=0;let layout,spriteHash;
  for(const entry of m.files){
    if(!entry.file.startsWith("buffy246/")||!exactNames.includes(entry.file.slice(9)))throw Error("Unexpected 245D asset path");
    const path=join(root,entry.file);const info=lstatSync(path);if(!info.isFile()||info.isSymbolicLink())throw Error("Unexpected 245D asset type");
    const bytes=readFileSync(path);size+=bytes.length;
    if(bytes.length!==entry.bytes||hash(bytes)!==entry.sha256)throw Error("Bad 245D asset "+entry.file);
    if(entry.file.endsWith(".webp")){
      if(bytes.toString("ascii",0,4)!=="RIFF"||bytes.toString("ascii",8,12)!=="WEBP"||entry.width!==1024||entry.height!==960||entry.mode!=="RGBA")throw Error("Bad 245D sprite");
      spriteHash=entry.sha256;
    }else layout=JSON.parse(bytes.toString("utf8"));
  }
  if(size!==m.bytes||!spriteHash||!layout||layout.config?.src!=="/assets/buffy246/sprite.webp"||layout.config.sha256!==spriteHash||layout.masterSha256!==m.masterSha256||layout.width!==1024||layout.height!==960||layout.cell?.join(",")!=="128,96"||layout.anchor?.join(",")!=="64,78"||layout.cells?.length!==80||layout.dirs?.join(",")!=="E,SE,S,SW,W,NW,N,NE"||layout.cells.some((c,i)=>c.i!==i||c.row!==Math.floor(i/8)||c.col!==i%8||c.margin<4)||new Set(layout.cells.map(c=>c.hash)).size!==80)throw Error("Bad 245D layout");
  console.log("245D exact optional sprite + layout, 80 frames");
}
