import assert from "node:assert/strict";
import {test} from "node:test";
import {nextRidgeRecipe,assertRidgeRecipeReceipt} from "./ridge068_natural.mjs";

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
