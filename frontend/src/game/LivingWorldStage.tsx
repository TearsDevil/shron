import {Atmosphere227} from "./Atmosphere227";
import {roomAtmosphere227} from "./atmosphere227Model";
import type {SanctumState194} from "../ui/Sanctum194";
import "../ui/sanctum194.css";
import type {HerbalistState176} from "../ui/Herbalist176";
import "../ui/herbalist176.css";
import type {SmelteryState174} from "../ui/Smeltery174";
import "../ui/smeltery174.css";
import type {ButcheryState172} from "../ui/Butchery172";
import "../ui/butchery172.css";
import {HearthSigil171} from "../ui/Campaign171";
import {art045} from "../sparks153/art045";
import {contentAsset147} from "../art/contentAssets147.ts";
import {Stride,routes,wakeStride} from "./Stride";
import type {InventoryItem,ResidentPublic} from "../types/game";
import type {Hero179dKit} from "../combat061/hero179d";
import {rigModel179d,type RigModel179d} from "../combat061/hero179dModel";
import {useLightCombat138} from "../combat061/combatBudget138";
import {useForeground136} from "../lifecycle/foreground136";
import {WorldHero182} from "./WorldHero182";
import "./roomFigure182.css";
import React from "react";
import {useGameStore} from "../store/useGameStore";
import {elapsedWalk,nearbyResidentRig182,residentInRoom,roomResidentPreset182} from "../community152/presence";
import {ResidentProfile} from "../community152/ResidentProfile";
import {Goods} from "../ui/Artwork";
import {art217,backdrop217,fixtureArt217} from "./sceneArt217";
import "./sceneArt217.css";
import {environment219,environment219Enabled} from "./sceneArt219";
import "./sceneArt219.css";
import {stagePoint219r1,logicalPoint219r1,propDesign219r1,details219r1} from "./roomComposition219r1";
import "./roomComposition219r1.css";
import {Buffy245Presence} from "../ui/Buffy245";
import type {BuffyProjection245,BuffyOffer245} from "./buffy245Model";

export const art = "/assets/0.3.0/";
export const cellarArt = {
  backdrop:"/assets/056/vault.jpg", arch:"/assets/056/arch.png",
  stairs:"/assets/056/stairs.png", workbench:"/assets/056/workbench.png",
} as const;

export type Point = [number,number];
const StorageRoom648=React.lazy(()=>import("./StorageRoom648"));
export type Resident124Id = "elder"|"savvana"|"velta"|"eremey227"|"demyan227";
export const resident124Art:Record<Resident124Id,{sprite:string;portrait:string;point:Point}> = {
  elder:{sprite:"elder_idle_0",portrait:"portrait_elder_borislav",point:[61,673]},
  savvana:{sprite:"preset_f_herbalist_0",portrait:"portrait_f_herbalist",point:[464,756]},
  velta:{sprite:"preset_f_craftsman_0",portrait:"portrait_f_craftsman",point:[388,701]},
  eremey227:{sprite:"preset_m_hunter_0",portrait:"portrait_m_hunter",point:[152,691]},
  demyan227:{sprite:"preset_m_guardsman_0",portrait:"portrait_m_guardsman",point:[316,745]},
};
export const placement = ([x,y]:Point,viewRoom?:string) => ({
  ...feet([x,y] as Point), zIndex:Math.round(y),
  transform:"translate(-50%,-100%) scale("+((viewRoom==="storage_648"||viewRoom==="storage_648_compact")?Math.max(.60,Math.min(1.08,.60+(logicalPoint219r1(viewRoom,[x,y])[1]-550)*.0014)):Math.max(.84,Math.min(1.12,.84+(y-600)/940)))+")"
});
export const feet = ([x,y]:Point) => ({left:x/5.4+"%",top:y/9.6+"%"});

// A single loading and movement path for the local player and other residents.
function Figure({preset,moving,covered,remote=false}:{preset:string;moving:boolean;covered:boolean;remote?:boolean}){
  const [failed,fail]=React.useState(false);
  if(failed||preset==="preset_f_leatherworker_0")return <img alt="" src={contentAsset147(art+"characters/"+preset+".png")}/>;
  return <span className="facing" aria-hidden="true"><span className="foot-anchor">
    {/* The pose strip is shared/cached by preset. Only the local hero needs a
        live Canvas2D stride; remote movement uses native keyframes. */}
    {!remote&&<Stride preset={preset} covered={covered}/>}
    <img className="poses" data-walking={moving} src={contentAsset147("/assets/0512/"+preset+".webp")} alt="" onError={()=>fail(true)}/>
  </span></span>;
}


// Reuse the room's existing traveller foot and facing element as the
// projection plane. Neither the shared skeleton nor its local gait owns
// coordinates: followRoute and the native y-sort still own world movement.
function RoomFigure182({preset,exactPreset,gender,name,inventory,kit,moving,covered,remote=false,active=true}:{
  preset:string;exactPreset?:string;gender?:string;name?:string;inventory?:readonly InventoryItem[];
  kit?:Hero179dKit;moving:boolean;covered:boolean;remote?:boolean;active?:boolean
}){
  const host=React.useRef<HTMLSpanElement>(null);
  const [size,setSize]=React.useState({width:0,height:0});
  const exact=rigModel179d(gender,exactPreset);
  const eligible=!!exact&&(remote?!!kit:!!inventory);
  React.useLayoutEffect(()=>{
    const node=host.current;
    if(!eligible||!node)return;
    const resize=()=>{
      const width=node.clientWidth,height=node.clientHeight;
      setSize(prior=>prior.width===width&&prior.height===height?prior:{width,height});
    };
    resize();
    if(typeof ResizeObserver==="undefined"){
      window.addEventListener("resize",resize);
      return()=>window.removeEventListener("resize",resize);
    }
    const observer=new ResizeObserver(resize);
    observer.observe(node);
    return()=>observer.disconnect();
  },[eligible]);
  // Unsupported/uncertain identities stay on exactly the established pose
  // strip. The nested fallback for a loading rig is only a CSS pose strip;
  // do not spin up the old Stride canvas concurrently with the shared rig.
  const fallback=<span className="room182-fallback" style={{width:size.width,height:size.height}}>
    <Figure key={preset} preset={preset} moving={moving&&!covered} covered={covered} remote/>
  </span>;
  return <span ref={host} className="facing room182-facing" data-room-hero182={eligible?exactPreset:undefined}
    data-room-hero-remote182={eligible&&remote||undefined}>
    {eligible&&size.width>0&&size.height>0?
      <span className="room182-origin"><WorldHero182 gender={gender} preset={exactPreset} name={name} inventory={inventory} kit={kit}
        height={size.height} moving={moving&&!covered} active={active&&!covered} light={remote} fallback={fallback}/></span>:
      <Figure key={preset} preset={preset} moving={moving&&!covered} covered={covered} remote={remote||eligible}/>}
  </span>;
}


