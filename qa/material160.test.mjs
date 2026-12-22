import {test} from "node:test";
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {accessibleSources160,cleanTrack160,needProgress160} from "../frontend/src/workshop160/model.ts";
const index=JSON.parse(readFileSync(new URL("../frontend/src/workshop160/sources160.json",import.meta.url),"utf8"));
const owner="self";
const person=(code,quantity,patch={})=>({template_code:code,quantity,category:"RESOURCE",genetics:{},...patch});
const admission={owner,roads:["REG_045_BLACKWOODS"],trails:["overgrown_edge"],completed:0,foes:[]};

test("a saved selection freezes actual quantities, merges repeated component slots, excludes invalid data",()=>{
 const r=cleanTrack160({recipeId:"club:branch,bast,bast",name:"Дубина",needs:[{code:"dry_branch",quantity:1},{code:"bast",quantity:1},{code:"bast",quantity:1}]});
 assert.deepEqual(r.needs,[{code:"dry_branch",quantity:1},{code:"bast",quantity:2}]);
 for(const x of [undefined,null,{}, {recipeId:"x",name:"x",needs:[{code:"a",quantity:-1}]},{recipeId:"x",name:"x",needs:[{code:"bad item",quantity:3}]}])assert.equal(cleanTrack160(x),null);
});

test("stock only counts inventory, not shared chest, equipment or forged quest/trophy metadata",()=>{
 const needs=[{code:"dry_branch",quantity:2},{code:"hunt_trophy_wolf_pelt",quantity:1}];
 const items=[person("dry_branch",1),person("dry_branch",3,{equipped_slot:"MAIN_HAND"}),person("hunt_trophy_wolf_pelt",1),
  person("hunt_trophy_wolf_pelt",1,{category:"QUEST",genetics:{huntTrophy:"mavka"}})];
 const partial=needProgress160(needs,items,index.trophyFoes);
 assert.deepEqual(partial.rows.map(x=>x.have),[1,0]);
 assert.equal(partial.complete,false);assert.equal(partial.collected,1);
 const complete=needProgress160(needs,[...items,person("dry_branch",5),
  person("hunt_trophy_wolf_pelt",1,{category:"QUEST",genetics:{huntTrophy:"slope_wolf"}})],index.trophyFoes);
 assert.equal(complete.collected,3); assert.equal(complete.complete,true);
});

test("only admitted road/trail, unlocked hunt foe, available event history threshold",()=>{
 let rows=accessibleSources160(index,admission,"dry_branch");
 assert.ok(rows.some(x=>x.location==="REG_045_BLACKWOODS"||x.location==="overgrown_edge"));
 assert.ok(rows.every(x=>["REG_045_BLACKWOODS","overgrown_edge"].includes(x.location)));
 assert.ok(rows.every(x=>(x.completed??0)<=0));
 assert.deepEqual(accessibleSources160(index,admission,"hunt_trophy_wolf_pelt"),[]);
 const open={...admission,foes:[{id:"slope_wolf",name:"Крутовой волк",region:"ridge"}]};
 rows=accessibleSources160(index,open,"hunt_trophy_wolf_pelt");
 assert.equal(rows.length,1); assert.equal(rows[0].location,"belltower");assert.equal(rows[0].foe,"slope_wolf");
 assert.deepEqual(accessibleSources160(index,{...open,foes:[{...open.foes[0],region:"mire"}]},"hunt_trophy_wolf_pelt"),[]);
 assert.deepEqual(accessibleSources160(index,admission,"unknown"),[]);
});
