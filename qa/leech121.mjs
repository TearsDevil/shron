import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,readdirSync} from "node:fs";
import {acceptLeech121,buildLiving117,liveEnemy119,livingPlan117,livingPlayback117} from "../frontend/src/combat061/living117.ts";

test("exact existing server ID and kill switch",async()=>{
 assert.equal(liveEnemy119("pilot_leech"),undefined);
 assert.equal(liveEnemy119("pilot_leech",false,true),"pilot_leech");
 assert.equal(liveEnemy119("leech",true,true),undefined);
 assert.equal(await buildLiving117({},async()=>{throw Error("unexpected asset request")},"foe","pilot_leech"),null);
});
test("heavy hit and cast use only confirmed effects; no fictional life drain",()=>{
 const poison={type:"poison",target:"player",source:"enemy",before:0,after:2};
 const cue={key:"hunt:9",action:"attack",intent:"heavy",events:[{target:"player",type:"damage",source:"enemy",amount:16},poison]};
 assert.equal(livingPlan117(cue,"pilot_leech").poison,true);
 assert.equal(livingPlan117(cue,"mavka").poison,false);
 assert.equal(livingPlan117({...cue,intent:"brace"},"pilot_leech").poison,false);
 for(const events of [
   [{target:"player",type:"dodge",source:"enemy",amount:22}],
   [{target:"player",type:"block",source:"guard",amount:16}],
   [{...poison,source:"tick"}],
   [{...poison,source:"antidote",after:0}],
 ])assert.equal(livingPlan117({...cue,events},"pilot_leech").poison,false);
 assert.equal(livingPlayback117(cue,650,undefined,"pilot_leech").foe,"heavy");
 assert.ok(Number.isFinite(livingPlayback117(cue,650,undefined,"pilot_leech").poisonFlash));
 assert.equal(livingPlayback117(undefined,650,undefined,"pilot_leech").poisonFlash,Infinity);
 assert.equal(livingPlayback117(undefined,1500,"victory","pilot_leech").foe,"fall");
});
test("complete optimized atlas, exact hash and safe frame geometry",()=>{
 const dir=new URL("../frontend/public/assets/live121/",import.meta.url),name="foe.json";
 const f=JSON.parse(readFileSync(new URL(name,dir)));
 assert.ok(acceptLeech121(f));
 assert.ok(!acceptLeech121({...f,complete:false}));
 assert.ok(!acceptLeech121({...f,profile:"mavka"}));
 assert.ok(f.pages.length>0&&f.pages.length<=6);
 assert.deepEqual(readdirSync(dir).sort(),[...f.pages.map(p=>p.src),name].sort());
 let bytes=0;
 for(const p of f.pages){
  assert.match(p.src,/^foe-[0-5]\.webp$/);
  const b=readFileSync(new URL(p.src,dir));
  bytes+=b.length;
  assert.equal(b.subarray(8,12).toString(),"WEBP");
  assert.equal(createHash("sha256").update(b).digest("hex"),p.sha256);
 }
 assert.ok(bytes<2000000,"optimize frames for mobile");
 for(const clip of Object.values(f.clips)){
  let last=-1;
  for(const [t,p,x,y,w,h,dx,dy] of clip.frames){
   assert.ok(f.pages[p]&&t>=last&&t<=clip.duration+.001&&x>=0&&y>=0&&w>0&&h>0&&x+w<=2048&&y+h<=2048);
   assert.ok(Number.isFinite(dx)&&Number.isFinite(dy));
   last=t;
  }
 }
});
