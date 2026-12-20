import {useEffect,useRef,useState,type ReactNode} from "react";
import {key118,loadProps118,loadWardrobe118,paint118,type Gear118} from "./equipment118";
import {battleRendererWarmPolicy,loadBattleRenderer} from "./rendererWarmup";

export function RidgeHero126({look,action,sequence,reaction,result,fallback}:{
 look:Gear118|null;action?:string;sequence?:number;reaction?:string;result?:string;fallback:ReactNode;
}){
 const host=useRef<HTMLDivElement>(null);
 const latest=useRef({action,sequence,reaction,result});
 latest.current={action,sequence,reaction,result};
 const [ready,setReady]=useState("");
 const key=look?.model==="female"?key118(look):"";
 useEffect(()=>{
  if(!key||!look||!host.current||battleRendererWarmPolicy()==="none")return;
  const root=host.current;
  let closed=false;
  let release=()=>{};
  const show=()=>{if(!closed)setReady(key)};
  const hide=()=>{if(!closed)setReady("")};
  void (async()=>{
   const p=await loadBattleRenderer();
   if(closed)return;
   const load=(path:string)=>p.Assets.load<import("pixi.js").Texture>(path).catch(()=>null);
   const [pack,props]=await Promise.all([loadWardrobe118(p,load,look),loadProps118(look,load)]);
   if(!pack||!props||closed)return;
   const app=new p.Application();
   try{await app.init({resizeTo:root,backgroundAlpha:0,autoDensity:true,
     resolution:Math.min(devicePixelRatio||1,2),preference:"webgl",powerPreference:"low-power"});}
   catch(e){try{app.destroy(true,{children:true})}catch{/* init did not allocate a renderer */}throw e}
   if(closed){app.destroy(true,{children:true});return;}
   root.append(app.canvas);
   app.canvas.addEventListener("webglcontextlost",hide);
   app.canvas.addEventListener("webglcontextrestored",show);
   const visibility=()=>{if(document.hidden)app.stop();else app.start();};
   document.addEventListener("visibilitychange",visibility);visibility();
   release=()=>{document.removeEventListener("visibilitychange",visibility);app.canvas.removeEventListener("webglcontextlost",hide);app.canvas.removeEventListener("webglcontextrestored",show);app.destroy(true,{children:true})};
   const clothing={body:new p.Sprite(p.Texture.EMPTY),weapon:new p.Sprite(p.Texture.EMPTY),
     shield:new p.Sprite(p.Texture.EMPTY),hand:new p.Sprite(p.Texture.EMPTY)};
   const shade=new p.Graphics().ellipse(0,0,23,5).fill({color:0x101610,alpha:.52});
   app.stage.addChild(shade,clothing.body,clothing.shield,clothing.weapon,clothing.hand);
   const reduced=matchMedia("(prefers-reduced-motion: reduce)");
   const created=performance.now();
   let last:number|undefined, began=created-1500, painted=false;
   app.ticker.add(()=>{
    if(closed||!root.clientWidth||!root.clientHeight||document.hidden)return;
    const c=latest.current, t=performance.now();
    // Only the confirmed command is handed here. A loaded checkpoint starts idle.
    if(last!==c.sequence){last=c.sequence;began=c.sequence!=null?t:created-1500;}
    const age=t-began;
    const pose=c.result==="defeat"?"fall":
     c.reaction==="damage"&&age>240&&age<650?"hurt":
     c.action==="attack"||c.action==="heavy"?c.action:
     c.action==="guard"||c.action==="cover"?"guard":
     c.action==="dodge"||c.action==="flank"||c.action==="lure"?"dodge":
     age<575&&["tonic","field_wrap","use"].includes(c.action??"")?(c.reaction==="heal"&&age>175?"heal":"consume"):"idle";
    const when=pose==="hurt"?age-240:pose==="heal"?age-175:pose==="fall"&&!c.sequence?1500:age;
    const w=root.clientWidth,h=root.clientHeight,k=Math.min(w/506,h/795,1.05);
    const x=w*.29,y=h*(h>=660?.71:.63);
    paint118(clothing,pack,look,props,pose,when,x-450*k,y-591*k,k,reduced.matches);
    shade.position.set(x,y);shade.scale.set(k);
    if(!painted){painted=true;show()}
   });
  })().catch(hide);
  return()=>{closed=true;release();setReady("")};
 },[key]); // pose and events are carried separately; no canvas restart per turn
 return <><div ref={host} className="ridge-hero126" data-live-heroine={key&&ready===key?"preset_f_scout_0":undefined}/>{(!key||ready!==key)&&fallback}</>;
}
