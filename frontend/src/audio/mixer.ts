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

type Voice={media:HTMLAudioElement;bus:GainNode;name:string;timer?:number};
let context:AudioContext|undefined;
let limiter:DynamicsCompressorNode|undefined;
const loops:Partial<Record<"music"|"ambient",Voice>>={};
const retiring=new Set<Voice>();
const effects=new Set<Voice>();
const last=new Map<string,number>();
let score="",bed="",listening=false;
let playSceneMusic=true;
const url=(name:string)=>contentAsset147("/assets/046/"+name+".mp3");
export const volume=()=>({...levels});
const audible=()=>listening&&isForeground136();

function ramp(node:GainNode,value:number,seconds=.25){
  const now=node.context.currentTime;
  node.gain.cancelScheduledValues(now);
  node.gain.setValueAtTime(node.gain.value,now);
  node.gain.linearRampToValueAtTime(value,now+seconds);
}

function voice(name:string,loop:boolean):Voice {
  const media=new Audio();
  media.loop=loop;
  media.preload="none";
  const bus=context!.createGain();
  bus.gain.value=0;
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
  const trim=ctx.createGain();
  trim.gain.value=trims[name]??1;
  const envelope=ctx.createGain();
  envelope.gain.value=0;
  ctx.createMediaElementSource(media).connect(trim).connect(envelope).connect(bus).connect(limiter);
  // Smooth abrupt waveform boundaries separately from channel volume and scene fades.
  const shape=()=>{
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
  return {name,bus,media};
}

function release(v:Voice){
  window.clearTimeout(v.timer);
  v.media.onplaying=null;
  v.media.onseeked=null;
  v.media.onended=null;
  v.media.onerror=null;
  v.media.pause();
  v.media.removeAttribute("src");
  v.media.load();
  v.bus.disconnect();
  retiring.delete(v);
  effects.delete(v);
}

function play(v:Voice,onFailure:()=>void=()=>{}){
  if(!audible())return;
  const current=()=>Object.values(loops).includes(v)||effects.has(v)||retiring.has(v);
  void v.media.play().then(()=>{
    // A pending play from a previous scene (or mount) must not resurrect it.
    // A quick hide/show may have validly restarted this very same loop.
    if(!audible()||!current())v.media.pause();
  }).catch(()=>{if(current())onFailure()});
}

function sync(channel:"music"|"ambient",name:string){
  if(!context||!audible())return;
  let v=loops[channel];
  if(v && (v.name!==name||!levels[channel])){
    delete loops[channel];
    const old=v;
    retiring.add(old);
    ramp(old.bus,0,.35);
    old.timer=window.setTimeout(()=>{if(retiring.has(old))release(old)},400);
    v=undefined;
  }
  if(!levels[channel]||!name)return;
  if(!v){
    v=voice(name,true);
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
  effects.add(v);
  v.bus.gain.value=level/100;
  const end=()=>{if(effects.has(v))release(v)};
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
    void context?.close().catch(()=>{});
    limiter=undefined;
    context=undefined;
    last.clear();
  }
}
