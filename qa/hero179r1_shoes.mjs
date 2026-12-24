import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {normalizeRig179d,groundedBones179d} from "../frontend/src/combat061/hero179dModel.ts";
import {normalizeCoat179d,coatTransform179d} from "../frontend/src/combat061/hero179dCoat.ts";
import {equippedShoes179d,normalizeShoe179d,shoeNames179d} from "../frontend/src/combat061/hero179dShoes.ts";
import {duration179d,poses179d,sample179d} from "../frontend/src/combat061/hero179dMotion.ts";
const lapti={code:"bast_lapti",name:shoeNames179d.bast_lapti,slot:"BOOTS",condition:100},boots={code:"marsh_boots",name:shoeNames179d.marsh_boots,slot:"FEET",condition:100};
const raven={code:"160_raven_boots",name:shoeNames179d["160_raven_boots"],slot:"BOOTS",condition:100};
assert.equal(equippedShoes179d([raven]),raven.code);assert.equal(equippedShoes179d([{...raven,slot:"FEET"}]),raven.code);
assert.equal(equippedShoes179d([{...raven,condition:0}]),undefined);assert.equal(equippedShoes179d([{...raven,name:boots.name}]),undefined);assert.equal(equippedShoes179d([raven,boots]),undefined);
assert.equal(equippedShoes179d([lapti]),lapti.code);assert.equal(equippedShoes179d([boots]),boots.code);
assert.equal(equippedShoes179d([lapti,{code:"hide_coat",name:"Куртка ходока",slot:"BODY",condition:100}]),lapti.code);
for(const rows of [[{...lapti,condition:0}],[{...boots,condition:null}],[{...lapti,name:"Двойные ходовые лапти"}],[{...boots,name:"Сапоги обходчика колоколов"}],[{...lapti,slot:"BODY"}],[{...boots,name:undefined}],[lapti,boots],[lapti,{...boots,code:"unknown"}]])assert.equal(equippedShoes179d(rows),undefined);
assert.equal(equippedShoes179d(),undefined);assert.equal(equippedShoes179d([]),undefined);
let samples=0,sets=0;
for(const model of ["male","female","hunter","fisher","herbalist","guardsman","fisherman","craftsman","leatherworker"]){
 const root=new URL("../frontend/public/assets/",import.meta.url);
 const rig=normalizeRig179d(JSON.parse(readFileSync(new URL("hero179d/"+model+".json",root))),model);assert(rig);
 const coat=normalizeCoat179d(JSON.parse(readFileSync(new URL("hero179r1-coat/"+model+"-coat.json",root))),rig);assert(coat);
 for(const item of Object.keys(shoeNames179d)){
  const raw=JSON.parse(readFileSync(new URL("hero179r1-shoes/"+model+"-"+item+".json",root))),shoe=normalizeShoe179d(raw,rig,item);assert(shoe);
  assert.equal(createHash("sha256").update(readFileSync(new URL("hero179r1-shoes/"+shoe.atlas.src,root))).digest("hex"),shoe.atlas.sha256);
  assert(!shoe.suppress.some(id=>coat.suppress.includes(id)),"coat and footwear may not overwrite each other");
  const all=[...rig.parts.filter(p=>!coat.suppress.includes(p.id)&&!shoe.suppress.includes(p.id)),...coat.parts,...shoe.parts].sort((a,b)=>a.z-b.z);
  assert(all.some(p=>p.id==="head")&&all.some(p=>p.id==="hand_near")&&all.some(p=>p.id==="hand_far"));
  assert.equal(new Set(all.map(p=>p.id)).size,all.length);
  for(const mutation of [x=>x.suppress.push("head"),x=>x.suppress.push("torso"),x=>x.suppress.push("leg_near_thigh"),x=>x.parts[0].parent="pelvis",x=>x.baseAtlasSha256="0".repeat(64),x=>x.item="wrong",x=>x.parts[0].rect[2]=2048,x=>x.suppress=x.suppress.filter(id=>id!=="foot_near")]){
   const candidate=structuredClone(raw);mutation(candidate);assert.equal(normalizeShoe179d(candidate,rig,item),null);
  }
  for(const clip of poses179d)for(let t=0;t<=duration179d(clip,model);t+=32){
   const f=sample179d(clip,model,t),bones=groundedBones179d(rig,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
   for(const p of shoe.parts){const a=coatTransform179d(p,rig,bones),b=bones.get(p.parent),parent=rig.parts.find(x=>x.id===p.parent);
    assert([a.x,a.y,a.a].every(Number.isFinite));assert.equal(a.a,b.a);
    assert(Math.abs(Math.hypot(a.x-b.x,a.y-b.y)-Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1]))<.00001);samples++;}
  }sets++;
 }
}
console.log(JSON.stringify({fittedSets:sets,attachmentSamples:samples,poses:21,exactOriginalRigAnchors:true,coatsCompatible:true,unsupportedBrokenAmbiguous:"not acquired"}));
