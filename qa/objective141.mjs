import {test} from "node:test";
import a from "node:assert/strict";
import {objective141} from "../frontend/src/ui/objective141.ts";
const state={done:true,stage:8,room:"izba",chronicleBook:{chapters:[],objective:"forest"}};
const withGoal=objective=>({...state,chronicleBook:{chapters:[],objective}});
test("authoritative objectives open the matching locations without issuing actions",()=>{
 a.equal(objective141(state).mapId,"REG_045_BLACKWOODS");
 a.equal(objective141(withGoal("mire_legacy")).mapId,"REG_045_ROTTEN_MIRE");
 a.equal(objective141(withGoal("mire")).mapId,"swamp_gate");
 a.equal(objective141(withGoal("ridge")).mapId,"belltower");
 a.equal(objective141(withGoal("mire_claim")).kind,"mire");
 a.equal(objective141(withGoal("ridge_report")).kind,"ridge");
 a.equal(objective141({...withGoal("mire_report"),mire:{stage:"debrief"}}).kind,"elder");
});
test("previous progress is resumed, not replayed; a closed path starts with stairs",()=>{
 a.equal(objective141({...state,action:"player_moved_once",target:"stove"}).id,"forest");
 a.equal(objective141({...withGoal("ridge"),room:"cellar_1"}).target,"stairs");
 a.equal(objective141(withGoal("recover")).kind,"bed");
 a.equal(objective141(withGoal("free")).mapId,undefined);
 a.equal(objective141({...state,done:false,action:"stove_lit",target:"stove",label:"Разжечь огонь"}).target,"stove");
});
test("an active road takes priority and exposes only its actual situation",()=>{
 a.equal(objective141({...withGoal("ridge"),edge:{enemy:2,title:"Топь"}}).target,"strike");
 a.equal(objective141({...withGoal("return"),edge:{enemy:0,complete:true}}).target,"home");
 a.equal(objective141({...withGoal("travelling"),edge:{enemy:0,event:{}}}).id,"trail-event");
});
