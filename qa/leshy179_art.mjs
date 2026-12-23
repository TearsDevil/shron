import {leshyArt179, normalizeLeshy179,leshyClips179,leshyBeat179,leshyCue179,leshyPoseTime179,leshyExtent179,leshyScale179,leshyReply179,freshLeshyRound179,staticLeshyClip179} from '../frontend/src/combat061/leshy179.ts';
import assert from 'node:assert/strict';
import test from 'node:test';
// Artificial manifest geometry is deliberately confined to this table test.
// It must never be published as a game asset or accepted as artistic QA.
const clips=Object.fromEntries(leshyClips179.map(k=>[k,{duration:1, impact:['attack','heavy_attack','root_grab'].includes(k)?.5:null,frames:[[0,0,0,0,64,100,0,0],[.5,0,0,0,64,100,0,0],[1,0,0,0,64,100,0,0]]}]));
const m={version:1,profile:'leshy_bonebreaker',sourceCount:20,complete:true,pages:[{src:'foe-0.webp',width:100,height:100,sha256:'a'.repeat(64)}],ground:[20,100],clips};
test('candidate has no enabled graphics by default',()=>assert.equal(leshyArt179,false));
test('canonical future manifest validates',()=>assert.ok(normalizeLeshy179(m)));
test('substitute foe rejected',()=>assert.equal(normalizeLeshy179({...m,profile:'gatekeeper'}),null));
test('incomplete source pack rejected',()=>assert.equal(normalizeLeshy179({...m,sourceCount:19}),null));
test('non-local pages rejected',()=>assert.equal(normalizeLeshy179({...m,pages:[{...m.pages[0],src:'../enemy.webp'}]}),null));
test('impact must be exact authored frame',()=>assert.equal(normalizeLeshy179({...m,clips:{...clips,attack:{...clips.attack,impact:.25}}}),null));
test('atlas cell cannot exceed page bounds',()=>{const bad=structuredClone(m);bad.clips.idle.frames[0][2]=50;assert.equal(normalizeLeshy179(bad),null)});
test('all ten clips required',()=>{const bad=structuredClone(m);delete bad.clips.root_grab;assert.equal(normalizeLeshy179(bad),null)});
const prev={enemy:{id:'leshy_bonebreaker',hp:30,phase:{number:1},intent:{id:'leshy_root_grab'}},player:{hp:30}},next={enemy:{...prev.enemy,hp:30},player:{hp:30,rooted:true}};
test('non-confirmed and retreat updates never replay animation',()=>{assert.equal(leshyCue179(prev,next,2,false,0),undefined);assert.equal(leshyCue179(prev,next,2,true,0,'retreat'),undefined)});
test('confirmed root uses canonical clip',()=>{const cue=leshyCue179(prev,next,2,true,0);assert.equal(leshyBeat179(cue,100,'leshy_stomp',false,k=>clips[k]).clip,'root_grab')});
test('light mode shows static authored key, final fall stays visible',()=>{assert.equal(leshyPoseTime179('idle',1,250,true),0);assert.equal(leshyPoseTime179('fall',1,250,true),1)});
test('native atlas geometry never applies the historical .8 scale',()=>{
 const ext=leshyExtent179(m);
 const scale=leshyScale179(ext,485,312,312,512,76);
 assert.equal(scale,4.85); // 100px idle height in the authored plane
 for(const clip of Object.values(clips))for(const r of clip.frames){
  assert.ok(320+(r[6]-m.ground[0])*scale>=0);
  assert.ok(320+(r[6]+r[4]-m.ground[0])*scale<=640);
  assert.ok(520+(r[7]-m.ground[1])*scale>=0);
 }
});
test('heavy wind-up, actual hit and phase transition follow acknowledged contact',()=>{
 assert.equal(leshyReply179('leshy_cleave'),'heavy_attack');
 const old={...prev,enemy:{...prev.enemy,intent:{id:'leshy_cleave'}}};
 const after={...next,enemy:{...next.enemy,hp:20,phase:{number:2}},player:{hp:20}};
 const cue=leshyCue179(old,after,5,true,0,undefined,'heavy');
 const pose=t=>leshyBeat179(cue,t,'leshy_stomp',false,k=>clips[k]).clip;
 assert.equal(pose(100),'telegraph');
 assert.equal(pose(450),'hurt');
 assert.equal(pose(630),'heavy_attack');
 assert.equal(pose(1000),'phase_transition');
 assert.equal(pose(1600),'telegraph');
});
test('reload, stale websocket state and hidden turn do not replay',()=>{
 const a={id:'shared',round:7,status:'active'};
 const b={...a,round:8};
 assert.ok(freshLeshyRound179(a,b));
 assert.ok(!freshLeshyRound179(a,b,false));
 assert.ok(!freshLeshyRound179(b,b));
 assert.ok(!freshLeshyRound179(a,{...b,round:9}));
 assert.ok(!freshLeshyRound179(a,{...b,status:'expired'}));
 assert.ok(!freshLeshyRound179(a,{...b,id:'another'}));
 assert.ok(!freshLeshyRound179({...a,status:'invited'},b));
});
test('victory fall begins only on confirmed hero contact; old terminal is final pose',()=>{
 const c=leshyCue179(prev,undefined,5,true,0,'victory','attack');
 assert.equal(leshyBeat179(c,100,'rest',true,k=>clips[k]).clip,'telegraph');
 assert.equal(leshyBeat179(c,200,'rest',true,k=>clips[k]).clip,'fall');
 const pose=leshyBeat179(undefined,0,'rest',true,k=>clips[k]);
 assert.equal(leshyPoseTime179(pose.clip,1,pose.age,false),1);
});

test('reduced mode draws only present authored stance, held roots and final fall',()=>{
 assert.equal(staticLeshyClip179('leshy_root_crush',false),'root_grab');
 assert.equal(staticLeshyClip179('leshy_stomp',false),'telegraph');
 assert.equal(staticLeshyClip179('rest',false),'idle');
 assert.equal(staticLeshyClip179('leshy_stomp',true),'fall');
});

// Real assets are checked in 179B only, never silently replaced by the synthetic fixture.
test('179B approved runtime pages match the manifest',async()=>{
 const fs=await import('node:fs/promises'),{createHash}=await import('node:crypto');
 const dir=new URL('../frontend/public/assets/live179/',import.meta.url);
 let raw;
 try{raw=JSON.parse(await fs.readFile(new URL('foe.json',dir),'utf8'));}
 catch(e){if(process.env.SHRON_REQUIRE_LESHY_ART==='1')throw e;assert.equal(e.code,'ENOENT');return;}
 const actual=normalizeLeshy179(raw);assert.ok(actual);
 assert.equal(actual.sourceCount,26);assert.equal(actual.pages.length,3);
 assert.deepEqual((await fs.readdir(dir)).sort(),['foe-0.webp','foe-1.webp','foe-2.webp','foe.json']);
 for(const page of actual.pages){
  const bytes=await fs.readFile(new URL(page.src,dir));
  assert.equal(bytes.subarray(0,4).toString(),'RIFF');assert.equal(bytes.subarray(8,12).toString(),'WEBP');
  assert.equal(createHash('sha256').update(bytes).digest('hex'),page.sha256);
 }
});
