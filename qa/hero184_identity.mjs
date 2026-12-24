import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {rigModel179d,rigGender179d,savedHeroPortrait180,normalizeRig179d} from "../frontend/src/combat061/hero179dModel.ts";
import {duration179d,sample179d,sampleWardrobe179e,sampleWorld182,poses179d} from "../frontend/src/combat061/hero179dMotion.ts";
import {contactTime179d} from "../frontend/src/combat061/hero179dContact.ts";
const exact=[["male","preset_m_wanderer_0"],["female","preset_f_scout_0"],["hunter","preset_m_hunter_0"],["fisher","preset_f_fisher_0"],["herbalist","preset_f_herbalist_0"],["guardsman","preset_m_guardsman_0"],["fisherman","preset_m_fisherman_0"]];
const hashes=new Set();
for(const [model,preset] of exact){
 assert.equal(rigModel179d(rigGender179d(model),preset),model);
 assert.equal(rigModel179d(rigGender179d(model)==="male"?"female":"male",preset),undefined);
 const raw=JSON.parse(readFileSync("frontend/public/assets/hero179d/"+model+".json"));
 assert(normalizeRig179d(raw,model));assert(!hashes.has(raw.atlas.sha256));hashes.add(raw.atlas.sha256);
}
const portrait=(preset)=>readFileSync("frontend/public"+savedHeroPortrait180(preset));
const dig=x=>createHash("sha256").update(x).digest("hex");
const gm=portrait("preset_m_guardsman_0"),fm=portrait("preset_m_fisherman_0");
assert.notEqual(dig(gm),dig(fm));
assert.notEqual(dig(fm),dig(portrait("preset_f_fisher_0")));
for(const b of [gm,fm]){assert.equal(b.subarray(0,4).toString(),"RIFF");assert.equal(b.subarray(8,12).toString(),"WEBP");}
for(const pose of poses179d){
 assert.equal(duration179d(pose,"guardsman"),duration179d(pose,"male"));
 assert.equal(duration179d(pose,"fisherman"),duration179d(pose,"male"));
 for(const ms of [0,190,450,900])assert.notDeepEqual(sample179d(pose,"guardsman",ms).angles,sample179d(pose,"fisherman",ms).angles);
}
for(const p of ["stepForward","hurt"])assert.notDeepEqual(sampleWorld182("guardsman",340,false,p).angles,sampleWorld182("fisherman",340,false,p).angles);
assert.notDeepEqual(sampleWardrobe179e("guardsman",600,false).angles,sampleWardrobe179e("fisherman",600,false).angles);
assert.equal(contactTime179d("attack"),190);assert.equal(contactTime179d("heavy"),450);
assert.equal(rigModel179d("female","preset_f_craftsman_0"),"craftsman");
assert.equal(rigModel179d("female","preset_f_leatherworker_0"),"leatherworker");
console.log("7 exact identities, unique rig SHA, male portraits, individual motion, unchanged contact time/duration, two legacy identities now fitted");
