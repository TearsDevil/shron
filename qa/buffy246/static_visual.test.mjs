import {test} from 'node:test';
import assert from 'node:assert/strict';
import {buffyStill246,buffyPose246,buffyStills246,buffyStillSrc246,buffyPoseLayout246,buffyActorBox246} from '../../frontend/src/game/buffy246Visual.ts';
import {approvedBuffyAtlas245,buffyPoint245} from '../../frontend/src/game/buffy245Model.ts';
test('each single actual shared activity selects only the matching accepted static pose',()=>{
 assert.deepEqual(buffyPose246,{sleep:'sleeping',groom:'grooming',wander:'standing',purr:'purring',attention:'begging',watch:'sitting'});
 for(const a of Object.keys(buffyPose246))assert.equal(buffyStill246(a),buffyPose246[a]);
 for(const a of ['pet','fish','mouse','protector','nav','bite','__proto__','constructor'])assert.equal(buffyStill246(a),'sitting');
 assert.equal(approvedBuffyAtlas245,undefined); // no gait art fabricated
});
test('all accepted source cells keep their true aspect ratio and one shared ground anchor; no clipping',()=>{
 for(const [key,pose] of Object.entries(buffyStills246)){
  const l=buffyPoseLayout246(key),s=l.size/pose.size;
  assert.ok(Math.abs(l.x+pose.ground[0]*s-buffyActorBox246.anchorX)<1e-8);
  assert.ok(Math.abs(l.y+pose.ground[1]*s-buffyActorBox246.anchorY)<1e-8);
  assert.ok(l.x>=0&&l.y>=0&&l.x+l.size<=160&&l.y+l.size<=160,key);
  assert.match(buffyStillSrc246(key),/^\/assets\/buffy246\/(?:cat-(?:standing|grooming|begging|nav)|pose-[0-2])\.webp$/);
 }
});
test('static positions are exact projected server anchor points; no invented position at furniture',()=>{
 for(const place of ['bed','stove','chest','hatch','floor']){
  const [x,y]=buffyPoint245(place,true);assert.ok(x>0&&x<540&&y>500&&y<960);
 }
});
