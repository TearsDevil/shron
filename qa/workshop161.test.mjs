import {test} from "node:test";
import assert from "node:assert/strict";
import {advice161} from "../frontend/src/ui/workshopAdvice161.ts";

const gear=(id,code,category,slot,durability=50)=>({id,template_code:code,name:code,category,equipped_slot:slot,
 quantity:1,durability,max_durability:50,genetics:{},quality_score:30,rarity:"COMMON"});
const weapon=gear("weapon","knotted_cudgel","WEAPON","MAIN_HAND");
const coat=gear("coat","hide_coat","ARMOR","BODY");
const recipe=(code,job,slots)=>({code,name:code,job,slot:code==="hide_coat"?"BODY":"MAIN_HAND",level:1,need:1,slots,cost:["Лыко ×1"]});
const book={catalog:[recipe("knotted_cudgel","carpenter",["dry_branch","bast",null]),recipe("hide_coat","tanner",["rags","bast",null])],jobs:[{id:"carpenter",rank:1},{id:"tanner",rank:1}]};
const advice=(items,variants)=>advice161(items,book,variants,1);

test("broken weapon selects that exact inventory instance for repair",()=>{
 const broken={...weapon,durability:0};
 assert.deepEqual(advice([broken,coat]).focus,{mode:"repair",repairId:"weapon"});
});
test("tool in weapon slot is not presented as an equipped weapon",()=>{
 const tool=gear("tool","bone_fishing_rod","TOOL","MAIN_HAND");
 const rec=advice([tool,coat]);
 assert.equal(rec.focus.recipe,"knotted_cudgel:dry_branch,bast,");
});
test("missing body gear uses its actual backpack candidate first",()=>{
 const spare={...coat,equipped_slot:null};
 assert.equal(advice([weapon,spare]).equip.item.id,spare.id);
});
test("missing body gear with an available authored variant opens the exact recipe",()=>{
 const newCoat={id:"160_road_coat",category:"ARMOR",slot:"BODY",ready:true,name:"Дорожный кожаный поддоспешник"};
 assert.deepEqual(advice([weapon],{recipes:[newCoat]}).focus,{mode:"craft",area:"gear",recipe:newCoat.id});
});
test("a single missing trophy points to the exact recipe and missing material",()=>{
 const cost=[{code:"bast",name:"Лыко",quantity:2,have:2},{code:"hunt_trophy_guard_shard",name:"Осколок",quantity:1,have:0}];
 const row={id:"160_boundary_pike",name:"Рогатина",workbench_level:2,cost,ready:false};
 assert.deepEqual(advice([weapon,coat],{recipes:[row]}).focus,{mode:"craft",area:"gear",recipe:row.id,material:"hunt_trophy_guard_shard"});
 assert.equal(advice([weapon,coat],{recipes:[{...row,lock:"Нужен уровень"}]}),undefined);
 assert.equal(advice([weapon,coat],{recipes:[{...row,cost:cost.map(c=>({...c,have:0}))}]}),undefined);
});
test("ready upgrade carries both recipe and exact item ID",()=>{
 const row={id:"160_road_coat",name:"Поддоспешник",upgrade_item_id:"spare",ready:true};
 assert.equal(advice([weapon,coat],{recipes:[],upgrades:[row]}).focus.recipe,"160_road_coat:spare");
});
test("healthy equipped old items do not invent advice if nothing is available",()=>{
 assert.equal(advice([weapon,coat],{recipes:[]}),undefined);
});
