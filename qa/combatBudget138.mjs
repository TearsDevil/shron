import {test} from 'node:test';
import assert from 'node:assert/strict';
import {combatFrameBudget138,conservative138} from '../frontend/src/combat061/combatBudget138.ts';
import {atlasPages138,atlasViews138} from '../frontend/src/combat061/atlasFrames138.ts';

test('lightweight signals, without assuming all phones or unknown hardware are slow',()=>{
  assert.equal(conservative138({}),false);
  assert.equal(conservative138({hardwareConcurrency:2}),false);
  assert.equal(conservative138({hardwareConcurrency:2,deviceMemory:4}),true);
  assert.equal(conservative138({saveData:true}),true);
  assert.equal(conservative138({reduced:true}),true);
  assert.equal(conservative138({effectiveType:'slow-2g'}),true);
  assert.equal(conservative138({effectiveType:'4g',deviceMemory:8,hardwareConcurrency:8}),false);
});
test('warmup, sparse lag and background are not sustained overload',()=>{
  const b=combatFrameBudget138();
  for(const time of [0,30,650,800,1020,1050,1080,1280,1310,1340])assert.equal(b.frame(time),false);
  b.pause();
  for(const time of [4800,4900,5300,5700,5735])assert.equal(b.frame(time),false);
  assert.equal(b.frame(8300),true);
});
test('continuous lag triggers the rendering fallback',()=>{
  const b=combatFrameBudget138();let result;
  for(const time of [0,100,800,1000,1207,1410,1610])result=b.frame(time);
  assert.equal(result,true);
});
test('atlas pages are loaded one at a time and stop on missing artwork',async()=>{
  let active=0,peak=0;const attempted=[];
  const result=await atlasPages138(['first','missing','unreached'],async name=>{
    attempted.push(name);active++;peak=Math.max(peak,active);
    await new Promise(resolve=>setTimeout(resolve,2));active--;return name==='missing'?null:{};
  });
  assert.equal(result,null);assert.equal(peak,1);assert.deepEqual(attempted,['first','missing']);
});
test('each visited atlas cell reuses its view and ownership is local to the atlas',()=>{
  class Rectangle{constructor(x,y,w,h){this.bounds={x,y,w,h}}}
  class Texture{constructor(options){Object.assign(this,options)}}
  const create=atlasViews138({Rectangle,Texture});
  const first={source:{id:1}},second={source:{id:2}};
  const a=create(first,0,0,10,20);
  assert.equal(a,create(first,0,0,10,20));
  assert.notEqual(a,create(first,1,1,10,20));
  assert.notEqual(a,create(second,0,0,10,20));
  assert.equal(a.source,first.source);
});
