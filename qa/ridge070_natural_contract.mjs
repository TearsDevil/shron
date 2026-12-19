import assert from "node:assert/strict";
import {test} from "node:test";
import {nextRidgeRecipe,assertRidgeRecipeReceipt,waitForRidgeActions} from "./ridge068_natural.mjs";

test("real resume choice uses the only offered and enabled recipe",()=>{
 assert.equal(nextRidgeRecipe([{id:"resume"},{id:"craft_mallet"}]),"craft_mallet");
 assert.equal(nextRidgeRecipe([{id:"craft_cloak",enabled:false},{id:"craft_marker"}]),"craft_marker");
 assert.equal(nextRidgeRecipe([{id:"resume"}]),undefined);
});
test("recipe requires delivery and exact payment, not just a successful response",()=>{
 const before={ridge_bell_bronze:1,hazel_rod:2};
 const after={ridge_bell_bronze:0,hazel_rod:1,ridge_signal_mallet:1};
 assert.doesNotThrow(()=>assertRidgeRecipeReceipt("craft_mallet",before,after));
 assert.throws(()=>assertRidgeRecipeReceipt("craft_mallet",before,{...after,hazel_rod:2}),/Wrong material debit/);
 assert.throws(()=>assertRidgeRecipeReceipt("craft_mallet",before,{...after,ridge_signal_mallet:2}),/Missing crafted item/);
});

test("terminal report reproduces old timeout and proceeds to receipt with new wait",async()=>{
 const state={step:"complete",revision:68,choices:[]};
 const page={locator(selector){
   assert.equal(selector,".ridge-actions[aria-busy=false]");
   return {async waitFor(options){if(options?.state!=="hidden")throw new Error("old timeout: rendered panel hidden")}};
 }};
 await assert.rejects(page.locator(".ridge-actions[aria-busy=false]").waitFor(),/old timeout/);
 await waitForRidgeActions(page,state);
 await assert.rejects(waitForRidgeActions(page,{...state,choices:[{id:"unexpected"}]}),/only optional inventory actions/);
});
test("nonterminal report still waits for visible actions",async()=>{
 const page={locator(){return {async waitFor(options){assert.deepEqual(options,{state:"visible"})}}}};
 await waitForRidgeActions(page,{step:"report",revision:67,choices:[{id:"report"}]});
});

test("completed ON route with optional crafting or undelivered findings waits for a visible panel",async()=>{
 const page={locator(){return {async waitFor(options){assert.deepEqual(options,{state:"visible"})}}}};
 await waitForRidgeActions(page,{step:"complete",revision:68,choices:[{id:"craft_cloak"},{id:"store_findings"}]});
});
