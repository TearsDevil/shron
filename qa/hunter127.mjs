import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {existsSync,readFileSync,readdirSync} from "node:fs";
import {acceptHunter127,buildLiving117,liveEnemy119,livingPlan117,livingPlayback117} from "../frontend/src/combat061/living117.ts";

const id="pilot_marsh_hunter";
const hit={target:"player",type:"damage",source:"enemy",amount:16};
const blocked={target:"player",type:"block",source:"guard",amount:12};
const dodged={target:"player",type:"dodge",source:"enemy",amount:18};
const cue=(intent,events,action="guard")=>({key:"turn:4",intent,events,action});
const show=(c,t=570,result)=>livingPlayback117(c,t,result,id);
test("exact existing server ID and kill switch",async()=>{
 assert.equal(liveEnemy119(id),undefined);
 assert.equal(liveEnemy119(id,false,false,true),id);
 assert.equal(liveEnemy119("marsh_hunter",true,true,true),undefined);
 assert.equal(await buildLiving117({},async()=>{throw Error("unexpected asset request")},"foe",id),null);
});
test("hook and net correspond to existing responses only",()=>{
 for(const event of [hit,blocked,dodged]){
  assert.equal(show(cue("strike",[event])).foe,"incoming");
  assert.equal(show(cue("heavy",[event])).foe,"heavy");
  assert.equal(livingPlan117(cue("heavy",[event]),id).poison,false);
 }
 for(const events of [[],[{...hit,source:"poison"}],[{...hit,source:"other"}],[{...hit,amount:0}]]){
  assert.equal(show(cue("heavy",events)).foe,"idle");
 }
 for(const source of ["counter","hunt_counter"]){
  assert.equal(show(cue("brace",[{...hit,source}],"heavy"),900).foe,"incoming");
 }
});
test("hunter's own dodge, damage, terminal victory and restored idle",()=>{
 assert.equal(show(cue("brace",[{type:"dodge",target:"enemy",source:"hunter"}],"attack")).foe,"evade");
 assert.equal(show(cue("strike",[{...hit,target:"enemy",source:"attack"}],"attack")).foe,"hurt");
 assert.equal(show(undefined,1500,"victory").foe,"fall");
 assert.equal(show(undefined,1500).foe,"idle");
 assert.equal(show(undefined,1500,"defeat").hero,"fall");
});
const dir=new URL("../frontend/public/assets/live127/",import.meta.url),file=new URL("foe.json",dir);
test("complete optimized atlas, pose clips, hashes and WebP bounds",{skip:!existsSync(file)},()=>{
 const m=JSON.parse(readFileSync(file));
 assert.ok(acceptHunter127(m));
 assert.ok(!acceptHunter127({...m,sourceCount:19}));
 assert.ok(!acceptHunter127({...m,profile:"pilot_leech"}));
 assert.ok(!acceptHunter127({...m,clips:{...m.clips,heavy:{...m.clips.heavy,impact:.73}}}));
 assert.deepEqual(readdirSync(dir).sort(),[...m.pages.map(p=>p.src),"foe.json"].sort());
 let bytes=0;
 for(const p of m.pages){
  assert.match(p.src,/^foe-[0-5]\.webp$/);
  const buffer=readFileSync(new URL(p.src,dir));bytes+=buffer.length;
  assert.equal(buffer.subarray(8,12).toString(),"WEBP");
  assert.equal(createHash("sha256").update(buffer).digest("hex"),p.sha256);
 }
 assert.ok(bytes<2000000,"optimize frames for mobile");
 for(const c of Object.values(m.clips)){
  for(const [t,i,x,y,w,h,dx,dy] of c.frames){
   assert.ok(m.pages[i]&&t>=0&&t<=c.duration+.001&&x>=0&&y>=0&&w>0&&h>0&&x+w<=1536&&y+h<=1536);
   assert.ok(Number.isFinite(dx)&&Number.isFinite(dy));
  }
 }
});
