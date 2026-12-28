import {test} from 'node:test';
import assert from 'node:assert/strict';
import {approvedBuffyAtlas245,buffyAtlasReady245,buffyDirections245,buffyDirection245,buffyTravel245,buffyPoints245,buffyPoint245,buffyRestFrames245,catCell245} from '../../frontend/src/game/buffy245Model.ts';
const atlas={src:'/assets/buffy246/sprite.webp',sha256:'f'.repeat(64),stride:Object.fromEntries(buffyDirections245.map(d=>[d,32]))};
test('closed artwork gate does not pretend a narrative painting is an anatomical sprite',()=>{
 assert.equal(approvedBuffyAtlas245,undefined);assert.equal(buffyAtlasReady245(approvedBuffyAtlas245),false);
 assert.equal(buffyAtlasReady245({...atlas,sha256:'unverified'}),false);assert.equal(buffyAtlasReady245({...atlas,src:'/assets/buffy245/buffy-0.webp'}),false);
 assert.equal(buffyAtlasReady245({...atlas,stride:{E:40}}),false);assert.equal(buffyAtlasReady245(atlas),true);
 assert.equal(catCell245.width*catCell245.cols,1024);assert.equal(catCell245.height*catCell245.rows,960);
 assert.deepEqual(Object.values(buffyRestFrames245).flat(),Array.from({length:14},(_,i)=>64+i));
});
test('all eight screen directions have distinct measured walking frames, no sideways texture flip',()=>{
 const dirs=[[1,0],[1,1],[0,1],[-1,1],[-1,0],[-1,-1],[0,-1],[1,-1]];
 dirs.forEach(([dx,dy],i)=>{const a=[300,700],b=[300+50*dx,700+50*dy];assert.equal(buffyDirection245(dx,dy),buffyDirections245[i]);
 for(let t=0;t<.7;t+=.1){const move=buffyTravel245(a,b,t,atlas);assert.ok(move.frame>=i*8&&move.frame<i*8+8);assert.ok(move.moving);assert.ok((move.point[0]-a[0])*dx>=0);assert.ok((move.point[1]-a[1])*dy>=0);}
 assert.equal(buffyTravel245(a,b,100,atlas).moving,false);assert.deepEqual(buffyTravel245(a,b,100,atlas).point,b);
 });
});
test('all actual furniture paths and projections converge at exact foot points with no post-arrival walking',()=>{
 for(const a of Object.keys(buffyPoints245))for(const b of Object.keys(buffyPoints245))for(const staged of [false,true]){
  const from=buffyPoint245(a,staged),to=buffyPoint245(b,staged),first=buffyTravel245(from,to,0,atlas),last=buffyTravel245(from,to,20,atlas);
  assert.deepEqual(first.point,from);assert.deepEqual(last.point,to);assert.equal(last.moving,false);
  assert.ok(last.point[0]>0&&last.point[0]<540&&last.point[1]>0&&last.point[1]<960);
 }
});
test('measured atlas stride follows rendered screen pixels and every octile segment has exact octant alignment',async()=>{
 const {buffyRoute245,buffyScale245}=await import('../../frontend/src/game/buffy245Model.ts');
 const actual={...atlas,stride:{E:38.4,SE:19.06803967339856,S:14.4,SW:19.06803967339856,W:38.4,NW:19.06803967339856,N:14.4,NE:19.06803967339855}};
 for(const staged of [false,true])for(const a of Object.keys(buffyPoints245))for(const b of Object.keys(buffyPoints245))for(let v=60;v<=170;v+=2){
  let from=buffyPoint245(a,staged);const target=buffyPoint245(b,staged),ratio=[.72,.72*v/100];
  for(const end of buffyRoute245(from,target,ratio)){
   const dx=Math.abs((end[0]-from[0])*ratio[0]),dy=Math.abs((end[1]-from[1])*ratio[1]);assert.ok(dx<1e-8||dy<1e-8||Math.abs(dx-dy)<1e-8);
   const elapsed=.02,m=buffyTravel245(from,end,elapsed,actual,ratio,72);
   if(m.moving){const measured=Math.hypot((m.point[0]-from[0])*ratio[0],(m.point[1]-from[1])*ratio[1]);const expected=actual.stride[m.direction]*72/128*buffyScale245((from[1]+end[1])/2)*1.35*elapsed;assert.ok(Math.abs(measured-expected)<1e-8);}
   from=end;
  }
  assert.deepEqual(from,target);
 }
});
