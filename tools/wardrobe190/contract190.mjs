/** Offline fit contract. Candidate IDs stay absent from runtime selectors.
 * Reuses existing exact rig, coat, footwear and motion validators.
 */
import assert from 'node:assert/strict';
import {readFileSync,readdirSync,lstatSync,existsSync} from 'node:fs';
import {resolve,dirname,join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {normalizeRig179d,rigSoles179d,groundedBones179d,rigItem179d} from '../../frontend/src/combat061/hero179dModel.ts';
import {normalizeCoat179d,coatTransform179d,coatFilename179d,equippedCoatCode179d} from '../../frontend/src/combat061/hero179dCoat.ts';
import {normalizeShoe179d,equippedShoes179d} from '../../frontend/src/combat061/hero179dShoes.ts';
import {wardrobePreviewSlot179e,wardrobeKit179e} from '../../frontend/src/ui/wardrobe179e.ts';
import {duration179d,poses179d,sample179d} from '../../frontend/src/combat061/hero179dMotion.ts';
const here=dirname(fileURLToPath(import.meta.url)),root=resolve(here,'../..'),assets=join(root,'frontend/public/assets');
const models=['male','female','hunter','fisher','herbalist','guardsman','fisherman','craftsman','leatherworker'];
const specs={
 '160_road_coat':{base:'hide_coat',slot:'BODY',name:'Дорожный кожаный поддоспешник',rarity:'UNCOMMON',file:model=>model+'-road-coat'},
 '160_firm_lapti':{base:'bast_lapti',slot:'BOOTS',name:'Двойные ходовые лапти',rarity:'UNCOMMON',file:model=>model+'-160_firm_lapti'},
};
const json=p=>JSON.parse(readFileSync(p,'utf8'));
const sha=p=>createHash('sha256').update(readFileSync(p)).digest('hex');
function rig(model){const base=normalizeRig179d(json(join(assets,'hero179d',model+'.json')),model);assert(base);assert.equal(sha(join(assets,'hero179d',base.atlas.src)),base.atlas.sha256);return base;}
// Adapt only the *offline validator's* exact pending identifier to the existing
// validator's accepted canonical name. No changes to the manifest on disk,
// runtime allowlist, actual artwork, item projection, or published assets.
function validate(raw,base,id){
 const spec=specs[id];assert(spec);assert(raw&&raw.item===id,'wrong exact variant ID');
 assert.equal(raw.atlas?.src,spec.file(base.model)+'.webp','wrong exact filename');
 const clone=structuredClone(raw);clone.item=spec.base;
 clone.atlas.src=id==='160_road_coat'?coatFilename179d(base.model,'hide_coat')+'.webp':base.model+'-bast_lapti.webp';
 const fit=id==='160_road_coat'?normalizeCoat179d(clone,base,'hide_coat'):normalizeShoe179d(clone,base,'bast_lapti');
 assert(fit,'existing fitted parser rejected structure');
 if(id==='160_road_coat'){
  assert(fit.parts.some(p=>p.id==='coat_torso'&&p.parent==='torso'),'complete torso bound to torso required');
  // Sleeveless road garment must not suppress existing sleeves, arm bones,
  // cuffs/elbows, or their underlayers. Allow shoulder edges, body and hems.
  const bodyOnly=/^(torso|shoulder_[a-z_]+|waist_[a-z_]+|belt|hem_[a-z_]+|skirt_[a-z_]+)$/;
  assert(fit.suppress.every(p=>bodyOnly.test(p)),'road vest may not cut base sleeves/limbs');
  const parent=/^(torso|pelvis|shoulder_[a-z_]+|waist_[a-z_]+|hem_[a-z_]+|skirt_[a-z_]+|arm_(near|far)_upper)$/;
  assert(fit.parts.every(p=>parent.test(p.parent)&&!/^coat_(arm_|sleeve_|elbow_|cuff_|bracer_|upper_)/.test(p.id)),'road vest includes sleeve or invalid parent');
 }
 return {...fit,item:id,atlas:{...fit.atlas,src:raw.atlas.src}};
}
function geometry(coat,shoe,base){
 assert(!coat.suppress.some(id=>shoe.suppress.includes(id)),'overlapping suppressions');
 const cells=[...base.parts.filter(p=>!coat.suppress.includes(p.id)&&!shoe.suppress.includes(p.id)),...coat.parts,...shoe.parts];
 assert.equal(new Set(cells.map(p=>p.id)).size,cells.length,'duplicate visible part');
 for(const id of ['head','neck','hand_near','hand_far','arm_near_upper','arm_near_fore','arm_far_upper','arm_far_fore'])assert(cells.some(p=>p.id===id),'lost base anatomy '+id);
 let samples=0;for(const pose of poses179d)for(let t=0;t<=duration179d(pose,base.model);t+=32){
  const f=sample179d(pose,base.model,t),bones=groundedBones179d(base,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
  for(const p of [...coat.parts,...shoe.parts]){const a=coatTransform179d(p,base,bones),b=bones.get(p.parent),ref=base.parts.find(x=>x.id===p.parent);assert([a.x,a.y,a.a].every(Number.isFinite));assert.equal(a.a,b.a);assert(Math.abs(Math.hypot(a.x-b.x,a.y-b.y)-Math.hypot(p.pivot[0]-ref.pivot[0],p.pivot[1]-ref.pivot[1]))<1e-5);samples++;}
 }return samples;
}
function anchorReport(){return {sourceSize:[832,1248],donors:['hunter','leatherworker'],rigs:models.map(model=>{const b=rig(model);return {model,preset:b.preset,baseAtlasSha256:b.atlas.sha256,ground:b.ground,soles:rigSoles179d(b),parts:b.parts.map(({id,parent,pivot,origin,scale,rect,z})=>({id,parent,pivot,origin,scale,rect,z}))};})};}
function verifyCanonicalAndDormant(){
 const data=json(join(root,'game_data/equipment160.json')).items;let checks=0;
 for(const model of models)for(const [id,s] of Object.entries(specs)){
  const item=data.find(x=>x.id===id);assert.deepEqual([item.base,item.name,item.rarity],[s.base,s.name,s.rarity]);
  assert(!rigItem179d(model,id),'pending art unexpectedly enabled');
  const row={id,template_code:s.base,name:s.name,category:'ARMOR',quantity:1,durability:50,max_durability:60,equipped_slot:null,genetics:{equipment160:id,custom_name:s.name},equipment160:{id,rarity:s.rarity}};
  assert.equal(wardrobePreviewSlot179e(row,s.slot,model),undefined,'pending art preview must stay unsupported');
  assert.deepEqual(wardrobeKit179e([{...row,equipped_slot:s.slot}]).armor,[],'pending visual must remain existing fallback');
  assert.equal(equippedCoatCode179d([{code:id,name:s.name,slot:s.slot,condition:50}]),undefined);
  assert.equal(equippedShoes179d([{code:id,name:s.name,slot:s.slot,condition:50}]),undefined);
  // Current canonical source still works even while new garment stays dormant.
  const old={...row,name:id==='160_road_coat'?'Куртка ходока':'Крепкие онучи и лапти',genetics:{},equipment160:undefined};
  assert.equal(wardrobePreviewSlot179e(old,s.slot,model),s.slot);
  assert.equal(wardrobeKit179e([{...old,equipped_slot:s.slot}]).armor[0].code,s.base);
  checks+=8;
 }return checks;
}
function pixel(...args){
 const p=spawnSync(process.env.PYTHON||'python3',[join(here,'art190.py'),...args],{encoding:'utf8'});
 if(p.error)throw p.error;assert.equal(p.status,0,p.stderr||'image checker failed');return JSON.parse(p.stdout);
}
function files(dir,expected){
 assert(lstatSync(dir).isDirectory()&&!lstatSync(dir).isSymbolicLink(),'staging directory unavailable');
 assert.deepEqual(readdirSync(dir).sort(),[...expected].sort(),'staged file set mismatch');
 for(const name of expected){let f=lstatSync(join(dir,name));assert(f.isFile()&&!f.isSymbolicLink(),'missing or symlink: '+name);}
}
function stage(dir){
 const expected=Object.fromEntries(Object.entries(specs).map(([id,s])=>[id,models.flatMap(m=>['.json','.webp'].map(ext=>s.file(m)+ext))]));
 assert(lstatSync(dir).isDirectory()&&!lstatSync(dir).isSymbolicLink(),'staging root unavailable');
 assert.deepEqual(readdirSync(dir).sort(),[...Object.keys(specs),'160_firm_lapti-icon.webp'].sort());
 for(const [id,names] of Object.entries(expected))files(join(dir,id),names);
 assert(lstatSync(join(dir,'160_firm_lapti-icon.webp')).isFile()&&!lstatSync(join(dir,'160_firm_lapti-icon.webp')).isSymbolicLink());
 const report={exactRigFits:0,geometrySamples:0,visibleSoles:0,assets:[],artisticAcceptance:false,runtimeEnabled:false};
 const seen=new Set();
 const prior=new Set(['hero179r1-coat','hero179r1-shoes'].flatMap(rel=>readdirSync(join(assets,rel)).filter(f=>f.endsWith('.webp')).map(f=>sha(join(assets,rel,f)))));
 const unique=(row)=>{assert(!prior.has(row.sha256),'unchanged old artwork '+row.file);assert(!seen.has(row.sha256),'duplicate derivative bytes '+row.file);seen.add(row.sha256);return row;};
 for(const model of models){const b=rig(model),fits=[];
  for(const [id,s] of Object.entries(specs)){
   const folder=join(dir,id),file=join(folder,s.file(model)+'.json'),fit=validate(json(file),b,id);
   const img=unique(pixel('atlas',folder,file,JSON.stringify(rigSoles179d(b))));report.visibleSoles+=img.visibleSolesChecked;
   report.assets.push({item:id,model,manifestSha256:sha(file),...img});fits.push(fit);report.exactRigFits++;
  }report.geometrySamples+=geometry(fits[0],fits[1],b);
 }
 const icon=unique(pixel('icon',join(dir,'160_firm_lapti-icon.webp')));
 for(const rel of ['161-items/160_road_coat.webp','041/bast_lapti.webp','041/riddle_bast_lapti.webp'])assert.notEqual(icon.sha256,sha(join(assets,rel)),'wrong icon reuse');report.assets.push({item:'160_firm_lapti',kind:'icon',...icon});
 return report;
}
function selfTest(){
 const dormantChecks=verifyCanonicalAndDormant();let rejected=0,geometrySamples=0;
 // Test-only in-memory metadata graft from already published base layer
 // contracts. This is not a new artwork, preview, or staging package.
 for(const model of models){
  const b=rig(model),coat=json(join(assets,'hero179r1-coat',model+'-coat.json')),shoe=json(join(assets,'hero179r1-shoes',model+'-bast_lapti.json'));
  coat.item='160_road_coat';coat.atlas.src=specs[coat.item].file(model)+'.webp';
  coat.suppress=coat.suppress.filter(id=>/^(torso|shoulder_[a-z_]+|waist_[a-z_]+|belt|hem_[a-z_]+|skirt_[a-z_]+)$/.test(id));
  coat.parts=coat.parts.filter(p=>!/^coat_(arm_|sleeve_|elbow_|cuff_|bracer_|upper_)/.test(p.id));
  shoe.item='160_firm_lapti';shoe.atlas.src=specs[shoe.item].file(model)+'.webp';
  const c=validate(coat,b,coat.item),s=validate(shoe,b,shoe.item);geometrySamples+=geometry(c,s,b);
  for(const [raw,mut] of [[coat,x=>x.suppress.push('arm_near_upper')],[coat,x=>x.parts[0].parent='head'],[coat,x=>x.parts[0].id='coat_sleeve_new'],[shoe,x=>x.suppress=x.suppress.filter(k=>k!=='foot_far')],[shoe,x=>x.parts[0].parent='torso'],[shoe,x=>x.suppress.push('head')],...[coat,shoe].flatMap(a=>[[a,x=>x.model='unknown'],[a,x=>x.item='wrong'],[a,x=>x.preset='fake'],[a,x=>x.atlas.src='../fake.webp'],[a,x=>x.baseAtlasSha256='0'.repeat(64)],[a,x=>x.parts[0].rect[2]=9999],[a,x=>x.parts[0].parent='unknown'],[a,x=>x.parts[1].rect=x.parts[0].rect]])]){
    const broken=structuredClone(raw);mut(broken);assert.throws(()=>validate(broken,b,raw.item));rejected++;
  }
 }
 // Exact existing road icon is intentionally reused, as requested.
 const realIcon=pixel('icon',join(assets,'161-items/160_road_coat.webp'));
 assert.equal(realIcon.sha256,'58fe58670a781cb06b074a34ae8da2374b6d1c9cf4d467486181741bc965b52a');
 assert.throws(()=>stage(join(here,'not-delivered')));
 assert.throws(()=>pixel('source',join(here,'not-delivered')));
 return {exactRigs:9,privateFitsAwaited:18,metadataFixtures:18,dormantChecks,rejectedMutations:rejected,attachmentSamplesFromExistingMetadata:geometrySamples,realRoadIcon:realIcon.sha256,missingInputRejected:true,pixelReferences:pixel('reference-test'),artisticAcceptance:false,runtimeEnabled:false};
}
const [mode,arg,...rest]=process.argv.slice(2);
assert(rest.length===0,'unexpected arguments');
if(mode==='--anchors'&&!arg)console.log(JSON.stringify(anchorReport(),null,2));
else if(mode==='--stage'&&arg)console.log(JSON.stringify(stage(resolve(arg)),null,2));
else if(mode==='--self-test'&&!arg)console.log(JSON.stringify(selfTest(),null,2));
else throw Error('usage: node tools/wardrobe190/contract190.mjs --self-test | --anchors | --stage PRIVATE_DIR');
