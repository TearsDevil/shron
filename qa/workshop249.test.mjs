import {test} from "node:test";
import assert from "node:assert/strict";
import {repairQuote249,replacements249} from "../frontend/src/workshop160/repair249.ts";

const item = (code,quantity=1,extra={})=>({template_code:code,quantity,category:"RESOURCE",equipped_slot:null,genetics:{},...extra});
const club = item("knotted_cudgel",1,{category:"WEAPON",durability:18,max_durability:35,repair_cost:{dry_branch:1},genetics:{stats:{dmg_max:6}}});
const bag=[club,item("dry_branch",1),item("dry_branch",20,{equipped_slot:"MAIN_HAND"}),item("bast",1),item("bast",7,{category:"QUEST"})];
const book = {catalog:[{code:club.template_code,name:"Суковатая дубина",job:"wood",slots:["dry_branch","bast",null],level:1,need:1}],jobs:[{id:"wood",rank:1,name:"Плотник"}]};

test("actual server repair quote, without fallback to nominal price or equipped material",()=>{
 const q=repairQuote249(club,bag);
 assert.deepEqual(q.rows,[{code:"dry_branch",quantity:1,have:1}]);
 assert.equal(q.ready,true);
 assert.equal(repairQuote249({...club,repair_cost:{dry_branch:2}},bag).ready,false);
 assert.equal(repairQuote249({...club,repair_cost:undefined},bag).ready,false);
 assert.equal(repairQuote249({...club,repair_cost:{}},bag).ready,false);
});
test("new comparison is independent of repair tariff; duplicates and missing are explicit",()=>{
 const q=repairQuote249(club,bag);
 assert.deepEqual(replacements249(club,book,[],q.stock,1),[{name:"Суковатая дубина",lock:null,rows:[{code:"dry_branch",quantity:1,have:1},{code:"bast",quantity:1,have:1}]}]);
 const expensive={catalog:[{...book.catalog[0],slots:["dry_branch","dry_branch","bast"],level:2}],jobs:book.jobs};
 assert.equal(replacements249(club,expensive,[],q.stock,1)[0].rows[0].quantity,2);
 assert.equal(replacements249(club,expensive,[],q.stock,1)[0].lock,"Нужен верстак 2");
});
test("variant replacements only use authored matching tool recipe and preserve actual trophy stocks",()=>{
 const rare={...club,equipment160:{id:"160_rare_club"}};
 const q=repairQuote249(rare,bag);
 assert.deepEqual(replacements249(rare,book,[],q.stock,1),[]);
 const rows=[{code:"hunt_trophy_guard_shard",name:"Осколок",quantity:1,have:1}];
 assert.deepEqual(replacements249(rare,book,[{id:"160_rare_club",name:"Дубина",cost:rows}],q.stock,1)[0].rows,rows);
});
