import {test} from 'node:test';
import assert from 'node:assert/strict';
import {confirmedDeparture137,confirmsDeparture137,isDeparture137} from '../frontend/src/lifecycle/departure137.ts';

const cabin={revision:3}, road={revision:4,edge:{area:'overgrown_edge'}};
const latency=(ms)=>new Promise(resolve=>setTimeout(resolve,ms));
const waiting=()=>new Promise(()=>{});
test('only actual departure actions enable the read-only recovery',()=>{
  assert.equal(isDeparture137('depart'),true);
  assert.equal(isDeparture137('depart:road:0:1'),true);
  for(const action of ['door','home','strike','observe'])assert.equal(isDeparture137(action),false);
  assert.equal(confirmsDeparture137(road,3),true);
  assert.equal(confirmsDeparture137({...road,revision:3},3),false);
  assert.equal(confirmsDeparture137({...cabin,revision:4},3),false);
});
test('fast authoritative POST does not start a GET',async()=>{
  let reads=0;
  assert.equal(await confirmedDeparture137(Promise.resolve(road),async()=>{reads++;return road;},3,()=>true,5),road);
  await latency(15);
  assert.equal(reads,0);
});
test('a later committed edge restores a road while the original response is unavailable',async()=>{
  let reads=0;
  assert.equal(await confirmedDeparture137(waiting(),async()=>{reads++;return road;},3,()=>true,1),road);
  assert.equal(reads,1);
});
test('stale and cabin-only reads never authorize input while the POST is pending',async()=>{
  for(const snapshot of [{...road,revision:3},{...cabin,revision:7}]){
    let release,published=false;
    const pending=confirmedDeparture137(new Promise(resolve=>release=resolve),async()=>snapshot,3,()=>true,1);
    void pending.then(()=>{published=true;});
    await latency(15);assert.equal(published,false);
    release(road);assert.equal(await pending,road);
  }
});
test('foreground guards recovery; late, rejected or aborted GET does not change the result',async()=>{
  let reads=0;
  const post=latency(15).then(()=>road);
  assert.equal(await confirmedDeparture137(post,async()=>{reads++;return road;},3,()=>false,1),road);
  assert.equal(reads,0);
  let signal;
  assert.equal(await confirmedDeparture137(latency(25).then(()=>road),s=>{signal=s;return waiting();},3,()=>true,1),road);
  assert.equal(signal.aborted,true);
  assert.equal(await confirmedDeparture137(latency(15).then(()=>road),async()=>{throw new Error('offline');},3,()=>true,1),road);
});
