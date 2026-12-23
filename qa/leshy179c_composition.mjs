import {readFile} from 'node:fs/promises';
import assert from 'node:assert/strict';
import test from 'node:test';
import {normalizeLeshy179,leshyExtent179} from '../frontend/src/combat061/leshy179.ts';
import {leshyComposition179,LESHY_HEIGHT_RATIO179,LESHY_REFERENCE_EXTENT179} from '../frontend/src/combat061/leshyComposition179.ts';

const art=normalizeLeshy179(JSON.parse(await readFile(new URL('../frontend/public/assets/live179/foe.json',import.meta.url),'utf8')));
assert.ok(art);
const extent=leshyExtent179(art);
test('reference extent equals the actual accepted Leshy V3',()=>assert.deepEqual(extent,LESHY_REFERENCE_EXTENT179));
test('one foot plane and all authored frames fit bounded HUD gaps',()=>{
 assert.equal(leshyComposition179(320,0).bossScale,0);
 for(const [width,height] of [[320,120],[375,260],[390,290],[402,315],[430,335]])for(const duo of [false,true]){
  const p=leshyComposition179(width,height,extent,duo);
  assert.ok(p.bossHeight>0&&p.heroHeight>0&&p.floor<=height);
  assert.ok(LESHY_HEIGHT_RATIO179>=1.3&&LESHY_HEIGHT_RATIO179<=1.55);
  assert.ok(Math.abs(p.bossHeight/p.heroHeight-LESHY_HEIGHT_RATIO179)<.001);
  for(const {frames} of Object.values(art.clips))for(const f of frames){
   const [,,,,w,h,dx,dy]=f;
   const x=p.bossX+(dx-art.ground[0])*p.bossScale,y=p.floor+(dy-art.ground[1])*p.bossScale;
   assert.ok(x>=0&&x+w*p.bossScale<=width+.001,`X overflow ${width} ${height}`);
   assert.ok(y>=0&&y+h*p.bossScale<=height+.001,`Y overflow ${width} ${height}`);
  }
 }
});
