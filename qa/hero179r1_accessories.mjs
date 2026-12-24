import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {normalizeRig179d,groundedBones179d} from "../frontend/src/combat061/hero179dModel.ts";
import {normalizeCoat179d,coatTransform179d} from "../frontend/src/combat061/hero179dCoat.ts";
import {normalizeShoe179d,shoeNames179d} from "../frontend/src/combat061/hero179dShoes.ts";
import {accessorySpecs179d,accessoryCodes179d,equippedAccessories179d,normalizeAccessory179d,accessorySecondary179d,accessoryLayerZ179d} from "../frontend/src/combat061/hero179dAccessories.ts";
import {duration179d,poses179d,sample179d} from "../frontend/src/combat061/hero179dMotion.ts";
const items=accessoryCodes179d.map(code=>({code,name:accessorySpecs179d[code].name,slot:accessorySpecs179d[code].slot,condition:100}));
for(let mask=0;mask<(1<<items.length);mask++){
 const active=items.filter((_,i)=>mask&(1<<i));
 assert.deepEqual(equippedAccessories179d(active),active.filter(x=>active.filter(y=>y.slot===x.slot).length===1).map(x=>x.code));
}
for(const item of items){
 for(const invalid of [{...item,condition:0},{...item,condition:null},{...item,condition:Infinity},{...item,name:"Вариант"},{...item,name:undefined},{...item,slot:"MAIN_HAND"},{...item,code:"unknown"}])assert.deepEqual(equippedAccessories179d([invalid]),[]);
 assert.deepEqual(equippedAccessories179d([item,item]),[],"ambiguous slot");
}
assert.deepEqual(equippedAccessories179d(),[]);
let attachmentSamples=0,combinations=0,maxSecondary=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"]){
 const root=new URL("../frontend/public/assets/",import.meta.url);
 const base=normalizeRig179d(JSON.parse(readFileSync(new URL("hero179d/"+model+".json",root))),model);assert(base);
 const coat=normalizeCoat179d(JSON.parse(readFileSync(new URL("hero179r1-coat/"+model+"-coat.json",root))),base);assert(coat);
 const shoes=[undefined,...Object.keys(shoeNames179d).map(code=>normalizeShoe179d(JSON.parse(readFileSync(new URL("hero179r1-shoes/"+model+"-"+code+".json",root))),base,code))];
 const overlays=accessoryCodes179d.map(item=>{
  const raw=JSON.parse(readFileSync(new URL("hero179r1-accessories/"+model+"-"+item+".json",root))),a=normalizeAccessory179d(raw,base,item);assert(a,item);
  assert.equal(createHash("sha256").update(readFileSync(new URL("hero179r1-accessories/"+a.atlas.src,root))).digest("hex"),a.atlas.sha256);
  for(const mutate of [x=>x.suppress.push("head"),x=>x.parts[0].parent="hand_near",x=>x.parts[0].secondary="unbounded",x=>x.baseAtlasSha256="0".repeat(64),x=>x.parts[0].rect[2]=3000,x=>x.parts[0].id="acc_wrong",x=>x.item="unknown"]){
   const bad=structuredClone(raw);mutate(bad);assert.equal(normalizeAccessory179d(bad,base,item),null);
  }return a;
 });
 for(let mask=0;mask<(1<<overlays.length);mask++)for(const jacket of [undefined,coat])for(const shoe of shoes){
  const a=overlays.filter((_,i)=>mask&(1<<i));if(new Set(a.map(p=>accessorySpecs179d[p.item].slot)).size!==a.length)continue;const suppressed=new Set([...(jacket?.suppress??[]),...(shoe?.suppress??[])]),parts=[...base.parts.filter(p=>!suppressed.has(p.id)),...(jacket?.parts??[]),...(shoe?.parts??[]),...a.flatMap(p=>p.parts)];
  assert.equal(new Set(parts.map(p=>p.id)).size,parts.length);
  assert(parts.some(p=>p.id==="head")&&parts.some(p=>p.id==="hand_near")&&parts.some(p=>p.id==="hand_far"));
  if((["female","fisher","herbalist","craftsman","leatherworker"].includes(model))&&mask){
   const raised=parts.filter(p=>["arm_near_fore","coat_bracer_near","hand_near","hand_near_grip_front"].includes(p.id));
   const maxAcc=Math.max(...a.flatMap(p=>p.parts).map(p=>p.z));assert(raised.every(p=>accessoryLayerZ179d(p,model,true)>maxAcc));
   const hair=parts.find(p=>p.id==="hair");if(hair)assert(raised.every(p=>accessoryLayerZ179d(p,model,true)<hair.z));
   assert.equal(accessoryLayerZ179d(parts.find(p=>p.id==="head"),model,true),parts.find(p=>p.id==="head").z);
  }
  combinations++;
 }
 for(const pose of poses179d)for(let t=0;t<=duration179d(pose,model);t+=32){
  const f=sample179d(pose,model,t),bones=groundedBones179d(base,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
  for(const overlay of overlays)for(const p of overlay.parts){
   const a=coatTransform179d(p,base,bones),b=bones.get(p.parent),parent=base.parts.find(x=>x.id===p.parent);
   assert([a.x,a.y,a.a].every(Number.isFinite));assert.equal(a.a,b.a);
   assert(Math.abs(Math.hypot(a.x-b.x,a.y-b.y)-Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1]))<.00001);
   const secondary=accessorySecondary179d(p.secondary,pose,model,t,false);
   assert(Math.abs(secondary)<=2.8*Math.PI/180+.000001);
   assert.equal(accessorySecondary179d(p.secondary,pose,model,t,true),0);
   maxSecondary=Math.max(maxSecondary,Math.abs(secondary)*180/Math.PI);attachmentSamples++;
  }
 }
}
console.log(JSON.stringify({exactRigs:9,validEquipmentCombinations:combinations,attachmentSamples,maxSecondaryDegrees:Math.round(maxSecondary*100)/100,poses:21,invalidSlotOrVariant:"not acquired",reduced:"zero secondary"}));
