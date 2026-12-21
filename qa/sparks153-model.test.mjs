import {test} from "node:test";
import assert from "node:assert/strict";
import {ready153,rituals153,sparkCount153,timeLeft153} from "../frontend/src/sparks153/model.ts";
test("always draws five available life slots with actual count",()=>{
 assert.equal(sparkCount153({sparks:0,maxSparks:5}),0);
 assert.equal(sparkCount153({sparks:7,maxSparks:5}),5);
 assert.equal(sparkCount153({sparks:3,maxSparks:5}),3);
});
test("return requires an authoritative available epoch and does not go early",()=>{
 assert.equal(ready153(null,33),false);
 assert.equal(ready153(34,33),false);
 assert.equal(ready153(33,33),true);
 assert.equal(timeLeft153(34,33),"1 мин");
 assert.equal(timeLeft153(3700,0),"1 ч 2 мин");
 assert.equal(timeLeft153(33,34),"Готово");
});
test("ritual buttons use authoritative price and availability",()=>{
 const fourth={target:4,cost:{bog_oak:3},available:false};
 assert.deepEqual(rituals153([fourth,{target:3,cost:{}}]),[fourth]);
});
