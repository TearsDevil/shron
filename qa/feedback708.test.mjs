import {test} from "node:test";
import assert from "node:assert/strict";
import {acceptedCardFeedback708} from "../frontend/src/card405/feedback708.ts";
const card=(id,name=id)=>({id,name,code:id});
const view=(fields={})=>({enemyName:"Противник",enemyHealth:10,health:40,block:0,turn:1,trainingRules:"5x3",rulesVersion:"702-retained-5x3-v1",hand:["a","b","c","d","e"].map(x=>card(x)),...fields});
const state=(revision,card431,edge={})=>({revision,edge:{enemy:card431?.enemyHealth??0,card431,...edge}});
test("accepted play derives only actual deltas and actual lost card",()=>{
 const a=state(10,view()),b=state(11,view({hand:["b","c","d","e"].map(x=>card(x)),enemyHealth:7,block:2}));
 const fx=acceptedCardFeedback708(a,b,"card431:play:a");
 assert.deepEqual(fx,{revision:11,played:{name:"a",id:"a",code:"a",shieldUsable:false},enemy:-3,health:0,block:2,turn:undefined,drawn:[]});
 for(const action of ["sync","card431:play:z","card431:retreat","card431:end"])assert.equal(acceptedCardFeedback708(a,b,action),undefined);
 assert.equal(acceptedCardFeedback708(a,{...b,revision:12},"card431:play:a"),undefined);
 assert.equal(acceptedCardFeedback708(a,state(11,view()),"card431:play:a"),undefined);
 assert.deepEqual(acceptedCardFeedback708(a,state(11,view({hand:["b","c","d","e"].map(x=>card(x)),health:49})),"card431:play:a")?.health,9);
});
test("turn consumes no retained card; draw IDs only genuinely new",()=>{
 const a=state(11,view({hand:["b","c","d"].map(x=>card(x))})),b=state(12,view({turn:2,hand:["b","c","d","f","g"].map(x=>card(x)),health:34}));
 const fx=acceptedCardFeedback708(a,b,"card431:end");assert.equal(fx.turn,2);assert.equal(fx.health,-6);assert.deepEqual(fx.drawn,["f","g"]);assert.equal(fx.played,undefined);
 assert.equal(acceptedCardFeedback708(a,b,"sync"),undefined);
});
test("terminal cue requires accepted exact enemy victory receipt",()=>{
 const a=state(20,view());
 assert.deepEqual(acceptedCardFeedback708(a,state(21,undefined,{battleOutcome153:{kind:"victory",enemyName:"Противник"}}),"card431:play:a")?.victory,{enemyName:"Противник"});
 assert.ok(acceptedCardFeedback708(a,{revision:21,edge:{battleOutcome153:{kind:"victory",enemyName:"Противник"}}},"card431:play:a")?.victory);
 for(const receipt of [undefined,{kind:"retreat",enemyName:"Противник"},{kind:"defeat",enemyName:"Противник"},{kind:"victory",enemyName:"Другой"}])assert.equal(acceptedCardFeedback708(a,state(21,undefined,{battleOutcome153:receipt}),"card431:play:a"),undefined);
 assert.equal(acceptedCardFeedback708(a,state(21,undefined,{enemy:1,battleOutcome153:{kind:"victory",enemyName:"Противник"}}),"card431:play:a"),undefined);
});
test("accepted fully blocked attack retains resolved intent without fake damage",()=>{
 const a=state(31,view({intentCode:"heavy",health:40})),b=state(32,view({turn:2,health:40,intentCode:"brace"}));
 const fx=acceptedCardFeedback708(a,b,"card431:end");assert.equal(fx.health,0);assert.equal(fx.resolvedAttack,true);
 assert.equal(acceptedCardFeedback708(state(31,view({intentCode:"brace"})),b,"card431:end").resolvedAttack,undefined);
 assert.equal(acceptedCardFeedback708(a,b,"sync"),undefined);
});
test("accepted cast remembers actual prior weapon even when it breaks",()=>{
 const a=state(31,view({sources:{weapon:{template:"hunter_spear"}},weaponCondition:1})),b=state(32,view({hand:["b","c","d","e"].map(x=>card(x)),sources:{weapon:{template:"hunter_spear"}},weaponCondition:0}));
 const fx=acceptedCardFeedback708(a,b,"card431:play:a");assert.equal(fx.played.weapon,"hunter_spear");assert.equal(fx.played.weaponUsable,true);
});