// Use the exact published head crop of the already selected rig. The bed's
// painted blanket supplies the covered body; no standing actor or canvas
// remains running while asleep. Rects come from the accepted hero179d atlases.
const sleepHeads251:Record<RigModel179d,[number,number,number,number,number,number]> = {
 male:[1536,848,497,101,130,128],female:[1536,901,982,358,163,187],
 hunter:[1536,736,512,360,136,154],fisher:[1280,919,237,419,173,209],
 herbalist:[1280,901,4,432,160,199],guardsman:[1536,784,1281,5,139,169],
 fisherman:[1280,720,119,311,148,157],craftsman:[1536,752,927,354,160,151],
 leatherworker:[1280,832,144,357,171,194],
};
function Sleeper251({gender,preset,name}:{gender?:string;preset?:string;name?:string}){
 const model=rigModel179d(gender,preset);
 const [aw,ah,x,y,w,h]=model?sleepHeads251[model]:[1,1,0,0,1,1];
 return <span aria-label="Герой спит" role="img" className="sleeper251" data-sleeper-model={model}>
   <span className="sleep-blanket251" aria-hidden="true"/>
   {model&&<span className="sleep-head251" title={name} aria-hidden="true" style={{
      aspectRatio:w+"/"+h,
      backgroundImage:`url("${contentAsset147("/assets/hero179d/"+model+".webp")}")`,
      backgroundSize:`${aw/w*100}% ${ah/h*100}%`,
      backgroundPosition:`${x/(aw-w)*100}% ${y/(ah-h)*100}%`,
   }}/>}
 </span>;
}
export function followRoute(node:HTMLDivElement,path:Point[],duration:number,elapsed=0){
  const poses=node.querySelector<HTMLElement>(".facing");
  const viewRoom=node.closest<HTMLElement>("[data-room-composition219r1]")?.dataset.roomComposition219r1;
  // Interpolate the authored logical segment through the same piecewise camera
  // so the visible walk cannot jump across a shifted obstacle. Timing is still logical.
  if(viewRoom)path=path.flatMap((p,i)=>{if(!i)return [p];const a=path[i-1],len=Math.hypot(p[0]-a[0],p[1]-a[1]),n=Math.max(1,Math.ceil(len/28));return Array.from({length:n},(_,k)=>[a[0]+(p[0]-a[0])*(k+1)/n,a[1]+(p[1]-a[1])*(k+1)/n] as Point)});
  const projected=path.map(p=>stagePoint219r1(viewRoom,p));
  let total=0;
  const frames=path.map(([x,y],i)=>{
    if(i)total+=Math.hypot(x-path[i-1][0],y-path[i-1][1]);
    return {...placement(projected[i],viewRoom),offset:total};
  });
  if(!total||duration<=0)return;
  let sign=poses?.dataset.face==="left"?-1:1;
  const turns=frames.map((frame,i)=>{
    frame.offset/=total;
    const dx=(projected[i+1]?.[0]??projected[i][0])-projected[i][0];
    if(Math.abs(dx)>3)sign=dx<0?-1:1;
    return {offset:frame.offset,transform:"scaleX("+sign+")",easing:"steps(1,end)"};
  });
  const travel=node.animate(frames,{duration,fill:"forwards"});
  if(elapsed>0)travel.currentTime=elapsed;
  // Project once per route. The compositor owns the path clock and facing.
  const room=node.closest<HTMLElement>(".hearth-scene");
  const sx=(room?.clientWidth||540)/540,sy=(room?.clientHeight||960)/960;
  let projectedLength=0;
  const segments=projected.slice(1).map(([x,y],i)=>{
    const dx=Math.abs(x-projected[i][0])*sx,dy=(y-projected[i][1])*sy;
    const perspective=Math.max(.84,Math.min(1.12,.84+((y+projected[i][1])/2-600)/940));
    const length=Math.hypot(dx,dy)/perspective,start=projectedLength;
    projectedLength+=length;
    return {from:frames[i].offset,offset:frames[i+1].offset,start,length,horizontal:dx/(Math.hypot(dx,dy)||1),facing:turns[i].transform.endsWith("(-1)")?-1:1};
  });
  routes.set(node,{travel,length:total,duration,segments,projectedLength});
  wakeStride();
  const release=()=>{if(routes.get(node)?.travel===travel)routes.delete(node)};
  travel.addEventListener("cancel",release,{once:true});
  travel.addEventListener("finish",release,{once:true});
  if(poses){
    const turn=poses.animate(turns,{duration});
    if(elapsed>0)turn.currentTime=elapsed;
    poses.dataset.face=sign===1?"right":"left";
    travel.addEventListener("cancel",()=>turn.cancel(),{once:true});
  }
  return travel;
}

/** One short atlas effect for an acknowledged station operation. The component
 * stays mounted if an overlay covers it, so uncovering does not replay a
 * finished pulse. Light mode never decodes the effect. */
function RoomWorkEffect218({kind,light}:{kind:"forge"|"cauldron";light:boolean}){
  const [finished,setFinished]=React.useState(light);
  React.useEffect(()=>{if(light)setFinished(true)},[light]);
  if(light||finished)return null;
  return <img className={"room218-work-effect room218-"+kind+"-effect"} alt="" aria-hidden="true"
    src={contentAsset147(art217("effects",kind==="forge"?"embers":"steam"))} decoding="async"
    onAnimationEnd={()=>setFinished(true)} onError={()=>setFinished(true)}/>;
}
/** Accepted UI035 F06: a single low-resolution 16-frame strip, used only
 * on the existing visible fire mouth. Geometry, seconds, repair and heat
 * remain owned by the established server projection. Weak/embers keep their
 * old visual. Reduced/covered/inactive never advance this animation. */
