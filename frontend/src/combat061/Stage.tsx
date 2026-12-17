import {useEffect,useRef,useState,type CSSProperties} from "react";
import type {ActionId,Pose} from "./api";

import {bossGeometry} from "./arenaGeometry";
import {heroSheet} from "./Prep";

const arena="/src/combat061/art/arena.webp";
const boss=(pose:Pose)=>"/src/combat061/art/gatekeeper-"+pose+".webp";
type P={pose:Pose;revision:number;active:boolean;heroAction?:ActionId;heroDamaged?:boolean;heroHealed?:boolean;reactionId?:string};
const poses:Pose[]=["idle","warning","attack","hurt","defend","defeated"];

export function Stage({pose,revision,active,heroAction,heroDamaged,heroHealed,reactionId}:P){
 const host=useRef<HTMLDivElement>(null);
 const latest=useRef<P>({pose,revision,active,heroAction,heroDamaged,heroHealed,reactionId});
 latest.current={pose,revision,active,heroAction,heroDamaged,heroHealed,reactionId};
 const [painted,markPainted]=useState(false);
 const [failed,markFailed]=useState<string[]>([]);
 const fallbackPose=failed.includes(boss(pose))?"idle":pose;
 const sprite=boss(fallbackPose);
 const [gx,gy]=bossGeometry[fallbackPose].ground;
 useEffect(()=>{
   const holder=host.current;
   if(!holder)return;
   let closed=false;
   let stop=()=>{};
   void (async()=>{
    try{
     const {Application,Assets,Rectangle,Sprite,Texture}=await import("pixi.js");
     if(closed)return;
     const app=new Application();
     await app.init({resizeTo:holder,backgroundAlpha:0,antialias:true,autoDensity:true,
       resolution:Math.min(window.devicePixelRatio||1,2),preference:"webgl",powerPreference:"low-power"});
     if(closed){app.destroy(true,{children:true});return;}
     const canvas=app.canvas;
     canvas.setAttribute("aria-hidden","true");
     holder.appendChild(canvas);
     const landscape=new Sprite(Texture.EMPTY), creature=new Sprite(Texture.EMPTY),hero=new Sprite(Texture.EMPTY);
     landscape.anchor.set(.5);
     creature.anchor.set(.5,1);
     hero.anchor.set(.5,1);
     app.stage.addChild(landscape,creature,hero);
     let heroFrames:InstanceType<typeof Texture>[]=[];

     type T=typeof Texture.EMPTY;
     const assets=new Map<string,Promise<T|null>>();
     const load=(path:string)=>{
       if(!assets.has(path))assets.set(path,Assets.load<T>(path).catch(()=>null));
       return assets.get(path)!;
     };
     void load(heroSheet).then(atlas=>{
       if(closed||!atlas)return;
       const frameWidth=atlas.width/4;
       heroFrames=[0,1,2,3].map(i=>new Texture({source:atlas.source,frame:new Rectangle(i*frameWidth,0,frameWidth,atlas.height)}));
     });
     void load(arena).then(asset=>{if(!closed&&asset)landscape.texture=asset});
     void load(boss("idle"));
     const idleWarm=window.setTimeout(()=>{if(!closed&&latest.current.active)for(const current of poses)void load(boss(current));},600);
     const reduce=matchMedia("(prefers-reduced-motion: reduce)");
     let assigned="", rendered:Pose="idle", previous=-1, entered=0, sequence=0, reacted=0;
     let previousEvent:string|undefined;
     const tick=()=>{
       const current=latest.current;
       const url=boss(current.pose);
       if(assigned!==url){
         assigned=url;
         const ticket=++sequence;
         void load(url).then(async next=>next?[next,current.pose] as const:[await load(boss("idle")),"idle"] as const).then(([texture,shownPose])=>{
           if(closed||ticket!==sequence)return;
           if(texture){creature.texture=texture;rendered=shownPose;markPainted(true)}
           else{creature.texture=Texture.EMPTY;markPainted(false)}
         });
       }
       const w=holder.clientWidth,h=holder.clientHeight;
       if(!w||!h)return;
       const now=performance.now();
       if(previous!==current.revision){entered=now;previous=current.revision;}
       if(previousEvent!==current.reactionId){previousEvent=current.reactionId;reacted=now;}
       if(landscape.texture!==Texture.EMPTY){
         landscape.position.set(w/2,h/2);
         landscape.scale.set(Math.max(w/landscape.texture.width,h/landscape.texture.height));
       }
       const heroTime=now-entered;
       const wind=reduce.matches?0:Math.max(0,1-heroTime/420);
       const push=wind*Math.sin(wind*Math.PI);
       const responseTime=now-reacted;
       const response=reduce.matches||!current.reactionId?0:Math.max(0,1-responseTime/340);
       const attacking=current.heroAction==="attack"||current.heroAction==="heavy";
       const using=current.heroAction==="tonic"||current.heroAction==="use";
       if(heroFrames.length){
         const frame=!reduce.matches&&wind>0?(attacking?3:current.heroAction==="dodge"?2:current.heroAction==="guard"||using?1:0):0;
         hero.texture=heroFrames[frame];
         hero.visible=current.active||current.pose==="defeated";
         hero.position.set(w*.21+(attacking?push*w*.23:current.heroAction==="dodge"?-push*w*.17:0)+(current.heroDamaged?Math.sin(responseTime*.12)*response*7:0),h*.99);
         hero.scale.set(Math.min(w*.46/hero.texture.width,h*.62/hero.texture.height)*(1+push*(attacking?.1:0)));
         hero.rotation=current.heroAction==="guard"?-push*.14:using?push*.08:0;
         hero.tint=response>0&&current.heroHealed?0xc1ebc4:response>0&&current.heroDamaged?0xffb7a0:0xffffff;
       }
       if(creature.texture===Texture.EMPTY)return;
       const elapsed=now-entered,t=Math.max(0,1-elapsed/390);
       const move=reduce.matches||!current.heroAction?0:rendered==="attack"?-t*Math.sin(t*Math.PI)*w*.15:
         rendered==="hurt"?Math.sin(elapsed*.12)*t*9:0;
       const pulse=reduce.matches||!current.active||["attack","hurt","defeated"].includes(current.pose)?0:
         Math.sin(elapsed/(current.pose==="warning"?142:650))*.012;
       const {ground,bounds}=bossGeometry[rendered];
       const scale=Math.min(w*.68/512,h*.61/512);
       const onGround=rendered==="defeated"?h*.88:h*.81;
       // Constrain the actual occupied pixels, not the transparent square.
       const minX=5+(ground[0]-bounds[0])*scale,maxX=w-5-(bounds[2]-ground[0])*scale;
       const x=Math.max(minX,Math.min(maxX,w*.68+move));
       creature.anchor.set(ground[0]/512,ground[1]/512);
       creature.position.set(x,onGround);
       creature.scale.set(scale*(1+pulse));
       creature.alpha=rendered==="defeated"?.92:1;
     };
     app.ticker.maxFPS=36;
     app.ticker.add(tick);
     stop=()=>{window.clearTimeout(idleWarm);app.ticker.remove(tick);app.destroy(true,{children:true});heroFrames.forEach(frame=>frame.destroy(false))};
    }catch{if(!closed)markPainted(false)}
   })();
   return()=>{closed=true;stop()};
 },[]);
 return <div className="combat-stage" data-render={painted?"pixi":"fallback"} data-pose={pose} data-active={active||pose==="defeated"} data-hero-action={heroAction} aria-hidden="true">
   <div className="combat-stage-host" ref={host}/>
   {!painted&&<div className="combat-stage-fallback">
     {failed.includes(sprite)?<svg className="fallback-beast" viewBox="0 0 240 240" fill="none">
       <path d="M37 217 49 150 66 137 65 98 52 68 74 75 82 44 101 65 141 65 163 43 171 78 193 71 179 100 177 131 196 147 207 216 185 217 167 191 152 225 91 225 73 191 59 217Z" fill="#222b24" stroke="#616c58" strokeWidth="3" strokeLinejoin="round"/>
       <path d="M76 128 81 173 117 202 154 173 162 129 143 122 131 137 109 137 96 122Z" fill="#394035" stroke="#555845" strokeWidth="2"/>
       <path d="M84 105 111 111 108 116 88 114ZM133 111 158 103 154 113 137 117Z" fill="#edb46c"/>
       <path d="M105 153 126 151 141 160 128 167 112 165Z" fill="#222b24"/>
     </svg>:<img className="fallback-beast" style={{"--ground-x":gx/512,"--ground-y":gy/512} as CSSProperties} src={sprite} alt="" onError={()=>markFailed(old=>old.includes(sprite)?old:[...old,sprite])}/>}
     {(active||pose==="defeated")&&<span key={revision} className="combat-hero-fallback"/>}
   </div>}
 </div>
}
