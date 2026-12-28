import assert from "node:assert/strict";
import test from "node:test";

class MockDocument extends EventTarget {
  hidden=false;
  videos=[];
  querySelectorAll(){return this.videos;}
}
class Video {
  paused=false; ended=false; isConnected=true; currentSrc="/test.mp4";
  getAttribute(){return null;}
  pause(){this.paused=true;}
  async play(){this.paused=false;}
}
const handlers=new Map();
const telegram={
  isActive:true,
  onEvent(k,fn){assert.ok(!handlers.has(k));handlers.set(k,fn);},
  offEvent(k,fn){assert.equal(handlers.get(k),fn);handlers.delete(k);},
};
globalThis.document=new MockDocument();
globalThis.window=Object.assign(new EventTarget(),{Telegram:{WebApp:telegram},setTimeout,clearTimeout});
globalThis.HTMLVideoElement=Video;
const {isForeground136,subscribeForeground136}=await import("../frontend/src/lifecycle/foreground136.ts");
function visibility(hidden){
  document.hidden=hidden;
  document.dispatchEvent(new Event("visibilitychange"));
}
function telegramActive(active){
  telegram.isActive=active;
  handlers.get(active?"activated":"deactivated")?.();
}

test("Telegram, browser visibility and pagehide are independent reasons to pause",()=>{
  const transitions=[];
  const video=new Video(),alreadyPaused=new Video();alreadyPaused.pause();
  document.videos=[video,alreadyPaused];
  const off=subscribeForeground136(()=>transitions.push(isForeground136()));
  const second=subscribeForeground136(()=>{});
  assert.equal(handlers.size,2);
  telegramActive(false);
  assert.equal(video.paused,true);
  visibility(true);
  visibility(false);
  assert.equal(isForeground136(),false);
  window.dispatchEvent(new Event("pagehide"));
  telegramActive(true);
  assert.equal(isForeground136(),false);
  window.dispatchEvent(new Event("pageshow"));
  assert.equal(isForeground136(),true);
  assert.equal(video.paused,false);
  assert.equal(alreadyPaused.paused,true);
  assert.deepEqual(transitions,[false,true]);
  off();assert.equal(handlers.size,2);
  second();assert.equal(handlers.size,0);
  document.videos=[];
});

test("late Telegram bridge binds on load and paused navigation resumes no detached video",()=>{
  delete window.Telegram;
  const video=new Video();
  document.videos=[video];
  const off=subscribeForeground136(()=>{});
  assert.equal(isForeground136(),true);
  window.Telegram={WebApp:telegram};
  telegram.isActive=false;
  window.dispatchEvent(new Event("load"));
  assert.equal(isForeground136(),false);
  assert.equal(video.paused,true);
  video.isConnected=false;
  telegramActive(true);
  assert.equal(video.paused,true);
  off();
  document.videos=[];
});

class Param {
  value=0;
  cancelScheduledValues(){}
  setValueAtTime(value){this.value=value;}
  linearRampToValueAtTime(value){this.value=value;}
}
class Node {
  constructor(context){this.context=context;this.context.nodes.push(this);}
  gain=new Param();
  targets=[];
  disconnectCount=0;
  connect(node){this.targets.push(node);return node;}
  disconnect(){this.targets=[];this.disconnectCount++;}
}
const contexts=[];
class Context {
  state="suspended";currentTime=0;pending=[];nodes=[];sources=[];
  constructor(){contexts.push(this);}
  change(state){
    return new Promise(resolve=>this.pending.push(()=>{
      if(this.state!=="closed")this.state=state;
      resolve();
    }));
  }
  resume(){return this.change("running");}
  suspend(){return this.change("suspended");}
  async close(){this.state="closed";}
  createGain(){return new Node(this);}
  createMediaElementSource(media){const source=new Node(this);this.sources.push({media,source});return source;}
  createDynamicsCompressor(){
    return Object.assign(new Node(this),Object.fromEntries(["threshold","ratio","knee","attack","release"].map(k=>[k,new Param()])));
  }
}
const audio=[];
class Audio {
  src="";paused=true;pending=[];
  constructor(){audio.push(this);}
  play(){
    this.paused=false;
    return new Promise(resolve=>this.pending.push(()=>{
      this.paused=false; this.onplaying?.(); resolve();
    }));
  }
  pause(){this.paused=true;}
  removeAttribute(){this.src="";}
  load(){}
}
globalThis.AudioContext=Context;
globalThis.Audio=Audio;
const flush=()=>new Promise(resolve=>setImmediate(resolve));
test("mixer drops transient effects; pending play/resume cannot revive a hidden or disposed mixer",async()=>{
  const {listen,scene,cue}=await import("../frontend/src/audio/mixer.ts");
  const dispose=listen();
  scene("score","ambient");
  document.dispatchEvent(new Event("pointerdown"));
  const [context]=contexts;
  assert.equal(audio.length,2);
  cue("effect");
  assert.equal(audio.length,3);
  telegramActive(false);
  cue("not-played");
  assert.equal(audio.length,3);
  assert.deepEqual(audio.map(v=>v.paused),[true,true,true]);
  assert.equal(audio[2].src,"");
  const voiceNodes=source=>{const [trim]=source.targets,[envelope]=trim.targets,[bus]=envelope.targets;return [source,trim,envelope,bus];};
  const loopNodes=context.sources.slice(0,2).flatMap(entry=>voiceNodes(entry.source));
  const effectSource=context.sources[2].source;
  assert.equal(effectSource.disconnectCount,1);
  assert.equal(effectSource.targets.length,0);
  // All three gain/source stages for the transient are disconnected;
  // the retained background loops remain attached for fast resume.
  const effectNodes=context.nodes.filter(node=>node.disconnectCount===1);
  assert.equal(effectNodes.length,4);
  assert.ok(effectNodes.every(node=>node.targets.length===0));
  assert.ok(loopNodes.every(node=>node.disconnectCount===0&&node.targets.length===1));
  context.pending.shift()(); // old resume resolves late, while inactive
  for(const v of audio)v.pending.shift()();
  await flush();
  assert.deepEqual(audio.map(v=>v.paused),[true,true,true]);
  telegramActive(true);
  for(const done of context.pending.splice(0))done(); // suspend can finish after reactivation
  await flush();
  for(const done of context.pending.splice(0))done();
  await flush();
  assert.equal(context.state,"running");
  assert.equal(audio.length,3,"only existing loops can resume");
  dispose();dispose();
  for(const v of audio)for(const done of v.pending.splice(0))done();
  await flush();
  assert.equal(context.state,"closed");
  assert.ok(loopNodes.every(node=>node.disconnectCount===1&&node.targets.length===0));
  assert.equal(context.sources.filter(entry=>entry.source.disconnectCount===1).length,3);
  assert.equal(handlers.size,0);
  assert.deepEqual(audio.map(v=>v.paused),[true,true,true]);
});

