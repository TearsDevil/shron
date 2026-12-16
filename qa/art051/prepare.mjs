// Node 22. Run outside the game build. Outputs are for review only.
import sharp from "sharp";
import {writeFile,mkdir,readFile} from "node:fs/promises";
import {join} from "node:path";
import {createHash} from "node:crypto";
import {isolate,cells} from "./key.mjs";
import {audit} from "./geometry.mjs";

const [, ,file,folder,mode="green",cols="1",rows="1"]=process.argv;
if(!file||!folder)throw Error("Expected input, new output directory, key mode and optional columns and rows");
const read=async path=>JSON.parse((await readFile(path,"utf8")).replace(/^[\uFEFF\uE907]|[\uE907]$/g,"").replaceAll("\u000b","\n"));
if(file==="audit"){
  console.log(JSON.stringify(audit(await read(folder),await read(mode)),null,2));
}else{
  const data=await readFile(file);
  const original=sharp(data,{limitInputPixels:30_000_000});
  const {format,hasAlpha}=await original.metadata();
  const {data:p,info:{width:w,height:h}}=await original.rotate().toColourspace("srgb").ensureAlpha().raw().toBuffer({resolveWithObject:true});
  const pixels=isolate(p,w,h,mode==="background"?"alpha":mode);
  const boxes=mode==="background"?[{left:0,top:0,width:w,height:h}]:cells(pixels,w,h,Number(cols),Number(rows));
  await mkdir(folder);
  const manifest={reviewRequired:true,sha256:createHash("sha256").update(data).digest("hex"),format,hasAlpha,w,h,mode,boxes};
  for(const [i,rect] of boxes.entries()){
    await sharp(Buffer.from(pixels),{raw:{width:w,height:h,channels:4}}).extract(rect)
      .resize({width:mode==="background"?900:512,withoutEnlargement:true})
      .webp({quality:90,alphaQuality:100}).toFile(join(folder,i+".webp"));
  }
  await writeFile(join(folder,"review.json"),JSON.stringify(manifest,null,2));
}
