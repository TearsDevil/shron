import {useEffect,useRef,useState,type ReactNode} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {awaitCombatForeground138,combatFrameBudget138,shedCombat138,useLightCombat138} from "./combatBudget138";
import {held118,buckler118} from "./equipment118";
import {rigModel179d,normalizeRig179d,groundedBones179d,worldPoint179d,measureContact179d,soles179d,type Rig179d,type RigModel179d} from "./hero179dModel";
import {sample179d,duration179d,heldPose179d,type Hero179dCue,type Hero179dPose} from "./hero179dMotion";
import "./hero179d.css";
export {rigModel179d};
export type {Hero179dCue,Hero179dPose};
export type Hero179dKit={weapon?:{code?:string;condition?:number|null}|null;shield?:{code?:string;condition?:number|null}|null};
type ImagePage={image:CanvasImageSource;width:number;height:number;dispose:()=>void};
type RigPage={rig:Rig179d;page:ImagePage};
const root="/assets/hero179d/";
async function decode(blob:Blob):Promise<ImagePage>{
 try{const b=await createImageBitmap(blob);return {image:b,width:b.width,height:b.height,dispose:()=>b.close()};}
 catch{const image=new Image(),url=URL.createObjectURL(blob);
  try{image.src=url;await image.decode();return {image,width:image.naturalWidth,height:image.naturalHeight,dispose:()=>image.removeAttribute("src")};}
  finally{URL.revokeObjectURL(url);}
 }
}
const pages=new Map<RigModel179d,{users:number;controller:AbortController;promise:Promise<RigPage>;loaded?:RigPage}>();
function lease(model:RigModel179d){
 let entry=pages.get(model);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal;
  const mine={users:0,controller,promise:undefined as unknown as Promise<RigPage>,loaded:undefined as RigPage|undefined};
  mine.promise=(async()=>{
   if(!await awaitCombatForeground138(signal))throw Error("hidden");
   const timer=window.setTimeout(()=>controller.abort(),10000);
   try{
    const r=await fetch(contentAsset147(root+model+".json"),{signal});if(!r.ok||!r.headers.get("content-type")?.includes("json"))throw Error("manifest");
    const rig=normalizeRig179d(await r.json(),model);if(!rig)throw Error("manifest bounds");
    const res=await fetch(contentAsset147(root+rig.atlas.src),{signal});if(!res.ok||!res.headers.get("content-type")?.startsWith("image/webp"))throw Error("atlas");
    const bytes=await res.arrayBuffer();if(bytes.byteLength>4*1024*1024)throw Error("compressed budget");
    const digest=await crypto.subtle.digest("SHA-256",bytes);
    if(Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join("")!==rig.atlas.sha256.toLowerCase()||!await awaitCombatForeground138(signal))throw Error("checksum");
    const page=await decode(new Blob([bytes],{type:"image/webp"}));
    if(signal.aborted||page.width!==rig.atlas.width||page.height!==rig.atlas.height){page.dispose();throw Error("atlas size");}
    try{measureContact179d(rig,page.image);}catch{/* A lower-memory fallback still uses measured foot soles. */}
    return mine.loaded={rig,page};
   }finally{window.clearTimeout(timer);}
  })();
  pages.set(model,mine);entry=mine;
 }
 const owned=entry;owned.users++;let released=false;
 return {promise:owned.promise,release:()=>{if(released)return;released=true;owned.users--;if(owned.users===0){owned.controller.abort();owned.loaded?.page.dispose();if(pages.get(model)===owned)pages.delete(model);}}};
}
type PropCode=keyof typeof held118|"bark_buckler";
type PropArt={url:string;x:number;y:number;angle:number;length:number;kind:"weapon"|"shield"};
const lengths:Record<keyof typeof held118,number>={knotted_cudgel:510,spiked_club:510,iron_cleaver:500,marsh_crusher:460,hunter_spear:940,polearm_pike:520};
function propArt(code:PropCode):PropArt {
 if(code==="bark_buckler")return {...buckler118,angle:0,length:300,kind:"shield"};
 const p=held118[code];return {...p,length:lengths[code],kind:"weapon"};
}
function activeCode(piece:Hero179dKit["weapon"],shield=false):PropCode|undefined{
 if(!piece||!(typeof piece.condition==="number"&&piece.condition>0)||!piece.code)return;
 if(shield)return piece.code==="bark_buckler"?piece.code:undefined;
 return Object.hasOwn(held118,piece.code)?piece.code as keyof typeof held118:undefined;
}
type Equipped={code:PropCode;art:PropArt;page:ImagePage};
const propPages=new Map<PropCode,{users:number;controller:AbortController;promise:Promise<Equipped>;loaded?:Equipped}>();
function propLease(code:PropCode){
 let entry=propPages.get(code);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal,art=propArt(code);
  const mine={users:0,controller,promise:undefined as unknown as Promise<Equipped>,loaded:undefined as Equipped|undefined};
  mine.promise=(async()=>{
   if(!await awaitCombatForeground138(signal))throw Error("hidden");
   const timer=window.setTimeout(()=>controller.abort(),6000);
   try{
    const res=await fetch(contentAsset147(art.url),{signal});if(!res.ok||!res.headers.get("content-type")?.startsWith("image/webp"))throw Error("prop unavailable");
    const blob=await res.blob();if(blob.size>512*1024||!await awaitCombatForeground138(signal))throw Error("prop budget");
    const page=await decode(blob);
    if(signal.aborted||page.width>512||page.height>512){page.dispose();throw Error("prop bounds");}
    return mine.loaded={code,art,page};
   }finally{window.clearTimeout(timer);}
  })();
  propPages.set(code,mine);entry=mine;
 }
 const owned=entry;owned.users++;let disposed=false;
 return {promise:owned.promise,release:()=>{if(disposed)return;disposed=true;if(--owned.users===0){owned.controller.abort();owned.loaded?.page.dispose();if(propPages.get(code)===owned)propPages.delete(code);}}};
}
type Props={model?:string;preset?:string;name:string;kit?:Hero179dKit;left:number;ground:number;height:number;cue?:Hero179dCue;light?:boolean;facing?:1|-1;fallback?:ReactNode;className?:string};
const terminal=(p?:Hero179dPose)=>p==="victory"||p==="defeat"||p==="death";
const terminalCue=(c?:Hero179dCue)=>c&&[c.followUp?.pose,c.reaction?.pose,c.pose].find(terminal);
const cueKey=(c?:Hero179dCue)=>c?String(c.revision)+":"+c.pose:"";
const dir=(facing?:1|-1)=>facing===-1?-1:1;
/** Source coordinate painting; props follow the true transformed hand socket,
 * never hover at a fixed distance from the actor rectangle. */
