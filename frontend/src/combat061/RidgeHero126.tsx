import {destroyPixiScene139} from "../game/destroyPixiScene139";
import {awaitCombatForeground138,combatFrameBudget138,lightCombat138,shedCombat138,useLightCombat138} from "./combatBudget138";
import {acquirePixiLifecycle136} from "./pixiLifecycle136";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {sceneTextures136} from "./sceneTextures136";
import {useEffect,useRef,useState,type ReactNode} from "react";
import {frame118,key118,loadProps118,loadWardrobe118,paint118,type Gear118} from "./equipment118";
import {leshyComposition179} from "./leshyComposition179";
import {battleRendererWarmPolicy,loadBattleRenderer} from "./rendererWarmup";

export function RidgeHero126({look,action,sequence,reaction,result,fallback,allowMale=false,impactSequence,leshyStage=false}:{
 look:Gear118|null;action?:string;sequence?:number;reaction?:string;result?:string;fallback:ReactNode;allowMale?:boolean;impactSequence?:number;leshyStage?:boolean;
}){
 const host=useRef<HTMLDivElement>(null);
 const lightweight=useLightCombat138();
 const latest=useRef({action,sequence,reaction,result,impactSequence});
 latest.current={action,sequence,reaction,result,impactSequence};
 const [ready,setReady]=useState("");
 const key=!lightweight&&look&&(look.model==="female"||allowMale)?key118(look):"";
 useEffect(()=>{
  if(!key||!look||!host.current||battleRendererWarmPolicy()==="none")return;
  const root=host.current;
  let closed=false;
  const lifetime=new AbortController();
  let release=()=>{};
  const show=()=>{if(!closed)setReady(key)};
  const hide=()=>{if(!closed)setReady("")};
  void (async()=>{
   if(!await awaitCombatForeground138(lifetime.signal))return;
   const p=await loadBattleRenderer();
   if(closed||lightCombat138())return;
   const owned=sceneTextures136(p);
   const load=async(url:string)=>await awaitCombatForeground138(lifetime.signal)?owned.load(url):null;
   release=()=>owned.close();
   const [pack,props]=await Promise.all([loadWardrobe118(p,load,look),loadProps118(look,load)]);
   if(!pack||!props||closed||!await awaitCombatForeground138(lifetime.signal)){owned.close();return;}
   const budget=combatFrameBudget138();
   const app=new p.Application();
   const releaseClocks=acquirePixiLifecycle136(p.Ticker);
   try{await app.init({resizeTo:root,backgroundAlpha:0,autoStart:false,autoDensity:true,
     resolution:Math.min(devicePixelRatio||1,1.5),preference:["canvas"]});}
   catch(e){try{destroyPixiScene139(app)}catch{/* init did not allocate a renderer */}releaseClocks();throw e}
   if(closed){try{destroyPixiScene139(app);}finally{releaseClocks();}return;}
   (app.renderer.events.setTargetElement as (target:HTMLElement|null)=>void).call(app.renderer.events,null);
   root.append(app.canvas);
   let lost=false;
   const reduced=matchMedia("(prefers-reduced-motion: reduce)");
   const created=performance.now();
   let last:number|undefined,lastImpact:number|undefined,impactAt=0,began=created-1500,painted=false;
   let suppressed:number|undefined=latest.current.impactSequence!==undefined?latest.current.sequence:undefined;
   if(suppressed!==undefined)last=suppressed;
   const contextLost=()=>{lost=true;app.stop();hide();};
   const contextBack=()=>{lost=false;if(isForeground136())app.start();show();};
   app.canvas.addEventListener("webglcontextlost",contextLost);
   app.canvas.addEventListener("webglcontextrestored",contextBack);
   const visibility=()=>{
    if(latest.current.impactSequence!==undefined){
     // No hero swing from an accepted command already seen on a previous
     // foreground session; show the current stance on resume.
     suppressed=latest.current.sequence;last=suppressed;began=performance.now()-1500;
    }
    if(!isForeground136()||lost){budget.pause();app.stop();}else app.start();
   };
   const unsubscribe=subscribeForeground136(visibility);visibility();
   release=()=>{owned.stopLoading();unsubscribe();app.canvas.removeEventListener("webglcontextlost",contextLost);app.canvas.removeEventListener("webglcontextrestored",contextBack);try{destroyPixiScene139(app);}finally{owned.close();releaseClocks();}};
   const clothing={body:new p.Sprite(p.Texture.EMPTY),weapon:new p.Sprite(p.Texture.EMPTY),
     shield:new p.Sprite(p.Texture.EMPTY),hand:new p.Sprite(p.Texture.EMPTY)};
   const shade=new p.Graphics().ellipse(0,0,23,5).fill({color:0x101610,alpha:.52});
   app.stage.addChild(shade,clothing.body,clothing.shield,clothing.weapon,clothing.hand);
   app.ticker.maxFPS=30;
   app.ticker.add(()=>{
    if(closed||!root.clientWidth||!root.clientHeight||!isForeground136()||lightCombat138())return;
    const live=latest.current,t=performance.now();
    const c=live.sequence!==undefined&&live.sequence===suppressed?{...live,action:undefined,reaction:undefined}:live;
    if(budget.frame(t)){shedCombat138();return;}
    // Only the confirmed command is handed here. A loaded checkpoint starts idle.
    if(last!==c.sequence){last=c.sequence;began=c.sequence!=null?t:created-1500;}
    if(c.impactSequence!==lastImpact){lastImpact=c.impactSequence;impactAt=t;}
    const age=t-began;
    const hurtAge=c.impactSequence===undefined?age-240:c.impactSequence===c.sequence?t-impactAt:-1;
    const pose=c.result==="defeat"?"fall":
     c.reaction==="damage"&&hurtAge>=0&&hurtAge<410?"hurt":
     c.action==="attack"||c.action==="heavy"?c.action:
     c.action==="guard"||c.action==="cover"?"guard":
     c.action==="dodge"||c.action==="flank"||c.action==="lure"?"dodge":
     age<575&&["tonic","field_wrap","use"].includes(c.action??"")?(c.reaction==="heal"&&age>175?"heal":"consume"):"idle";
    const when=pose==="hurt"?hurtAge:pose==="heal"?age-175:pose==="fall"&&!c.sequence?1500:age;
    const w=root.clientWidth,h=root.clientHeight,layout=leshyStage?leshyComposition179(w,h):undefined;
    const bodyHeight=leshyStage?frame118(pack,look.family,"idle",0,true).body.texture.height/.8:230;
    const k=layout?layout.heroHeight/Math.max(1,bodyHeight):Math.min(w/506,h/795,1.05);
    const x=layout?layout.heroXs[0]:w*.29,y=layout?layout.floor:h*(h>=660?.71:.63);
    const anchor=leshyStage?(look.model==="female"?452:464):450;
    paint118(clothing,pack,look,props,pose,when,x-anchor*k,y-591*k,k,reduced.matches);
    shade.position.set(x,y);shade.scale.set(k);
    if(layout){app.canvas.dataset.leshyHeroHeight=layout.heroHeight.toFixed(2);app.canvas.dataset.leshyFloor=layout.floor.toFixed(2);}
    if(!painted){painted=true;show()}
   });
  })().catch(()=>{release();release=()=>{};hide();});
  return()=>{closed=true;lifetime.abort();release();setReady("")};
 },[key,leshyStage]); // pose and events are carried separately; no canvas restart per turn
 return <><div ref={host} className="ridge-hero126" data-live-heroine={key&&ready===key&&look?.model==="female"?"preset_f_scout_0":undefined} data-live-hero173={allowMale&&key&&ready===key?look?.model:undefined}/>{(!key||ready!==key)&&fallback}</>;
}
