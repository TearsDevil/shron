import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {normalizeRig179d,worldPoint179d} from '../../frontend/src/combat061/hero179dModel.ts';
import {contactFrame179d,solveContact179d,propHeads179d,contactTime179d,contactVector179d,contactSocket179d} from '../../frontend/src/combat061/hero179dContact.ts';
import {duration179d} from '../../frontend/src/combat061/hero179dMotion.ts';
import {leshyComposition179} from '../../frontend/src/combat061/leshyComposition179.ts';
import {gripVariant189,normalizeGrip189} from '../../frontend/src/combat061/hero179dGrip.ts';
import {propVariants189,visualProp189} from '../../frontend/src/combat061/prop189.ts';
import {wardrobeKit179e,wardrobePreviewSlot179e} from '../../frontend/src/ui/wardrobe179e.ts';
const read=path=>readFileSync(new URL(path,import.meta.url),'utf8');const json=path=>JSON.parse(read(path));
const specs=json('contract.json'),catalog=json('../../game_data/equipment160.json');
const report=process.argv[2]==='--report'&&process.argv[3]?JSON.parse(readFileSync(process.argv[3],'utf8')):null;
assert(process.argv.length===2||report,'usage: geometry.mjs [--report optimized-intake-report.json]');
if(report){assert.equal(report.stage,'optimized');assert.equal(report.items.length,4);assert.deepEqual(report.items.map(r=>r.id).sort(),Object.keys(specs).sort());}
const heroSource=read('../../frontend/src/combat061/hero179d.tsx'),heldSource=read('../../frontend/src/combat061/equipment118.ts');
const rows=Object.values(catalog).find(v=>Array.isArray(v)&&v.some(x=>x.id==='160_leech_spear'));assert(rows);
const models=['male','female','hunter','fisher','herbalist','guardsman','fisherman','craftsman','leatherworker'];
let contacts=0,guards=0,projections=0,maxError=0,maxAdvance=0;
for(const [id,s] of Object.entries(specs)){
 const row=rows.find(v=>v.id===id);assert.deepEqual([row.base,row.name,row.rarity],[s.base,s.name,s.rarity]);
 assert(Object.hasOwn(propVariants189,id));const activated=propVariants189[id];assert.deepEqual(propHeads179d[s.base],s.tip);
 const entry=heldSource.match(new RegExp(`\\b${s.base}\\s*:\\s*\\{[^}]+\\}`))?.[0];assert(entry, s.base);
 const numbers=Object.fromEntries([...entry.matchAll(/([xy]):\s*(\.?\d+(?:\.\d+)?)/g)].map(m=>[m[1],Number(m[2])]));assert.deepEqual([numbers.x,numbers.y],s.grip);
 assert(entry.includes('Math.PI/'+s.angleDivisor));assert(heroSource.includes(`${s.base}:${s.length}`));
 assert.equal(gripVariant189(s.base),s.wandererGrip??undefined);
 for(const model of models){
  const rig=normalizeRig179d(json('../../frontend/public/assets/hero179d/'+model+'.json'),model);assert(rig);
  assert.equal(!!normalizeGrip189(json('../../frontend/public/assets/hero189-grip/wanderer.json'),rig),model==='male');
  for(const hand of ['near','far']){assert(rig.parts.some(p=>p.id===`hand_${hand}_grip`));assert(rig.parts.some(p=>p.id===`hand_${hand}_grip_front`));}
  const measured=report?.items.find(r=>r.id===id);
  const [width,height]=measured?.size??[activated.width,activated.height],grip=activated.grip.map((v,i)=>v/[width,height][i]),head=activated.tip.map((v,i)=>v/[width,height][i]),prop={width,height,grip,head,size:activated.contactLength/Math.hypot(activated.tip[0]-activated.grip[0],activated.tip[1]-activated.grip[1]),pierce:s.pierce};
  const oldLength=Math.hypot((s.tip[0]-s.grip[0])*s.size[0],(s.tip[1]-s.grip[1])*s.size[1])*s.length/(s.angleDivisor===4?Math.hypot(...s.size):Math.max(...s.size));assert(Math.abs(oldLength-activated.contactLength)<1e-6);
  if(measured){assert.equal(measured.base,s.base);assert(width>24&&height>24&&width<=512&&height<=512);assert.deepEqual(measured.grip,activated.grip);assert.deepEqual(measured.tip,activated.tip);assert.equal(measured.propSha256,activated.sha256);assert.equal(measured.iconSha256,activated.iconSha256);}
  const length=Math.hypot(...contactVector179d(prop));
  const item={id,template_code:s.base,name:s.name,category:'WEAPON',quantity:1,durability:50,max_durability:100,equipped_slot:null,genetics:{equipment160:id,custom_name:s.name},equipment160:{id,rarity:s.rarity}};
  const initial=JSON.stringify(item);assert.equal(wardrobePreviewSlot179e(item,'MAIN_HAND',model),'MAIN_HAND');
  for(const [idx,row] of [item,{...item,genetics:{},equipment160:undefined},{...item,equipment160:{id,rarity:'invalid'}}].entries()){
   const kit=wardrobeKit179e([row],{id,slot:'MAIN_HAND'});assert.equal(kit.weapon.code,s.base);assert.equal(kit.weapon.visualVariant189,idx===0?id:undefined);assert.equal(visualProp189(kit.weapon),idx===0?id:undefined);
   assert.equal(wardrobeKit179e([{...row,equipped_slot:'MAIN_HAND'}]).weapon.code,s.base);projections+=4;
  }
  assert.equal(JSON.stringify(item),initial);assert.equal(wardrobeKit179e([item]).weapon,null);
  for(const [w,h] of [[320,184],[375,230],[390,240],[402,300],[430,340]])for(const duo of [false,true]){
   const layout=leshyComposition179(w,h,undefined,duo),css=layout.heroHeight/(rig.ground[1]-Math.min(...rig.parts.map(p=>p.origin[1])));
   for(let i=0;i<layout.heroXs.length;i++){
    const q=layout.heroTargets[i],target=[rig.ground[0]+(q.x-layout.heroXs[i])/css*layout.heroFacings[i],rig.ground[1]+(q.y-layout.floor)/css];
    function socketCheck(frame){const socket=contactSocket179d(rig,'main',true);assert(Math.hypot(...frame.grip.map((v,k)=>v-worldPoint179d(rig,frame.bones,socket.part,socket.point)[k]))<1e-6);assert(Math.abs(Math.hypot(frame.tip[0]-frame.grip[0],frame.tip[1]-frame.grip[1])-length)<1e-6);assert(frame.tip.every(Number.isFinite));}
    for(const pose of ['attack','heavy']){
     const solution=solveContact179d(rig,pose,prop,target,q.maxAdvance/css);
     const hit=contactFrame179d(rig,pose,contactTime179d(pose),false,prop,solution);socketCheck(hit);
     const error=Math.hypot(target[0]-hit.tip[0],target[1]-hit.tip[1])*css;
     assert(error<=3,JSON.stringify({id,model,w,i,pose,error}));assert(solution.advance>=0&&solution.advance*css<=q.maxAdvance+.01);
     for(const t of [0,duration179d(pose,model)])assert.equal(contactFrame179d(rig,pose,t,false,prop,solution).advance,0);
     maxError=Math.max(maxError,error);maxAdvance=Math.max(maxAdvance,solution.advance*css);contacts++;
    }
    for(const pose of ['guard','shieldGuard'])for(const t of [0,Math.floor(duration179d(pose,model)/2),duration179d(pose,model)]){
     const frame=contactFrame179d(rig,pose,t,false,prop);socketCheck(frame);assert.equal(frame.advance,0);assert.equal(frame.error,-1);guards++;
    }
   }
  }
 }
}
console.log(JSON.stringify({canonicalFixtures:report?0:4,optimizedCandidateProps:report?4:0,rigs:9,contacts,guardFrames:guards,projections,maxErrorCSS:+maxError.toFixed(4),maxAdvanceCSS:+maxAdvance.toFixed(4),note:report?'Geometry of validated optimized report; still requires visual review.':'Technical geometry on actual existing base art; no Gemini images validated.'}));
