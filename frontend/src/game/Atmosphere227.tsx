import {useEffect,useRef,useState} from "react";
import type {Application,Texture} from "pixi.js";
import {useForeground136,isForeground136} from "../lifecycle/foreground136";
import {useLightCombat138} from "../combat061/combatBudget138";
import {sceneTextures136} from "../combat061/sceneTextures136";
import {destroyPixiScene139} from "./destroyPixiScene139";
import {atmosphere227Art,atmosphere227Enabled,type Atmosphere227Plan} from "./atmosphere227Model";
import "./atmosphere227.css";

const W=324,H=576;
/** Decoration only. The room/route still owns all authoritative position and
 * navigation. One bounded canvas at a time; no shared Assets cache, ticker,
 * input listener or hidden-layer raf. A weak device retains the reviewed
 * static/weather CSS fallback. */
export function Atmosphere227({plan,visible}:{plan:Atmosphere227Plan|undefined;visible:boolean}){
 const foreground=useForeground136(),light=useLightCombat138();
 const host=useRef<HTMLSpanElement>(null);
 const [covered,setCovered]=useState(()=>document.documentElement.hasAttribute("data-sparks227-overlay"));
 useEffect(()=>{
  const refresh=()=>setCovered(document.documentElement.hasAttribute("data-sparks227-overlay"));
  window.addEventListener("sparks227-visibility",refresh);refresh();
  return ()=>window.removeEventListener("sparks227-visibility",refresh);
 },[]);
 const active=atmosphere227Enabled&&visible&&foreground&&!light&&!covered&&!!plan;
 const key=active?JSON.stringify(plan):"";
 useEffect(()=>{
  if(!active||!plan||!host.current)return;
  const node=host.current;let closed=false,app:Application|undefined,owned:ReturnType<typeof sceneTextures136>|undefined,timer:number|undefined;
  const sliceTextures:Texture[]=[];
  let frames=0;
  let start=0;
  function dispose(){
   if(closed)return;closed=true;window.clearTimeout(timer);delete node.dataset.ready227;delete node.dataset.frames227;
   owned?.stopLoading();
   if(app){app.stop();destroyPixiScene139(app);app=undefined;}
   for(const slice of sliceTextures)slice.destroy(false);
   owned?.close();
  }
  async function begin(){
   const p=await import("pixi.js");
   if(closed||!isForeground136())return;
   const candidate=new p.Application();
   await candidate.init({width:W,height:H,backgroundAlpha:0,resolution:1,autoDensity:false,antialias:false,autoStart:false,preference:["canvas"]});
   if(closed){destroyPixiScene139(candidate);return;}
   app=candidate;
   app.stop();
   (app.renderer.events.setTargetElement as (target:HTMLElement|null)=>void).call(app.renderer.events,null);
   app.canvas.setAttribute("aria-hidden","true");node.appendChild(app.canvas);
   owned=sceneTextures136({ImageSource:p.ImageSource,Texture:p.Texture});
   const layers=await Promise.all(plan!.layers.map(async spec=>({spec,tex:await owned!.load(atmosphere227Art(spec.art))})));
   if(closed||!app)return;
   if(layers.some(layer=>!layer.tex)){dispose();return;}
   const drawables: Array<(t:number)=>void>=[];
   for(const {spec,tex} of layers){
    if(!tex)continue;
    if(spec.motion==="leaf"){
     // 15 distinct cells available, but at most six leaves in motion.
     for(let i=0;i<6;i++){
      const n=(i*2+1)%15,frame=new p.Rectangle(n%4*128,Math.floor(n/4)*96,128,96);
      const slice=new p.Texture({source:tex.source,frame});sliceTextures.push(slice);
      const sprite=new p.Sprite(slice);sprite.anchor.set(.5);
      sprite.width=10+i*2;sprite.height=sprite.width*.75;sprite.alpha=spec.opacity;
      app.stage.addChild(sprite);
      drawables.push(t=>{sprite.x=((i*71+t*(19+i*2))%(W+80))-40;sprite.y=((i*113+t*(9+i*3))%(H*.65+35))-25;sprite.rotation=Math.sin(i+t*(.4+i*.12))*.65+i;});
     }
     continue;
    }
    const sprite=new p.Sprite(tex);sprite.anchor.set(.5);sprite.width=W*spec.width;sprite.height=H*spec.height;
    app.stage.addChild(sprite);
    drawables.push(t=>{
      const rise=spec.motion==="rise", dust=spec.motion==="dust";
      sprite.position.set(W*spec.x+Math.sin(t*(rise?.35:.18))*W*(rise?.009:dust?.018:.045),H*spec.y+Math.cos(t*.25)*H*(rise?.017:.008));
      sprite.alpha=spec.opacity*(.86+.14*Math.sin(t*.63+spec.x*3));
      if(rise){sprite.scale.y=(H*spec.height/tex.height)*(1+.045*Math.sin(t*.62));}
    });
   }
   if(plan!.rain){
    // Weather stays a local indication, never a gameplay cue. Reuse 2D
    // Graphics path primitives already used by the valley map.
    for(let i=0;i<(plan!.storm?19:14);i++){
     const streak=new p.Graphics().moveTo(0,0).lineTo(-4,10+i%6).stroke({color:0xc7d8d5,width:1,alpha:plan!.storm?.23:.16});
     app.stage.addChild(streak);drawables.push(t=>streak.position.set(((i*73+W*3-t*36%W)%W),(i*109+t*(plan!.storm?165:121))%(H+20)-15));
    }
   }
   if(closed||!drawables.length){dispose();return;}
   node.dataset.ready227="true";start=performance.now();
   const tick=()=>{
    if(closed||!app||!isForeground136())return;
    const t=(performance.now()-start)/1000;
    for(const draw of drawables)draw(t);
    app.render();node.dataset.frames227=String(++frames);
    timer=window.setTimeout(tick,84); // 12 fps soft decoration
   };
   tick();
  }
  // Give native navigation/background/hero priority; avoid decoration on the
  // critical first frame after a journey/room switch.
  timer=window.setTimeout(()=>void begin().catch(dispose),240);
  return dispose;
 },[active,key]);
 return active?<span className="shron227-atmosphere" data-atmosphere227={plan?.id} ref={host} aria-hidden="true"/>:null;
}
