import {cartArena230} from "./cartArena230";
import {shishigaBeat154,type ShishigaOutcome154} from "./shishiga154";
import {bellBeat151} from "./bellringer151";
import {gateArenaPoster140,gateIdlePoster140} from "./gateRestore140";
import {gateBeat140,phase140} from "./gatekeeper140";
import {destroyPixiScene139} from "../game/destroyPixiScene139";
import {awaitCombatForeground138,combatFrameBudget138,lightCombat138,shedCombat138,useLightCombat138} from "./combatBudget138";
import {acquirePixiLifecycle136} from "./pixiLifecycle136";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {sceneTextures136} from "./sceneTextures136";
import {lazy,Suspense,useEffect,useLayoutEffect,useRef,useState,type CSSProperties} from "react";
import type {ActionId,EnemyArtId,Pose} from "./api";

import {enemyFrame,uniqueFrames} from "./enemyArt063";
import {heldWeapon,heldShield,heroFrame,type HeroIdentity,type HeroPose} from "./heroArt063";

import {currentEnemyPose,rigPoses,rigLayerOrder} from "./heroLayers";
import {loadBattleRenderer} from "./rendererWarmup";

import {bellringer151,gatekeeper140,buildLiving117,livingPlayback117,paintLiving117,visual117,liveEnemy119,type LiveEnemy119,type LivingCue} from "./living117";
import {heroinePose120} from "./heroine120";
import {wardrobePath118,loadWardrobe118,loadProps118,key118,paint118,type Gear118,type PropTextures118,type Wardrobe118} from "./equipment118";
import arena from "./art/arena.webp?url";
import {rigModel179d} from "./hero179dModel";
import type {Hero179dKit} from "./hero179d";
import {stageCue186,stageHeroLayout186,stageStaticBox186} from "./stageHero186";
const Rig186=lazy(()=>import("./hero179d").then(m=>({default:m.HeroRig179d})));
type P={heroKit?:Hero179dKit;death?:boolean;shishigaDuel?:boolean;shishigaOutcome?:ShishigaOutcome154;bossPhase?:number;enemyIntent?:string;fullScene?:boolean;enemy?:EnemyArtId;pose:Pose;warning?:boolean;hero:HeroIdentity;heroPose:HeroPose;revision:number;active:boolean;heroAction?:ActionId;heroDamaged?:boolean;heroHealed?:boolean;reactionId?:string;onVisualReady?:()=>void;livingHero?:boolean;livingLook?:Gear118|null;livingCue?:LivingCue;result?:"victory"|"defeat"};