test("Pixi global clocks stop while Telegram is inactive even with two renderer owners",async()=>{
  const {acquirePixiLifecycle136}=await import("../frontend/src/combat061/pixiLifecycle136.ts");
  const ticker=()=>({
    autoStart:true,started:true,count:1,
    stop(){this.started=false;},
    start(){this.started=true;},
  });
  const pair={system:ticker(),shared:ticker()};
  const first=acquirePixiLifecycle136(pair),second=acquirePixiLifecycle136(pair);
  assert.equal(handlers.size,2);
  telegramActive(false);
  assert.ok(Object.values(pair).every(clock=>!clock.started&&!clock.autoStart));
  first();first();
  assert.ok(Object.values(pair).every(clock=>!clock.started&&!clock.autoStart));
  telegramActive(true);
  assert.ok(Object.values(pair).every(clock=>clock.started&&clock.autoStart));
  telegramActive(false);
  Object.values(pair).forEach(clock=>clock.count=0);
  second();
  assert.ok(Object.values(pair).every(clock=>!clock.started&&clock.autoStart));
  assert.equal(handlers.size,0);
  telegram.isActive=true;
});

test("last Pixi renderer lease released while hidden restores policy without reviving its still-pending clocks",async()=>{
  const {acquirePixiLifecycle136}=await import("../frontend/src/combat061/pixiLifecycle136.ts");
  const ticker=()=>({autoStart:true,started:true,count:1,stop(){this.started=false;},start(){this.started=true;}});
  const pair={system:ticker(),shared:ticker()};
  const release=acquirePixiLifecycle136(pair);
  telegramActive(false);
  // Decorative map canvas destruction is deferred; its listener can still
  // exist when ownership ends. The last lease must not start it in background.
  release();
  assert.ok(Object.values(pair).every(clock=>clock.autoStart&&!clock.started));
  telegram.isActive=true;
});
test("mixer reuses media/source pairs and stale play/end promises cannot affect the next voice generation",async()=>{
  const {listen,scene,cue}=await import("../frontend/src/audio/mixer.ts");
  telegram.isActive=true;
  const first=audio.length;
  const dispose=listen();
  scene("score-a","ambient-a");
  document.dispatchEvent(new Event("pointerdown"));
  const context=contexts.at(-1);
  cue("effect-a");
  const effect=audio.at(-1);
  const oldDone=effect.pending.shift();
  const oldEnded=effect.onended;
  oldEnded(); // actual release
  assert.equal(effect.src,"");
  cue("effect-b");
  assert.equal(audio.length-first,3,"the released HTMLAudioElement/source pair is reused");
  const currentSrc=effect.src;
  oldEnded(); // stale queued callback must not release the second assignment
  assert.equal(effect.src,currentSrc);
  oldDone(); // stale play resolves while this same element has a new valid assignment
  await flush();
  assert.equal(effect.paused,false);
  assert.equal(effect.src,currentSrc);
  effect.onended();
  // Rapid scene changes overlap fades; force many more allocations than cap.
  for(let i=0;i<20;i++)scene("score-"+i,"ambient-"+i);
  for(let i=0;i<30;i++){
    cue("shot-"+i);
    const transient=audio.slice(first).find(v=>v.onended&&v.src);
    assert.ok(transient); transient.onended();
  }
  assert.ok(audio.length-first<=9,"media pairs bounded despite rapid transitions");
  assert.equal(context.sources.length,audio.length-first,"one media source per element for context lifetime");
  telegramActive(false);
  assert.ok(audio.slice(first).every(v=>v.paused));
  dispose();
  for(const v of audio.slice(first))for(const done of v.pending.splice(0))done();
  await flush();
  assert.ok(audio.slice(first).every(v=>v.paused&&!v.src));
  assert.equal(context.state,"closed");
});
