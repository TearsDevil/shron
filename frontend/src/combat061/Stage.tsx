import {useEffect,useRef,useState} from "react";
import type {Pose} from "./api";

const arena="/src/combat061/art/arena.webp";
const boss=(pose:Pose)=>"/src/combat061/art/gatekeeper-"+pose+".webp";
type P={pose:Pose;revision:number;active:boolean};
const poses:Pose[]=["idle","warning","attack","hurt","defend","defeated"];

export function Stage({pose,revision,active}:P){
 const host=useRef<HTMLDivElement>(null);
 const latest=useRef<P>({pose,revision,active});
 latest.current={pose,revision,active};
 const [painted,markPainted]=useState(false);
 const [failed,markFailed]=useState<string[]>([]);
 const sprite=failed.includes(boss(pose))?boss("idle"):boss(pose);
 useEffect(()=>{
   const holder=host.current;
   if(!holder)return;
   let closed=false;
   let stop=()=>{};
   void (async()=>{
    try{
     const {Application,Assets,Sprite,Texture}=await import("pixi.js");
     if(closed)return;
     const app=new Application();
     await app.init({resizeTo:holder,backgroundAlpha:0,antialias:true,autoDensity:true,
       resolution:Math.min(window.devicePixelRatio||1,2),preference:"webgl",powerPreference:"low-power"});
     if(closed){app.destroy(true,{children:true});return;}
     const canvas=app.canvas;
     canvas.setAttribute("aria-hidden","true");
     holder.appendChild(canvas);
     const landscape=new Sprite(Texture.EMPTY), creature=new Sprite(Texture.EMPTY);
     landscape.anchor.set(.5);
     creature.anchor.set(.5,1);
     app.stage.addChild(landscape,creature);
     type T=typeof Texture.EMPTY;
     const assets=new Map<string,Promise<T|null>>();
     const load=(path:string)=>{
       if(!assets.has(path))assets.set(path,Assets.load<T>(path).catch(()=>null));
       return assets.get(path)!;
     };
     void load(arena).then(asset=>{if(!closed&&asset)landscape.texture=asset});
     void load(boss("idle"));
     const idleWarm=window.setTimeout(()=>{if(!closed&&latest.current.active)for(const current of poses)void load(boss(current));},600);
     const reduce=matchMedia("(prefers-reduced-motion: reduce)");
     let assigned="", previous=-1, entered=0, sequence=0;
     const tick=()=>{
       const current=latest.current;
       const url=boss(current.pose);
       if(assigned!==url){
         assigned=url;
         const ticket=++sequence;
         void load(url).then(async next=>next??await load(boss("idle"))).then(texture=>{
           if(closed||ticket!==sequence)return;
           if(texture){creature.texture=texture;markPainted(true)}
           else{creature.texture=Texture.EMPTY;markPainted(false)}
         });
       }
       const w=holder.clientWidth,h=holder.clientHeight;
       if(!w||!h)return;
       const now=performance.now();
       if(previous!==current.revision){entered=now;previous=current.revision;}
       if(landscape.texture!==Texture.EMPTY){
         landscape.position.set(w/2,h/2);
         landscape.scale.set(Math.max(w/landscape.texture.width,h/landscape.texture.height));
       }
       if(creature.texture===Texture.EMPTY)return;
       const elapsed=now-entered,t=Math.max(0,1-elapsed/390);
       const move=reduce.matches?0:current.pose==="attack"?-t*Math.sin(t*Math.PI)*w*.15:
         current.pose==="hurt"?Math.sin(elapsed*.12)*t*9:0;
       const pulse=reduce.matches||!current.active||["attack","hurt","defeated"].includes(current.pose)?0:
         Math.sin(elapsed/(current.pose==="warning"?142:650))*.012;
       const scale=Math.min(w*.76/creature.texture.width,h*.94/creature.texture.height);
       creature.position.set(w*.52+move,h*.985);
       creature.scale.set(scale*(1+pulse));
       creature.alpha=current.pose==="defeated"?.8:1;
     };
     app.ticker.maxFPS=36;
     app.ticker.add(tick);
     stop=()=>{window.clearTimeout(idleWarm);app.ticker.remove(tick);app.destroy(true,{children:true})};
    }catch{if(!closed)markPainted(false)}
   })();
   return()=>{closed=true;stop()};
 },[]);
 return <div className="combat-stage" data-render={painted?"pixi":"fallback"} data-pose={pose} aria-hidden="true">
   <div className="combat-stage-host" ref={host}/>
   {!painted&&<div className="combat-stage-fallback">
     {failed.includes(sprite)?<svg className="fallback-beast" viewBox="0 0 240 240" fill="none">
       <path d="M37 217 49 150 66 137 65 98 52 68 74 75 82 44 101 65 141 65 163 43 171 78 193 71 179 100 177 131 196 147 207 216 185 217 167 191 152 225 91 225 73 191 59 217Z" fill="#222b24" stroke="#616c58" strokeWidth="3" strokeLinejoin="round"/>
       <path d="M76 128 81 173 117 202 154 173 162 129 143 122 131 137 109 137 96 122Z" fill="#394035" stroke="#555845" strokeWidth="2"/>
       <path d="M84 105 111 111 108 116 88 114ZM133 111 158 103 154 113 137 117Z" fill="#edb46c"/>
       <path d="M105 153 126 151 141 160 128 167 112 165Z" fill="#222b24"/>
     </svg>:<img className="fallback-beast" src={sprite} alt="" onError={()=>markFailed(old=>old.includes(sprite)?old:[...old,sprite])}/>}
   </div>}
 </div>
}
