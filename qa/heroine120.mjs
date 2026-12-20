import test from "node:test";
import assert from "node:assert/strict";
import {acceptHeroine120,heroineAtlas120,heroinePose120,heroinePresets120} from "../frontend/src/combat061/heroine120.ts";
const scout="preset_f_scout_0";
const approval={[scout]:true};
test("only the exact Scout may load the accepted wardrobe",()=>{
 for(const preset of heroinePresets120)assert.equal(heroineAtlas120("female",preset),preset===scout?"/assets/live126/"+scout+"/hero.json":null);
 assert.equal(heroineAtlas120("female",scout,approval),"/assets/live126/"+scout+"/hero.json");
 for(const model of ["male","neutral","unknown"])assert.equal(heroineAtlas120(model,scout,approval),null);
 for(const preset of [undefined,"preset_f_fisher_0","preset_m_wanderer_0","__proto__","../hero"])assert.equal(heroineAtlas120("female",preset,approval),null);
});
test("partial clip sets, wrong model and wrong identity cannot activate",()=>{
 const clip={duration:1,frames:[{},{}]};
 const clips=Object.fromEntries([
  ...["idle","attack","heavy","guard","dodge","consume","hurt","heal","fall"].map(p=>"blunt-"+p),
  ...["fist","slash","pierce"].flatMap(p=>[p+"-attack",p+"-heavy"]),
 ].map(key=>[key,clip]));
 const manifest={preset:scout,model:"female",version:1,clips};
 assert.equal(acceptHeroine120(manifest,scout),true);
 assert.equal(acceptHeroine120({...manifest,model:"male"},scout),false);
 assert.equal(acceptHeroine120(manifest,"preset_f_fisher_0"),false);
 for(const key of Object.keys(clips)){
  assert.equal(acceptHeroine120({...manifest,clips:{...clips,[key]:{...clip,frames:[{}]}}},scout),false);
 }
});
test("visual consumables follow confirmed cues; hurt and defeat take precedence",()=>{
 assert.equal(heroinePose120("idle",undefined,false,Infinity),"idle");
 assert.equal(heroinePose120("idle","use",false,80),"consume");
 assert.equal(heroinePose120("idle","use",true,160),"heal");
 assert.equal(heroinePose120("idle","use",true,159),"consume");
 assert.equal(heroinePose120("idle","use",true,800),"idle");
 assert.equal(heroinePose120("idle","use",false,500),"idle");
 assert.equal(heroinePose120("idle","use",true,Infinity),"idle");
 assert.equal(heroinePose120("hurt","use",true,200),"hurt");
 assert.equal(heroinePose120("fall","use",true,200),"fall");
 assert.equal(heroinePose120("heavy","heavy",false,80),"heavy");
});
