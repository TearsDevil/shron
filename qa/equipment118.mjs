import test from "node:test";
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {readFileSync,readdirSync} from "node:fs";
import ts from "../frontend/node_modules/typescript/lib/typescript.js";

const src=new URL("../frontend/src/combat061/equipment118.ts",import.meta.url);
const gate=readFileSync(new URL("./heroine120.ts",src),"utf8");
const text=gate+"\n"+readFileSync(src,"utf8").replace(/^import .* from "\.\/heroine120";$/m,"").replace(/^import (\w+) from "(.*?)\?url";$/gm,(_,k,path)=>"const "+k+"="+JSON.stringify(path)+";");
const js=ts.transpileModule(text,{compilerOptions:{target:ts.ScriptTarget.ES2022,module:ts.ModuleKind.ESNext}}).outputText;
const {outfit118,ridgeLook126,held118,body118,frame118,key118,loadProps118}=await import("data:text/javascript;base64,"+Buffer.from(js).toString("base64"));
const live={model:"male",weapon:"hunter_spear",shield:"bark_buckler"};
const guard={code:"bark_buckler",condition:54};
const battle={player:{condition:{weapon:1}},loadout:{weapon:{code:"hunter_spear",condition:1},shield:guard,armor:[guard]}};
test("exact gear maps to all released families",()=>{
 const testIDs={hunter_spear:"pierce",polearm_pike:"pierce",iron_cleaver:"slash",spiked_club:"blunt",knotted_cudgel:"blunt",marsh_crusher:"blunt"};
 for(const [weapon,family] of Object.entries(testIDs)){
  let b={...battle,loadout:{...battle.loadout,weapon:{...battle.loadout.weapon,code:weapon}}};
  assert.equal(outfit118({...live,weapon},b).family,family);
  assert.equal(outfit118({...live,weapon},b).shield,"bark_buckler");
 }
 assert.equal(Object.keys(held118).length,6);
 for(const [weapon,v] of Object.entries(held118)){
  assert.ok(v.url.includes(weapon));
  assert.ok(v.x>=0&&v.x<=1&&v.y>=0&&v.y<=1);
 }
});
test("weapon break draws fists while retaining the confirmed shield",()=>{
 const broken={...battle,player:{condition:{weapon:0}},loadout:{...battle.loadout,weapon:{condition:0,code:"hunter_spear"}}};
 assert.equal(key118(outfit118({...live,weapon:null},broken)),"male:fist:-:bark_buckler");
 assert.equal(outfit118(live,broken),null);
});
test("unapproved outfit and female placeholder cannot select male runtime assets",()=>{
 assert.equal(body118.female,null);
 for(const look of [{...live,weapon:"ember_brand"},{...live,model:"female"},{...live,model:"neutral"}])assert.equal(outfit118(look,battle),null);
 assert.equal(outfit118(live,{...battle,loadout:{...battle.loadout,armor:[{code:"hide_coat",condition:35}]}}),null);
 assert.equal(outfit118(live,undefined),null);
});
test("the fitted Scout grips only confirmed weapons and shields in Ridge",()=>{
 const hero={model:"female",preset:"preset_f_scout_0"};
 const k=battle.loadout;
 assert.equal(key118(ridgeLook126(hero,k)),"female:preset_f_scout_0:pierce:hunter_spear:bark_buckler");
 for(const preset of ["preset_f_craftsman_0","preset_f_herbalist_0","preset_f_fisher_0",undefined])
   assert.equal(ridgeLook126({...hero,preset},k),null);
 assert.equal(ridgeLook126(hero,{...k,armor:[{code:"hide_coat",condition:33}]}),null);
 const broken=ridgeLook126(hero,{...k,weapon:{...k.weapon,condition:0}});
 assert.equal(key118(broken),"female:preset_f_scout_0:fist:-:bark_buckler");
 assert.equal(ridgeLook126(hero,{...k,weapon:{...k.weapon,code:"ember_brand"}}),null);
});
test("missing prop never displays another weapon and animator keeps its frame clock",async()=>{
 const look=outfit118(live,battle);
 assert.equal(await loadProps118(look,async()=>null),null);
 const q={duration:1,frames:[{t:0,id:1},{t:.5,id:2}]};
 assert.equal(frame118({"pierce-attack":q},"pierce","attack",250,false).id,2);
 assert.equal(frame118({"pierce-attack":q},"pierce","attack",250,true).id,1);
});
test("derived WebP pages match manifest; each animated family and grip is populated",()=>{
 const base=new URL("../frontend/public/assets/live118/",import.meta.url);
 const raw=JSON.parse(readFileSync(new URL("hero.json",base)));
 assert.equal(raw.version,1);assert.ok(raw.pages.length<=3);
 assert.ok(readdirSync(base).every(x=>/^(hero\.json|hero-\d+\.webp)$/.test(x)));
 for(const page of raw.pages){
  const b=readFileSync(new URL(page.src,base));
  assert.equal(b.subarray(8,12).toString(),"WEBP");
  assert.equal(createHash("sha256").update(b).digest("hex"),page.sha256);
 }
 for(const k of ["fist","blunt","pierce","slash"]){
  for(const move of ["attack","heavy"]){
   const c=raw.clips[k+"-"+move];assert.ok(c.duration>1&&c.frames.length>=10);
   for(const f of c.frames){assert.equal(f[9].length,6);assert.ok(f[9].every(Number.isFinite));}
  }
 }
 assert.notDeepEqual(raw.clips["slash-attack"].frames[5][9],raw.clips["pierce-attack"].frames[5][9]);
});
