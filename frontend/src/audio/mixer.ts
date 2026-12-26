import {contentAsset147} from "../art/contentAssets147.ts";
import {trims} from "./trims.ts";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136.ts";

type Channel = "music"|"ambient"|"effects"|"ui";
export type Levels = Record<Channel,number>;
const defaults:Levels={music:18,ambient:22,effects:35,ui:25};
const storageKey="shron.audio.v1";
const levels={...defaults};
try {
  const saved=JSON.parse(localStorage.getItem(storageKey)||"{}");
  if(saved?.ui===undefined && Number.isFinite(saved?.effects))levels.ui=Math.min(25,Math.max(0,saved.effects));
  for(const key of Object.keys(levels) as Channel[]){
    if(Number.isFinite(saved?.[key]))levels[key]=Math.max(0,Math.min(100,saved[key]));
  }
} catch { /* Private sessions can disable storage. */ }

type Voice={media:HTMLAudioElement;source:MediaElementAudioSourceNode;trim:GainNode;envelope:GainNode;bus:GainNode;name:string;timer?:number;generation:number;active:boolean};
let context:AudioContext|undefined;
let limiter:DynamicsCompressorNode|undefined;
const loops:Partial<Record<"music"|"ambient",Voice>>={};
const retiring=new Set<Voice>();
const effects=new Set<Voice>();
// An AudioContext can retain a MediaElementAudioSourceNode even after every
// edge is disconnected. Reuse a bounded set of element/source pairs for its
// entire lifetime (2 loops + up to 3 effects + 4 still fading voices).
const voices=new Set<Voice>();
const MAX_VOICES=9;
const last=new Map<string,number>();
let score="",bed="",listening=false;
let playSceneMusic=true;
const url=(name:string)=>contentAsset147(name==="intro225-breath"?"/assets/shron225-private/prologue/breath.mp3":"/assets/046/"+name+".mp3");
export const volume=()=>({...levels});
const audible=()=>listening&&isForeground136();

function ramp(node:GainNode,value:number,seconds=.25){
  const now=node.context.currentTime;
  node.gain.cancelScheduledValues(now);
  node.gain.setValueAtTime(node.gain.value,now);
  node.gain.linearRampToValueAtTime(value,now+seconds);
}

function voice(name:string,loop:boolean):Voice|undefined {
  const ctx=context!;
  if(!limiter){
    limiter=ctx.createDynamicsCompressor();
    limiter.threshold.value=-8;
    limiter.ratio.value=14;
    limiter.knee.value=5;
    limiter.attack.value=.003;
    limiter.release.value=.18;
    limiter.connect(ctx.destination);
  }
  let v=[...voices].find(candidate=>!candidate.active);
  if(!v&&voices.size>=MAX_VOICES){
    // If rapid scene changes fill the fading allowance, finish the oldest
    // fade before allocating another source. Current loops/effects are untouched.
    const oldest=retiring.values().next().value as Voice|undefined;
    if(oldest){release(oldest);v=oldest;}
    else return; // strict allocation bound; never interrupt gameplay
  }
  if(!v){
    const media=new Audio();
    media.preload="none";
    const source=ctx.createMediaElementSource(media);
    v={media,source,trim:ctx.createGain(),envelope:ctx.createGain(),bus:ctx.createGain(),name,active:false,generation:0};
    voices.add(v);
  }
  const {media,source,trim,envelope,bus}=v;
  const generation=++v.generation;
  v.active=true;
  v.name=name;
  media.loop=loop;
  // A reused voice cannot inherit the previous fade or channel volume.
  for(const node of [trim,envelope,bus])node.gain.cancelScheduledValues(ctx.currentTime);
  trim.gain.value=trims[name]??1;
  envelope.gain.value=0;
  bus.gain.value=0;
  source.connect(trim).connect(envelope).connect(bus).connect(limiter);
  // Smooth abrupt waveform boundaries separately from channel volume and scene fades.
  const shape=()=>{
    if(!v.active||v.generation!==generation)return;
    if(!audible()){media.pause();return;}
    if(!Number.isFinite(media.duration)||media.paused)return;
    const now=ctx.currentTime, remaining=media.duration-media.currentTime;
    const fade=loop ? .12 : .012;
    if(remaining<=0)return;
    const g=envelope.gain;
    g.cancelScheduledValues(now);
    g.setValueAtTime(0,now);
    g.linearRampToValueAtTime(1,now+Math.min(remaining/3,fade));
    g.setValueAtTime(1,now+Math.max(remaining*2/3,remaining-fade));
    g.linearRampToValueAtTime(0,now+remaining);
  };
  media.onplaying=shape;
  media.onseeked=shape;
  media.src=url(name);
  return v;
}

function release(v:Voice){
  if(!v.active)return;
  v.active=false;
  v.generation++;
  window.clearTimeout(v.timer);
  v.timer=undefined;
  v.media.onplaying=null;
  v.media.onseeked=null;
  v.media.onended=null;
  v.media.onerror=null;
  v.media.pause();
  v.media.removeAttribute("src");
  v.media.load();
  // Disconnect the complete per-voice graph, not only its final bus.
  // Chromium otherwise retains the detached HTMLAudioElement via the
  // MediaElementAudioSourceNode long after its src has been cleared.
  v.source.disconnect();
  v.trim.disconnect();
  v.envelope.disconnect();
  v.bus.disconnect();
  retiring.delete(v);
  effects.delete(v);
}

