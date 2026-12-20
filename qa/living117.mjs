import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,readdirSync} from "node:fs";
import test from "node:test";
import {buildLiving117,live117Eligible,livingPlayback117,livingPlan117} from "../frontend/src/combat061/living117.ts";

const assets=new URL("../frontend/public/assets/live117/",import.meta.url);
test("three derived WebPs only, atlas references, delays and hashes are valid",()=>{
 assert.deepEqual(readdirSync(assets).sort(),["foe-0.webp","foe-1.webp","foe.json","hero-0.webp","hero.json"]);
 for(const side of ["foe","hero"]){
  const doc=JSON.parse(readFileSync(new URL(side+".json",assets)));
  assert.equal(doc.version,1);assert.ok(doc.clips.idle&&doc.clips.fall);
  for(const page of doc.pages){
   const data=readFileSync(new URL(page.src,assets));
   assert.equal(data.subarray(8,12).toString(),"WEBP");
   assert.equal(createHash("sha256").update(data).digest("hex"),page.sha256);
  }
  for(const spec of Object.values(doc.clips)){
   let prev=-1;
   for(const [t,i,x,y,w,h,dx,dy] of spec.frames){
    assert.ok(t>=prev&&t<=spec.duration+.00002);prev=t;
    assert.ok(doc.pages[i]&&x>=0&&y>=0&&w>0&&h>0&&x+w<=1536&&y+h<=1536&&Number.isFinite(dx)&&Number.isFinite(dy));
   }
  }
 }
});
const bare={model:"male",weapon:"knotted_cudgel",shield:null};
const set={player:{condition:{weapon:5}},loadout:{armor:[],weapon:{condition:5}}};
test("D6 only with exact playable kit; condition 0 cannot revive a baked club",()=>{
 assert.equal(live117Eligible(bare,set),true);
 for(const id of [{...bare,model:"female"},{...bare,weapon:"hunter_spear"},{...bare,shield:"bark_buckler"}])
  assert.equal(live117Eligible(id,set),false);
 assert.equal(live117Eligible(bare,{...set,player:{condition:{weapon:0}}}),false);
 assert.equal(live117Eligible(bare,{...set,loadout:{armor:[{code:"hide_coat"}]}}),false);
 assert.equal(live117Eligible(bare),false);
});
test("visual timeline only emits flashes for confirmed relevant turn events",()=>{
 const fresh={key:"t2",action:"heavy",intent:"heavy",events:[{target:"enemy",type:"damage",amount:15},{target:"player",type:"dodge"}]};
 assert.equal(livingPlayback117(undefined,0).flash,Infinity);
 assert.equal(livingPlayback117(fresh,50).hero,"heavy");
 assert.equal(livingPlayback117(fresh,630).foe,"heavy");
 assert.ok(livingPlayback117(fresh,460).flash>0&&livingPlayback117(fresh,460).flash<100);
 assert.equal(livingPlayback117(fresh,1090,"victory").foe,"fall");
 assert.equal(livingPlayback117(undefined,1500,"defeat").hero,"fall");
 assert.equal(livingPlan117({key:"x",action:"guard",events:[{type:"damage",target:"player",amount:3,source:"poison"}]}).response,false);
});
test("unavailable image restores original renderer instead of throwing", async()=>{
 const old=globalThis.fetch;
 globalThis.fetch=async()=>new Response(JSON.stringify({version:1,pages:[{src:"foe-0.webp"}],clips:{idle:{duration:1,frames:[[0,0,1,1,1,1,0,0]]}}}),{headers:{"content-type":"application/json"}});
 try{assert.equal(await buildLiving117({},async()=>null,"foe"),null);}finally{globalThis.fetch=old;}
});