function RoomHearthFlame683({active,fire}:{active:boolean;fire?:string}){
 const [ready,setReady]=React.useState(false);
 const [failed,setFailed]=React.useState(false);
 const mild=fire==="weak"||fire==="dying";
 const load=!mild&&!failed&&(active||ready);
 const fallback=contentAsset147(art217("effects","forge_fire"));
 const visible=load&&ready;
 return <>
   {!visible&&<img className="room217-stove-fire" data-hearth683-motion="false" src={fallback} alt="" decoding="async" onError={e=>{const legacy=contentAsset147(art+"effects/fire_0.png");if(e.currentTarget.getAttribute("src")!==legacy)e.currentTarget.src=legacy}}/>}
   {load&&<span className="room217-stove-fire room683-fire" data-hearth683-motion={String(active&&visible)} data-hearth683-ready={String(visible)} style={{visibility:visible?"visible":"hidden"}} aria-hidden="true">
     <span className="room683-fire-window">
       <img className="room683-fire-strip" alt="" src={contentAsset147("/assets/hearth683/fire-loop.webp")} decoding="async" fetchPriority="low" onLoad={()=>setReady(true)} onError={()=>setFailed(true)}/>
     </span>
   </span>}
 </>;
}
const room218FurnitureContact:Record<string,string>={
  bed:"bed",chest:"low",woodpile:"low",south_east:"low",
  stairs:"wide",workbench:"wide",up2:"wide",up3:"wide",up4:"wide",
  drying172:"tall",table172:"wide",vat172:"low",chest172:"low",
  forge174:"tall",grind174:"tall",anvil174:"tall",chest174:"low",
  shelf:"tall",healer:"wide",cauldron:"tall",chest176:"low",altar194:"wide",
};
const contact218=(id:string)=>room218FurnitureContact[id]&&<i className="room218-contact" data-contact218={room218FurnitureContact[id]} aria-hidden="true"/>;

type Props = {
  asleep251?:boolean;
  guideHidden?:boolean; interactionDisabled?:boolean; covered:boolean; descending:boolean; chestOpen:boolean; fire?:string; tutorialFire224?:string; broken:boolean; room:string; flags:string[]; preset?:string; target?:string; position:Point;
  hero:React.RefObject<HTMLDivElement>; walking:boolean; night:boolean;
  self:string;spirit?:boolean;done:boolean; move:(action:string,goal?:Point)=>void; interact:()=>void; meetElder?:()=>void; elderQuest?:boolean; campaignElder171?:boolean; label?:string;
  floor172?:ButcheryState172;floorTarget172?:string;onFloorGate172?:()=>void;
  floor174?:SmelteryState174;floorTarget174?:string;onFloorGate174?:()=>void;forgeEffect174?:number;
  floor194?:SanctumState194;onFloorGate194?:()=>void;
  floor176?:HerbalistState176;floorTarget176?:string;onFloorGate176?:()=>void;herbalistEffect176?:number;
  visitors?:{id:Resident124Id;name:string;marker:boolean}[];
  greet?:(id:Resident124Id,node:HTMLButtonElement)=>void;
  storage648Token?:string;onStorage648?:(slot:number,point:Point)=>void;storage648?:{canEnter?:boolean;canExit?:boolean};
  buffy245?:BuffyProjection245|null; buffy245Offer?:BuffyOffer245; buffy245Disabled?:boolean; onBuffy245?:()=>void; startBuffy245?:(offer:BuffyOffer245)=>void;
};

