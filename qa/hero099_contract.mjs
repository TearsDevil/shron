import test from "node:test";
import a from "node:assert/strict";
import {parseRig099,resolveRig099,layerTransform099,equipped099} from "../frontend/src/hero099/rig099.ts";
const layer=(role,file,extra={})=>({role,file,size:[384,592],...extra});
const anchors={ground:[192,576],leftFoot:[147,574],rightFoot:[243,576],mainGrip:[278,290],offGrip:[126,310],head:[193,93],neck:[197,170],fx:[205,230]};
const data=()=>({version:1,preset:"preset_m_wanderer_0",gender:"MALE",facing:"right",canvas:[384,592],poses:{idle:{anchors,
 layers:[layer("body","body.png"),layer("clothes","shirt.png"),
 layer("weapon","club.png",{code:"knotted_cudgel",size:[70,180],attach:"mainGrip",pivot:[25,134],rotation:-30,scale:1.125}),
 layer("shield","shield.png",{code:"bark_buckler",size:[132,132],attach:"offGrip",pivot:[65,65]})]}}});
const identity={gender:"MALE",preset:"preset_m_wanderer_0"};
const urls={"body.png":"body","shirt.png":"shirt","club.png":"club","shield.png":"shield"};
test("exact identity, no swapping sex, unknown or related preset",()=>{
 const asset={rig:parseRig099(data()),urls};
 a.equal(resolveRig099(asset,identity,"idle").layers.length,2);
 for(const look of [{...identity,gender:"FEMALE"},{...identity,gender:undefined},{...identity,preset:"preset_m_hunter_0"},{}])a.equal(resolveRig099(asset,look,"idle"),undefined);
 const f=data();f.preset="preset_f_scout_0";f.gender="FEMALE";
 a.equal(resolveRig099({rig:parseRig099(f),urls},{preset:f.preset,gender:f.gender},"idle").layers.length,2);
});
test("never borrow item art; strip/break drops the matching layer",()=>{
 const asset={rig:parseRig099(data()),urls};
 const withKit=resolveRig099(asset,{...identity,loadout:{MAIN_HAND:"knotted_cudgel",OFF_HAND:"bark_buckler"}},"idle");
 a.deepEqual(withKit.layers.map(l=>l.role),["body","clothes","weapon","shield"]);
 a.equal(resolveRig099(asset,{...identity,loadout:{MAIN_HAND:"hunter_spear"}},"idle"),undefined);
 a.equal(resolveRig099({...asset,urls:{...urls,"club.png":""}},{...identity,loadout:{MAIN_HAND:"knotted_cudgel"}},"idle"),undefined);
 a.deepEqual(resolveRig099(asset,identity,"idle").layers.map(l=>l.role),["body","clothes"]);
 const club={template_code:"knotted_cudgel",quantity:1,equipped_slot:"MAIN_HAND",max_durability:50,durability:30};
 a.deepEqual(equipped099([club]),{MAIN_HAND:"knotted_cudgel"});
 a.deepEqual(equipped099([{...club,durability:0}]),{});
 a.deepEqual(equipped099([club,club]),{});
 a.deepEqual(equipped099([],"fur_cap"),{HEADWEAR:"fur_cap"});
});
test("the item pivot is mapped to the authored grip; missing pose retains that preset",()=>{
 const asset={rig:parseRig099(data()),urls};
 const draft=resolveRig099(asset,{...identity,loadout:{MAIN_HAND:"knotted_cudgel"}},"guard");
 a.equal(draft.pose,"idle");
 a.deepEqual(draft.layers[2].origin,[278,290]);
 a.equal(layerTransform099(draft.layers[2]),"translate(278 290) rotate(-30) scale(1.125) translate(-25 -134)");
});
test("reject path traversal, authored ground drift, wrong hand, forged IDs and unsafe geometry",()=>{
 const fail=mutate=>{const x=structuredClone(data());mutate(x);a.throws(()=>parseRig099(x));};
 fail(x=>x.poses.idle.layers[0].file="../outside.png");
 fail(x=>x.poses.idle.layers[0].file="https://domain.test/body.png");
 fail(x=>x.poses.idle.anchors.ground=[193,576]);
 fail(x=>x.poses.idle.anchors.leftFoot=[20,200]);
 fail(x=>x.poses.idle.layers[2].attach="offGrip");
 fail(x=>x.poses.idle.layers[2].code="fake_axe");
 fail(x=>x.poses.idle.layers[2].pivot=[75,180]);
 fail(x=>x.poses.idle.layers[2].scale=Infinity);
 fail(x=>x.poses.idle.layers[1].file="body.png");
 fail(x=>x.gender="FEMALE");
 fail(x=>x.poses.idle.layers.push(x.poses.idle.layers[2]));
});
