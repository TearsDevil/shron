import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {staff183,staffFallAngle183} from "../frontend/src/combat061/staff183.ts";
import {normalizeRig179d,groundedBones179d,rotate179d,worldPoint179d,rigModel179d,rigItem179d} from "../frontend/src/combat061/hero179dModel.ts";
import {sample179d,sampleWorld182,sampleWardrobe179e,duration179d,poses179d} from "../frontend/src/combat061/hero179dMotion.ts";
import {contactVector179d,contactSocket179d,propAngle179d,tip179d} from "../frontend/src/combat061/hero179dContact.ts";
const bytes=readFileSync("frontend/public"+staff183.url);
assert.equal(createHash("sha256").update(bytes).digest("hex"),staff183.sha256);
assert.equal(bytes.subarray(0,4).toString(),"RIFF");assert.equal(bytes.subarray(8,12).toString(),"WEBP");
let dimensions;
for(let offset=12;offset+8<bytes.length;){const name=bytes.subarray(offset,offset+4).toString(),len=bytes.readUInt32LE(offset+4);
 if(name==="VP8L"){assert.equal(bytes[offset+8],0x2f);const bits=bytes.readUInt32LE(offset+9);dimensions=[(bits&16383)+1,((bits>>14)&16383)+1];break;}offset+=8+len+(len%2);}
assert.deepEqual(dimensions,[staff183.width,staff183.height]);
assert(staff183.tip[1]<staff183.grip[1]&&staff183.butt[1]>staff183.grip[1]);
const prop={width:staff183.width,height:staff183.height,grip:[...staff183.grip],head:[...staff183.tip],size:staff183.length/staff183.height,pierce:false};
const tip=contactVector179d(prop),butt=[(staff183.butt[0]-prop.grip[0])*prop.width*prop.size,(staff183.butt[1]-prop.grip[1])*prop.height*prop.size];
let motion=0,fall=0,clamp=0,minClearance=Infinity,cloth=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"]){
 const rig=normalizeRig179d(JSON.parse(readFileSync("frontend/public/assets/hero179d/"+model+".json")),model);assert(rig);
 assert(rigItem179d(model,"ember_brand"));const grip=contactSocket179d(rig,"main",true);
 for(const pose of poses179d)for(let ms=0;ms<=duration179d(pose,model);ms+=25){
  const f=sample179d(pose,model,ms),bones=groundedBones179d(rig,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
  const joint=worldPoint179d(rig,bones,grip.part,grip.point),v=tip179d(rig,bones,prop);assert.deepEqual(v.grip,joint);
  const angle=propAngle179d(prop,bones.get(grip.part).a);
  if(pose==="death"||pose==="defeat"){
   const actual=staffFallAngle183(angle,joint[1],rig.ground[1]);
   if(Math.abs(actual-angle)>1e-6)clamp++;
   const y=Math.max(joint[1]+rotate179d(...tip,actual)[1],joint[1]+rotate179d(...butt,actual)[1]);
   const clearance=rig.ground[1]-y;assert(clearance>=-.01,JSON.stringify({model,pose,ms,clearance}));minClearance=Math.min(minClearance,clearance);fall++;
  }
  if(model==="herbalist"){assert(Math.abs(f.angles.scarf_tail)<=4.5&&Math.abs(f.angles.skirt_near)<=2.6);cloth++}
  motion++;
 }
 for(const pose of ["breath","stepForward","hurt"])for(let ms=0;ms<1800;ms+=30){
  const f=sampleWorld182(model,ms,false,pose),bones=groundedBones179d(rig,f.angles,f.support,0,f.nextSupport,f.supportMix),joint=worldPoint179d(rig,bones,grip.part,grip.point);
  const angle=-Math.PI*.38-Math.atan2(tip[1],tip[0])+bones.get(grip.part).a*.17;
  const y=Math.max(joint[1]+rotate179d(...tip,angle)[1],joint[1]+rotate179d(...butt,angle)[1]);
  assert(y<=rig.ground[1]+1,JSON.stringify({model,pose,ms,clearance:rig.ground[1]-y}));motion++;
 }
}
assert.equal(rigModel179d("female","preset_f_herbalist_0"),"herbalist");
assert.equal(rigModel179d("male","preset_f_herbalist_0"),undefined);
console.log(JSON.stringify({actualStaffBytes:bytes.length,dimensions,motion,fall,clamp,minFallClearanceSourcePx:Math.round(minClearance*1000)/1000,cloth,exactRigs:9}));
