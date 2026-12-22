import {test} from "node:test";
import assert from "node:assert/strict";
import {battleTrigger161,homeAdvice161,outcomeAdvice161,rememberResult161,readyResultAtHome161,dismissResult161} from "../frontend/src/ui/battleAdviceModel161.ts";

const gear=(id,slot,code,durability=50,max_durability=50,category=slot==="MAIN_HAND"?"WEAPON":"ARMOR",quantity=1)=>({id,equipped_slot:slot,template_code:code,name:code,quantity,durability,max_durability,category});
const weapon=gear("weapon","MAIN_HAND","knotted_cudgel");
const armor=gear("armor","BODY","hide_coat");
const shield=gear("shield","OFF_HAND","bark_buckler");
test("trigger only actual defeat or low remaining HP at victory, never retreat or unknown vitals",()=>{
 assert.equal(battleTrigger161("defeat"),"defeat");
 assert.equal(battleTrigger161("victory",{hp:25,maxHp:100}),"hard-victory");
 assert.equal(battleTrigger161("victory",{hp:26,maxHp:100}),undefined);
 assert.equal(battleTrigger161("victory",{hp:0,maxHp:0}),undefined);
 assert.equal(battleTrigger161("victory",undefined),undefined);
 assert.equal(battleTrigger161("retreat",{hp:0,maxHp:100}),undefined);
 assert.equal(battleTrigger161(undefined,{hp:10,maxHp:100}),undefined);
});
test("prioritize actual equipped broken weapon and preserve exact repair identity among canonical variants",()=>{
 const spareBroken=gear("spare",null,"knotted_cudgel",0);
 const worn={...weapon,durability:0};
 const advice=homeAdvice161([spareBroken,worn,armor,shield]);
 assert.equal(advice.warning.code,"weapon_broken");
 assert.equal(advice.warning.itemId,"weapon");
 assert.equal(advice.warning.action,"repair");
 assert.equal(advice.warning.recipeCode,"knotted_cudgel");
});
test("actual missing protection, broken armor and worn gear use real percent durability; no offhand light as shield",()=>{
 assert.equal(homeAdvice161([weapon,shield]).warning.recipeCode,"hide_coat");
 assert.equal(homeAdvice161([weapon,{...armor,durability:0},shield]).warning.itemId,"armor");
 assert.equal(homeAdvice161([{...weapon,durability:7,max_durability:24},armor,shield]).warning.itemId,"weapon");
 assert.equal(homeAdvice161([weapon,{...armor,durability:34,max_durability:100},shield]).warning.itemId,"armor");
 assert.equal(homeAdvice161([weapon,armor,gear("light","OFF_HAND","hearth_torch",50,50,"TOOL")]).warning.code,"shield_missing");
 assert.equal(homeAdvice161([gear("empty","MAIN_HAND","knotted_cudgel",50,50,"WEAPON",0),armor,shield]).warning.code,"weapon_missing");
});
test("only recommend a recipe for absent medicine; acknowledge actual healing item when present",()=>{
 assert.equal(homeAdvice161([weapon,armor,shield]).warning.recipeCode,"field_wrap");
 assert.equal(homeAdvice161([weapon,armor,shield,gear("heal",null,"field_wrap",0,0,"CONSUMABLE")]).actionLabel,"В рюкзак");
});
test("unknown projection does not falsely claim absent armor or broken equipment",()=>{
 assert.match(outcomeAdvice161("defeat"),/Перед новым боем/);
 assert.match(outcomeAdvice161("defeat",{weapon:undefined,armor:undefined,shield:undefined}),/Перед новым боем/);
 assert.match(outcomeAdvice161("defeat",{weapon:{code:"knotted_cudgel",condition:0},armor:[]}),/Оружие · прочность 0% в бою/);
 assert.match(outcomeAdvice161("hard-victory",{weapon:{code:"knotted_cudgel",condition:100},armor:[{code:"hide_coat",condition:100,slot:"BODY"}],shield:{code:"bark_buckler",condition:12}}),/Щит · низкая прочность/);
 assert.doesNotMatch(outcomeAdvice161("defeat",{weapon:{code:"knotted_cudgel",condition:100},armor:[{code:"misc",condition:50,slot:"misc:0"}],shield:undefined}),/не надета/);
});

test("return gate: one viewer-specific advice, no early ready state while away, no duplicate on remount",()=>{
 const initial={}, own=rememberResult161(initial,"hero","fight:1");
 assert.equal(own.pending.homeReady,false);
 assert.equal(rememberResult161(own,"hero","fight:1"),own);
 const shelter={id:"hero",in_home:true,on_road:false,status:"IDLE"};
 assert.equal(readyResultAtHome161(own,{...shelter,on_road:true}),own);
 assert.equal(readyResultAtHome161(own,{...shelter,status:"EXPEDITION"}),own);
 assert.equal(readyResultAtHome161(own,{...shelter,in_home:false}),own);
 assert.equal(readyResultAtHome161(own,{...shelter,id:"another"}),own);
 const returned=readyResultAtHome161(own,shelter);
 assert.equal(returned.pending.homeReady,true);
 assert.equal(readyResultAtHome161(returned,shelter),returned);
 assert.equal(dismissResult161(returned,own.pending),returned);
 const dismissed=dismissResult161(returned,returned.pending);
 assert.equal(dismissed.pending,undefined);
 assert.equal(rememberResult161(dismissed,"hero","fight:1"),dismissed);
 assert.ok(rememberResult161(dismissed,"hero","fight:2").pending);
 assert.ok(rememberResult161(dismissed,"different","fight:1").pending);
});