export function LivingWorldStage({asleep251,guideHidden,interactionDisabled,covered,descending,chestOpen,fire,tutorialFire224,broken,self,spirit,room,flags,preset,target,position,hero,walking,night,done,move,interact,meetElder,elderQuest,campaignElder171,label,visitors,greet,floor172,floorTarget172,onFloorGate172,floor174,floorTarget174,onFloorGate174,forgeEffect174,floor176,floorTarget176,onFloorGate176,herbalistEffect176,floor194,onFloorGate194,storage648Token,onStorage648,storage648,buffy245,buffy245Offer,buffy245Disabled,onBuffy245,startBuffy245}:Props) {
  const residents=useGameStore(s=>s.liveResidents??s.snapshot!.residents);
  const local=useGameStore(s=>s.snapshot?.me);
  const [picked,pick]=React.useState<string>();
  const others=done?residents.filter(r=>residentInRoom(r,self,room)):[];
  const profile=covered||asleep251?undefined:others.find(r=>r.id===picked);
  const sceneCovered=covered||!!profile;
  const constrained=useLightCombat138();
  const foreground219=useForeground136();
  // The local actor is the only live room ticker. At most one nearby,
  // authoritative remote actor is composed in static/light mode, so an
  // entire hut never mounts all hero atlas sets. Under load retain every
  // resident's exact established sprite and clickable profile instead.
  const nearby=nearbyResidentRig182(others,self,room,position,sceneCovered||constrained);
  React.useEffect(()=>{if(picked&&!profile)pick(undefined);},[picked,profile]);
  const sceneFire=done?fire:tutorialFire224??fire;
  const lit = done || tutorialFire224!==undefined ? ["burning","dying","strong","normal","weak"].includes(sceneFire??"") : flags.includes("stove_lit");
  const cellar = room === "cellar_1";
  const workshop648 = room==="storage_648";
  // On short screens preserve the full authoritative plane; enlarging the
  // floor there would push far hit targets under the persistent HUD.
  const [compact648,setCompact648]=React.useState(()=>typeof window!=="undefined"&&window.innerHeight<630);
  React.useEffect(()=>{if(!workshop648)return;const update=()=>setCompact648(window.innerHeight<630);update();window.addEventListener("resize",update);return()=>window.removeEventListener("resize",update)},[workshop648]);
  const butchery=room==="butchery_2";
  const smeltery=room==="smeltery_3";
  const herbalist=room==="herbalist_4";
  const sanctum=room==="sanctum_5";
  const [cauldronHotReady176,setCauldronHotReady176]=React.useState(false);
  React.useEffect(()=>{if(!herbalist)setCauldronHotReady176(false)},[herbalist]);
  const [lidReady,setLidReady]=React.useState(false);
  const [forgeHotReady174,setForgeHotReady174]=React.useState(false);
  React.useEffect(()=>{if(!smeltery)setForgeHotReady174(false)},[smeltery]);
  const titles:Record<string,string>={bed:"Лежанка",door:"Дверь",stove:"Печь",chest:"Общий ларь",hatch_stand:"Спуститься",stairs:"В избу",workbench:"Верстак"};
  const layered=done&&!cellar&&!butchery&&!smeltery&&!herbalist&&!sanctum&&!workshop648;
  const [unavailable217,setUnavailable217]=React.useState<string>();
  const candidate217=backdrop217(room);
  const scene217=!!candidate217&&unavailable217!==candidate217;
  const staging=scene217&&environment219Enabled;
  const viewRoom=workshop648?(compact648?"storage_648_compact":room):staging?room:undefined;
  const project=(point:Point)=>stagePoint219r1(viewRoom,point);
  const design=(id:string,point:Point,size:Point)=>staging?propDesign219r1(room,id,point,size):{point,size,portal:false,label:point,depth:point[1],surface:false};
  const legacyBackdrop=workshop648?"/assets/workshop097/workshop_clean.webp":sanctum?"/assets/194-sanctum/bg.webp":herbalist?"/assets/176-herbalist/bg.webp":smeltery?"/assets/174-smeltery/bg.webp":butchery?"/assets/041/cellar.webp":cellar?cellarArt.backdrop:layered?"/assets/052/"+(night?"night":"day")+".jpg":art+"rooms/"+room+"/bg_clean.png";
  const artFallback=(legacy:string)=>(e:React.SyntheticEvent<HTMLImageElement>)=>{
    const fallback=contentAsset147(legacy);
    if(e.currentTarget.getAttribute("src")!==fallback)e.currentTarget.src=fallback;
  };
  const still217=(id:string,x:number,y:number,w:number,h:number,src:string,legacy?:string,depth=y)=>{
    const d=design(id,[x,y],[w,h]);return <span key={id}
    className={"room217-static room217-"+id} style={{...feet(d.point),width:d.size[0]/5.4+"%",height:d.size[1]/9.6+"%",zIndex:staging?d.depth:depth}}>
    {contact218(id)}
    <img className="room217-static-image" src={contentAsset147(src)} alt="" onError={legacy?artFallback(legacy):e=>{e.currentTarget.hidden=true}} decoding="async"/>
  </span>};
  const sleeping=!!asleep251&&room==="izba";
  const sleeper=sleeping&&<Sleeper251 gender={local?.gender} preset={local?.appearance?.preset??preset} name={local?.name}/>;
  const cabin217=(id:string,x:number,y:number,w:number,h:number,src?:string,legacy?:string,depth=y)=>{
    const actionable=target===id||(done&&id!=="south_east");
    const picture=src&&<img className="prop" src={contentAsset147(src)} alt="" decoding="async" onError={legacy?artFallback(legacy):e=>{e.currentTarget.hidden=true}}/>;
    if(!actionable)return src?still217(id,x,y,w,h,src,legacy,depth):null;
    const label217=done?titles[id]:label;
    const d=staging&&id!=="door"&&id!=="stove"?design(id,[x,y],[w,h]):{point:[x,y] as Point,size:[w,h] as Point,depth};
    return <button type="button" className={"fixture room217-fixture "+id+(target===id&&!guideHidden?" focus":"")}
      data-goal-fixture141={id} disabled={interactionDisabled&&!(sleeping&&id==="bed")} aria-label={label217}
      aria-expanded={id==="chest"&&done?chestOpen:undefined}
      style={{...feet(d.point),width:d.size[0]/5.4+"%",height:d.size[1]/9.6+"%",zIndex:id==="hatch_stand"?1:d.depth}}
      onClick={e=>{e.stopPropagation();if(done&&id==="chest"&&chestOpen)return;done?move(({hatch_stand:"down",bed:"bed_open"} as Record<string,string>)[id]||id):interact();}}>
      {src&&contact218(id)}
      {picture}{id==="bed"&&sleeper}
      {id==="door"&&broken&&<img className="room217-door-damage" src="/assets/042/broken.webp" alt="Дверь выбита"/>}
    </button>;
  };

  const stove=sceneFire==="prepared" || sceneFire==="damaged" ? sceneFire : "cold";
  const layers:Record<string,string>={bed:"bed",door:"door",stove:stove||"cold",chest:chestOpen?"open":"chest",hatch_stand:"hatch"};
  const roomArt = (id:string) => {
    if(id==="hatch_stand")return "/assets/0511/"+(descending&&walking?"descent":"closed")+".webp";
    if(cellar) return cellarArt[id as "stairs"|"workbench"];
    if(id==="chest")return "/assets/071/e2-chest-"+(chestOpen?"open":"closed")+".webp";
    return "/assets/052/"+layers[id]+".png";
  };
  const object = (id:string, x:number,y:number,width:number,height:number,depth=y) => {
    if(!(target===id || (done && id!=="south_east")))return null;
    const d=design(id,[x,y],[width,height]);
    return <button className={"fixture "+id+(target===id&&!guideHidden?" focus":"")} style={{...feet(d.point),zIndex:(layered||cellar)?(id==="hatch_stand"?1:(staging?d.depth:depth)):undefined,width:d.size[0]/5.4+"%",height:d.size[1]/9.6+"%"}}
      data-goal-fixture141={id} disabled={interactionDisabled&&!(sleeping&&id==="bed")} aria-label={done?titles[id]:label} aria-expanded={id==="chest"&&done?chestOpen:undefined} onClick={e=>{e.stopPropagation();if(done&&id==="chest"&&chestOpen)return;done?move(({stairs:"up",workbench:"bench",hatch_stand:"down",bed:"bed_open"} as Record<string,string>)[id]||id):interact()}}>{(cellar||(layered&&layers[id]))&&<>
        {scene217&&contact218(id)}
        {id==="chest"&&layered ? <div className="lid-states">
          <img className="prop" alt="" src="/assets/071/e2-chest-closed.webp"/>
          <img className="prop lid-open" alt="" src="/assets/071/e2-chest-open.webp" fetchPriority="low" decoding="async" onLoad={()=>setLidReady(true)} data-open={chestOpen&&lidReady}/>
        </div> : <img className="prop" alt="" src={contentAsset147(fixtureArt217(id,roomArt(id),scene217,chestOpen))} onError={artFallback(roomArt(id))}/>}
        {id==="bed"&&sleeper}
        {id==="stove"&&lit&&<span className="stove-mouth" aria-hidden="true"><img src={contentAsset147(art+"effects/fire_0.png")} alt=""/></span>}
        {id==="door"&&broken&&<img className="splinters" src="/assets/042/broken.webp" alt="Дверь выбита"/>}
      </>}</button>;
  };
  // Same feet/anchor projection and native y-order as the hero and neighbors.
  // Art is composed from already published isolated objects; the backend
  // owns exact collision polygons and movement endpoints.
  const floorProp=(id:string,label:string,src:string,x:number,y:number,w:number,h:number,action:()=>void,depth=y,disabled=false,scale?:number)=>{
    const d=design(id,[x,y],[w,h]);
    return <button type="button" className="fixture floor172-fixture" data-goal-fixture141={id} data-floor172-object={id}
      data-composition-portal={staging&&d.portal||undefined} data-composition-surface={staging&&d.surface||undefined} data-floor172-target={floorTarget172===id||undefined} data-floor174-object={(smeltery||id==="lower_hatch174")?id:undefined} data-floor174-target={floorTarget174===id||undefined} data-floor176-object={(herbalist||id==="lower_hatch176")?id:undefined} data-floor176-target={floorTarget176===id||undefined} data-floor194-object={(sanctum||id==="lower_hatch194")?id:undefined} aria-label={label}
      disabled={interactionDisabled||disabled} onClick={e=>{e.stopPropagation();action();}}
      style={{...feet(d.point),width:d.size[0]/5.4+"%",height:d.size[1]/9.6+"%",zIndex:staging?d.depth:depth}}>
      {scene217&&!d.portal&&!d.surface&&contact218(id)}
      {(!staging||!d.portal||id==="rune_door172")&&<img className="floor172-prop" alt="" data-room217-open-portal={scene217&&id==="rune_door172"&&!!floor172?.open||undefined} src={contentAsset147(fixtureArt217(id,src,scene217,chestOpen))} onError={artFallback(src)} data-forge174-replaced={!scene217&&id==="forge174"&&floor174?.restored&&forgeHotReady174||undefined} data-cauldron176-replaced={!scene217&&id==="cauldron"&&floor176?.restored&&cauldronHotReady176||undefined} style={!staging&&scale?{width:scale+"%",height:scale+"%",left:(100-scale)/2+"%",top:(100-scale)/2+"%"}:undefined} decoding="async"/>}
      {!scene217&&id==="forge174"&&<img className="forge174-hot" alt="" src={contentAsset147("/assets/174-smeltery/forge-hot.webp")}
        data-show={!!floor174?.restored&&forgeHotReady174} decoding="async" fetchPriority="low" onLoad={()=>setForgeHotReady174(true)} onError={()=>setForgeHotReady174(false)} />}
      {!scene217&&id==="cauldron"&&<img className="cauldron176-hot" alt="" src={contentAsset147("/assets/176-herbalist/cauldron-hot.webp")}
        data-show={!!floor176?.restored&&cauldronHotReady176} decoding="async" fetchPriority="low" onLoad={()=>setCauldronHotReady176(true)} onError={()=>setCauldronHotReady176(false)}/>}
      {scene217&&id==="forge174"&&floor174?.restored&&<img className="room217-forge-fire" alt="" src={contentAsset147(art217("effects","forge_fire"))} decoding="async" onError={e=>{e.currentTarget.hidden=true}}/>}
      {scene217&&id==="cauldron"&&floor176?.restored&&<img className="room217-cauldron-fire" alt="" src={contentAsset147(art217("effects","flame"))} decoding="async" onError={e=>{e.currentTarget.hidden=true}}/>}
      {scene217&&id==="forge174"&&floor174?.restored&&!!forgeEffect174&&
        <RoomWorkEffect218 key={"forge218:"+forgeEffect174} kind="forge" light={constrained}/>}
      {scene217&&id==="cauldron"&&floor176?.restored&&!!herbalistEffect176&&
        <RoomWorkEffect218 key={"cauldron218:"+herbalistEffect176} kind="cauldron" light={constrained}/>}
      {id==="anvil174"&&<span className="floor174-anvil-hit" aria-hidden="true"/>}
      {(herbalist||sanctum||id==="lower_hatch176")&&<span className="floor176-hit" aria-hidden="true"/>}
      <img className="floor172-pin" alt="" src="/assets/056/marker.png"/>
    </button>;
  };
  const host=visitors?.find(r=>r.id==="elder");
  const guest=(id:Resident124Id,name:string,marker:boolean,old=false)=>{
    const data=resident124Art[id];
    return <button key={id} type="button" className={"elder elder-interact resident124"+(id==="elder"?" mire-npc":"")}
      style={scene217?placement(project(data.point)):{...feet(data.point),zIndex:data.point[1]}} aria-label={name}
      aria-description={id==="elder"&&campaignElder171?"Цель основной кампании":marker?"Есть поручение":undefined} aria-haspopup="dialog"
      disabled={sleeping} data-resident124={id} data-campaign171-npc={id==="elder"&&campaignElder171||undefined} data-resident-quest={marker||undefined} onClick={e=>{
        e.stopPropagation();
        if(old)meetElder?.();else greet?.(id,e.currentTarget);
      }}>
      {scene217&&<i className="room218-npc-contact" aria-hidden="true"/>}
      <img src={contentAsset147(art+"characters/"+data.sprite+".png")} alt=""/>
      <span className={marker?"voices073-npc-marker":undefined} aria-hidden="true">{id==="elder"&&campaignElder171?<HearthSigil171 className="campaign171-npc-sigil"/>:marker?"◆ ":""}{name}</span>
    </button>;
  };
  return <div data-sleeping251={sleeping||undefined} data-room-composition219r1={viewRoom} data-room-art217={scene217||undefined} data-room182-budget={constrained?"light":"full"} data-spirit153={spirit||undefined} data-scene-covered={sceneCovered||undefined} data-fire={done?fire:undefined} style={spirit&&art045("navi-aura")?{["--navi-art045"]: `url("${art045("navi-aura")}")`} as React.CSSProperties:undefined} data-room172={butchery?"butchery_2":cellar?"cellar_1":undefined} data-room174={smeltery?"smeltery_3":room} data-room194={sanctum?"sanctum_5":undefined} data-room176={herbalist?"herbalist_4":undefined} data-cauldron176-lit={herbalist?Boolean(floor176?.restored):undefined} data-forge174-lit={smeltery?Boolean(floor174?.restored):undefined} className={["hearth-scene",layered?"layered":"",workshop648?"workshop648-scene":sanctum?"sanctum194":herbalist?"herbalist176":smeltery?"smeltery174":butchery?"butchery172":cellar?"workshop":"izba",night?"night":"day"].join(" ")} onClick={e=>{if(done&&!interactionDisabled){const b=e.currentTarget.getBoundingClientRect();move("walk",logicalPoint219r1(viewRoom,[(e.clientX-b.left)*540/b.width,(e.clientY-b.top)*960/b.height]))}}}>
    <img className="layer" key={scene217?candidate217:legacyBackdrop} src={contentAsset147(scene217?candidate217!:legacyBackdrop)} onError={()=>{if(scene217)setUnavailable217(candidate217)}} alt="" fetchPriority="high" decoding="async"/>
    {workshop648 ? (storage648Token&&onStorage648?<React.Suspense fallback={<button type="button" className="workshop648-entry" onClick={e=>{e.stopPropagation();move("storage648:exit")}}>В клеть</button>}><StorageRoom648 token={storage648Token} covered={sceneCovered||sleeping||!foreground219} disabled={!!interactionDisabled||walking} onSlot={onStorage648} onMove={move} chestOpen={!!chestOpen} heroPosition={position} compactCamera={compact648}/></React.Suspense>:<button type="button" className="workshop648-entry" onClick={e=>{e.stopPropagation();move("storage648:exit")}}>Вернуться в клеть</button>) : sanctum ? <>
      {/* The side arch belongs to the backdrop. Only its return route is interactive. */}
      <button type="button" className="fixture floor172-fixture sanctum194-exit" data-floor194-object="up5" data-goal-fixture141="up5" aria-label="В Знахарский чулан" disabled={interactionDisabled} style={{...feet(staging?design("up5",[120,657],[80,78]).point:scene217?[42,548]:[120,657]),width:(staging?78:scene217?84:80)/5.4+"%",height:(staging?90:scene217?178:78)/9.6+"%",zIndex:658}} onClick={e=>{e.stopPropagation();move("up5");}}><img className="floor172-pin" src="/assets/056/marker.png" alt=""/></button>
      {floorProp("altar194","Каменный алтарь","/assets/194-sanctum/altar.webp",401,716,scene217?118:102,scene217?88:69,()=>move("floor194:altar"))}
      {!constrained&&!sceneCovered&&<span className="sanctum194-atmosphere" aria-hidden="true">{!scene217&&<><i/><i/></>}</span>}
    </> : herbalist ? <>
      {floorProp("up4","В Старую плавильню","/assets/056/stairs.png",326,633,112,101,()=>move("up4"))}
      {floor176?.enabled&&<>
        {floor176.restored&&<span key={"glow"+herbalistEffect176} className={"cauldron176-glow"+(herbalistEffect176?" flare":"")} aria-hidden="true"/>}
        {floorProp("shelf","Лекарская полка","/assets/176-herbalist/shelf.webp",133,716,122,180,()=>move("floor176:station:shelf"))}
        {floorProp("healer","Лекарский стол","/assets/176-herbalist/healer.webp",414,787,142,135,()=>move("floor176:station:healer"))}
        {floorProp("cauldron","Знахарский котёл","/assets/176-herbalist/cauldron-cold.webp",115,819,148,178,()=>move("floor176:station:cauldron"))}
        {floorProp("chest176","Общий ларь",chestOpen?"/assets/056/open.png":"/assets/056/chest.png",431,877,91,89,()=>{if(!chestOpen)move("floor176:chest");})}
        <img hidden={staging} className="floor172-occluder" src="/assets/041/book.webp" alt="" style={{...feet([408,749]),width:38/5.4+"%",height:38/9.6+"%",zIndex:788,transform:"translate(-50%,-100%)"}} decoding="async"/>
        {floorProp("ledger","Журнал знахаря","/assets/041/book.webp",301,704,76,76,()=>move("floor176:station:ledger"),704,false,0)}
        <img hidden={staging} className="floor172-occluder" src="/assets/041/lantern.webp" alt="" style={{...feet([379,650]),width:42/5.4+"%",height:54/9.6+"%",zIndex:650,transform:"translate(-50%,-100%)"}} decoding="async"/>
        {floor194?.enabled&&onFloorGate194&&floorProp("lower_hatch194",floor194.open&&floor194.eligible?"В Запечатанное капище":"Запечатанный спуск",floor194.open?"/assets/0511/descent.webp":"/assets/0511/closed.webp",112,908,88,floor194.open?99:66,onFloorGate194)}
        {!scene217&&floor176.restored&&!!herbalistEffect176&&<span key={herbalistEffect176} className="cauldron176-steam" aria-hidden="true"><i/><i/></span>}
      </>}
    </> : smeltery ? <>
      {floorProp("up3","В Мясницкий погреб","/assets/056/stairs.png",360,625,103,92,()=>move("up3"))}
      {floor174?.enabled&&<>
        {floor174.restored&&<span key={forgeEffect174} className={"forge174-glow"+(forgeEffect174?" flare":"")} aria-hidden="true"/>}
        {floorProp("forge174","Кузнечный горн","/assets/174-smeltery/forge-cold.webp",118,780,180,240,()=>move("floor174:station:forge174"))}
        {floorProp("grind174","Точильный круг","/assets/174-smeltery/grindstone.webp",418,701,98,98,()=>move("floor174:station:grind174"),701,!floor174.fired)}
        {floorProp("anvil174","Наковальня","/assets/059/anvil.png",412,791,96,126,()=>move("floor174:station:anvil174"))}
        {floorProp("chest174","Общий ларь",chestOpen?"/assets/056/open.png":"/assets/056/chest.png",94,865,91,89,()=>{if(!chestOpen)move("floor174:chest");})}
        <img hidden={staging} className="floor172-occluder" src="/assets/041/lantern.webp" alt="" style={{...feet([340,612]),width:44/5.4+"%",height:55/9.6+"%",zIndex:612,transform:"translate(-50%,-100%)"}} decoding="async"/>
        {floor176?.enabled&&onFloorGate176&&floorProp("lower_hatch176",floor176.open&&floor176.marked&&floor176.eligible?"В Знахарский чулан":"Знахарская печать",floor176.open?"/assets/0511/descent.webp":"/assets/0511/closed.webp",393,874,112,floor176.open?130:82,onFloorGate176)}
        {!scene217&&floor174.restored&&!!forgeEffect174&&<span key={forgeEffect174} className="forge174-embers is-live" aria-hidden="true"><i/><i/></span>}
      </>}
    </> : butchery ? <>
      {floorProp("up2","В Сырую клеть","/assets/056/stairs.png",422,620,87,78,()=>move("up2"))}
      {floor172?.enabled&&<>
        {floorProp("ledger172","Книга","/assets/041/book.webp",251,550,76,76,()=>move("floor172:inspect"),550,false,62)}
        {floorProp("drying172","Сушильная полка","/assets/042/shelf.webp",164,678,95,125,()=>move("floor172:station:drying172"))}
        {floorProp("vat172","Кожевенный стол","/assets/059/tanner.png",418,748,140,110,()=>move("floor172:station:vat172"))}
        {floorProp("table172","Разделочный стол","/assets/041/bench.webp",145,769,144,130,()=>move("floor172:station:table172"))}
        {floorProp("chest172","Общий ларь",chestOpen?"/assets/056/open.png":"/assets/056/chest.png",100,846,91,89,()=>{if(!chestOpen)move("floor172:chest");})}
        {floor174?.enabled&&onFloorGate174&&floorProp("lower_hatch174",floor174.open&&floor174.marked&&floor174.eligible?"В плавильню":"Запечатанный спуск",floor174.open?"/assets/0511/descent.webp":"/assets/0511/closed.webp",382,868,120,floor174.open?134:88,onFloorGate174)}
        <img hidden={staging} className="floor172-occluder" src="/assets/041/lantern.webp" alt="" style={{...feet([344,575]),width:44/5.4+"%",height:55/9.6+"%",zIndex:575,transform:"translate(-50%,-100%)"}} decoding="async"/>
      </>}
    </> : cellar ? <>
      {!scene217&&<><img className="vault-arch" alt="" src={cellarArt.arch}/><span className="forge-light" aria-hidden="true"/></>}
      {storage648?.canEnter&&<button type="button" className="workshop648-entry" aria-label="В отдельную мастерскую" data-workshop648-entry disabled={!!interactionDisabled||walking} onClick={e=>{e.stopPropagation();move("storage648:enter")}}>В мастерскую →</button>}
      {object("stairs",243,735,228,203)}
      {object("workbench",120.5,786,181,178)}
      {done&&floor172?.enabled&&onFloorGate172&&floorProp("rune_door172",floor172.open&&floor172.eligible&&floor172.marked?"В погреб":"Каменная дверь",floor172.open?"/assets/0.3.0/objects/door_open.png":"/assets/0.3.0/objects/door_closed.png",scene217?464:floor172.open?469:453,scene217?510:683,scene217?142:floor172.open?184:155,scene217?72:95,onFloorGate172)}
    </> : <>
      {scene217 ? <>
        {cabin217("bed",107,868,245,184,"/assets/052/bed.png",undefined,856)}
        {/* The new backdrop already depicts the stove and the door. Their
            existing commands attach to the actual visible features. */}
        {cabin217("door",486,512,108,276)}
        {cabin217("stove",95,530,190,160)}
        {cabin217("chest",341,615,108,104,chestOpen?"/assets/056/open.png":art217("props","chest"),chestOpen?"/assets/056/open.png":"/assets/071/e2-chest-closed.webp",613)}
        {cabin217("hatch_stand",290,798,152,99,descending&&walking?"/assets/0511/descent.webp":art217("props","hatch"),"/assets/0511/closed.webp",1)}
        {still217("woodpile",57,650,70,58,art217("props","firewood"),"/assets/0511/woodpile.webp",652)}
        {target==="south_east"&&cabin217("south_east",396,810,120,74,art217("props","firewood"),"/assets/041/raw_firewood.webp")}
        {sceneFire==="prepared"&&!lit&&still217("fuel",92,468,75,44,art217("props","firewood"),"/assets/041/raw_firewood.webp",531)}
        {lit&&<><span className="room218-stove-floor-light" aria-hidden="true"/><span className="room217-stove-light" aria-hidden="true"/><RoomHearthFlame683 active={foreground219&&!sceneCovered&&!constrained} fire={sceneFire}/></>}
      </> : layered ? <>
        <img className="rafters" src="/assets/0511/rafters.webp" alt=""/>
        <img className="wall-shelves" src="/assets/0511/herbs.webp" alt=""/>
        <img className="woodpile" style={{...feet([57,650]),zIndex:652}} src="/assets/0511/woodpile.webp" alt=""/>
        {object("bed",107,868,245,184,856)}
        {object("door",448,612,119,210)}
        {/* The PNG includes lower transparent padding; sort by the plinth,
             not the art anchor, so a hero on the floor in front stays visible. */}
        {object("stove",171,658,182,262,628)}
        {object("chest",341,615,108,104,613)}
        {object("hatch_stand",290,798,152,99)}
      </> : <>
      {object("door",478,583,91,198)}
      {object("stove",107,550,106,107)}
      {object("chest",246,567,106,88)}
      {object("hatch_stand",303,684,167,66)}</>}
      {!scene217&&<>{object("south_east",396,810,120,74)}
      {target==="south_east" && <img className="wood" alt="" src="/assets/041/raw_firewood.webp"/>}
      {!layered && lit && <img className="flames" src={contentAsset147(art+"effects/fire_0.png")} alt=""/>}
      {lit && !layered && <div className="sparks" aria-hidden="true"><i/><i/><i/></div>}
      {!layered && <img className="layer" src={art+"rooms/izba/"+(night?"shadow_night":"light_day")+".png"} alt=""/>}
      {layered && lit && <span className="warm-pool"/>}
      {!layered && lit && <img className="layer fire-glow" src={art+"rooms/izba/light_stove_warm.png"} alt=""/>}</>}
      {layered && host && greet ? guest("elder",host.name,host.marker||!!elderQuest)
        : layered && meetElder ? guest("elder","Борислав",!!elderQuest,true)
        : scene217?<span className="elder room218-static-npc" style={placement(project(layered?[61,673]:[367.2,681.6]))}>
          <i className="room218-npc-contact" aria-hidden="true"/><img src={contentAsset147(art+"characters/elder_idle_0.png")} alt="Борислав"/>
          </span>:<img style={layered?{...feet([61,673]),zIndex:673}:{zIndex:681}} className="elder" src={art+"characters/elder_idle_0.png"} alt="Борислав"/>}
      {layered&&greet&&visitors?.filter(v=>v.id!=="elder"&&resident124Art[v.id]).map(v=>guest(v.id,v.name,v.marker))}
    </>}
    {staging&&foreground219&&details219r1(room).map(d=><span key={d.name} className="room219-detail" data-detail219={d.name} data-shade aria-hidden="true"
      style={{...feet(d.point),width:d.size[0]/5.4+"%",height:d.size[1]/9.6+"%",zIndex:d.depth}}>
      <img src={contentAsset147(environment219(d.name))} decoding="async" fetchPriority="low" alt="" onError={e=>{e.currentTarget.parentElement!.hidden=true}}/>
    </span>)}
    <Atmosphere227 visible={scene217&&foreground219&&!sceneCovered&&!constrained} plan={roomAtmosphere227(room,sceneFire,night,!!floor174?.restored)}/>
    <div className="dusk"/>
    {others.filter(r=>!r.sleeping251).map(r=><Neighbor key={r.id} r={r} viewRoom={viewRoom} covered={sceneCovered||sleeping} pick={pick} live={r.id===nearby}/>)}
    <div className={"traveller"+(spirit?" player153-spirit":"")} ref={hero} style={{...placement(project(position),viewRoom),visibility:sleeping?"hidden":undefined}}>
      {!sleeping&&<RoomFigure182 key={preset} preset={preset||"preset_m_wanderer_0"} exactPreset={local?.appearance?.preset}
        gender={local?.gender} inventory={local?.id===self?local.inventory:undefined} name={local?.name}
        moving={walking} covered={sceneCovered} active={!spirit}/>}
    </div>
    {layered&&room==="izba"&&onBuffy245&&startBuffy245&&<Buffy245Presence cat={buffy245} offer={buffy245Offer} staged={staging} covered={sceneCovered} disabled={buffy245Disabled||sleeping} open={onBuffy245} start={startBuffy245}/>}
    {profile&&<ResidentProfile key={profile.id} r={profile} preset={roomResidentPreset182(profile)} close={()=>pick(undefined)}/>}
  </div>
}

