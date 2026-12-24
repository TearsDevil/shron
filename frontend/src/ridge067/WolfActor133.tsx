import {awaitCombatForeground138,combatFrameBudget138,lightCombat138,shedCombat138,useLightCombat138} from "../combat061/combatBudget138";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {useEffect,useRef,useState,type ReactNode} from "react";
import {acceptRidgeAtlas134,wolfCanvas133,ridgeAtlasPose134,type RidgeAtlas134,type RidgeLiveProfile134,type WolfCue133} from "./wolf133";
import "./wolf133.css";

const profiles={
 slope_wolf:{path:"/assets/live133/",enabled:import.meta.env?.VITE_SHRON_WOLF133==="1",
  sprite:"wolf",ready:"pounce",dimension:4,target:449},
 boundary_guard:{path:"/assets/live134/",enabled:import.meta.env?.VITE_SHRON_BORDER134==="1",
  sprite:"foe",ready:"brace",dimension:5,target:445},
} as const;
const {width:W,height:H,groundX:GX,groundY:GY}=wolfCanvas133;
const painters:Record<RidgeLiveProfile134,number>={slope_wolf:0,boundary_guard:0};
export const ridgeAtlasReady134=(profile:RidgeLiveProfile134)=>painters[profile]>0;
export const wolfReady133=()=>ridgeAtlasReady134("slope_wolf");
type Network=EventTarget&{saveData?:boolean;effectiveType?:string};

async function loadPage133(path:string,src:string,signal:AbortSignal){
 const r=await fetch(path+src,{signal});
 if(!r.ok||!r.headers.get("content-type")?.startsWith("image/webp"))throw Error("Ridge atlas unavailable");
 const bitmap=await createImageBitmap(await r.blob());
 if(signal.aborted||bitmap.width>3072||bitmap.height>3072){bitmap.close();throw Error("Ridge atlas size");}
 return bitmap;
}

