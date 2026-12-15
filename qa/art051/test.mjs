import assert from 'node:assert/strict';
import {isolate,cells} from './key.mjs';

for(const mode of ['green','white']){
  const raw=new Uint8Array(100*80*4);
  for(let i=0;i<8000;i++){
    const x=i%20,y=Math.floor(i/100)%20;
    const inner=x>3&&x<16&&y>3&&y<16;
    const detail=x===10&&y===10?[255,255,255,255]:x===9&&y===10?[0,255,0,255]:[80,55,33,255];
    raw.set(inner?detail:mode==='green'?[0,255,0,255]:[255,255,255,255],i*4);
  }
  const before=raw.slice();
  const output=isolate(raw,100,80,mode);
  assert.deepEqual(raw,before);
  assert.equal(output[3],0);
  assert.equal(output[4039],255);
  assert.equal(output[4043],255);
  assert.equal(cells(output,100,80,5,4).length,20);
  assert.throws(()=>cells(raw,100,80,5,4));
}
