import {useEffect,useRef,useState} from "react";
import type {Application,Texture} from "pixi.js";
import {useForeground136,isForeground136} from "../lifecycle/foreground136";
import {useLightCombat138} from "../combat061/combatBudget138";
import {sceneTextures136} from "../combat061/sceneTextures136";
import {destroyPixiScene139} from "./destroyPixiScene139";
import {approvedBuffyAtlas245,buffyAtlasReady245,buffyPoint245,buffyPlaceText245,buffyActivityText245,buffyRestFrames245,buffyRoute245,buffyScale245,buffyTravel245,catCell245,type BuffyProjection245} from "./buffy245Model";
import type {RoomPoint} from "./roomComposition219r1";

/** An owned tiny Pixi drawable in the existing depth-sorted cabin DOM scene.
 * Actual actions/places remain server-owned; this adapter never writes state.
 * Released completely when covered, minimized, in another room or in light
 * mode. Artwork must be an approved anatomical atlas, never a scene crop. */
export function Buffy245Actor({cat,staged,covered,onOpen,onReady,onMissing}:{cat:BuffyProjection245;staged:boolean;covered:boolean;onOpen:()=>void;onReady:(ready:boolean)=>void;onMissing:()=>void}){
 const hit=useRef<HTMLButtonElement>(null),host=useRef<HTMLButtonElement>(null),foreground=useForeground136(),light=useLightCombat138();
 const atlas=approvedBuffyAtlas245;
 const latest=useRef(cat);latest.current=cat;
 const unavailable=useRef(onMissing);unavailable.current=onMissing;
 const readiness=useRef(onReady);readiness.current=onReady;
 const [ready,setReady]=useState(false);const initial=useRef(buffyPoint245(cat.place,staged));
 const active=!!cat.present&&!covered&&foreground&&!light&&buffyAtlasReady245(atlas);
 useEffect(()=>{
  if(!active||!host.current||!buffyAtlasReady245(atlas))return;
  const node=host.current;let closed=false,app:Application|undefined,owned:ReturnType<typeof sceneTextures136>|undefined,timer:number|undefined;
  const frames:Texture[]=[];
  const dispose=()=>{
   if(closed)return;closed=true;window.clearTimeout(timer);owned?.stopLoading();
   if(app){app.stop();destroyPixiScene139(app);app=undefined;}
   for(const frame of frames)frame.destroy(false);
   owned?.close();
   delete node.dataset.buffyReady245;
  };
  async function begin(){
   const p=await import("pixi.js");if(closed||!isForeground136())return;
   const candidate=new p.Application();await candidate.init({width:128,height:96,backgroundAlpha:0,resolution:1,autoDensity:false,antialias:false,autoStart:false,preference:["canvas"]});
   if(closed){destroyPixiScene139(candidate);return;}
   app=candidate;app.stop();(app.renderer.events.setTargetElement as (target:HTMLElement|null)=>void).call(app.renderer.events,null);
   app.canvas.setAttribute("aria-hidden","true");node.appendChild(app.canvas);
   owned=sceneTextures136({ImageSource:p.ImageSource,Texture:p.Texture});
   const texture=await owned.load(atlas!.src,atlas!.sha256);
   if(closed||!app)return;
   if(!texture||texture.width!==catCell245.width*catCell245.cols||texture.height!==catCell245.height*catCell245.rows){dispose();unavailable.current();return;}
   for(let i=0;i<80;i++)frames.push(new p.Texture({source:texture.source,frame:new p.Rectangle(i%8*128,Math.floor(i/8)*96,128,96)}));
   // Only contact shadow uses a drawn primitive, never the missing cat art.
   const shadow=new p.Graphics().ellipse(64,78,34,8).fill({color:0x17100c,alpha:.36});
   const sprite=new p.Sprite(frames[64]);app.stage.addChild(shadow,sprite);
   let current=buffyPoint245(latest.current.place,staged),target=current,from=current,travelStart=performance.now(),lastActivity=latest.current.activity,poseStart=travelStart,route:RoomPoint[]=[];let moving=false;
   let priorFrame=-1,priorPoint:RoomPoint|undefined;
   node.dataset.buffyReady245="true";setReady(true);readiness.current(true);
   function tick(){
    if(closed||!isForeground136()||!app)return;
    const now=performance.now(),s=latest.current,next=buffyPoint245(s.place,staged);
    const scene=node.parentElement,ratio:RoomPoint=[(scene?.clientWidth||540)/540,(scene?.clientHeight||960)/960];
    // Retarget only after reaching a known anchor. Every corner in the
    // diagonal-first route between authoritative anchors has mesh proof.
    if(!moving&&route.length===0&&(next[0]!==target[0]||next[1]!==target[1])){route=buffyRoute245(current,next,ratio);from=current;target=route.shift()!;travelStart=now;}
    else if(!moving&&route.length){from=current;target=route.shift()!;travelStart=now;}
    if(s.activity!==lastActivity){lastActivity=s.activity;poseStart=now;}
    const motion=buffyTravel245(from,target,(now-travelStart)/1000,atlas!,ratio,node.clientWidth);moving=motion.moving;
    current=motion.point;
    const clip=buffyRestFrames245[s.activity]??buffyRestFrames245.wander;
    const restPeriod=s.activity==="groom"?180:s.activity==="sleep"?1050:650;
    const frame=(motion.moving||route.length)?motion.frame:clip[Math.floor((now-poseStart)/restPeriod)%clip.length];
    if(frame!==priorFrame){sprite.texture=frames[frame];app.render();priorFrame=frame;}
    if(!priorPoint||priorPoint[0]!==current[0]||priorPoint[1]!==current[1]){
     node.style.left=current[0]/5.4+"%";node.style.top=current[1]/9.6+"%";node.style.zIndex=String(Math.round(current[1]));
     node.style.transform=`translate(-50%,-81.25%) scale(${buffyScale245(current[1])})`;priorPoint=current;
    }
    if(hit.current){hit.current.style.left=node.style.left;hit.current.style.top=node.style.top;}node.dataset.buffyFrame=String(frame);node.dataset.buffyMoving=String(motion.moving||route.length>0);node.dataset.buffyDirection=motion.direction;timer=window.setTimeout(tick,(motion.moving||route.length)?42:s.activity==="groom"?100:200);
   }
   tick();
  }
  timer=window.setTimeout(()=>void begin().catch(()=>{dispose();unavailable.current();}),240);
  return ()=>{dispose();setReady(false);readiness.current(false);};
 },[active,staged,atlas]);
 return active?<><button ref={host} type="button" tabIndex={-1} aria-hidden="true" className="buffy245-actor" data-buffy246-actor data-buffy246-ready={ready||undefined} data-buffy246-renderer="atlas" data-buffy246-place={cat.place} aria-label={`Баффи ${buffyActivityText245[cat.activity]} ${buffyPlaceText245[cat.place]}`} aria-haspopup="dialog" disabled={!ready}
   style={{visibility:ready?"visible":"hidden"}} onClick={e=>{e.stopPropagation();onOpen();}}/>{ready&&<button ref={hit} type="button" className="buffy246-hit" aria-label={`Баффи ${buffyActivityText245[cat.activity]} ${buffyPlaceText245[cat.place]}`} aria-haspopup="dialog" style={{left:initial.current[0]/5.4+"%",top:initial.current[1]/9.6+"%"}} onClick={e=>{e.stopPropagation();onOpen()}}/>}</>:null;
}
