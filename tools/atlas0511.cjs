// node tools/atlas0511.cjs INPUT OUTPUT (sharp)
const sharp=require("sharp"),{join}=require("node:path"),fs=require("node:fs");
const [src,out]=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
async function sprite(file,name,rect,width){
 const source=sharp(join(src,"D3_"+file+".jpg"));
 const {width:w,height:h}=await source.metadata();
 if(w!==(file==="FOREGROUND"?756:864)||h!==(file==="FOREGROUND"?1344:1152))throw Error(file);
 const [left,top,r,b]=rect;
 const {data,info}=await source.extract({left,top,width:r-left,height:b-top}).ensureAlpha().raw().toBuffer({resolveWithObject:true});
 for(let i=0;i<data.length;i+=4){
   const x=(i/4)%info.width,y=Math.floor(i/4/info.width);
   if(file==="FOREGROUND"&&y>760&&x<500){data[i+3]=0;continue}
   const g=data[i+1],other=Math.max(data[i],data[i+2]),spill=g-other;
   if(g<78||spill<26)continue;
   data[i+3]=Math.max(0,255-2.8*(spill-26));
   data[i+1]=Math.min(g,other+6);
 }
 await sharp(data,{raw:info}).resize({width}).webp({quality:85,alphaQuality:92}).toFile(join(out,name+".webp"));
}
(async()=>{
 await sprite("STAIRS_ATLAS","closed",[12,139,430,445],190);
 await sprite("STAIRS_ATLAS","descent",[439,61,852,524],174);
 await sprite("FOREGROUND","rafters",[0,0,756,1026],540);
 await sprite("STORAGE_ATLAS","woodpile",[22,840,207,1080],85);
 await sprite("STORAGE_ATLAS","herbs",[608,787,843,1080],108);
})().catch(e=>{console.error(e);process.exitCode=1});
