import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {wardrobeModel179e,wardrobeSupported179e,wardrobePreviewSlot179e,wardrobeKit179e} from '../frontend/src/ui/wardrobe179e.ts';
import {sampleWardrobe179e} from '../frontend/src/combat061/hero179dMotion.ts';
import {normalizeRig179d,groundedBones179d,rigSoles179d,worldPoint179d,rigItem179d} from '../frontend/src/combat061/hero179dModel.ts';
const paths=JSON.parse(readFileSync('game_data/recipes_riddles.json')).recipes;
const spec={knotted_cudgel:'MAIN_HAND',hunter_spear:'MAIN_HAND',bark_buckler:'OFF_HAND',hide_coat:'BODY',bast_lapti:'BOOTS',marsh_boots:'BOOTS',ridge_wind_cloak:'CLOAK',whetstone_strap:'BELT',rawhide_satchel:'BACK'};
function item(code,slot=null,extra={}){
 const r=paths[code]??{category:'ARMOR',name:'Ветровая накидка'};
 return {id:code,template_code:code,category:r.category,quantity:1,durability:25,max_durability:25,equipped_slot:slot,name:r.name,genetics:{},...(code==='ridge_wind_cloak'?{expedition_item:true,equip_slot:'CLOAK'}:{}),...extra};
}
const all=Object.keys(spec).map(k=>item(k));
const raw=JSON.stringify(all);
assert.deepEqual(wardrobeKit179e(all),{weapon:null,shield:null,armor:[],visualAccessories:[]});
for(const i of all){
 const slot=spec[i.template_code];
 assert.equal(wardrobePreviewSlot179e(i),slot);
 assert.equal(wardrobePreviewSlot179e(i,'NECK'),i.expedition_item?'CLOAK':undefined);
 assert.equal(wardrobeSupported179e({...i,durability:0},slot),false);
 assert.equal(wardrobeSupported179e({...i,quantity:2},slot),false);
 const k=wardrobeKit179e(all,{id:i.id,slot});
 assert.equal([k.weapon,k.shield,...k.armor,...k.visualAccessories].filter(Boolean).length,1);
}
assert.equal(JSON.stringify(all),raw,'preview mutates inventory');
const armed=[item('knotted_cudgel','MAIN_HAND'),item('bast_lapti','BOOTS'),item('hide_coat','BODY'),item('ridge_wind_cloak','CLOAK'),item('whetstone_strap','BELT'),item('rawhide_satchel','BACK'),item('bark_buckler','OFF_HAND'),item('hunter_spear'),item('marsh_boots')];
const real=wardrobeKit179e(armed);
assert.deepEqual(real.visualAccessories.map(x=>x.code),['ridge_wind_cloak','whetstone_strap','rawhide_satchel']);
assert.equal(real.weapon.code,'knotted_cudgel');assert.equal(real.shield.code,'bark_buckler');
const trying=wardrobeKit179e(armed,{id:'marsh_boots',slot:'BOOTS'});
assert.deepEqual(trying.armor.map(x=>x.code),['hide_coat','marsh_boots']);
assert.deepEqual(wardrobeKit179e(armed).armor.map(x=>x.code),['hide_coat','bast_lapti']);
assert.equal(wardrobeKit179e(armed,{id:'hunter_spear',slot:'MAIN_HAND'}).weapon.code,'hunter_spear');
assert.equal(wardrobeKit179e(armed,{id:'hunter_spear',slot:'OFF_HAND'}).weapon.code,'knotted_cudgel');
assert.equal(wardrobeKit179e([...armed,{...item('whetstone_strap','BELT'),id:'other',durability:0}]).visualAccessories.length,2);
assert.equal(wardrobeKit179e([item('ridge_wind_cloak','MAIN_HAND')]).weapon,null);
assert.equal(wardrobeSupported179e({...item('hide_coat'),genetics:{equipment160:'160_road_coat'}},'BODY'),false);
assert.equal(wardrobeSupported179e({...item('hide_coat'),name:'hide_coat'},'BODY'),true);
const presetPairs=[['male','preset_m_wanderer_0'],['female','preset_f_scout_0'],['hunter','preset_m_hunter_0'],['fisher','preset_f_fisher_0'],['herbalist','preset_f_herbalist_0'],['guardsman','preset_m_guardsman_0'],['fisherman','preset_m_fisherman_0'],['craftsman','preset_f_craftsman_0'],['leatherworker','preset_f_leatherworker_0']];
let samples=0;
for(const [model,preset] of presetPairs){
 assert.equal(wardrobeModel179e(model,preset),model);
 const rig=normalizeRig179d(JSON.parse(readFileSync('frontend/public/assets/hero179d/'+model+'.json')),model);
 assert.ok(rig);const staticPose=sampleWardrobe179e(model,0,true);
 assert.deepEqual(staticPose,sampleWardrobe179e(model,90000,true));
 for(let t=0;t<=16000;t+=100){
  const s=sampleWardrobe179e(model,t,false),bones=groundedBones179d(rig,s.angles,s.support,s.step,s.nextSupport,s.supportMix);
  const soles=rigSoles179d(rig),depths=['foot_near','foot_far'].map(id=>worldPoint179d(rig,bones,id,soles[id])[1]-soles[id][1]);
  assert.ok(depths.every(x=>x<=.0001));assert.ok(Math.max(...depths)>=-.0001);assert.equal(s.step,0); samples++;
 }
}
for(const id of ['unknown'])for(const gender of ['MALE','FEMALE'])assert.equal(wardrobeModel179e(gender,id),undefined);
assert.equal(wardrobeModel179e('MALE','preset_f_scout_0'),undefined);
assert.equal(wardrobeModel179e('MALE','preset_m_hunter_0'),'hunter');
assert.equal(wardrobeModel179e('FEMALE','preset_f_fisher_0'),'fisher');
assert.equal(wardrobeModel179e('FEMALE','preset_m_hunter_0'),undefined);
assert.equal(wardrobeModel179e('MALE','preset_f_fisher_0'),undefined);
for(const [model] of presetPairs){
 for(const code of ['hide_coat','marsh_boots','bast_lapti','ridge_wind_cloak','whetstone_strap','rawhide_satchel']){
  assert.equal(Boolean(wardrobePreviewSlot179e(item(code),null,model)),rigItem179d(model,code));
 }
 for(const [code,slot] of [['bone_fishing_rod','MAIN_HAND'],['iron_pick_axe','MAIN_HAND'],['hearth_torch','OFF_HAND']]){
  assert.equal(wardrobePreviewSlot179e(item(code),null,model),slot);
  const tool=wardrobeKit179e([item(code,slot)]);
  assert.equal(tool.weapon,null);assert.equal(tool.shield,null);
  assert.equal(tool.wardrobeProps[slot==='MAIN_HAND'?'main':'off'].code,code);
  assert.equal(wardrobePreviewSlot179e({...item(code),category:'WEAPON'},null,model),undefined);
 }
}
console.log(JSON.stringify({canonicalItems:all.length,restGroundSamples:samples,exactRigs:9,previewMutation:false,duplicateSlot:'suppressed',otherPresets:0,reduced:'static'}));
