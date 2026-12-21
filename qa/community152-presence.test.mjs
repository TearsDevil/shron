import {test} from "node:test";
import assert from "node:assert/strict";
import {applyWalk,elapsedWalk,finishWalk,mergeResident,replaceResident,residentInRoom,residentPreset} from "../frontend/src/community152/presence.ts";

const resident=(overrides={})=>({id:"peer",name:"Тест",gender:"FEMALE",appearance:{preset:"preset_f_craftsman_0"},
 is_online:true,in_home:true,room_location:"izba",pos_x:.5,pos_y:.8,motion_rev:6,equipment:[],...overrides});
const walk={id:"peer",from:"izba",room:"cellar_1",path:[[200,700],[240,800]],end:[243,735],rev:7,ms:600,action:"down"};

test("peers use their saved preset and gender, with matching legacy defaults",()=>{
 assert.equal(residentPreset(resident()),"preset_f_craftsman_0");
 assert.equal(residentPreset(resident({gender:"MALE",appearance:{preset:"preset_m_fisherman_0"}})),"preset_m_fisherman_0");
 assert.equal(residentPreset(resident({appearance:{preset:"preset_m_hunter_0"}})),"preset_f_scout_0");
 assert.equal(residentPreset(resident({gender:"MALE",appearance:{}})),"preset_m_wanderer_0");
 assert.equal(residentPreset(resident({appearance:{preset:"toString"},gender:undefined})),undefined);
});

test("peer appears only in the same room and while present; away is distinct from offline",()=>{
 assert.equal(residentInRoom(resident({away:true}),"self","izba"),true);
 for(const r of [resident({id:"self"}),resident({is_online:false}),resident({in_home:false}),resident({room_location:"cellar_1"})])
   assert.equal(residentInRoom(r,"self","izba"),false);
});

test("walking to another floor starts at the route start and settles to the authoritative destination",()=>{
 const moving=applyWalk(resident(),walk,100);
 assert.equal(moving.room_location,"izba");
 assert.equal(moving.pos_x,200/540);
 assert.equal(moving.pos_y,700/960);
 assert.equal(elapsedWalk(moving.walk,250),150);
 assert.equal(elapsedWalk(moving.walk,999),600);
 assert.equal(applyWalk(moving,walk,252),moving);
 assert.equal(finishWalk(moving,6),moving);
 const end=finishWalk(moving,7);
 assert.equal(end.room_location,"cellar_1");
 assert.equal(end.pos_x,243/540);
 assert.equal(end.pos_y,735/960);
 assert.equal(end.walk,undefined);
});

test("new equipment/preset are not lost on a refresh during movement; departure overrides the walk",()=>{
 const moving=applyWalk(resident(),walk,100);
 const fresh=resident({motion_rev:7,appearance:{preset:"preset_f_herbalist_0"},room_location:"cellar_1",
   equipment:[{slot:"MAIN_HAND",template_code:"knotted_cudgel"}]});
 const merged=mergeResident(fresh,moving);
 assert.equal(merged.walk,moving.walk);
 assert.equal(merged.room_location,"izba");
 assert.equal(merged.equipment,fresh.equipment);
 assert.equal(residentPreset(merged),"preset_f_herbalist_0");
 assert.equal(mergeResident({...fresh,is_online:false},moving).walk,undefined);
 assert.equal(mergeResident({...fresh,in_home:false},moving).walk,undefined);
});

test("updates preserve other row identity so standing peers do not restart rendering",()=>{
 const a=resident(), b=resident({id:"other"}), roster=[a,b];
 assert.equal(replaceResident(roster,a),roster);
 const edit=replaceResident(roster,{...a,away:true});
 assert.equal(edit[1],b);
 assert.equal(edit[0].away,true);
});
