import {test} from "node:test";
import assert from "node:assert/strict";
import {combatCues711,categorySymbol711} from "../frontend/src/card405/art711.ts";
import {acceptedCardFeedback708} from "../frontend/src/card405/feedback708.ts";
const row=(code)=>({name:code,id:"id",code,shieldUsable:false});
const fx=(fields={})=>({revision:11,enemy:0,health:0,block:0,drawn:[],...fields});
test("category symbols exactly mapped, aliases reflect existing attack/armor categories",()=>{
 for(const category of ["attack","defense","dodge","counter","tactical","spell","curse","consumable"])
  assert.equal(categorySymbol711(category),"assets/category711/"+category+".webp");
 assert.equal(categorySymbol711("weapon"),categorySymbol711("attack"));
 assert.equal(categorySymbol711("armor"),categorySymbol711("defense"));
 for(const bad of ["constructor","__proto__","unknown"])assert.equal(categorySymbol711(bad),undefined);
});
test("irrelevant, stale, terminal, and non-native presentations must not create effects",()=>{
 const f=fx({played:row("jab"),enemy:-6});
 assert.deepEqual(combatCues711(f,10,true),[]);
 assert.deepEqual(combatCues711(f,11,false),[]);
 assert.deepEqual(combatCues711(undefined,11,true),[]);
 assert.deepEqual(combatCues711({...f,victory:{enemyName:"known"}},11,true),[]);
 assert.deepEqual(combatCues711(fx({enemy:-6,played:row("spell_force")}),11,true),[]);
 assert.deepEqual(combatCues711(fx({enemy:0,played:row("jab")}),11,true),[]);
 assert.deepEqual(combatCues711(fx({health:-4}),11,true),[]);
});
test("actual local damage, positive guard and heal, no fake physical damage or defense",()=>{
 assert.deepEqual(combatCues711(fx({played:row("c454_022"),enemy:-9}),11,true),[{kind:"hit",side:"enemy"}]);
 assert.deepEqual(combatCues711(fx({turn:2,resolvedAttack:true,health:-7}),11,true),[{kind:"hit",side:"hero"}]);
 assert.deepEqual(combatCues711(fx({turn:2,resolvedAttack:true,health:0}),11,true),[]);
 assert.deepEqual(combatCues711(fx({played:row("ward"),block:6}),11,true),[{kind:"guard",side:"hero"}]);
 assert.deepEqual(combatCues711(fx({played:row("band"),health:9,block:2}),11,true),[{kind:"guard",side:"hero"},{kind:"heal",side:"hero"}]);
});
test("same projection reached from sync never generates a sprite, accepted local play does",()=>{
 const card={id:"id",code:"jab",name:"тычок"};
 const before={revision:10,edge:{card431:{rulesVersion:"702-retained-5x3-v1",enemyName:"test",enemyHealth:10,health:20,turn:1,block:0,hand:[card]}}};
 const after={revision:11,edge:{card431:{...before.edge.card431,enemyHealth:4,hand:[]}}};
 assert.deepEqual(combatCues711(acceptedCardFeedback708(before,after,"sync"),11,true),[]);
 assert.deepEqual(combatCues711(acceptedCardFeedback708(before,after,"card431:play:id"),11,true),[{kind:"hit",side:"enemy"}]);
});

// Source-specific fallback: existing precise item illustration, not another weapon or new art.
import {cardArtwork708} from "../frontend/src/card405/art.ts";
test("spiked club cards depict exact existing usable source only",()=>{
 const exact={weapon:"spiked_club",weaponUsable:true,shieldUsable:false,sourceRole:"weapon",sourceTemplate:"spiked_club"};
 for(const c of ["c454_001","c454_002","c454_003"]){
  assert.equal(cardArtwork708(c,exact),"assets/041/spiked_club.webp");
  assert.equal(cardArtwork708(c,{...exact,weaponUsable:false}),undefined);
  assert.equal(cardArtwork708(c,{...exact,sourceTemplate:"knotted_cudgel"}),undefined);
  assert.equal(cardArtwork708(c,{...exact,sourceRole:"body"}),undefined);
 }
 assert.equal(cardArtwork708("jab",{...exact,weaponUsable:false,sourceRole:"body"}),"assets/card097/jab.webp");
 assert.equal(cardArtwork708("c454_001",{...exact,weapon:"knotted_cudgel",sourceTemplate:"knotted_cudgel"}),"assets/card097/c454_001.webp");
});
