import {useEffect,useRef,useState} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {awaitCombatForeground138,combatFrameBudget138,shedCombat138,useLightCombat138} from "./combatBudget138";
import {leshyArt179,leshyDir179,leshyRate179,leshyBeat179,leshyPoseTime179,normalizeLeshy179,type LeshyCue179,type LeshyManifest179} from "./leshy179";
import "./leshy179.css";
type Props={cue?:LeshyCue179;intent?:string;fallen?:boolean;onReady:(ready:boolean)=>void;onImpact?:(revision:number)=>void;postcard?:boolean};
/** Uses the same foreground/budget policy as RidgeAtlasActor134. No Pixi
 * application or persistent ticker is created, and every ImageBitmap lives only
 * in this mounted encounter. Light mode decodes just the desired static cell. */
export default function LeshyActor179({cue,intent,fallen=false,onReady,onImpact,postcard=false}:Props){
 const canvas=useRef<HTMLCanvasElement>(null),latest=useRef({cue,intent,fallen}),readyFn=useRef(onReady),impactFn=useRef(onImpact);
 latest.current={cue,intent,fallen};readyFn.current=onReady;impactFn.current=onImpact;
 const light=useLightCombat138()||postcard,[ready,setReady]=useState(false);
 const drawState=useRef<()=>void>(()=>{});
 const generation=useRef(0);
 useEffect(()=>{
  if(!leshyArt179)return;
  const raw=canvas.current,context=raw?.getContext("2d",{alpha:true});if(!raw||!context)return;
  const c=raw,ctx=context;
  const controller=new AbortController(),signal=controller.signal;
  let closed=false,id=0,idle=0,m:LeshyManifest179|undefined,last=0;
  let painted=false,loading=false,ageStart=0,activeCue:number|undefined,blockedCue=latest.current.cue?.revision;
  let serial=0,impacted:number|undefined;
  const pages=new Map<number,ImageBitmap>();
  const budget=combatFrameBudget138();
  const myGeneration=++generation.current;
  const owns=()=>!closed&&!signal.aborted&&myGeneration===generation.current;
  function show(value:boolean){
   if(!owns()||painted===value)return;
   painted=value;setReady(value);readyFn.current(value);
  }
  const stop=()=>{if(id)cancelAnimationFrame(id);id=0;window.clearTimeout(idle);idle=0;};
  let timer=window.setTimeout(()=>controller.abort(),12000);
  const close=()=>{stop();controller.abort();window.clearTimeout(timer);for(const image of pages.values())image.close();pages.clear();};
  function failed(){if(owns()){setReady(false);readyFn.current(false);}close();}
  async function loadPage(i:number){
   const existing=pages.get(i);if(existing)return existing;
   if(!m||!await awaitCombatForeground138(signal))throw Error("Unavailable");
   const def=m.pages[i];
   const r=await fetch(contentAsset147(leshyDir179+def.src),{signal});
   if(!r.ok||!r.headers.get("content-type")?.startsWith("image/webp"))throw Error("Atlas unavailable");
   const bytes=await r.arrayBuffer();
   // Verify the exact published page digest before decoding. Do not fetch it
   // twice. Browsers without SubtleCrypto must fall back to text instead.
   const digest=await crypto.subtle.digest("SHA-256",bytes);
   const hex=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,"0")).join("");
   if(hex!==def.sha256.toLowerCase())throw Error("Atlas checksum");
   const bitmap=await createImageBitmap(new Blob([bytes],{type:"image/webp"}));
   if(!owns()||bitmap.width!==def.width||bitmap.height!==def.height){bitmap.close();throw Error("Atlas bounds");}
   pages.set(i,bitmap);return bitmap;
  }
  function pose(now:number){
   const props=latest.current,fresh=props.cue?.revision!==blockedCue?props.cue:undefined;
   if(fresh?.revision!==activeCue){activeCue=fresh?.revision;ageStart=now;}
   return leshyBeat179(fresh,fresh?now-ageStart:now,props.intent,props.fallen,key=>m!.clips[key]);
  }
  function redraw(now:number){
   id=0;if(!owns()||!m||!isForeground136())return;
   if(!light&&budget.frame(now)){shedCombat138();return;}
   if(last&&now-last<32&&!light){id=requestAnimationFrame(redraw);return;}last=now;
   const beat=pose(now),clip=m.clips[beat.clip];
   let row=clip.frames[0];const t=leshyPoseTime179(beat.clip,clip.duration,beat.age,light);
   for(const f of clip.frames){if(f[0]>t+.0001)break;row=f;}
   const [,i,x,y,w,h,dx,dy]=row;
   const ticket=++serial;
   const paint=(image:ImageBitmap)=>{
    if(!owns()||serial!==ticket||!isForeground136()||!m)return;
    const visible=Math.max(...m.clips.idle.frames.map(r=>Math.max(r[4],r[5])));
    // Global ground is author-measured relative to the runtime scene offsets.
    // Keep actual anchor unchanged; size only the entire actor.
    const scale=Math.min(480/Math.max(1,visible),.96);
    ctx.clearRect(0,0,c.width,c.height);
    ctx.drawImage(image,x,y,w,h,320+(dx-m.ground[0])*scale,550+(dy-m.ground[1])*scale,w*scale,h*scale);
    c.dataset.leshyClip=beat.clip;show(true);
    const confirmed=latest.current.cue;
    if(!light&&confirmed&&activeCue===confirmed.revision&&impacted!==activeCue&&clip.impact!=null&&beat.age>=clip.impact*1000/leshyRate179){impacted=activeCue;impactFn.current?.(confirmed.revision);}
   };
   const image=pages.get(i);
   if(image)paint(image);
   else if(light&&!loading){
    loading=true;
    void loadPage(i).then(paint).catch(failed).finally(()=>{loading=false;if(serial!==ticket)wake();});
   }
   if(!light){
    // Full idle cycles at 12 FPS; short authoritative cues at up to 30 FPS.
    if(["idle","telegraph","guard"].includes(beat.clip))idle=window.setTimeout(()=>{idle=0;id=requestAnimationFrame(redraw);},69);
    else id=requestAnimationFrame(redraw);
   }
  }
  function wake(){
   if(!owns()||!m||!isForeground136())return;
   if(light){redraw(performance.now());return;}
   if(!id&&!idle)id=requestAnimationFrame(redraw);
  }
  function foreground(){
   if(!isForeground136()){stop();budget.pause();blockedCue=latest.current.cue?.revision;serial++;}
   else wake();
  }
  drawState.current=()=>{if(light)wake();};
  const dispose=subscribeForeground136(foreground);
  void (async()=>{
   if(!await awaitCombatForeground138(signal))return;
   const r=await fetch(contentAsset147(leshyDir179+"foe.json"),{signal});
   if(!r.ok||!r.headers.get("content-type")?.includes("json"))throw Error("Manifest unavailable");
   const accepted=normalizeLeshy179(await r.json());if(!accepted)throw Error("Manifest rejected");
   m=accepted;
   if(!light)for(let i=0;i<accepted.pages.length;i++)await loadPage(i);
   if(!owns())return;
   window.clearTimeout(timer);timer=0;wake();
  })().catch(failed);
  signal.addEventListener("abort",()=>{if(!closed){stop();setReady(false);readyFn.current(false);}}, {once:true});
  return()=>{closed=true;drawState.current=()=>{};dispose();close();setReady(false);readyFn.current(false);};
 },[light]);
 useEffect(()=>drawState.current(),[intent,fallen,cue?.revision]);
 return <canvas ref={canvas} hidden={!ready} width={640} height={600} data-leshy179-atlas={ready?"ready":undefined} className="leshy179-actor" aria-hidden="true"/>;
}
