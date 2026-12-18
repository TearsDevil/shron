import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { test } from "node:test";

const require=createRequire(new URL("../frontend/package.json",import.meta.url));
const ts=require("typescript");
const src=readFileSync(new URL("../frontend/src/combat061/rendererWarmup.ts",import.meta.url),"utf8");
const {outputText}=ts.transpileModule(src,{compilerOptions:{module:ts.ModuleKind.ESNext,target:ts.ScriptTarget.ES2022}});
const {prewarmBattleRenderer,battleRendererWarmPolicy}=await import("data:text/javascript;base64,"+Buffer.from(outputText).toString("base64"));

const simulate=(idle=true)=>{
  const pending=new Map(),api={setTimeout:cb=>(pending.set(1,cb),1),clearTimeout:id=>pending.delete(id)};
  if(idle)Object.assign(api,{requestIdleCallback:api.setTimeout,cancelIdleCallback:api.clearTimeout});
  return {api,pending,run:()=>{for(const cb of pending.values())cb();pending.clear();}};
};
test("prewarm is idle, checks visibility again, and does not create the renderer",()=>{
  const {api,run}=simulate();
  let called=0,visible=true;
  const load=()=>{called++;return Promise.resolve()};
  prewarmBattleRenderer({effectiveType:"4g"},api,()=>visible,load);
  assert.equal(called,0);
  visible=false; run();
  assert.equal(called,0);
  visible=true;
  prewarmBattleRenderer({effectiveType:"4g"},api,()=>visible,load);
  run();
  assert.equal(called,1);
});
test("request respects save-data and 2G; leaving prep cancels idle and fallback",()=>{
  for(const idle of [true,false]){
    const {api,pending,run}=simulate(idle);
    let count=0; const load=()=>{count++;return Promise.reject(new Error("network"))};
    for(const mode of [{saveData:true},{effectiveType:"slow-2g"},{effectiveType:"2g"}]){
      prewarmBattleRenderer(mode,api,()=>true,load);
      assert.equal(pending.size,0);
    }
    const cancel=prewarmBattleRenderer({effectiveType:"3g"},api,()=>true,load);
    assert.equal(pending.size,1);
    cancel(); run(); assert.equal(count,0);
    prewarmBattleRenderer({},api,()=>true,load);run();assert.equal(count,1);
  }
});

test("only 3G defers the speculative download until authoritative headers",()=>{
 assert.equal(battleRendererWarmPolicy({effectiveType:"3g"}),"confirmed");
 assert.equal(battleRendererWarmPolicy({effectiveType:"4g"}),"prepare");
 assert.equal(battleRendererWarmPolicy({}),"prepare");
 for(const link of [{saveData:true,effectiveType:"3g"},{saveData:true,effectiveType:"4g"},{effectiveType:"2g"},{effectiveType:"slow-2g"}]){
  assert.equal(battleRendererWarmPolicy(link),"none");
 }
});

test("only explicit 4G preloads WebGL, without delaying base JS or bypassing data saving",()=>{
  for(const [link,expected] of [
    [{effectiveType:"4g"},["base","webgl"]],
    [{effectiveType:"4g",saveData:true},[]],
    [{effectiveType:"3g"},["base"]],
    [{},["base"]],
  ]){
    const {api,run}=simulate();
    const calls=[];
    const never=new Promise(()=>{});
    prewarmBattleRenderer(link,api,()=>true,()=>{calls.push("base");return never;},()=>{calls.push("webgl");return never;});
    assert.deepEqual(calls,[]);
    run();
    assert.deepEqual(calls,expected);
  }
});

test("no connection hint defers after a slow navigation and keeps a measured fast link warm",()=>{
 assert.equal(battleRendererWarmPolicy({},180),"confirmed");
 assert.equal(battleRendererWarmPolicy({},40),"prepare");
 assert.equal(battleRendererWarmPolicy({saveData:true},40),"none");
 assert.equal(battleRendererWarmPolicy({effectiveType:"3g"},40),"confirmed");
 assert.equal(battleRendererWarmPolicy({effectiveType:"4g"},180),"prepare");
 const {api,run}=simulate(), seen=[];
 const load=()=>{seen.push("base");return Promise.resolve();};
 const fast=()=>{seen.push("webgl");return Promise.resolve();};
 prewarmBattleRenderer({},api,()=>true,load,fast,40); run();
 assert.deepEqual(seen,["base","webgl"]);
});