export function Stage({heroKit,death,shishigaDuel,shishigaOutcome,bossPhase,enemyIntent,fullScene,enemy,pose,warning,hero:identity,heroPose,revision,active,heroAction,heroDamaged,heroHealed,reactionId,onVisualReady,livingHero,livingLook,livingCue,result}:P){
 const host=useRef<HTMLDivElement>(null);
 const lightweight=useLightCombat138();
 const exact=!!heroKit&&!!rigModel179d(identity.model,identity.preset)&&(active||!!result);
 const [size,setSize]=useState({w:0,h:0}),[foeLive186,setFoeLive186]=useState(false);
 useLayoutEffect(()=>{
  if(!host.current||!exact)return;
  const node=host.current,measure=()=>setSize(old=>old.w===node.clientWidth&&old.h===node.clientHeight?old:{w:node.clientWidth,h:node.clientHeight});
  measure();const r=new ResizeObserver(measure);r.observe(node);return()=>r.disconnect();
 },[exact]);
 const cueClock=useRef({key:livingCue?.key,at:performance.now()});
 if(cueClock.current.key!==livingCue?.key)cueClock.current={key:livingCue?.key,at:performance.now()};
 const rigCue=stageCue186(livingCue,revision,cueClock.current.at,(heroKit?.shield?.condition??0)>0,result,death,enemy??"shishiga");
 // The opening duel owns its illustration and static opponent. Its optional
 // rig shares this D6 renderer, without issuing any other arena requests.
 const heroOnly=enemy===undefined;
 const bellScene=enemy==="deaf_bellringer"&&fullScene;
 const gateScene=gatekeeper140&&fullScene&&enemy==="gatekeeper";
 const [gatePoseLoaded,setGatePoseLoaded]=useState<string>();
 const latest=useRef<P>({shishigaDuel,shishigaOutcome,bossPhase,enemyIntent,fullScene,enemy,pose,warning,hero:identity,heroPose,revision,active,heroAction,heroDamaged,heroHealed,reactionId,onVisualReady,livingHero,livingLook,livingCue,result});
 latest.current={shishigaDuel,shishigaOutcome,bossPhase,enemyIntent,fullScene,enemy,pose,warning,hero:identity,heroPose,revision,active,heroAction,heroDamaged,heroHealed,reactionId,onVisualReady,livingHero,livingLook,livingCue,result};
 const [painted,markPainted]=useState(false);
 const [actorPainted,markActorPainted]=useState(false);
 const [held,setHeld]=useState<string>();
 const [shieldHeld,setShieldHeld]=useState<string>();
 const [failed,markFailed]=useState<string[]>([]);
 useEffect(()=>{
   // The story normally starts combat music on first paint.
   if(!lightweight||!onVisualReady||!isForeground136())return;
   const frame=requestAnimationFrame(()=>latest.current.onVisualReady?.());
   return()=>cancelAnimationFrame(frame);
 },[lightweight,onVisualReady]);
 const heroFallback=heroFrame(identity,"right",heroPose);
 const fallbackWeapon=heldWeapon(identity,heroFallback), fallbackShield=heldShield(identity,heroFallback);
 const staticPose=currentEnemyPose(pose,active,!!heroAction);
 const fallbackPose:Pose=enemy==="pilot_marsh_hunter"&&staticPose==="warning"||enemy&&failed.includes(enemyFrame(enemy,staticPose,bossPhase).url)?"idle":staticPose;
 const telegraph=enemy==="pilot_marsh_hunter"&&active&&warning&&!heroAction;
 const frame=enemy?enemyFrame(enemy,fallbackPose,bossPhase):undefined;
 const sprite=frame?.url;
 useEffect(()=>{
   const holder=host.current;
   if(!holder||lightweight){setFoeLive186(false);return;}
   let closed=false;
   const lifetime=new AbortController();
   let stop=()=>{};
   void (async()=>{
    try{
     if(!await awaitCombatForeground138(lifetime.signal))return;
     const pixi=await loadBattleRenderer();
     if(!await awaitCombatForeground138(lifetime.signal))return;
     const {Application,Container,Graphics,Sprite,Texture,Ticker}=pixi;
     if(closed||lightCombat138())return;
     const timingBudget=combatFrameBudget138();
     const app=new Application();
     const releaseClocks=acquirePixiLifecycle136(Ticker);
     try{await app.init({resizeTo:holder,backgroundAlpha:0,autoStart:false,antialias:false,autoDensity:true,
       resolution:Math.min(window.devicePixelRatio||1,1.5),preference:["canvas"]});}catch(error){try{destroyPixiScene139(app);}catch{/* init may not have allocated a renderer */}releaseClocks();throw error;}
     if(closed){try{destroyPixiScene139(app);}finally{releaseClocks();}return;}
     const canvas=app.canvas;
     canvas.setAttribute("aria-hidden","true");
     (app.renderer.events.setTargetElement as (target:HTMLElement|null)=>void).call(app.renderer.events,null);
     holder.appendChild(canvas);
     let contextLost=false;const contextLostListener=()=>{contextLost=true;app.stop();markPainted(false);markActorPainted(false);setFoeLive186(false);delete holder.dataset.live117;delete holder.dataset.live118Kit;delete holder.dataset.bellClip151;delete holder.dataset.shishigaClip154;};
     const contextBack=()=>{contextLost=false;markPainted(creature.texture!==Texture.EMPTY);markActorPainted(hero.texture!==Texture.EMPTY);motionState="";kitShown="";if(isForeground136())app.start();};
     canvas.addEventListener("webglcontextlost",contextLostListener);
     canvas.addEventListener("webglcontextrestored",contextBack);
     const owned=sceneTextures136(pixi);
     const load=owned.load;
     const loadAtlas=async(url:string)=>await awaitCombatForeground138(lifetime.signal)?load(url):null;
     stop=()=>{owned.stopLoading();try{destroyPixiScene139(app);}finally{owned.close();releaseClocks();}};
     const landscape=new Sprite(Texture.EMPTY), creature=new Sprite(Texture.EMPTY),hero=new Sprite(Texture.EMPTY);
     landscape.anchor.set(.5);
     creature.anchor.set(.5,1);
     hero.anchor.set(.5,1);
     const actor=new Container(), weapon=new Sprite(Texture.EMPTY), shield=new Sprite(Texture.EMPTY);
     weapon.anchor.set(.5,.82);
     shield.anchor.set(.5);
     const creatureShade=new Graphics().ellipse(0,0,27,5).fill({color:0x10140e,alpha:.44});
     const heroShade=new Graphics().ellipse(0,0,24,6).fill({color:0x11130d,alpha:.49});
     creatureShade.visible=false;heroShade.visible=false;
     const rig=Object.fromEntries(rigLayerOrder.map(slot=>[slot,new Container()]));
     actor.addChild(...rigLayerOrder.map(slot=>rig[slot]));
     rig.body.addChild(hero);rig.weapon.addChild(weapon);rig.shield.addChild(shield);
     const movingHero=new Sprite(Texture.EMPTY),movingFoe=new Sprite(Texture.EMPTY),livingFx=new Graphics();
     movingHero.visible=movingFoe.visible=false;
     const layeredHero=new Container();
     const clothing={body:new Sprite(Texture.EMPTY),weapon:new Sprite(Texture.EMPTY),shield:new Sprite(Texture.EMPTY),hand:new Sprite(Texture.EMPTY)};
     layeredHero.addChild(clothing.body,clothing.shield,clothing.weapon,clothing.hand);
     layeredHero.visible=false;
     let wardrobe:Wardrobe118|null=null, wardrobeRequested="", dressing:PropTextures118|null=null, dressingRequested="";
     let kitShown="",stance118:number|undefined;
     let previousKit:{look:Gear118;props:PropTextures118}|undefined, brokenBeat:{key:string;look:Gear118;props:PropTextures118}|undefined;
     app.stage.addChild(landscape,creatureShade,heroShade,creature,movingFoe,actor,movingHero,layeredHero,livingFx);
     type LivingPack=Awaited<ReturnType<typeof buildLiving117>>;
     let d6:LivingPack;
     const foePacks=new Map<LiveEnemy119,LivingPack>();
     const asked=new Set<string>();
     let cueKey:string|undefined, cueAt=0, motionAt=0, motionState="",gateLoadedAt=Infinity,bellLoadedAt=Infinity,shishigaLoadedAt=Infinity;
     const showAtlas=(side:"hero"|"foe",enemy:LiveEnemy119="bog_wraith")=>{
       const key=side==="hero"?"hero":enemy;
       if(asked.has(key))return;asked.add(key);
       void buildLiving117(pixi,loadAtlas,side,enemy,lifetime.signal).then(data=>{
         if(!closed){
           if(side==="hero")d6=data;
           else{foePacks.set(enemy,data);if(data&&enemy==="gatekeeper")gateLoadedAt=performance.now();if(data&&enemy==="deaf_bellringer")bellLoadedAt=performance.now();if(data&&enemy==="shishiga")shishigaLoadedAt=performance.now();}
         }
       });
     };
     let rigArt=heroFallback;
     let heroUrl="", heroTicket=0,weaponUrl="",weaponTicket=0,shieldUrl="",shieldTicket=0;

     let arenaRequested=false;
     const loadArena=()=>{
       // The Gatekeeper uses the same arena as a continuous DOM underlay.
       if(gateScene||bellScene||heroOnly||closed||arenaRequested||!isForeground136())return;
       arenaRequested=true;
       void load(arena).then(asset=>{if(!closed&&asset)landscape.texture=asset});
     };
     // A failed or hung core texture must never suppress unrelated art forever.
     let arenaElapsed=false;
     const arenaDeadline=window.setTimeout(()=>{arenaElapsed=true;loadArena();},8000);
     let warmed:EnemyArtId|undefined, warmTimer:number|undefined, visualSent=false;
     let coreFrame=0;
     const optionalWarm=()=>{
       const link=(navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string}}).connection;
       return isForeground136()&&!link?.saveData&&!/^(slow-)?[23]g$/.test(link?.effectiveType??"");
     };
     const reduce=matchMedia("(prefers-reduced-motion: reduce)");
     let assigned="", rendered:Pose="idle", previous=-1, entered=0, sequence=0, reacted=0;
     let previousEvent:string|undefined;
     let actorWasPainted=false,foeWasLive=false;
     const tick=()=>{
       if(contextLost||!isForeground136()||lightCombat138())return;
       const current=latest.current;
       const now=performance.now();
       if(timingBudget.frame(now)){shedCombat138();return;}
       if(previous!==current.revision){entered=now;previous=current.revision;}
       const authenticatedPose=currentEnemyPose(current.pose,current.active,!!current.heroAction);
       const visiblePose=current.enemy!=="gatekeeper"&&current.enemy!=="deaf_bellringer"&&current.active&&current.warning&&now-entered>425?"warning":authenticatedPose;
       const stablePose:Pose=current.enemy==="pilot_marsh_hunter"&&visiblePose==="warning"?"idle":visiblePose;
       const enemyId=current.enemy;
       const url=enemyId?enemyFrame(enemyId,stablePose,current.bossPhase).url:undefined;
       const painting=enemyId+":"+stablePose+(enemyId==="deaf_bellringer"?":"+current.bossPhase:"");
       if(enemyId&&url&&assigned!==painting&&!(creature.texture!==Texture.EMPTY&&(current.enemy==="gatekeeper"||current.enemy==="deaf_bellringer")&&foePacks.get(current.enemy))){
         assigned=painting;
         const ticket=++sequence;
         void load(url).then(async next=>next?[next,stablePose] as const:[await load(enemyFrame(enemyId,"idle",current.bossPhase).url),"idle"] as const).then(([texture,shownPose])=>{
           if(closed||ticket!==sequence)return;
           if(texture){creature.texture=texture;rendered=shownPose;if(!contextLost)markPainted(true)}
           else{creature.texture=Texture.EMPTY;markPainted(false);loadArena()}
         });
       }
       const w=holder.clientWidth,h=holder.clientHeight;
       if(!w||!h)return;
       if(previousEvent!==current.reactionId){previousEvent=current.reactionId;reacted=now;}
       if(cueKey!==current.livingCue?.key){cueKey=current.livingCue?.key;cueAt=now;}
       if(motionAt===0)motionAt=now;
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
       if(!exact&&heroUrl!==heroArtwork.url){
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
       if(!exact&&weaponUrl!==(heldArt?.url??"")){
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
       if(!exact&&shieldUrl!==(shieldArt?.url??"")){
         shieldUrl=shieldArt?.url??"";
         shield.texture=Texture.EMPTY;setShieldHeld(undefined);
         const t=++shieldTicket;
         if(shieldArt)void load(shieldArt.url).then(texture=>{
           if(closed||t!==shieldTicket)return;
           if(texture){shield.texture=texture;setShieldHeld(shieldArt.code)}
           else loadArena();
         });
       }
       actor.visible=!exact&&(current.active||current.pose==="defeated"||current.heroPose==="defeated")&&hero.texture!==Texture.EMPTY;
       heroShade.visible=actor.visible;
       if(!heroOnly&&actorWasPainted!==actor.visible){actorWasPainted=actor.visible;markActorPainted(actor.visible)}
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
       if(enemyId&&creature.texture===Texture.EMPTY)return;
       // The current opponent, hero and actual gear outrank scenery and
       // subsequent poses. Fallback layout remains usable while these load.
       const essential=exact||!!actor.visible&&(!heldArt||weapon.visible)&&(!shieldArt||shield.visible);
       if(essential&&!visualSent){
         visualSent=true;
         coreFrame=window.requestAnimationFrame(()=>{if(!closed)latest.current.onVisualReady?.()});
       }
       if(essential){window.clearTimeout(arenaDeadline);loadArena();}
       if(enemyId&&essential&&current.active&&(!exact||!liveEnemy119(enemyId))&&warmed!==enemyId&&optionalWarm()&&
         !(current.fullScene&&(current.enemy==="gatekeeper"&&gatekeeper140||current.enemy==="deaf_bellringer"))){
         warmed=enemyId;
         const enemy=enemyId;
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
       const onGround=current.fullScene?h*(h>=660?.66:.59):rendered==="defeated"?h*.88:h*.81;
       let x=w*.68;
       if(enemyId){
         const {ground,bounds,size,axis=512}=enemyFrame(enemyId,rendered,current.bossPhase);
         const scale=Math.min(w*.68/axis,h*.61/axis)*size;
         // Constrain the actual occupied pixels, not the transparent square.
         const minX=5+(ground[0]-bounds[0])*scale,maxX=w-5-(bounds[2]-ground[0])*scale;
         x=Math.max(minX,Math.min(maxX,x+move));
         creature.anchor.set(ground[0]/axis,ground[1]/axis);
         creature.position.set(x,onGround);
         creatureShade.visible=true;
         creatureShade.position.set(x,onGround);
         creatureShade.scale.set(Math.max(.48,Math.min(1.25,w/390)));
         creature.scale.set(scale*(1+pulse));
         creature.alpha=rendered==="defeated"?.92:1;
         creature.tint=enemyId==="pilot_marsh_hunter"&&current.active&&current.warning&&!current.heroAction?0xffd3a0:0xffffff;
       }

       // Loading, visibility and replay are independent of authoritative commands.
       const useHero=!!(!exact&&visual117&&current.fullScene&&current.livingHero&&(current.active||current.result));
       const foe119=visual117&&current.fullScene&&(current.active||current.result)?liveEnemy119(current.shishigaDuel?"shishiga":current.enemy):undefined;
       const oldShishigaOutcome=foe119==="shishiga"&&current.shishigaOutcome&&(!cueKey||cueAt<shishigaLoadedAt);
       const foePack=foe119&&!oldShishigaOutcome?foePacks.get(foe119):undefined;
       if(essential&&optionalWarm()){
         if(useHero&&!current.livingLook)showAtlas("hero");if(foe119)showAtlas("foe",foe119);
       }
       const look=!exact&&visual117&&current.fullScene&&(current.active||current.result)?current.livingLook:null;
       const wanted=look?key118(look):"";
       const allow=essential&&optionalWarm();
       const atlas=look?wardrobePath118(look)??"":"";
       if(allow&&look&&atlas&&wardrobeRequested!==atlas){
         wardrobeRequested=atlas;wardrobe=null;
         void loadWardrobe118(pixi,loadAtlas,look).then(data=>{if(!closed&&wardrobeRequested===atlas)wardrobe=data;});
       }
       if(dressingRequested!==wanted){
         // After the server confirms a break, show the previous weapon
         // only during its last strike, and switch to fists on recovery.
         const old=previousKit, cue=current.livingCue;
         if(old?.look.weapon&&look&&wardrobePath118(old.look)===atlas&&!look.weapon&&cue&&cue.events.some(e=>e.type==="wear"&&e.slot==="weapon"&&e.after===0&&e.code===old.look.weapon)){
           brokenBeat={key:cue.key,...old};
         }
         dressingRequested="";
         dressing=null;
         if(allow&&look){
           dressingRequested=wanted;
           void loadProps118(look,load).then(data=>{if(!closed&&wanted===dressingRequested)dressing=data;});
         }
       }
       const breakShown=brokenBeat&&wardrobePath118(brokenBeat.look)===atlas&&brokenBeat.key===cueKey&&now-cueAt<(current.livingCue?.action==="heavy"?560:320)&&!reduce.matches?brokenBeat:undefined;
       const paintLook=breakShown?.look??look,paintProps=breakShown?.props??dressing;
       const paintKey=paintLook?key118(paintLook):"";
       if(look&&dressing?.key===wanted)previousKit={look,props:dressing};
       else if(!look)previousKit=undefined;
       const wearing=!!(paintLook&&atlas&&wardrobeRequested===atlas&&wardrobe&&paintProps?.key===paintKey);
       const heroLive=wearing||useHero&&!!d6,foeLive=!!foePack;
       layeredHero.visible=wearing;
       movingHero.visible=heroLive&&!wearing; movingFoe.visible=foeLive;
       if(kitShown!==(wearing?paintKey:"")){
         kitShown=wearing?paintKey:"";
         if(kitShown)holder.dataset.live118Kit=kitShown;else delete holder.dataset.live118Kit;
       }
       if(heroLive||heroOnly)actor.visible=false;
       if(foeWasLive!==foeLive){foeWasLive=foeLive;setFoeLive186(foeLive);}
       if(heroOnly&&actorWasPainted!==heroLive){actorWasPainted=heroLive;markActorPainted(heroLive)}
       if(heroOnly&&!heroLive)heroShade.visible=false;
       creature.visible=!!enemyId&&!foeLive;
       const state=(exact?"rig179d ":heroLive?"d6 ":"")+(foeLive?(foe119==="shishiga"?"shishiga":foe119==="deaf_bellringer"?"bellringer":foe119==="gatekeeper"?"gatekeeper":foe119==="mavka"?"mavka":foe119==="pilot_leech"?"piyavochnik":foe119==="pilot_marsh_hunter"?"lovchiy":"bolotnik"):"");
       if(state!==motionState){motionState=state;if(state)holder.dataset.live117=state.trim();else delete holder.dataset.live117;}
       if(!foeLive||foe119!=="shishiga")delete holder.dataset.shishigaClip154;
       livingFx.clear();
       if(heroLive||foeLive){
         // Match active hero/foe on one calibrated coordinate plane from 116.
         const arena230=current.shishigaDuel||current.shishigaOutcome?cartArena230(w,h):undefined;
         const k=arena230?.k??Math.min(w/506,h/795,1.05), ox=arena230?.ox??w*.5-527*k, oy=arena230?.oy??h*(h>=660?.685:.625)-585*k;
         const elapsed=cueKey?now-cueAt:current.result?1500:Infinity;
         // Do not replay an exchange that finished while the optional atlas was
         // loading; reloads have no command cue even if the server still has events.
         const gate=foe119==="gatekeeper"&&foePack;
         const gateCue=gate&&cueAt>=gateLoadedAt?current.livingCue:undefined;
         const gateElapsed=gateCue?elapsed:current.result?1500:Math.max(0,now-motionAt);
         const gateBeat=gate?gateBeat140(gateCue,gateElapsed,current.result,phase140(current.bossPhase),current.enemyIntent,key=>gate[key]):undefined;
         const bell=foe119==="deaf_bellringer"&&foePack;
         const bellCue=bell&&cueAt>=bellLoadedAt&&current.livingCue?.bell?
           {action:current.livingCue.action,bell:current.livingCue.bell}:undefined;
         const bellElapsed=bellCue?elapsed:current.result?1500:Math.max(0,now-motionAt);
         const bellBeat=bell?bellBeat151(bellCue,bellElapsed,current.result,phase140(current.bossPhase),current.enemyIntent,key=>bell[key]):undefined;
         const shishiga=foe119==="shishiga"&&foePack;
         const shishigaCue=shishiga&&cueAt>=shishigaLoadedAt?current.livingCue:undefined;
         const shishigaBeat=shishiga?shishigaBeat154(shishigaCue,elapsed,Math.max(0,now-shishigaLoadedAt),
           current.shishigaOutcome,key=>shishiga[key]):undefined;
         const timing=livingPlayback117(current.livingCue,elapsed,current.result,foe119,
           shishigaBeat?.replyAt??(bellBeat&&bellCue?bellBeat.replyHit:gateBeat&&gateCue?gateBeat.replyHit:undefined));
         const pulse=(dt:number,x:number,y:number,tint:number)=>{
           if(dt<0||dt>200||reduce.matches)return;
           const a=1-dt/200, r=(3+dt*.042)*k;
           livingFx.circle(x,y,r).fill({color:tint,alpha:a*.86});
           for(let ix=0;ix<5;ix++){
             const turn=ix*1.257,rx=Math.cos(turn),ry=Math.sin(turn);
             livingFx.moveTo(x+rx*r,y+ry*r).lineTo(x+rx*(r+5),y+ry*(r+5)).stroke({color:tint,width:1.2,alpha:a});
           }
         };
         const clock=(time:number)=>Number.isFinite(time)?time:now-motionAt;
         if(wearing&&wardrobe&&paintLook&&paintProps){
           stance118??=paintLook.model==="female"?0:paintLook.family==="fist"?28:paintLook.family==="pierce"?-13:0;
           const ox118=ox+stance118*k;
           const pose=paintLook.model==="female"?heroinePose120(timing.hero,current.livingCue?.action,timing.healFlash!==Infinity,elapsed):timing.hero;
           const age=pose==="heal"?elapsed-160:timing.phaseHero;
           paint118(clothing,wardrobe,paintLook,paintProps,pose,clock(age),ox118,oy,k,reduce.matches);
           heroShade.visible=true;heroShade.position.set(ox118+450*k,oy+591*k);
         }else if(heroLive&&d6){
           paintLiving117(movingHero,d6,timing.hero,clock(timing.phaseHero),ox,oy,k,reduce.matches);
           heroShade.visible=true;heroShade.position.set(ox+450*k,oy+591*k);
         }
         if(shishiga&&shishigaBeat){
           movingFoe.visible=shishigaBeat.visible;
           creatureShade.visible=shishigaBeat.visible&&shishigaBeat.clip!=="leave";
           creatureShade.position.set(ox+608*k,oy+579*k);
           if(shishigaBeat.visible)paintLiving117(movingFoe,shishiga,shishigaBeat.clip,shishigaBeat.age,ox,oy,k,reduce.matches);
           if(holder.dataset.shishigaClip154!==shishigaBeat.clip)holder.dataset.shishigaClip154=shishigaBeat.clip;
         }else if(bell&&bellBeat){
           paintLiving117(movingFoe,bell,bellBeat.clip,bellBeat.age,ox,oy,k,reduce.matches,true);
           creatureShade.position.set(ox+608*k,oy+579*k);
           if(holder.dataset.bellClip151!==bellBeat.clip)holder.dataset.bellClip151=bellBeat.clip;
           const age=bellBeat.shockAge;
           if(!reduce.matches&&age>=0&&age<=330){
             // The wave only decorates a confirmed bell/rampage reply, at the authored impact frame.
             const waveX=ox+566*k,waveY=oy+579*k;
             const radius=(8+age*.40)*k,alpha=(1-age/330)*.72;
             livingFx.ellipse(waveX,waveY,radius,radius*.24).stroke({color:0xe9c786,width:2.2,alpha});
             livingFx.ellipse(waveX,waveY,radius*.72,radius*.16).stroke({color:0xf1dfae,width:1.1,alpha:alpha*.50});
           }
         }else if(gate&&gateBeat){
           paintLiving117(movingFoe,gate,gateBeat.clip,gateBeat.age,ox,oy,k,reduce.matches);
           creatureShade.position.set(ox+608*k,oy+579*k);
           if(holder.dataset.gateClip140!==gateBeat.clip)holder.dataset.gateClip140=gateBeat.clip;
         }else if(foePack){
           const foeAge=clock(timing.phaseFoe);
           const foePose=foe119==="pilot_marsh_hunter"&&current.warning&&timing.foe!=="fall"&&
             (!current.livingCue||elapsed>1700)?"ready":timing.foe;
           paintLiving117(movingFoe,foePack,foePose,(foe119==="mavka"||foe119==="pilot_leech")&&timing.foe==="idle"?foeAge*.25:foeAge,ox,oy,k,reduce.matches);
           creatureShade.position.set(ox+(foe119==="mavka"?582:foe119==="pilot_leech"?602:foe119==="pilot_marsh_hunter"?611:608)*k,oy+(foe119==="pilot_marsh_hunter"?581:579)*k);
         }
         pulse(timing.flash,foeLive?ox+(timing.heavy?571:577)*k:x-17,foeLive?oy+415*k:onGround-h*.19,0xf6be79);
         pulse(timing.counterFlash,exact?w*.285:heroLive?ox+444*k:actor.x,exact?h*(h>=660?.69:.63)-Math.min(w*.43,h*.46)*.55:heroLive?oy+465*k:actor.y-h*.13,foe119==="mavka"?0xa8dbc7:0xe29b6b);
         if(foeLive&&foe119==="pilot_leech")pulse(timing.poisonFlash,heroLive?ox+444*k:actor.x,heroLive?oy+460*k:actor.y-h*.18,0xa9d87c);
         pulse(timing.healFlash,exact?w*.285:heroLive?ox+449*k:actor.x,exact?h*(h>=660?.69:.63)-Math.min(w*.43,h*.46)*.55:heroLive?oy+478*k:actor.y-h*.13,0xb7e6a2);
       }
     };
     app.ticker.maxFPS=30;
     app.ticker.add(tick);
     const visibility=()=>{if(!isForeground136()||contextLost){timingBudget.pause();app.stop();}else {app.start();if(arenaElapsed&&!arenaRequested)loadArena();}};
     const unsubscribe=subscribeForeground136(visibility);visibility();
     const teardown=stop;
     stop=()=>{unsubscribe();window.clearTimeout(arenaDeadline);window.clearTimeout(warmTimer);window.cancelAnimationFrame(coreFrame);app.ticker.remove(tick);canvas.removeEventListener("webglcontextlost",contextLostListener);canvas.removeEventListener("webglcontextrestored",contextBack);teardown();};
    }catch{if(!closed){stop();stop=()=>{};markPainted(false);markActorPainted(false)}}
   })();
   return()=>{closed=true;lifetime.abort();delete holder.dataset.live117;delete holder.dataset.live118Kit;delete holder.dataset.gateClip140;delete holder.dataset.bellClip151;delete holder.dataset.shishigaClip154;stop();markPainted(false);markActorPainted(false);setFoeLive186(false)};
 },[lightweight,gateScene,bellScene,heroOnly,exact]);
 const usePainted=heroOnly||!lightweight&&painted,useActor=exact||!lightweight&&actorPainted;
 const layout=exact&&size.w&&size.h?stageHeroLayout186(size.w,size.h,enemy??"shishiga",foeLive186,enemy?enemyFrame(enemy,"idle",bossPhase):undefined,!!(shishigaDuel||shishigaOutcome)):undefined;
 const exactBox=exact&&size.w&&size.h&&frame?stageStaticBox186(size.w,size.h,frame):undefined;
 const fallback186=layout?<img className="stage186-exact-fallback" src={`/assets/0.3.0/characters/${identity.preset}.png`} style={{left:layout.left,top:layout.ground,height:layout.height}} alt=""/>:null;
 const gatePoster=gateScene&&sprite&&!usePainted&&gatePoseLoaded!==sprite&&!failed.includes(sprite);
 const idleGround=gateScene?enemyFrame("gatekeeper","idle").ground:undefined;
 const stageStyle=bellScene?{background:"transparent"}:gateScene?{backgroundImage:`url("${arena}"),url("${gateArenaPoster140}")`,backgroundPosition:"center",backgroundSize:"cover"}:undefined;
 return <div className="combat-stage" style={stageStyle} data-bell-scene151={bellScene||undefined} data-gate-underlay140={gateScene||undefined} data-quality138={lightweight?"light":"full"} data-scene-full={fullScene||undefined} data-render={(heroOnly?useActor:usePainted)?"pixi":"fallback"} data-stage186={exact?identity.preset:undefined} data-pose={staticPose} data-telegraph={telegraph||undefined} data-active={active||pose==="defeated"} data-hero-action={heroAction} data-hero-pose={heroPose} data-held-weapon={usePainted?held:undefined} data-held-shield={usePainted?shieldHeld:undefined} aria-hidden="true">
   <div className="combat-stage-host" ref={host}/>
   {(!usePainted||!useActor)&&<div className="combat-stage-fallback">
     {gatePoster&&idleGround&&<img className="fallback-beast" data-gate-poster140="true"
       style={{"--ground-x":idleGround[0]/512,"--ground-y":idleGround[1]/512,"--beast-size":1} as CSSProperties}
       src={gateIdlePoster140} alt=""/>}
     {!usePainted&&frame&&sprite&&(failed.includes(sprite)?<svg className="fallback-beast" viewBox="0 0 240 240" fill="none">
       <path d="M37 217 49 150 66 137 65 98 52 68 74 75 82 44 101 65 141 65 163 43 171 78 193 71 179 100 177 131 196 147 207 216 185 217 167 191 152 225 91 225 73 191 59 217Z" fill="#222b24" stroke="#616c58" strokeWidth="3" strokeLinejoin="round"/>
       <path d="M76 128 81 173 117 202 154 173 162 129 143 122 131 137 109 137 96 122Z" fill="#394035" stroke="#555845" strokeWidth="2"/>
       <path d="M84 105 111 111 108 116 88 114ZM133 111 158 103 154 113 137 117Z" fill="#edb46c"/>
       <path d="M105 153 126 151 141 160 128 167 112 165Z" fill="#222b24"/>
     </svg>:<img className="fallback-beast" style={exactBox?{position:"absolute",left:exactBox.x,top:exactBox.y,width:exactBox.width,height:exactBox.height,transform:"none",bottom:"auto",objectFit:"fill",visibility:gatePoster?"hidden":undefined}: {"--ground-x":frame.ground[0]/(frame.axis??512),"--ground-y":frame.ground[1]/(frame.axis??512),"--beast-size":frame.size,visibility:gatePoster?"hidden":undefined} as CSSProperties} key={gateScene?sprite:undefined} src={sprite} alt="" decoding="async" fetchPriority="high" onLoad={gateScene?()=>setGatePoseLoaded(sprite):undefined} onError={()=>markFailed(old=>old.includes(sprite)?old:[...old,sprite])}/>)}
     {!heroOnly&&!useActor&&(active||pose==="defeated"||heroPose==="defeated")&&<span key={revision} className="combat-hero-fallback">
       <img className="combat-hero-body" src={heroFallback.url} alt=""/>
       {fallbackWeapon&&<img className="combat-held-fallback" data-weapon={fallbackWeapon.code} src={fallbackWeapon.url}
        style={{"--held-angle":`${fallbackWeapon.angle}rad`} as CSSProperties} alt=""/>}
       {fallbackShield&&<img className="combat-held-shield" data-shield={fallbackShield.code} src={fallbackShield.url} alt=""/>}
     </span>}
   </div>}
   {layout&&<Suspense fallback={fallback186}><Rig186 model={identity.model} preset={identity.preset} name="Герой" kit={heroKit} {...layout} cue={rigCue} light={lightweight} fallback={fallback186}/></Suspense>}
 </div>
}