const Neighbor=React.memo(function Neighbor({r,covered,pick,live,viewRoom}:{r:ResidentPublic;viewRoom?:string;covered:boolean;pick:(id:string)=>void;live:boolean}){
  const ref=React.useRef<HTMLDivElement>(null);
  const walk=r.walk;
  React.useLayoutEffect(()=>{
    if(covered||!walk||!ref.current||!walk.ms||matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    const motion=followRoute(ref.current,walk.path,walk.ms,elapsedWalk(walk,performance.now()));
    return ()=>motion?.cancel();
  },[walk,covered]);
  const preset=roomResidentPreset182(r);
  const shownGear=r.equipment?.filter(g=>g.slot==="MAIN_HAND"||g.slot==="OFF_HAND"||g.slot==="BODY")??[];
  return <div className={"traveller neighbor"+(r.spirit153?" player153-spirit":"")} data-away={!!r.away} data-chill={r.has_chill} ref={ref} style={placement(stagePoint219r1(viewRoom,[r.pos_x*540,r.pos_y*960]),viewRoom)}>
    {preset&&<RoomFigure182 key={preset} preset={preset} exactPreset={r.appearance?.preset} gender={r.gender}
      kit={live?r.visual182:undefined} name={r.name} moving={!!walk&&!covered} covered={covered} remote active={live}/>}
    <button className="neighbor152-hit" type="button" aria-label={r.name} aria-haspopup="dialog"
      tabIndex={covered?-1:undefined}
      data-remote-character={r.id} data-remote-preset={preset} data-remote-gender={r.gender} data-away={!!r.away}
      data-remote-room={r.room_location} data-remote-equipment={r.equipment?.map(g=>g.template_code).join(",")}
      onClick={e=>{e.stopPropagation();if(!covered)pick(r.id);}}>
      <small aria-hidden="true">{r.name}{r.has_chill?" · озноб":""}{r.away?" · отошёл":!walk&&r.activity?" · "+r.activity:""}</small>
      {!preset&&<span className="neighbor152-unknown" aria-hidden="true">◆</span>}
      {shownGear.length>0&&<span className="neighbor152-gear" aria-hidden="true">{shownGear.map(g=><Goods key={g.slot} code={g.template_code}/>)}</span>}
    </button>
  </div>;
});
