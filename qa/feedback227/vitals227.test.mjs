import {test} from "node:test";
import assert from "node:assert/strict";
import {roadVitals227} from "../../frontend/src/ui/vitals227.ts";
import {admitsClock223} from "../../frontend/src/store/snapshot223.ts";
const base={hp:100,max_hp:100,stamina:100,max_stamina:100};
const forest={hp:100,max_hp:100,stamina:107,max_stamina:110};
test("QA052 107 after creation belongs to 110, not earlier CharacterSelf 100",()=>{
 assert.deepEqual(roadVitals227({edge:{hp:100,energy:107},selfVitals:forest,heroMax217:{hp:100,energy:110}},base),forest);
 const key={...forest,hp:55,stamina:83};
 assert.equal(roadVitals227({edge:{hp:55,energy:83},selfVitals:key},base).max_stamina,110);
 assert.equal(roadVitals227({edge:{hp:55,energy:83},selfVitals:key},base).stamina,83);
});
test("older packet never fabricates limit or silently clamps excessive value",()=>{
 assert.deepEqual(roadVitals227({edge:{hp:100,energy:107}},base),base);
 assert.deepEqual(roadVitals227({edge:{hp:100,energy:107},heroMax217:{hp:100,energy:110}},base),forest);
 assert.deepEqual(roadVitals227({edge:{hp:100,energy:107},heroMax217:{hp:100,energy:100}},base),base);
});
test("reordered older response denied before pair selection",()=>{
 const newer={revision:12,serverTime:2000,serial:3};
 assert.equal(admitsClock223(newer,{revision:10,serverTime:2100,serial:6}),false);
 assert.equal(admitsClock223(newer,{revision:12,serverTime:1900,serial:6}),false);
 assert.deepEqual(roadVitals227(undefined,forest),forest);
});
