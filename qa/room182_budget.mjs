import assert from 'node:assert/strict';
import {nearbyResidentRig182,roomResidentPreset182} from '../frontend/src/community152/presence.ts';
const make=(i,overrides={})=>({id:'res'+String(i).padStart(2,'0'),name:'QA',gender:i%2?'MALE':'FEMALE',
  appearance:{preset:i%2?'preset_m_hunter_0':'preset_f_fisher_0'},avatar_variant:0,
  room_location:'izba',pos_x:(185+i)/540,pos_y:765/960,status:'IDLE',night_duty:'SLEEP',
  has_chill:false,is_online:true,in_home:true,visual182:{weapon:null,shield:null,armor:[],visualAccessories:[]},...overrides});
for(const count of [1,2,5,10,25]){
  const rows=Array.from({length:count},(_,i)=>make(i));
  assert.equal(nearbyResidentRig182(rows,'self','izba',[185,765],false),'res00');
  assert.equal(nearbyResidentRig182(rows,'self','izba',[185+count-1,765],false),rows.at(-1).id);
  assert.equal(nearbyResidentRig182(rows,'self','izba',[185,765],true),undefined);
  assert.equal(nearbyResidentRig182(rows,'self','cellar_1',[185,765],false),undefined);
}
for(const invalid of [
  {visual182:undefined},{spirit153:true},{away:true},{in_home:false},{is_online:false},
  {gender:'MALE',appearance:{preset:'preset_f_fisher_0'}},
  {appearance:{preset:'preset_f_craftsman_0'}},{appearance:undefined},
  {room_location:'smeltery_3'},{pos_x:1,pos_y:0},{pos_x:NaN}
]) {
  assert.equal(nearbyResidentRig182([make(0,invalid)],'self','izba',[185,765],false),undefined);
}
assert.equal(nearbyResidentRig182([make(0,{id:'self'})],'self','izba',[185,765],false),undefined);
assert.equal(nearbyResidentRig182([make(1,{visual182:undefined}),make(2)],'self','izba',[185,765],false),'res02');
console.log('room182_budget: 1/2/5/10/25 visible residents => at most one authoritative nearby static rig; all constrained/away/offline/unsupported/legacy/distant excluded');

assert.equal(roomResidentPreset182({gender:"FEMALE",appearance:{preset:"preset_f_leatherworker_0"}}),"preset_f_leatherworker_0");
assert.equal(roomResidentPreset182({gender:"MALE",appearance:{preset:"preset_f_leatherworker_0"}}),"preset_m_wanderer_0");
assert.equal(roomResidentPreset182({gender:"FEMALE",appearance:{preset:"preset_f_herbalist_0"}}),"preset_f_herbalist_0");
