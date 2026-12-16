// Usage: node tools/atlas0512.cjs frontend/public/assets/0.3.0/characters OUTPUT D6_INPUT
// Keep all original poses. Correct source offsets before switching frames.
const sharp=require("sharp"), {join}=require("node:path"),fs=require("node:fs");
const [dir,out,d6]=process.argv.slice(2);
const presets=["preset_m_hunter_0","preset_m_wanderer_0","preset_m_guardsman_0","preset_m_fisherman_0","preset_f_herbalist_0","preset_f_craftsman_0","preset_f_fisher_0","preset_f_scout_0"];
fs.mkdirSync(out,{recursive:true});
// Refit the three legacy sprites clipped at the ankle. Anchor X is
// measured at the trouser hem relative to the idle pose on a 96px tile.
const hems={preset_f_herbalist_0:[29,49],preset_f_scout_0:[39,72],preset_f_fisher_0:[38,64]};
async function shoes(){
 const {data,info}=await sharp(join(d6,"D6_FEMALE_RIG_CLOTHING_ATLAS.png"))
  .extract({left:934,top:665,width:162,height:135}).ensureAlpha().raw().toBuffer({resolveWithObject:true});
 for(let i=0;i<data.length;i+=4){
   const diff=data[i+1]-Math.max(data[i],data[i+2]);
   if(diff>22){data[i+3]=Math.max(0,255-3*(diff-22));data[i+1]=Math.max(data[i],data[i+2])}
 }
 return sharp(data,{raw:info}).modulate({brightness:.74}).resize(19,13,{fit:"fill"}).png().toBuffer();
}
async function build(preset){
 const frames=[],centers=[],shoe=await shoes();let frame=0;
 for(const key of ["0","idle_1","walk_0","walk_1"]){
   const input=join(dir,preset.slice(0,-1)+key+".png");
   const {data,info}=await sharp(input).ensureAlpha().raw().toBuffer({resolveWithObject:true});
   if(info.width!==96||info.height!==148)throw Error(input);
   let bottom=0,total=0,moment=0;
   for(let y=0;y<148;y++)for(let x=0;x<96;x++){
     const alpha=data[4*(96*y+x)+3];
     if(alpha>90)bottom=y;
     if(y>=48&&y<91){moment+=x*alpha;total+=alpha}
   }
   if(bottom<135||!total)throw Error(input);
   centers.push(Math.round(moment/total));
   const feet=hems[preset];
   const top=(feet?144:154)-bottom;
   const left=10+centers[0]-centers.at(-1);
   if(left<0||left>20)throw Error("Unexpected drift "+input);
   const pose=await sharp(input).extract({left:0,top:0,width:96,height:bottom+1}).png().toBuffer();
   frames.push({input:pose,top,left:116*frame+left});
   if(feet){
     const dx=frame===2?-2:frame===3?2:0;
     frames.push({input:shoe,left:116*frame+10+feet[1]-7-dx,top:140-(frame===3?2:0)});
     frames.push({input:shoe,left:116*frame+10+feet[0]-7+dx,top:142-(frame===2?2:0)});
   }
   frame++;
 }
 await sharp({create:{width:464,height:155,channels:4,background:"#00000000"}}).composite(frames)
    .webp({quality:92,alphaQuality:100}).toFile(join(out,preset+".webp"));
 console.log(preset,centers);
}
(async()=>{for(const name of presets)await build(name)})().catch(e=>{console.error(e);process.exitCode=1});
