import assert from "node:assert/strict";
import {test} from "node:test";
import {destroyPixiScene139} from "../frontend/src/game/destroyPixiScene139.ts";

test("closing one Pixi scene removes its canvas and children without clearing global pools",()=>{
  const calls=[];
  destroyPixiScene139({destroy:(...args)=>calls.push(args)});
  assert.deepEqual(calls,[[{removeView:true,releaseGlobalResources:false},{children:true,context:true}]]);
});
