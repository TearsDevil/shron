import {useEffect,useRef,useState} from "react";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {combatFrameBudget138,shedCombat138,useLightCombat138} from "./combatBudget138";
import {leshyArt179,leshyRate179,leshyBeat179,leshyPoseTime179,leshyExtent179,staticLeshyClip179,type LeshyCue179,type LeshyManifest179} from "./leshy179";
import {leshyComposition179} from "./leshyComposition179";
import {leaseLeshyPages179,type LeshyPage179} from "./leshyPages179";
import "./leshy179.css";
type Props={cue?:LeshyCue179;intent?:string;fallen?:boolean;onReady:(ready:boolean)=>void;onAnimationReady?:(ready:boolean)=>void;onFailed?:()=>void;onImpact?:(revision:number)=>void;postcard?:boolean};
/** Uses the same foreground/budget policy as RidgeAtlasActor134. No Pixi
 * application or persistent ticker is created, and every ImageBitmap lives only
 * in this mounted encounter. Light mode decodes just the desired static cell. */
export default function LeshyActor179({cue,intent,fallen=false,onReady,onAnimationReady,onFailed,onImpact,postcard=false}:Props){
 const canvas=useRef<HTMLCanvasElement>(null),latest=useRef({cue,intent,fallen}),readyFn=useRef(onReady),animatedFn=useRef(onAnimationReady),failedFn=useRef(onFailed),impactFn=useRef(onImpact);
 latest.current={cue,intent,fallen};readyFn.current=onReady;animatedFn.current=onAnimationReady;failedFn.current=onFailed;impactFn.current=onImpact;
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
  let extent:ReturnType<typeof leshyExtent179>|undefined;
  let visiblePage:number|undefined,reduced=true;
  // Prefer the prepared encounter lease. If a full page is unavailable the
  // same approved static atlas can still be displayed in reduced mode.
  let pack=leaseLeshyPages179(light);
  void pack.ready.catch(()=>{});
  const budget=combatFrameBudget138();
  const myGeneration=++generation.current;
  animatedFn.current?.(false);
  const owns=()=>!closed&&!signal.aborted&&myGeneration===generation.current;
  function show(value:boolean){
   if(!owns()||painted===value)return;
   painted=value;setReady(value);readyFn.current(value);
  }
  const stop=()=>{if(id)cancelAnimationFrame(id);id=0;window.clearTimeout(idle);idle=0;};
  let timer=window.setTimeout(()=>controller.abort(),12000);
  const close=()=>{stop();controller.abort();window.clearTimeout(timer);pack.release();};
  function failed(){close();}
  function pose(now:number){
   const props=latest.current,fresh=props.cue?.revision!==blockedCue?props.cue:undefined;
   if(fresh?.revision!==activeCue){activeCue=fresh?.revision;ageStart=fresh?fresh.at:now;}
   return leshyBeat179(fresh,fresh?now-ageStart:now,props.intent,props.fallen,key=>m!.clips[key]);
  }
  function redraw(now:number){
   id=0;if(!owns()||!m||!isForeground136())return;
   if(!reduced&&budget.frame(now)){shedCombat138();return;}
   if(last&&now-last<32&&!reduced){id=requestAnimationFrame(redraw);return;}last=now;
   const beat=reduced?{clip:staticLeshyClip179(latest.current.intent,latest.current.fallen),age:0}:pose(now),clip=m.clips[beat.clip];
   // Reduced mode has no transient clock. A current root hold uses the
   // already authored contact frame; the final fall is held at its end.
   let row=clip.frames[0];
   const t=reduced&&beat.clip==="root_grab"?(clip.impact??0):leshyPoseTime179(beat.clip,clip.duration,beat.age,reduced);
   for(const f of clip.frames){if(f[0]>t+.0001)break;row=f;}
   const [,i,x,y,w,h,dx,dy]=row;
   const ticket=++serial;
   const paint=(image:LeshyPage179)=>{
    if(!owns()||serial!==ticket||!isForeground136()||!m)return;
    // A native atlas is already in one measured plane. The same scale
    // applies through all ten clips; its common floor cannot drift when a
    // different cell is cropped. Bound the widest/tallest frames once.
    const host=c.parentElement;
    if(!host||!extent)return;
    const width=host.clientWidth,height=host.clientHeight;
    if(!width||!height)return;
    const ratio=Math.min(devicePixelRatio||1,1.5),cw=Math.max(1,Math.round(width*ratio)),ch=Math.max(1,Math.round(height*ratio));
    if(c.width!==cw)c.width=cw;if(c.height!==ch)c.height=ch;
    ctx.setTransform(cw/width,0,0,ch/height,0,0);
    ctx.clearRect(0,0,width,height);
    const layout=leshyComposition179(width,height,extent,postcard),scale=layout.bossScale;
    // Ground contact stays fixed through every atlas clip. The soft contact
    // shadow is drawn in the same CSS-pixel plane, not baked in any frame.
    if(scale>0){
     ctx.save();ctx.translate(layout.bossX,layout.floor);
     ctx.scale(Math.max(1,layout.bossHeight*.21),Math.max(1,layout.bossHeight*.039));
     const shadow=ctx.createRadialGradient(0,0,0,0,0,1);
     shadow.addColorStop(0,"#080f0bc9");shadow.addColorStop(.58,"#080f0b78");shadow.addColorStop(1,"#080f0b00");
     ctx.fillStyle=shadow;ctx.beginPath();ctx.ellipse(0,0,1,1,0,0,Math.PI*2);ctx.fill();ctx.restore();
     ctx.drawImage(image.source,x,y,w,h,layout.bossX+(dx-m.ground[0])*scale,layout.floor+(dy-m.ground[1])*scale,w*scale,h*scale);
    }
    c.dataset.leshyHeight=layout.bossHeight.toFixed(2);c.dataset.leshyFloor=layout.floor.toFixed(2);c.dataset.leshyX=layout.bossX.toFixed(2);

    if(reduced&&visiblePage!==i){visiblePage=i;pack.retainOnly(i);}
    c.dataset.leshyClip=beat.clip;c.dataset.leshyFrame=String(row[0]);c.dataset.leshyAnimation=reduced?"static":"full";show(true);
    const confirmed=latest.current.cue;
    if(!reduced&&confirmed&&activeCue===confirmed.revision&&impacted!==activeCue&&clip.impact!=null&&beat.age>=clip.impact*1000/leshyRate179){impacted=activeCue;impactFn.current?.(confirmed.revision);}
   };
   const image=pack.peek(i);
   if(image)paint(image);
   else if(reduced&&!loading){
    loading=true;
    void pack.load(i).then(paint).catch(failed).finally(()=>{loading=false;if(serial!==ticket)wake();});
   }
   if(!reduced){
    // Full idle cycles at 12 FPS; short authoritative cues at up to 30 FPS.
    if(["idle","telegraph","guard"].includes(beat.clip))idle=window.setTimeout(()=>{idle=0;id=requestAnimationFrame(redraw);},69);
    else if(beat.clip!=="fall"||t<clip.duration)id=requestAnimationFrame(redraw);
   }
  }
  function wake(){
   if(!owns()||!m||!isForeground136())return;
   if(reduced){redraw(performance.now());return;}
   if(!id&&!idle)id=requestAnimationFrame(redraw);
  }
  function foreground(){
   if(!isForeground136()){stop();budget.pause();blockedCue=latest.current.cue?.revision;activeCue=undefined;serial++;}
   else{
    // Do not replay an acknowledgement delivered while Telegram was hidden.
    blockedCue=latest.current.cue?.revision;activeCue=undefined;wake();
   }
  }
  drawState.current=wake;
  const dispose=subscribeForeground136(foreground);
  // Light/postcard mode has no clock, so resize alone must repaint the
  // currently loaded cell; no additional ticker or frame callback.
  const resize=typeof ResizeObserver!=="undefined"?new ResizeObserver(wake):undefined;
  if(c.parentElement)resize?.observe(c.parentElement);
  void (async()=>{
   // Initial stance is a genuine verified cell, available without waiting for
   // the later pages. Page zero contains idle, telegraph and attack contacts.
   // While the rest of the full atlas prepares, use its static presentation.
   m=await pack.manifest;
   await pack.load(m.clips.telegraph.frames[0][1]);
   if(!owns())return;
   extent=leshyExtent179(m);window.clearTimeout(timer);timer=0;wake();
   if(light)return;
   try{
    await pack.ready;
    if(!owns())return;
    // A command acknowledged in static mode is already represented by its
    // confirmed state. Do not replay that turn when animation becomes ready.
    reduced=false;blockedCue=latest.current.cue?.revision;activeCue=undefined;
    animatedFn.current?.(true);wake();
   }catch{
    if(!owns())return;
    // Later page failure leaves a verified static preview; recover the
    // reduced lease independently. The last frame remains visible meanwhile.
    const old=pack;const next=leaseLeshyPages179(true);
    try{
     await next.ready;
     if(!owns()){next.release();return;}
     pack=next;old.release();visiblePage=undefined;wake();
    }catch{next.release();/* The last checked entry frame remains available. */}
   }
  })().catch(failed);
  signal.addEventListener("abort",()=>{if(!closed){stop();pack.release();setReady(false);readyFn.current(false);failedFn.current?.();}}, {once:true});
  return()=>{closed=true;drawState.current=()=>{};resize?.disconnect();dispose();close();setReady(false);readyFn.current(false);animatedFn.current?.(false);};
 },[light,postcard]);
 useEffect(()=>drawState.current(),[intent,fallen,cue?.revision]);
 return <canvas ref={canvas} hidden={!ready} width={640} height={600} data-leshy179-atlas={ready?"ready":undefined} className="leshy179-actor" aria-hidden="true"/>;
}