type ActorProps={
 fallback:ReactNode;cue?:WolfCue133;intent?:string;fallen?:boolean;
};
export function WolfActor133(props:ActorProps){
 return <RidgeAtlasActor134 profile="slope_wolf" {...props}/>;
}
export function RidgeAtlasActor134({profile,fallback,cue,intent,fallen=false}:ActorProps&{profile:RidgeLiveProfile134}){
 const config=profiles[profile];
 const lightweight=useLightCombat138();
 const ref=useRef<HTMLCanvasElement>(null), props=useRef({cue,intent,fallen});
 props.current={cue,intent,fallen};
 const [painted,show]=useState(false);
 const [policy,setPolicy]=useState(false);
 useEffect(()=>{
  if(!config.enabled)return;
  const media=matchMedia("(prefers-reduced-motion: reduce)");
  const net=(navigator as Navigator&{connection?:Network}).connection;
  const check=()=>setPolicy(!media.matches&&!net?.saveData&&!["2g","slow-2g"].includes(net?.effectiveType??""));
  check();media.addEventListener("change",check);net?.addEventListener?.("change",check);
  return()=>{media.removeEventListener("change",check);net?.removeEventListener?.("change",check)};
 },[config]);
 useEffect(()=>{
  if(!policy||lightweight)return;
  const canvas=ref.current, ctx=canvas?.getContext("2d",{alpha:true});
  if(!canvas||!ctx)return;
  const controller=new AbortController(), {signal}=controller;
  let timeout=0;
  let closed=false;
  let frame=0,started=false,ready=false,blockedCue:number|undefined,last=0;
  let previous:unknown, entry:WolfCue133|undefined;
  let firstTurn:{revision:number;at:number}|undefined;
  let wasHidden=!isForeground136();
  let idleTimer:number|undefined;
  const pages:ImageBitmap[]=[];
  let atlas:RidgeAtlas134;
  const budget=combatFrameBudget138();
  const dispose=()=>{
   if(frame)cancelAnimationFrame(frame);
   window.clearTimeout(idleTimer);idleTimer=undefined;
   frame=0;
   if(ready){ready=false;painters[profile]--;}
   if(!signal.aborted)controller.abort();
   for(const p of pages)p?.close();
   pages.length=0;
   delete canvas.dataset.wolfClip;delete canvas.dataset.guardClip;
  };
  canvas.dataset.atlasState="loading";
  const failed=(reason="load")=>{canvas.dataset.atlasState="fallback-"+reason;dispose();if(!closed)show(false);};
  timeout=window.setTimeout(()=>failed("timeout"),profile==="boundary_guard"?12000:7000);
  const paint=(now:number)=>{
   frame=0;
   if(signal.aborted||!isForeground136()||!started||lightCombat138())return;
   if(budget.frame(now)){shedCombat138();return;}
   try{
    let slow=false;
    if(!last||now-last>=30){
     last=now;
     const c=props.current, cue=c.cue?.revision!==blockedCue&&(!c.cue?.startAfter||now>=c.cue.at)?c.cue:undefined;
     if(profile==="boundary_guard"&&cue&&cue.revision!==firstTurn?.revision&&ready&&now-cue.at<2800){
      // A fresh confirmed cue begins on the first frame actually displayed.
      // Do not catch up through an entire short strike after a busy frame.
      firstTurn={revision:cue.revision,at:now};
     }
     const cueAt=cue?.revision===entry?.revision?entry?.at:cue?.revision===firstTurn?.revision?firstTurn?.at:cue?.at;
     const [clip,t]=ridgeAtlasPose134(atlas,cue,cue&&cueAt!==undefined?now-cueAt:now,c.intent===config.ready,c.fallen);
     slow=clip==="idle"||props.current.fallen&&clip==="fall"&&now-(cueAt??0)>1500;
     const list=atlas.clips[clip].frames;
     let row=list[0];
     for(const f of list){if(f[0]>t+.0001)break;row=f;}
     if(row!==previous){
      const [,i,x,y,w,h,dx,dy]=row;
      ctx.clearRect(0,0,W,H);
      ctx.drawImage(pages[i],x,y,w,h,GX+dx,GY+dy,w,h);
      previous=row;
     }
     if(profile==="slope_wolf"&&canvas.dataset.wolfClip!==clip)canvas.dataset.wolfClip=clip;
     if(profile==="boundary_guard"&&canvas.dataset.guardClip!==clip)canvas.dataset.guardClip=clip;
     if(!ready){ready=true;canvas.dataset.atlasState="ready";painters[profile]++;show(true);}
    }
    if(slow)idleTimer=window.setTimeout(()=>{idleTimer=undefined;frame=requestAnimationFrame(paint);},61);
    else frame=requestAnimationFrame(paint);
   }catch{failed("draw");}
  };
  const pause=()=>{
   if(!isForeground136()){
    budget.pause();wasHidden=true;blockedCue=props.current.cue?.revision;
    if(frame)cancelAnimationFrame(frame);frame=0;
    window.clearTimeout(idleTimer);idleTimer=undefined;
   }else{
    if(wasHidden){wasHidden=false;blockedCue=props.current.cue?.revision;}
    if(started&&!frame&&!signal.aborted)frame=requestAnimationFrame(paint);
   }
  };
  const unsubscribe=subscribeForeground136(pause);
  void (async()=>{
   if(!await awaitCombatForeground138(signal))return;
   const r=await fetch(config.path+"foe.json",{signal});
   if(!r.ok||!r.headers.get("content-type")?.includes("json"))throw Error("Ridge manifest unavailable");
   const m:unknown=await r.json();
   if(!acceptRidgeAtlas134(m,profile))throw Error("Invalid Ridge atlas");
   for(const p of m.pages){
    if(signal.aborted||lightCombat138()||!await awaitCombatForeground138(signal))return;
    const image=await loadPage133(config.path,p.src,signal);
    if(signal.aborted){image.close();return;}
    pages.push(image);
   }
   if(signal.aborted)return;
   if(Object.values(m.clips).some(clip=>clip.frames.some(([,i,x,y,w,h])=>x+w>pages[i].width||y+h>pages[i].height)))throw Error("Ridge atlas bounds");
   atlas=m;
   // Match the accepted static sprite, not the width of the full canvas.
   const visibleSize=Math.max(...m.clips.idle.frames.map(r=>r[config.dimension]));
   if(visibleSize<(profile==="slope_wolf"?160:140)||visibleSize>480)throw Error("Ridge atlas size");
   const widthFactor=config.target/visibleSize;
   canvas.style.setProperty("--wolf-width-multiplier",String(widthFactor));
   // If the player just accepted a new encounter while the pack loaded,
   // allow its one-shot entrance to start when the first frame is available.
   // A restored encounter, a background tab, or a later turn cannot do this.
   const c=props.current.cue;
   const now=performance.now();
   if(c?.clips[0]==="approach"&&c.clips[1]==="roar"&&now-c.at<3500&&!wasHidden)entry={...c,at:now};
   started=true;
   if(!isForeground136())blockedCue=props.current.cue?.revision;
   pause();
  })().catch(()=>{if(!signal.aborted)failed();}).finally(()=>clearTimeout(timeout));
  return()=>{closed=true;clearTimeout(timeout);unsubscribe();dispose();show(false);};
 },[policy,profile,config,lightweight]);
 return <>
  {(!policy||!painted||lightweight)&&fallback}
  <canvas ref={ref} width={W} height={H} className={`ridge-sprite ridge-sprite-${config.sprite} ridge-wolf133`}
   data-live-wolf={profile==="slope_wolf"&&policy&&painted&&!lightweight?"slope_wolf":undefined}
   data-live-guard={profile==="boundary_guard"&&policy&&painted&&!lightweight?"boundary_guard":undefined} hidden={!policy||!painted||lightweight} aria-hidden="true"/>
 </>;
}
