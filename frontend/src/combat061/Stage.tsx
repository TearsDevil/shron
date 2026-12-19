import {ApprovedHero099,hasApprovedHero099} from "../hero099/HeroRig099";
import type {Look099} from "../hero099/rig099";
import {useVisualRig099} from "../ui/useHeroLook099";
import {useEffect,useLayoutEffect,useRef,useState,type CSSProperties} from "react";
import type {ActionId,EnemyArtId,Pose} from "./api";

import {enemyFrame,uniqueFrames} from "./enemyArt063";
import {heldWeapon,heldShield,heroFrame,type HeroIdentity,type HeroPose} from "./heroArt063";

import {currentEnemyPose,rigPoses,rigLayerOrder} from "./heroLayers";
import {loadBattleRenderer} from "./rendererWarmup";

import arena from "./art/arena.webp?url";
type P={fullScene?:boolean;enemy:EnemyArtId;pose:Pose;warning?:boolean;hero:HeroIdentity;look?:Look099;heroPose:HeroPose;revision:number;active:boolean;heroAction?:ActionId;heroDamaged?:boolean;heroHealed?:boolean;reactionId?:string;onVisualReady?:()=>void};

export function Stage({fullScene,enemy,pose,warning,hero:identity,look,heroPose,revision,active,heroAction,heroDamaged,heroHealed,reactionId,onVisualReady}:P){
 const host=useRef<HTMLDivElement>(null);
 const [expired,expire]=useState<string>();
 const actionKey=JSON.stringify([revision,reactionId,heroAction,heroPose]);
 const visibleHero=active||pose==="defeated"||heroPose==="defeated";
 const candidate=look&&visibleHero?look:undefined;
 const hasRig=!!candidate&&hasApprovedHero099(candidate,heroPose);
 const staticHeroPose=(expired===actionKey&&heroPose!=="defeated"&&heroPose!=="windup")?"idle":heroPose;
 const approved=useVisualRig099(candidate,staticHeroPose);
 const rigLive=useRef(false);
 rigLive.current=approved.shown;
 const applyRig=useRef<(shown:boolean)=>void>();
 useLayoutEffect(()=>applyRig.current?.(approved.shown),[approved.shown]);
 useEffect(()=>{
  if(!hasRig||heroPose==="idle"||heroPose==="windup"||heroPose==="defeated")return;
  const timer=window.setTimeout(()=>expire(actionKey),440);
  return ()=>window.clearTimeout(timer);
 },[hasRig,heroPose,actionKey]);
 const latest=useRef<P>({fullScene,enemy,pose,warning,hero:identity,look,heroPose,revision,active,heroAction,heroDamaged,heroHealed,reactionId,onVisualReady});
 latest.current={fullScene,enemy,pose,warning,hero:identity,look,heroPose,revision,active,heroAction,heroDamaged,heroHealed,reactionId,onVisualReady};
 const [painted,markPainted]=useState(false);
 const [actorPainted,markActorPainted]=useState(false);
 const [held,setHeld]=useState<string>();
 const [shieldHeld,setShieldHeld]=useState<string>();
 const [failed,markFailed]=useState<string[]>([]);
 const heroFallback=heroFrame(identity,"right",heroPose);
 const fallbackWeapon=heldWeapon(identity,heroFallback), fallbackShield=heldShield(identity,heroFallback);
 const staticPose=currentEnemyPose(pose,active,!!heroAction);
 const fallbackPose:Pose=enemy==="pilot_marsh_hunter"&&staticPose==="warning"||failed.includes(enemyFrame(enemy,staticPose).url)?"idle":staticPose;
 const telegraph=enemy==="pilot_marsh_hunter"&&active&&warning&&!heroAction;
 const {url:sprite,ground:[gx,gy],size}=enemyFrame(enemy,fallbackPose);
 useEffect(()=>{
   const holder=host.current;
   if(!holder)return;
   let closed=false;
   let stop=()=>{};
   void (async()=>{
    try{
     const {Application,Assets,Container,Graphics,Sprite,Texture}=await loadBattleRenderer();
     if(closed)return;
     const app=new Application();
     try{await app.init({resizeTo:holder,backgroundAlpha:0,antialias:true,autoDensity:true,
       resolution:Math.min(window.devicePixelRatio||1,2),preference:"webgl",powerPreference:"low-power"});}catch(error){try{app.destroy(true,{children:true});}catch{/* init may not have allocated a renderer */}throw error;}
     if(closed){app.destroy(true,{children:true});return;}
     const canvas=app.canvas;
     canvas.setAttribute("aria-hidden","true");
     holder.appendChild(canvas);
     stop=()=>app.destroy(true,{children:true});
     const landscape=new Sprite(Texture.EMPTY), creature=new Sprite(Texture.EMPTY),hero=new Sprite(Texture.EMPTY);
     landscape.anchor.set(.5);
     creature.anchor.set(.5,1);
     hero.anchor.set(.5,1);
     const actor=new Container(), weapon=new Sprite(Texture.EMPTY), shield=new Sprite(Texture.EMPTY);
     applyRig.current=shown=>{actor.renderable=!shown;};
     applyRig.current(rigLive.current);
     weapon.anchor.set(.5,.82);
     shield.anchor.set(.5);
     const creatureShade=new Graphics().ellipse(0,0,27,5).fill({color:0x10140e,alpha:.44});
     const heroShade=new Graphics().ellipse(0,0,24,6).fill({color:0x11130d,alpha:.49});
     creatureShade.visible=false;heroShade.visible=false;
     const rig=Object.fromEntries(rigLayerOrder.map(slot=>[slot,new Container()]));
     actor.addChild(...rigLayerOrder.map(slot=>rig[slot]));
     rig.body.addChild(hero);rig.weapon.addChild(weapon);rig.shield.addChild(shield);
     app.stage.addChild(landscape,creatureShade,heroShade,creature,actor);
     let rigArt=heroFallback;
     let heroUrl="", heroTicket=0,weaponUrl="",weaponTicket=0,shieldUrl="",shieldTicket=0;

     type T=typeof Texture.EMPTY;
     const assets=new Map<string,Promise<T|null>>();
     const load=(path:string)=>{
       if(!assets.has(path))assets.set(path,Assets.load<T>(path).catch(()=>null));
       return assets.get(path)!;
     };
     let arenaRequested=false;
     const loadArena=()=>{
       if(closed||arenaRequested)return;
       arenaRequested=true;
       void load(arena).then(asset=>{if(!closed&&asset)landscape.texture=asset});
     };
     // A failed or hung core texture must never suppress unrelated art forever.
     const arenaDeadline=window.setTimeout(loadArena,8000);
     let warmed:EnemyArtId|undefined, warmTimer:number|undefined, visualSent=false;
     let coreFrame=0;
     const optionalWarm=()=>{
       const link=(navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string}}).connection;
       return !document.hidden&&!link?.saveData&&!/^(slow-)?[23]g$/.test(link?.effectiveType??"");
     };
     const reduce=matchMedia("(prefers-reduced-motion: reduce)");
     let assigned="", rendered:Pose="idle", previous=-1, entered=0, sequence=0, reacted=0;
     let previousEvent:string|undefined;
     let actorWasPainted=false;
     const tick=()=>{
       const current=latest.current;
       const now=performance.now();
       if(previous!==current.revision){entered=now;previous=current.revision;}
       const authenticatedPose=currentEnemyPose(current.pose,current.active,!!current.heroAction);
       const visiblePose=current.enemy!=="gatekeeper"&&current.active&&current.warning&&now-entered>425?"warning":authenticatedPose;
       const stablePose:Pose=current.enemy==="pilot_marsh_hunter"&&visiblePose==="warning"?"idle":visiblePose;
       const url=enemyFrame(current.enemy,stablePose).url;
       const painting=current.enemy+":"+stablePose;
       if(assigned!==painting){
         assigned=painting;
         const ticket=++sequence;
         void load(url).then(async next=>next?[next,stablePose] as const:[await load(enemyFrame(current.enemy,"idle").url),"idle"] as const).then(([texture,shownPose])=>{
           if(closed||ticket!==sequence)return;
           if(texture){creature.texture=texture;rendered=shownPose;markPainted(true)}
           else{creature.texture=Texture.EMPTY;markPainted(false);loadArena()}
         });
       }
       const w=holder.clientWidth,h=holder.clientHeight;
       if(!w||!h)return;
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
       const selectedPose=(current.reactionId&&responseTime<440)||heroTime<440||current.heroPose==="defeated"||current.heroPose==="windup"?current.heroPose:"idle";
       const poseRig=rigPoses[selectedPose];
       const motion=reduce.matches?0:selectedPose==="defeated"?1:selectedPose==="windup"?.72:
         selectedPose==="hurt"||selectedPose==="heal"?response:push*2.4;
       const heroArtwork=heroFrame(current.hero,"right",selectedPose);
       if(heroUrl!==heroArtwork.url){
         heroUrl=heroArtwork.url;
         const ticket=++heroTicket;
         // Keep the last usable pose while the new frame decodes.
         void load(heroUrl).then(async next=>next?{texture:next,art:heroArtwork}:{
           texture:await load(heroFrame({model:"neutral",weapon:null,shield:null},"right","idle").url),
           art:heroFrame({model:"neutral",weapon:null,shield:null},"right","idle")
         }).then(({texture,art})=>{
           if(closed||ticket!==heroTicket)return;
           if(texture){
             hero.texture=texture;
             rigArt=art;
             hero.anchor.set(art.ground[0]/art.width,art.ground[1]/art.height);
           }else loadArena();
         });
       }
       const heldArt=heldWeapon(current.hero,rigArt);
       if(weaponUrl!==(heldArt?.url??"")){
         weaponUrl=heldArt?.url??"";
         weapon.texture=Texture.EMPTY;setHeld(undefined);
         const t=++weaponTicket;
         if(heldArt)void load(heldArt.url).then(texture=>{
           if(closed||t!==weaponTicket)return;
           if(texture){weapon.texture=texture;setHeld(heldArt.code)}
           else loadArena();
         });
       }
       const shieldArt=heldShield(current.hero,rigArt);
       if(shieldUrl!==(shieldArt?.url??"")){
         shieldUrl=shieldArt?.url??"";
         shield.texture=Texture.EMPTY;setShieldHeld(undefined);
         const t=++shieldTicket;
         if(shieldArt)void load(shieldArt.url).then(texture=>{
           if(closed||t!==shieldTicket)return;
           if(texture){shield.texture=texture;setShieldHeld(shieldArt.code)}
           else loadArena();
         });
       }
       actor.visible=(current.active||current.pose==="defeated"||current.heroPose==="defeated")&&hero.texture!==Texture.EMPTY;
       actor.renderable=!rigLive.current;
       heroShade.visible=actor.visible;
       if(actorWasPainted!==actor.visible){actorWasPainted=actor.visible;markActorPainted(actor.visible)}
       if(actor.visible){
         const groundY=current.fullScene?(h>=660?.72:.65):.96;
         actor.position.set(w*.21+(motion*w*poseRig.x)+(current.heroDamaged?Math.sin(responseTime*.12)*response*7:0),h*groundY);
         actor.scale.set(Math.min(w*.36/hero.texture.width,h*.55/hero.texture.height)*rigArt.scale*(1+push*(attacking?.08:0)));
         actor.rotation=motion*poseRig.angle;
         heroShade.position.set(actor.x,actor.y);
         heroShade.scale.set(Math.max(.55,Math.min(1,w/390)));
         hero.tint=response>0&&current.heroHealed?0xc1ebc4:response>0&&current.heroDamaged?0xffb7a0:0xffffff;
         weapon.visible=!!heldArt&&weapon.texture!==Texture.EMPTY;
         if(heldArt&&weapon.visible){
           weapon.position.set(heldArt.x-rigArt.ground[0],heldArt.y-rigArt.ground[1]);
           weapon.scale.set(heldArt.scale);
           weapon.rotation=heldArt.angle+motion*poseRig.weapon;
         }
         shield.visible=!!shieldArt&&shield.texture!==Texture.EMPTY;
         if(shieldArt&&shield.visible){
           shield.position.set(shieldArt.x-rigArt.ground[0],shieldArt.y-rigArt.ground[1]);
           shield.scale.set(shieldArt.scale);
           shield.rotation=shieldArt.angle+motion*poseRig.shield;
         }
       }
       if(creature.texture===Texture.EMPTY)return;
       // The current opponent, hero and actual gear outrank scenery and
       // subsequent poses. Fallback layout remains usable while these load.
       const essential=rigLive.current||!!actor.visible&&(!heldArt||weapon.visible)&&(!shieldArt||shield.visible);
       if(essential&&!visualSent){
         visualSent=true;
         coreFrame=window.requestAnimationFrame(()=>{if(!closed)latest.current.onVisualReady?.()});
       }
       if(essential){window.clearTimeout(arenaDeadline);loadArena();}
       if(essential&&current.active&&warmed!==current.enemy&&optionalWarm()){
         warmed=current.enemy;
         const enemy=warmed;
         window.clearTimeout(warmTimer);
         warmTimer=window.setTimeout(()=>{
           if(closed||latest.current.enemy!==enemy||!optionalWarm())return;
           for(const path of uniqueFrames(enemy))if(enemy!=="pilot_marsh_hunter"||path!==enemyFrame(enemy,"warning").url)void load(path);
         },900);
       }
       const elapsed=now-entered,t=Math.max(0,1-elapsed/390);
       const move=reduce.matches||!current.heroAction?0:rendered==="attack"?-t*Math.sin(t*Math.PI)*w*.15:
         rendered==="hurt"?Math.sin(elapsed*.12)*t*9:0;
       const pulse=reduce.matches||!current.active||["attack","hurt","defeated"].includes(current.pose)?0:
         Math.sin(elapsed/(current.pose==="warning"?142:650))*.012;
       const {ground,bounds,size}=enemyFrame(current.enemy,rendered);
       const scale=Math.min(w*.68/512,h*.61/512)*size;
       const onGround=current.fullScene?h*(h>=660?.66:.59):rendered==="defeated"?h*.88:h*.81;
       // Constrain the actual occupied pixels, not the transparent square.
       const minX=5+(ground[0]-bounds[0])*scale,maxX=w-5-(bounds[2]-ground[0])*scale;
       const x=Math.max(minX,Math.min(maxX,w*.68+move));
       creature.anchor.set(ground[0]/512,ground[1]/512);
       creature.position.set(x,onGround);
       creatureShade.visible=true;
       creatureShade.position.set(x,onGround);
       creatureShade.scale.set(Math.max(.48,Math.min(1.25,w/390)));
       creature.scale.set(scale*(1+pulse));
       creature.alpha=rendered==="defeated"?.92:1;
       creature.tint=current.enemy==="pilot_marsh_hunter"&&current.active&&current.warning&&!current.heroAction?0xffd3a0:0xffffff;
     };
     app.ticker.maxFPS=36;
     app.ticker.add(tick);
     stop=()=>{window.clearTimeout(arenaDeadline);window.clearTimeout(warmTimer);window.cancelAnimationFrame(coreFrame);app.ticker.remove(tick);app.destroy(true,{children:true})};
    }catch{if(!closed){stop();stop=()=>{};markPainted(false);markActorPainted(false)}}
   })();
   return()=>{closed=true;applyRig.current=undefined;stop()};
 },[]);
 return <div className="combat-stage" data-scene-full={fullScene||undefined} data-render={painted?"pixi":"fallback"} data-pose={staticPose} data-telegraph={telegraph||undefined} data-active={active||pose==="defeated"} data-hero-action={heroAction} data-hero-pose={heroPose} data-held-weapon={painted?held:undefined} data-held-shield={painted?shieldHeld:undefined} aria-hidden="true">
   <div className="combat-stage-host" ref={host}/>
   {candidate&&approved.key&&<ApprovedHero099 key={approved.key} look={candidate} pose={staticHeroPose} className="combat-hero-rig099" onReady={approved.onReady}/>}
   {(!painted||!actorPainted&&!approved.shown)&&<div className="combat-stage-fallback">
     {!painted&&(failed.includes(sprite)?<svg className="fallback-beast" viewBox="0 0 240 240" fill="none">
       <path d="M37 217 49 150 66 137 65 98 52 68 74 75 82 44 101 65 141 65 163 43 171 78 193 71 179 100 177 131 196 147 207 216 185 217 167 191 152 225 91 225 73 191 59 217Z" fill="#222b24" stroke="#616c58" strokeWidth="3" strokeLinejoin="round"/>
       <path d="M76 128 81 173 117 202 154 173 162 129 143 122 131 137 109 137 96 122Z" fill="#394035" stroke="#555845" strokeWidth="2"/>
       <path d="M84 105 111 111 108 116 88 114ZM133 111 158 103 154 113 137 117Z" fill="#edb46c"/>
       <path d="M105 153 126 151 141 160 128 167 112 165Z" fill="#222b24"/>
     </svg>:<img className="fallback-beast" style={{"--ground-x":gx/512,"--ground-y":gy/512,"--beast-size":size} as CSSProperties} src={sprite} alt="" decoding="async" fetchPriority="high" onError={()=>markFailed(old=>old.includes(sprite)?old:[...old,sprite])}/>)}
     {!actorPainted&&!approved.shown&&visibleHero&&<span key={revision} className="combat-hero-fallback">
       <img className="combat-hero-body" src={heroFallback.url} alt=""/>
       {fallbackWeapon&&<img className="combat-held-fallback" data-weapon={fallbackWeapon.code} src={fallbackWeapon.url}
        style={{"--held-angle":`${fallbackWeapon.angle}rad`} as CSSProperties} alt=""/>}
       {fallbackShield&&<img className="combat-held-shield" data-shield={fallbackShield.code} src={fallbackShield.url} alt=""/>}
     </span>}
   </div>}
 </div>
}