export function paintHero179d(ctx:CanvasRenderingContext2D,rig:Rig179d,page:CanvasImageSource,pose:Hero179dPose,ms:number,light:boolean,weapon?:Equipped,shield?:Equipped){
 const sample=sample179d(pose,rig.model,ms,light),bones=groundedBones179d(rig,sample.angles,sample.support,sample.step,sample.nextSupport,sample.supportMix);
 // Foot/contact depth follows the painted anatomy. No single floating
 // full-body drop shadow, and no new GPU effects or filters on iPhone.
 ctx.save();ctx.fillStyle="rgba(18,20,14,.42)";
 if(sample.support==="fall"||sample.nextSupport==="fall"&&sample.supportMix>.5){ctx.beginPath();ctx.ellipse(rig.ground[0],rig.ground[1]-3,265,12,0,0,Math.PI*2);ctx.fill();}
 else for(const id of ["foot_far","foot_near"] as const){
  const sole=soles179d[id],center=worldPoint179d(rig,bones,id,sole);
  const height=Math.max(0,sole[1]-center[1]);ctx.globalAlpha=Math.max(.2,1-height/140);
  ctx.beginPath();ctx.ellipse(center[0],sole[1]+2,id==="foot_far"?72:42,7,0,0,Math.PI*2);ctx.fill();
 }
 ctx.restore();
 function prop(p:Equipped,which:"main"|"off"){
  const socket=rig.sockets[which],hand=bones.get(socket.part)!;
  const pos=worldPoint179d(rig,bones,socket.part,socket.point),art=p.art;
  // Long thin props retain native aspect ratio. Diagonal sprites measure
  // their painted length along the diagonal rather than their square box.
  const diagonal=art.angle===Math.PI/4&&art.kind==="weapon";
  const size=art.length/(diagonal?Math.hypot(p.page.width,p.page.height):Math.max(p.page.width,p.page.height));
  const w=p.page.width*size,h=p.page.height*size;
  ctx.save();ctx.translate(pos[0],pos[1]);
  // Source art blade points up (vertical) or to NE (diagonal). Grip
  // orientation is the transformed wrist; no independent drifting weapon.
  ctx.rotate(hand.a+(art.kind==="weapon"?(Math.PI*5/6-(diagonal?Math.PI/4:0)):0));
  ctx.drawImage(p.page.image,-art.x*w,-art.y*h,w,h);ctx.restore();
 }
 let shieldDrawn=false,weaponDrawn=false;
 for(const p of rig.parts){
  const b=bones.get(p.id)!;

  const [x,y,w,h]=p.rect;
  ctx.save();ctx.translate(b.x,b.y);ctx.rotate(b.a);
  ctx.drawImage(page,x,y,w,h,p.origin[0]-p.pivot[0],p.origin[1]-p.pivot[1],w/p.scale,h/p.scale);
  ctx.restore();
  if(p.id==="hand_far"&&shield){prop(shield,"off");shieldDrawn=true;}
  if(p.id==="hand_near"&&weapon&&!rig.parts.some(candidate=>candidate.id==="hand_near_front")){prop(weapon,"main");weaponDrawn=true;}
  if(p.id==="hand_near_front"&&weapon&&!weaponDrawn){
   // Optional front finger layer belongs above the prop. Repaint it after grip.
   prop(weapon,"main");weaponDrawn=true;
   ctx.save();ctx.translate(b.x,b.y);ctx.rotate(b.a);ctx.drawImage(page,x,y,w,h,p.origin[0]-p.pivot[0],p.origin[1]-p.pivot[1],w/p.scale,h/p.scale);ctx.restore();
  }
 }
 if(shield&&!shieldDrawn)prop(shield,"off");if(weapon&&!weaponDrawn)prop(weapon,"main");
}
export function HeroRig179d(props:Props){
 const model=rigModel179d(props.model,props.preset),light=useLightCombat138()||Boolean(props.light);
 const [ready,setReady]=useState(false),[renderedKit,setRenderedKit]=useState("separate");
 const latest=useRef({...props,light}),canvas=useRef<HTMLCanvasElement>(null),refresh=useRef(()=>{}),loaded=useRef<RigPage>(),gears=useRef<{weapon?:Equipped;shield?:Equipped}>({});
 latest.current={...props,light};
 const weapon=activeCode(props.kit?.weapon),shield=activeCode(props.kit?.shield,true);
 useEffect(()=>{
  setRenderedKit("separate");gears.current={};refresh.current();if(!model)return;
  const ls=[weapon&&propLease(weapon),shield&&propLease(shield)] as const;let closed=false;
  Promise.all(ls.map(l=>l?l.promise.catch(()=>undefined):undefined)).then(([w,s])=>{
   if(closed)return;gears.current={weapon:w,shield:s};setRenderedKit([w?.code,s?.code].filter(Boolean).join(",")||"separate");refresh.current();
  });
  return()=>{closed=true;gears.current={};for(const l of ls)if(l)l.release();};
 },[model,weapon,shield]);
 useEffect(()=>{
  setReady(false);const node=canvas.current,ctx=node?.getContext("2d",{alpha:true});if(!model||!node||!ctx)return;
  const c=node,context=ctx,asset=lease(model);
  let closed=false,id=0,start=0,last=0,painted=false,blocked=cueKey(latest.current.cue),anim:Hero179dCue|undefined;
  const budget=combatFrameBudget138();let currentPose:Hero179dPose="breath";
  const stop=()=>{if(id)cancelAnimationFrame(id);id=0;budget.pause();};
  function draw(now:number){
   id=0;if(closed||!loaded.current||!isForeground136())return;
   const p=latest.current,pack=loaded.current;
   if(!p.height||p.height<1)return;
   const fresh=cueKey(p.cue);
   if(fresh!==blocked){blocked=fresh;anim=p.cue;start=now;}
   if(!anim&&terminalCue(p.cue)){anim={pose:terminalCue(p.cue)!,revision:p.cue!.revision};start=now-duration179d(anim.pose,model!);}
   let elapsed=now-start,pose:Hero179dPose=anim?.pose??"breath";
   if(anim){
    const delay=Math.max(0,anim.delayMs??0);
    if(elapsed<delay){pose="alert";elapsed=0;}
    else{
     elapsed-=delay;
     if(anim.followUp&&elapsed>=anim.followUp.delayMs){pose=anim.followUp.pose;elapsed-=anim.followUp.delayMs;}
     else if(anim.reaction&&elapsed>=anim.reaction.delayMs){pose=anim.reaction.pose;elapsed-=anim.reaction.delayMs;}
     if(!heldPose179d(pose)&&elapsed>=duration179d(pose,model!)){pose="breath";elapsed=now;}
    }
   }
   // Reduced/postcard and frame-budget shedding paint the acknowledged
   // outcome immediately. They cannot wait for a future animation tick;
   // a lethal/victory reaction must not freeze the hero in a wind-up.
   if(p.light&&anim){pose=anim.followUp?.pose??anim.reaction?.pose??anim.pose;elapsed=duration179d(pose,model!);}
   currentPose=pose;c.dataset.heroPose=currentPose;
   const dpr=p.light?1:Math.min(1.5,window.devicePixelRatio||1);
   const width=Math.ceil(p.height*2.3*dpr),height=Math.ceil(p.height*1.35*dpr);
   if(c.width!==width||c.height!==height){c.width=width;c.height=height;}
   context.setTransform(1,0,0,1,0,0);context.clearRect(0,0,width,height);
   const k=p.height*dpr/(pack.rig.ground[1]-Math.min(...pack.rig.parts.map(part=>part.origin[1]))),baseline=height/1.12;
   context.translate(width/2,baseline);context.scale(k*dir(p.facing),k);context.translate(-pack.rig.ground[0],-pack.rig.ground[1]);
   const eq=gears.current;
   paintHero179d(context,pack.rig,pack.page.image,pose,elapsed,p.light,pose==="consume"?undefined:eq.weapon,eq.shield);
   if(!painted){painted=true;setReady(true);}
  }
  function tick(now:number){
   id=0;if(closed||!isForeground136()||latest.current.light)return;
   if(now-last>=1000/24){if(budget.frame(now)){shedCombat138();return;}last=now;draw(now);}
   if(!closed&&!latest.current.light)id=requestAnimationFrame(tick);
  }
  function update(){
   if(closed||!isForeground136()){stop();return;}
   if(latest.current.light){stop();draw(performance.now());}
   else if(!id&&loaded.current){draw(performance.now());id=requestAnimationFrame(tick);}
  }
  const visibility=()=>{if(!isForeground136()){stop();blocked=cueKey(latest.current.cue);anim=undefined;}else update();};
  const off=subscribeForeground136(visibility);refresh.current=update;
  asset.promise.then(pack=>{if(closed)return;loaded.current=pack;start=performance.now();update();}).catch(()=>{if(!closed)setReady(false);});
  return()=>{closed=true;stop();off();asset.release();loaded.current=undefined;refresh.current=()=>{};c.width=1;c.height=1;};
 },[model]);
 useEffect(()=>{refresh.current();},[props.height,props.facing,light,props.cue?.revision,props.cue?.pose]);
 if(!model)return <>{props.fallback}</>;
 return <>
  {!ready&&props.fallback}
  <div className={"hero179d "+(props.className??"")} style={{left:props.left,top:props.ground,visibility:ready?"visible":"hidden"}} data-hero-preset={props.preset} data-hero-render={ready?"skeletal179d":"loading"} data-hero-equipment={renderedKit} data-hero-height={props.height.toFixed(2)} data-hero-ground={props.ground.toFixed(2)} aria-label={props.name+": "+(renderedKit==="separate"?"основной облик; экипировка отдельно":"облик с подтверждёнными предметами")}>

   <canvas ref={canvas} className="hero179d-canvas" aria-hidden="true" style={{width:props.height*2.3,height:props.height*1.35,left:-props.height*1.15,top:-props.height*1.35/1.12}}/>
  </div>
 </>;
}