function play(v:Voice,onFailure:()=>void=()=>{}){
  if(!audible())return;
  const generation=v.generation;
  const current=()=>v.active&&v.generation===generation&&(Object.values(loops).includes(v)||effects.has(v)||retiring.has(v));
  void v.media.play().then(()=>{
    // A pending play from a previous scene (or mount) must not resurrect it.
    // A quick hide/show may have validly restarted this very same loop.
    if(v.generation!==generation){
      // A stale promise from a previous use must not pause a new active voice.
      if(!v.active||!audible())v.media.pause();
      return;
    }
    if(!audible()||!current())v.media.pause();
  }).catch(()=>{if(current())onFailure()});
}

function sync(channel:"music"|"ambient",name:string){
  if(!context||!audible())return;
  let v=loops[channel];
  if(v && (v.name!==name||!levels[channel])){
    if(channel==="music"){
      // At most one score stream: fade the old track out fully before
      // allocating the next source. The callback reads the latest desired
      // scene, never the outdated request which started this transition.
      if(v.timer===undefined){
        const old=v,generation=old.generation;
        ramp(old.bus,0,.32);
        old.timer=window.setTimeout(()=>{
          if(loops.music!==old||old.generation!==generation)return;
          delete loops.music;release(old);refresh();
        },350);
      }
      return;
    }
    delete loops[channel];
    const old=v;
    retiring.add(old);
    ramp(old.bus,0,.35);
    const generation=old.generation;
    old.timer=window.setTimeout(()=>{if(old.generation===generation&&retiring.has(old))release(old)},400);
    v=undefined;
  }
  if(channel==="music"&&v?.timer!==undefined){
    // Scene bounced back before the score ended: preserve playback position.
    window.clearTimeout(v.timer);v.timer=undefined;
  }
  if(!levels[channel]||!name)return;
  if(!v){
    v=voice(name,true);
    if(!v)return;
    loops[channel]=v;
  }
  if(v.media.paused)play(v);
  ramp(v.bus,levels[channel]/100,.55);
}

function refresh(){
  if(playSceneMusic||!levels.music)sync("music",score);
  sync("ambient",bed);
}

export function scene(music:string,ambience:string,options?:{deferMusic?:boolean}){
  playSceneMusic=!options?.deferMusic;
  score=music;
  bed=ambience;
  refresh();
}

export function adjust(channel:Channel,value:number){
  if(!Number.isFinite(value))return;
  levels[channel]=Math.max(0,Math.min(100,value));
  try{localStorage.setItem(storageKey,JSON.stringify(levels))}catch{}
  for(const v of effects)if(effectChannel(v.name)===channel)ramp(v.bus,levels[channel]/100,.04);
  refresh();
}

function effectChannel(name:string){return /^ui[-_]/.test(name)?"ui":"effects"}
export function cue(name:string){
  const level=levels[effectChannel(name)];
  if(!context||!audible()||!level||effects.size>=3)return;
  const now=performance.now();
  if(now-(last.get(name)??-1000)<160)return;
  last.set(name,now);
  const v=voice(name,false);
  if(!v)return;
  effects.add(v);
  v.bus.gain.value=level/100;
  const generation=v.generation;
  const end=()=>{if(v.generation===generation&&effects.has(v))release(v)};
  v.media.onended=end;
  v.media.onerror=end;
  v.timer=window.setTimeout(end,12000);
  play(v,end);
}

export function listen(){
  if(listening)return ()=>{};
  listening=true;
  let live=true;
  function wake(){
    if(!live||!audible())return;
    try {
      const current=context??=new AudioContext();
      if(current.state!=="running")void current.resume().then(()=>{
        if(live&&context===current&&!audible()&&current.state==="running")pause();
      }).catch(()=>{});
      refresh();
    }catch{ /* Audio failure must not block input. */ }
  }
  function pause(){
    for(const v of Object.values(loops))v.media.pause();
    for(const v of [...effects,...retiring])release(v);
    const current=context;
    if(current)void current.suspend().then(()=>{
      if(live&&context===current&&audible()&&current.state!=="running")wake();
    }).catch(()=>{});
  }
  function visibility(){
    if(!isForeground136()){pause();return}
    if(context)wake();
  }
  function click(e:MouseEvent){
    if(e.target instanceof Element && e.target.closest("button:not(:disabled)"))cue("ui-click");
  }
  document.addEventListener("pointerdown",wake,true);
  document.addEventListener("keydown",wake,true);
  document.addEventListener("click",click,true);
  const unsubscribe=subscribeForeground136(visibility);
  return ()=>{
    if(!live)return;
    live=false;
    listening=false;
    document.removeEventListener("pointerdown",wake,true);
    document.removeEventListener("keydown",wake,true);
    document.removeEventListener("click",click,true);
    unsubscribe();
    for(const v of [...effects,...retiring])release(v);
    for(const v of Object.values(loops))release(v);
    delete loops.music;
    delete loops.ambient;
    voices.clear();
    void context?.close().catch(()=>{});
    limiter=undefined;
    context=undefined;
    last.clear();
  }
}
