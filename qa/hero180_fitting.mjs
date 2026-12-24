/** Measured new bodies, exact fitted assets, no money/combat state. */
import assert from "node:assert/strict";
import {readFileSync,existsSync} from "node:fs";
import {createHash} from "node:crypto";
import {normalizeRig179d,groundedBones179d,rigItem179d,rigSoles179d,worldPoint179d} from "../frontend/src/combat061/hero179dModel.ts";
import {normalizeCoat179d,coatTransform179d} from "../frontend/src/combat061/hero179dCoat.ts";
import {normalizeShoe179d,shoeNames179d} from "../frontend/src/combat061/hero179dShoes.ts";
import {normalizeAccessory179d,accessoryCodes179d,accessorySpecs179d,accessorySecondary179d} from "../frontend/src/combat061/hero179dAccessories.ts";
import {duration179d,poses179d,sample179d,sampleWardrobe179e} from "../frontend/src/combat061/hero179dMotion.ts";
import {contactFrame179d,solveContact179d,propHeads179d,contactTime179d} from "../frontend/src/combat061/hero179dContact.ts";
import {leshyComposition179} from "../frontend/src/combat061/leshyComposition179.ts";
const root=new URL("../frontend/public/assets/",import.meta.url);
const read=path=>JSON.parse(readFileSync(new URL(path,root)));
const sha=path=>createHash("sha256").update(readFileSync(new URL(path,root))).digest("hex");
const props={knotted_cudgel:[24,100,.45,.83,510,false],spiked_club:[30,100,.51,.84,510,false],iron_cleaver:[24,100,.44,.82,500,false],marsh_crusher:[160,160,.25,.75,460,false],hunter_spear:[160,160,.37,.63,940,true],polearm_pike:[128,128,.35,.66,520,true]};
let contacts=0,attachmentSamples=0,combinations=0,maxError=0,maxDecoded=0;const capabilities={};
for(const [model,preset,portrait] of [["hunter","preset_m_hunter_0","portrait_m_hunter"],["fisher","preset_f_fisher_0","portrait_f_fisher"]]){
 const raw=read("hero179d/"+model+".json"),base=normalizeRig179d(raw,model);assert(base,model);
 assert.equal(base.preset,preset);assert.equal(sha("hero179d/"+base.atlas.src),base.atlas.sha256);
 const image=readFileSync(new URL("hero180/"+portrait+".webp",root));assert.equal(image.subarray(0,4).toString(),"RIFF");assert.equal(image.subarray(8,12).toString(),"WEBP");assert(image.length<=512*1024);
 let decoded=base.atlas.width*base.atlas.height*4;let layerCodes=[];
 function layer(folder,filename,code,normalize){
  const path=folder+"/"+filename+".json",allowed=rigItem179d(model,code);
  assert.equal(existsSync(new URL(path,root)),allowed,"registry and physical asset differ: "+model+" "+code);
  if(!allowed)return undefined;
  const source=read(path),layer=normalize(source);assert(layer,model+" "+code);
  assert.equal(layer.baseAtlasSha256,base.atlas.sha256);
  assert.equal(sha(folder+"/"+layer.atlas.src),layer.atlas.sha256);
  const wrong=structuredClone(source);wrong.baseAtlasSha256="0".repeat(64);assert.equal(normalize(wrong),null);
  layerCodes.push(code);return layer;
 }
 const coat=layer("hero179r1-coat",model+"-coat","hide_coat",x=>normalizeCoat179d(x,base));
 const shoes=Object.keys(shoeNames179d).map(code=>layer("hero179r1-shoes",model+"-"+code,code,x=>normalizeShoe179d(x,base,code))).filter(Boolean);
 const acc=accessoryCodes179d.map(code=>layer("hero179r1-accessories",model+"-"+code,code,x=>normalizeAccessory179d(x,base,code))).filter(Boolean);
 const dim=x=>x?x.atlas.width*x.atlas.height*4:0;decoded+=dim(coat)+Math.max(0,...shoes.map(dim))+Object.values(acc.reduce((by,x)=>{const slot=accessorySpecs179d[x.item].slot;by[slot]=Math.max(by[slot]??0,dim(x));return by;},{})).reduce((a,b)=>a+b,0);maxDecoded=Math.max(maxDecoded,decoded);
 capabilities[model]={parts:base.parts.length,layers:layerCodes,decodedBytes:decoded};
 for(const mask of Array.from({length:1<<acc.length},(_,i)=>i))for(const jacket of [undefined,...(coat?[coat]:[])])for(const shoe of [undefined,...shoes]){
  const active=acc.filter((_,i)=>mask&(1<<i));if(new Set(active.map(p=>accessorySpecs179d[p.item].slot)).size!==active.length)continue;const overlays=[jacket,shoe,...active].filter(Boolean);
  const suppressed=new Set(overlays.flatMap(x=>x.suppress??[]));
  assert(!suppressed.has("head")&&!suppressed.has("hand_near")&&!suppressed.has("hand_far"));
  const parts=[...base.parts.filter(p=>!suppressed.has(p.id)),...overlays.flatMap(x=>x.parts)];
  assert.equal(new Set(parts.map(p=>p.id)).size,parts.length);
  combinations++;
 }
 const overlays=[coat,...shoes,...acc].filter(Boolean);
 for(const pose of poses179d)for(let t=0;t<=duration179d(pose,model);t+=32){
  const f=sample179d(pose,model,t),bones=groundedBones179d(base,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
  for(const fitted of overlays)for(const p of fitted.parts){
   const a=coatTransform179d(p,base,bones),b=bones.get(p.parent),parent=base.parts.find(x=>x.id===p.parent);
   assert([a.x,a.y,a.a].every(Number.isFinite));assert.equal(a.a,b.a);
   assert(Math.abs(Math.hypot(a.x-b.x,a.y-b.y)-Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1]))<.00001);
   const secondary=accessorySecondary179d(p.secondary,pose,model,t,false);
   assert(Math.abs(secondary)<=2.8*Math.PI/180+.000001);assert.equal(accessorySecondary179d(p.secondary,pose,model,t,true),0);attachmentSamples++;
  }
 }
 const soles=rigSoles179d(base);assert.deepEqual(soles,raw.soles);
 for(let t=0;t<=16000;t+=100){
  const f=sampleWardrobe179e(model,t,false),bones=groundedBones179d(base,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
  const depths=["foot_near","foot_far"].map(id=>worldPoint179d(base,bones,id,soles[id])[1]-soles[id][1]);
  assert(depths.every(x=>x<=.0001)&&Math.max(...depths)>=-.0001);
 }
 for(const [w,h] of [[320,184],[375,230],[390,240],[402,300],[430,340]])for(const duo of [false,true]){
  const layout=leshyComposition179(w,h,undefined,duo),css=layout.heroHeight/(base.ground[1]-Math.min(...base.parts.map(p=>p.origin[1])));
  for(let i=0;i<layout.heroXs.length;i++)for(const [code,data] of [...Object.entries(props),["bare",null]])for(const pose of ["attack","heavy","side"]){
   let prop;if(data){const [width,height,x,y,length,pierce]=data;prop={width,height,grip:[x,y],head:propHeads179d[code],size:length/(width===height?Math.hypot(width,height):Math.max(width,height)),pierce};}
   const q=prop?layout.heroTargets[i]:layout.heroTargets[i].bare;
   const target=[base.ground[0]+(q.x-layout.heroXs[i])/css*layout.heroFacings[i],base.ground[1]+(q.y-layout.floor)/css];
   const sol=solveContact179d(base,pose,prop,target,q.maxAdvance/css),frame=contactFrame179d(base,pose,contactTime179d(pose),false,prop,sol);
   const err=Math.hypot(target[0]-frame.tip[0],target[1]-frame.tip[1])*css;
   assert(err<=3,JSON.stringify({model,w,h,duo,i,code,pose,error:err}));
   assert(sol.advance>=0&&sol.advance*css<=q.maxAdvance+.01);
   maxError=Math.max(maxError,err);contacts++;
  }
 }
}
console.log(JSON.stringify({capabilities,contacts,maxContactErrorCSS:Math.round(maxError*1000)/1000,attachmentSamples,combinations,maxNewSingleRigDecodedBytes:maxDecoded}));
