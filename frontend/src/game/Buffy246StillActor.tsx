import {useEffect,useRef,useState} from "react";
import type {Application} from "pixi.js";
import {useForeground136,isForeground136} from "../lifecycle/foreground136";
import {useLightCombat138} from "../combat061/combatBudget138";
import {sceneTextures136} from "../combat061/sceneTextures136";
import {destroyPixiScene139} from "./destroyPixiScene139";
import {contentAsset147} from "../art/contentAssets147";
import {buffyPoint245,buffyScale245,buffyPlaceText245,buffyActivityText245,type BuffyProjection245} from "./buffy245Model";
import {buffyStill246,buffyStills246,buffyStillSrc246,buffyActorBox246,buffyPoseLayout246,type BuffyStillKey246} from "./buffy246Visual";

/** An actual opaque/transparent authored still belongs to the existing room's
 * depth-sorted projection. One Canvas renderer and one texture per drawn pose.
 * No faux stride, translation tween, RAF or timer is introduced in 246. An
 * actual state change replaces the still and foot point atomically; the full
 * 245 anatomical gait adapter remains gated until its real atlas is accepted. */
export function Buffy246StillActor({cat,staged,covered,disabled,cue,open,onReady,onMissing}:{cat:BuffyProjection245;staged:boolean;covered:boolean;disabled?:boolean;cue?:string;open:()=>void;onReady:(ready:boolean)=>void;onMissing:()=>void}){
 const foreground=useForeground136(),light=useLightCombat138();
 const selected=buffyStill246(cat.activity),host=useRef<HTMLSpanElement>(null);
 const live=foreground&&!covered;
 const [fallback,setFallback]=useState(false),[shown,setShown]=useState<{key:BuffyStillKey246;place:BuffyProjection245["place"]}|undefined>();
 const useImage=fallback||light;
 const callbacks=useRef({onReady,onMissing});callbacks.current={onReady,onMissing};
 // This component deliberately remounts its owned decoded art for a different
 // pose. Authenticated state changes are infrequent (server pose deadline),
 // and cleanup is synchronous, bounding decoded textures at one.
 useEffect(()=>{
  if(!live||useImage||!host.current)return;
  const node=host.current;let closed=false,app:Application|undefined,owned:ReturnType<typeof sceneTextures136>|undefined;
  const dispose=()=>{if(closed)return;closed=true;owned?.stopLoading();if(app){app.stop();destroyPixiScene139(app);app=undefined;}owned?.close();};
  setShown(undefined);callbacks.current.onReady(false);
  async function begin(){
   const p=await import("pixi.js");if(closed||!isForeground136())return;
   const candidate=new p.Application();await candidate.init({width:160,height:160,backgroundAlpha:0,resolution:1,autoDensity:false,antialias:false,autoStart:false,preference:["canvas"]});
   if(closed){destroyPixiScene139(candidate);return;}
   app=candidate;app.stop();(app.renderer.events.setTargetElement as (target:HTMLElement|null)=>void).call(app.renderer.events,null);
   owned=sceneTextures136({ImageSource:p.ImageSource,Texture:p.Texture});
   const texture=await owned.load(buffyStillSrc246(selected));
   if(closed||!app)return;
   if(!texture||texture.width!==buffyStills246[selected].size||texture.height!==buffyStills246[selected].size)throw Error("Buffy still invalid");
   const l=buffyPoseLayout246(selected),shadow=new p.Graphics().ellipse(buffyActorBox246.anchorX,buffyActorBox246.anchorY,l.shadow/2,4.2).fill({color:0x17100c,alpha:.36});
   const sprite=new p.Sprite(texture);sprite.position.set(l.x,l.y);sprite.width=l.size;sprite.height=l.size;
   app.stage.addChild(shadow,sprite);app.canvas.setAttribute("aria-hidden","true");node.appendChild(app.canvas);app.render();
   setShown({key:selected,place:cat.place});callbacks.current.onReady(true);
  }
  void begin().catch(()=>{if(!closed){dispose();setFallback(true);}});
  return ()=>{dispose();callbacks.current.onReady(false);};
 },[selected,live,useImage]);
 useEffect(()=>{if(!live)return;if(useImage){setShown(undefined);callbacks.current.onReady(false);}},[live,useImage,selected]);
 // While a new still is being decoded, no previous pose travels over the
 // floor. The small fallback cue remains accessible until the new still is ready.
 const point=buffyPoint245(cat.place,staged),layout=buffyPoseLayout246(selected);
 const ready=!!shown&&shown.key===selected;
 const style={left:point[0]/5.4+"%",top:point[1]/9.6+"%",zIndex:Math.round(point[1]),transform:`translate(-50%,-81.25%) scale(${buffyScale245(point[1])})`,visibility:ready?"visible" as const:"hidden" as const};
 if(!live)return null;
 return <><button type="button" tabIndex={-1} aria-hidden="true" className="buffy246-still" data-buffy246-actor data-buffy246-pose={selected} data-buffy246-place={cat.place} data-buffy246-renderer={useImage?"image":"pixi"} data-buffy246-ready={ready||undefined} data-buffy246-night-due={!!cue||cat.night246?.offer||cat.night246?.opened||cat.night246?.shadowOffer||undefined}
  aria-label={`Баффи ${buffyActivityText245[cat.activity]??""} ${buffyPlaceText245[cat.place]??""}`} aria-description={cue??(cat.night246?.offer||cat.night246?.opened?"Разговоры у печи":undefined)} aria-haspopup="dialog" disabled={disabled||!ready} style={style} onClick={e=>{e.stopPropagation();open()}}>
  {useImage?<><i aria-hidden="true" className="buffy246-contact" style={{width:layout.shadow/160*100+"%"}}/>
    <img key={selected} src={contentAsset147(buffyStillSrc246(selected))} alt="" decoding="async" style={{left:layout.x/160*100+"%",top:layout.y/160*100+"%",width:layout.size/160*100+"%"}} onLoad={()=>{setShown({key:selected,place:cat.place});callbacks.current.onReady(true)}} onError={()=>callbacks.current.onMissing()}/></>:<span ref={host} className="buffy246-canvas-host"/>}
 </button>{ready&&<button className="buffy246-hit" type="button" aria-label={`Баффи ${buffyActivityText245[cat.activity]} ${buffyPlaceText245[cat.place]}`} aria-haspopup="dialog" style={{left:style.left,top:style.top}} disabled={disabled} onClick={e=>{e.stopPropagation();open()}}/>}</>;
}
