import {test} from "node:test";
import assert from "node:assert/strict";
import {activityLabel154,presentByStop154} from "../frontend/src/community154/presence.ts";
const admitted=new Set(["shelter","REG_045_BLACKWOODS", "overgrown_edge"]);
const row=(id,location,extra={})=>({id,location,name:id,activity:null,profession:null,gender:"FEMALE",...extra});
test("groups present peers at exact admitted locations, with legacy izba alias",()=>{
 const a=row("B","shelter"),b=row("A","izba"),c=row("C","REG_045_BLACKWOODS");
 const grouped=presentByStop154([a,b,c],admitted);
 assert.deepEqual(grouped.get("shelter"),[a,b]);assert.deepEqual(grouped.get("REG_045_BLACKWOODS"),[c]);assert.equal(grouped.size,2);
});
test("does not mark locked, hidden, unmatched or duplicate peers",()=>{
 const a=row("A","overgrown_edge"), duplicate=row("A","shelter");
 const grouped=presentByStop154([row("Z","belltower"),row("Y",null),row("X","REG_045_NORTH_RIDGE"),a,duplicate],admitted);
 assert.deepEqual([...grouped], [["overgrown_edge",[a]]]);
});
test("no fabricated status for a peer who has no public activity",()=>{
 assert.equal(activityLabel154(null),undefined);
 assert.equal(activityLabel154("combat"),"В бою");
 assert.equal(activityLabel154("wounded"),"Ранен");
 assert.equal(activityLabel154("spy"),undefined);
});

import {mapRoster154} from "../frontend/src/community154/mapWire.ts";
test("socket roster is replaced, self/invalid/duplicate rows never render",()=>{
 const other=row("other","shelter"),moved=row("other","overgrown_edge"),self=row("me","shelter");
 assert.deepEqual(mapRoster154({players:[self,other,moved,{},null]},"me"),[other]);
 assert.deepEqual(mapRoster154({players:[moved]},"me"),[moved]);
 assert.deepEqual(mapRoster154({players:[]},"me"),[]);
 assert.deepEqual(mapRoster154({players:"not a roster"},"me"),[]);
});

test("confirmed rest and wound labels expire without losing the player",()=>{
 const sleeping=row("resting","shelter",{activity:"rest",activityUntil:104});
 assert.equal(presentByStop154([sleeping],admitted,103).get("shelter")[0].activity,"rest");
 assert.equal(presentByStop154([sleeping],admitted,104).get("shelter")[0].activity,null);
});
