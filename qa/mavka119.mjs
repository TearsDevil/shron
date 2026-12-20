import assert from "node:assert/strict";
import test from "node:test";
import {readFileSync,readdirSync} from "node:fs";
import {createHash} from "node:crypto";
import {acceptMavka119,buildLiving117,liveEnemy119,liveEnemyReady119,livingPlan117,livingPlayback117} from "../frontend/src/combat061/living117.ts";

test("the disabled switch cannot fetch the Mavka pack",async()=>{
 assert.equal(liveEnemy119("mavka"),undefined);
 assert.equal(liveEnemy119("mavka",true),"mavka");
 assert.equal(liveEnemy119("bog_wraith"),"bog_wraith");
 assert.equal(liveEnemy119("Mavka"),undefined);
 let requests=0;
 const old=globalThis.fetch;
 globalThis.fetch=async()=>{requests++;throw new Error("network prohibited")};
 try{
  assert.equal(await buildLiving117({},async()=>null,"foe","mavka"),null);
  assert.equal(requests,0);
  assert.equal(liveEnemyReady119("mavka"),false);
 }finally{globalThis.fetch=old;}
});
test("a partial package cannot replace existing art",()=>{
 const clip={duration:1,frames:[[0],[1]]}, clips=Object.fromEntries(["idle","incoming","heavy","hurt","fall"].map(k=>[k,clip]));
 const exact={version:1,profile:"mavka",sourceCount:18,complete:true,clips};
 assert.equal(acceptMavka119(exact),true);
 assert.equal(acceptMavka119({...exact,sourceCount:10}),false);
 assert.equal(acceptMavka119({...exact,profile:"bog_wraith"}),false);
 assert.equal(acceptMavka119({...exact,complete:false}),false);
 assert.equal(acceptMavka119({...exact,clips:{idle:clip}}),false);
});
test("Mavka takes the existing server intent only; no false hit on brace or recovery",()=>{
 const curse={key:"mire:6",action:"guard",intent:"heavy",events:[{target:"player",type:"stamina",source:"curse",amount:9}]};
 assert.equal(livingPlan117(curse,"mavka").response,true);
 assert.equal(livingPlan117(curse,"bog_wraith").response,false);
 assert.equal(livingPlan117({...curse,intent:"brace"},"mavka").response,false);
 assert.equal(livingPlayback117(undefined,500,undefined,"mavka").foe,"idle");
 assert.equal(livingPlayback117(curse,600,undefined,"mavka").foe,"heavy");
});


test("released atlas is complete and contains only normalized WebP with safe frame geometry",()=>{
 const dir=new URL("../frontend/public/assets/live119/",import.meta.url);
 const f=JSON.parse(readFileSync(new URL("foe.json",dir)));
 assert.ok(acceptMavka119(f));
 assert.deepEqual(readdirSync(dir).sort(),[...f.pages.map(p=>p.src),"foe.json"].sort());
 assert.ok(f.pages.length<=3);
 for(const page of f.pages){
  const b=readFileSync(new URL(page.src,dir));
  assert.equal(b.subarray(8,12).toString(),"WEBP");
  assert.equal(createHash("sha256").update(b).digest("hex"),page.sha256);
 }
 for(const motion of Object.values(f.clips))for(const [t,p,x,y,w,h,dx,dy] of motion.frames){
  assert.ok(f.pages[p]&&t>=0&&t<=motion.duration+.001&&x>=0&&y>=0&&x+w<=1536&&y+h<=1536&&w>0&&h>0);
  assert.ok(Number.isFinite(dx)&&Number.isFinite(dy)&&dx>365&&dx+w/.8<840);
 }
});
