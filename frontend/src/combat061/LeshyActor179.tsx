import {useEffect,useRef,useState} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {awaitCombatForeground138,combatFrameBudget138,shedCombat138,useLightCombat138} from "./combatBudget138";
import {leshyArt179,leshyDir179,leshyRate179,leshyBeat179,leshyPoseTime179,leshyExtent179,staticLeshyClip179,normalizeLeshy179,type LeshyCue179,type LeshyManifest179} from "./leshy179";
import {leshyComposition179} from "./leshyComposition179";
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
  type Page={source:CanvasImageSource;width:number;height:number;close:()=>void};
  const pages=new Map<number,Page>();
  let extent:ReturnType<typeof leshyExtent179>|undefined;
  let visiblePage:number|undefined;
  // Full pack is bounded by the validated maximum six pages; the reduced
  // mode retains only its current static page, never the entire pack.
  function releasePage(i:number){pages.get(i)?.close();pages.delete(i);}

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
   const blob=new Blob([bytes],{type:"image/webp"});
   let image:Page;
   try{
    const bitmap=await createImageBitmap(blob);
    image={source:bitmap,width:bitmap.width,height:bitmap.height,close:()=>bitmap.close()};
   }catch {
    // Older mobile engines lacking ImageBitmap WebP decode can still display
    // the same checked derivative. No remote or borrowed boss fallback.
    const element=new Image(),url=URL.createObjectURL(blob);
    try{
     element.src=url;await element.decode();
     image={source:element,width:element.naturalWidth,height:element.naturalHeight,close:()=>element.removeAttribute("src")};
    }finally{URL.revokeObjectURL(url);}
   }
   if(!owns()||image.width!==def.width||image.height!==def.height){image.close();throw Error("Atlas bounds");}
   pages.set(i,image);return image;
  }
  function pose(now:number){
   const props=latest.current,fresh=props.cue?.revision!==blockedCue?props.cue:undefined;
   if(fresh?.revision!==activeCue){activeCue=fresh?.revision;ageStart=fresh?fresh.at:now;}
   return leshyBeat179(fresh,fresh?now-ageStart:now,props.intent,props.fallen,key=>m!.clips[key]);
  }
  function redraw(now:number){
   id=0;if(!owns()||!m||!isForeground136())return;
   if(!light&&budget.frame(now)){shedCombat138();return;}
   if(last&&now-last<32&&!light){id=requestAnimationFrame(redraw);return;}last=now;
   const beat=light?{clip:staticLeshyClip179(latest.current.intent,latest.current.fallen),age:0}:pose(now),clip=m.clips[beat.clip];
   // Reduced mode has no transient clock. A current root hold uses the
   // already authored contact frame; the final fall is held at its end.
   let row=clip.frames[0];
   const t=light&&beat.clip==="root_grab"?(clip.impact??0):leshyPoseTime179(beat.clip,clip.duration,beat.age,light);
   for(const f of clip.frames){if(f[0]>t+.0001)break;row=f;}
   const [,i,x,y,w,h,dx,dy]=row;
   const ticket=++serial;
   const paint=(image:Page)=>{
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

    if(light&&visiblePage!==i){visiblePage=i;for(const old of pages.keys())if(old!==i)releasePage(old);}
    c.dataset.leshyClip=beat.clip;c.dataset.leshyFrame=String(row[0]);show(true);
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
    else if(beat.clip!=="fall"||t<clip.duration)id=requestAnimationFrame(redraw);
   }
  }
  function wake(){
   if(!owns()||!m||!isForeground136())return;
   if(light){redraw(performance.now());return;}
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
   if(!await awaitCombatForeground138(signal))return;
   const r=await fetch(contentAsset147(leshyDir179+"foe.json"),{signal});
   if(!r.ok||!r.headers.get("content-type")?.includes("json"))throw Error("Manifest unavailable");
   const accepted=normalizeLeshy179(await r.json());if(!accepted)throw Error("Manifest rejected");
   m=accepted;extent=leshyExtent179(accepted);
   if(!light)for(let i=0;i<accepted.pages.length;i++)await loadPage(i);
   if(!owns())return;
   window.clearTimeout(timer);timer=0;wake();
  })().catch(failed);
  signal.addEventListener("abort",()=>{if(!closed){stop();setReady(false);readyFn.current(false);}}, {once:true});
  return()=>{closed=true;drawState.current=()=>{};resize?.disconnect();dispose();close();setReady(false);readyFn.current(false);};
 },[light,postcard]);
 useEffect(()=>drawState.current(),[intent,fallen,cue?.revision]);
 return <canvas ref={canvas} hidden={!ready} width={640} height={600} data-leshy179-atlas={ready?"ready":undefined} className="leshy179-actor" aria-hidden="true"/>;
}
