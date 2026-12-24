import assert from "node:assert/strict";
import {readFileSync,existsSync} from "node:fs";
import {createHash} from "node:crypto";
import {normalizeRig179d,rigModel179d,rigGender179d,savedHeroPortrait180} from "../frontend/src/combat061/hero179dModel.ts";
import {duration179d,sample179d,sampleWardrobe179e,sampleWorld182,poses179d} from "../frontend/src/combat061/hero179dMotion.ts";
import {contactTime179d} from "../frontend/src/combat061/hero179dContact.ts";
import {residentPreset,roomResidentPreset182} from "../frontend/src/community152/presence.ts";
const p=JSON.parse(readFileSync("game_data/characters_030.json")).starter_presets;
assert.equal(p.length,9);assert.equal(new Set(p.map(x=>x.id)).size,9);
const rigHashes=new Set(),portraits=new Set();
for(const x of p){
 const gender=x.gender==="M"?"MALE":"FEMALE";
 const m=rigModel179d(gender,x.id);assert(m,x.id);assert.equal(rigGender179d(m),gender.toLowerCase());
 assert.equal(rigModel179d(gender==="MALE"?"FEMALE":"MALE",x.id),undefined);
 const catalog=JSON.parse(readFileSync("frontend/public/assets/hero179d/"+m+".json"));assert(normalizeRig179d(catalog,m));assert(!rigHashes.has(catalog.atlas.sha256));rigHashes.add(catalog.atlas.sha256);
 assert.equal(x.portrait_url,savedHeroPortrait180(x.id));assert.equal(x.avatar_url,x.portrait_url);
 const file="frontend/public"+x.portrait_url;assert(existsSync(file),file);
 const hash=createHash("sha256").update(readFileSync(file)).digest("hex");assert(!portraits.has(hash),x.id);portraits.add(hash);
 const resident={gender,appearance:{preset:x.id}};assert.equal(residentPreset(resident),x.id);assert.equal(roomResidentPreset182(resident),x.id);
}
for(const pose of poses179d){
 for(const m of ["craftsman","leatherworker"])assert.equal(duration179d(pose,m),duration179d(pose,"female"));
 for(const ms of [0,190,450,900])assert.notDeepEqual(sample179d(pose,"craftsman",ms).angles,sample179d(pose,"leatherworker",ms).angles);
}
for(const p of ["stepForward","hurt"])assert.notDeepEqual(sampleWorld182("craftsman",340,false,p).angles,sampleWorld182("leatherworker",340,false,p).angles);
assert.notDeepEqual(sampleWardrobe179e("craftsman",600,false).angles,sampleWardrobe179e("leatherworker",600,false).angles);
assert.equal(contactTime179d("attack"),190);assert.equal(contactTime179d("heavy"),450);
assert.equal(rigModel179d("female","preset_unknown_0"),undefined);
console.log("All nine canonical IDs, gender, unique atlas and portrait digests, mapped avatar URLs, current room and community identity, same timings; unknown rejected");
