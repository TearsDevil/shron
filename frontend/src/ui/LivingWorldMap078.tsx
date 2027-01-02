import {Action681,Plate681} from "./gameKit681/GameKit681";
import "./worldBook702.css";
import "./visual668.css";
import type {RoadDuration065} from "./roadDurations065";
import {locationPlate221} from "./locationArt221";
import type {Objective141} from "./objective141";
import {HearthSigil171} from "./Campaign171";
import {GearWarning160} from "./GearWarning160";
import {gearWarnings160,type GearWarning160 as GearWarning} from "./gearPrepIntent160";
import {CoopInvite156} from "../coop156/CoopInvite";
import {landmarkBox,world102Enabled} from "./world102Art";
import {useGameStore} from "../store/useGameStore";
import {ResidentProfile} from "../community152/ResidentProfile";
import {residentPreset} from "../community152/presence";
import {MapResidents} from "../community154/MapResidents";
import {activityLabel154,presentByStop154,type MapPresencePlayer154} from "../community154/presence";
import {contentAsset147} from "../art/contentAssets147.ts";
import type {MarshPoint146} from "./chronicle097Data";
import {markTravel137} from "../lifecycle/departure137";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {WorldBadge130} from "../world130/WorldBadge130";
import type {HuntRegion} from "../hunt087/api";
import { createPortal } from "react-dom";
import { useWorldCamera } from "./world079Camera";
import { useEffect, useLayoutEffect, useMemo, useRef, useState, useId, type CSSProperties } from "react";
import { Goods } from "./Artwork";
import {MapMaterialCard163} from "./MapMaterialCard163";
import {JourneyMapNotes163} from "./JourneyMapNotes163";
import {knownJourneyStops163,observedLinks163,type JourneyMap163} from "./journeyMap163";
import {visibleMapStops220,visibleMapLinks220} from "./worldDiscovery220";
import { world093Routes, world093Trails, world093StoryArt, world093BossArt } from "./world093Catalog";
import { request } from "../api/client";
import {Preparation261} from "./Preparation261";
import type { Mire } from "../mire063/api";
import "./world078.css";
import type { VisualWeather130 } from "./weather130";
import {privateWorldArt as privateAssets,worldGroundUrl as baseUrl} from "./world082Ground";

const W=756,H=1344;
const absentPresence:MapPresencePlayer154[]=[];
const mapMotifs:Record<string,string>=Object.fromEntries([...Object.values(world093Routes),...Object.values(world093Trails)].map(p=>[p.id,p.motif]));
const points=[
 {title:"Изба",x:.50,y:.522,anchor:.85,w:205,art:"shelter"},
 {title:"Болотные земли",x:.405,y:.733,anchor:.903,w:126,art:"swamp_gate"},
 {title:"Сухой Кряж",x:.63,y:.182,anchor:.938,w:171,art:"belltower"}
] as const;
type Entry={open:boolean; reopen?:boolean; action:()=>void};
export type MapAction={label:string;action:()=>void;disabled?:boolean;id?:string};
export type MapDestination={id:string;discovered?:boolean;title:string;label?:string;point?:{x:number;y:number;marker?:string;object?:string};
 image?:string;danger?:string;intro?:string;enemy?:string;loot?:{code:string;name:string}[];locked?:string;
 details?:string[];marshPoints?:MarshPoint146[];requirements?:{label:string;met:boolean}[];goal?:boolean;side?:boolean;via?:string;primary?:MapAction;storyAction?:MapAction;alternatives?:MapAction[];gatherAction?:MapAction;travelDurations?:RoadDuration065[]};
type Props={preparation261Enabled?:boolean;departureNotice?:string;journey?:JourneyMap163;prepareGear?:(warning:GearWarning)=>void;browseRegion?:string;visible?:boolean;firstRoute?:boolean;token:string;home:()=>void;trails?:()=>void;mire:Entry;ridge:Entry;busy:boolean;hunt?:Partial<Record<HuntRegion,()=>void>>;
 conditions?:VisualWeather130; storyGoal?:string; storyObjective?:Objective141; trackedStops?:string[]; destinations?:MapDestination[];selected?:string|null;onSelect?:(id:string|undefined)=>void;extraActions?:MapAction[]};
type ScreenPoint=MapDestination & {point:NonNullable<MapDestination["point"]>;cx:number;cy:number};
type Rect={x:number;y:number;w:number;h:number};
const touches=(a:Rect,b:Rect)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
function labelLayout(stops:ScreenPoint[],width:number,height:number,top:number,bottom:number,art:Rect[]=[]){
 const result:Record<string,{left:number;top:number;width:number}|undefined>={};
 const occupied=[...stops.map(p=>({x:p.cx-16,y:p.cy-16,w:32,h:32})),...art];
 const order=[...stops].sort((a,b)=>Number(!!b.goal)-Number(!!a.goal)||Number(!!a.locked)-Number(!!b.locked));
 for(const p of order){
  const w=Math.min(118,Math.max(36,Math.ceil((p.label??p.title).length*7)+15));
  const h=21;
  const boxes=[{x:p.cx-w/2,y:p.cy+20},{x:p.cx+20,y:p.cy-h/2},{x:p.cx-20-w,y:p.cy-h/2},{x:p.cx-w/2,y:p.cy-19-h}];
  const box=boxes.map(b=>({...b,w,h})).find(b=>b.x>=2&&b.x+w<=width-2&&b.y>=top&&b.y+h<=height-bottom&&!occupied.some(o=>touches({...b,x:b.x-2,y:b.y-2,w:b.w+4,h:b.h+4},o)));
  if(box){occupied.push(box);result[p.id]={left:box.x-p.cx+22,top:box.y-p.cy+22,width:w};}
 }
 return result;
}

export default function LivingWorldMap({preparation261Enabled=false,departureNotice,prepareGear,token,home,trails,mire,ridge,busy,hunt,conditions,storyGoal,storyObjective,trackedStops=[],destinations=[],selected,onSelect,extraActions=[],visible=true,firstRoute=false,browseRegion,journey}:Props){
 const inventory=useGameStore(s=>visible&&!firstRoute&&!browseRegion?s.snapshot?.me.inventory:undefined);
 const roster=useGameStore(state=>visible&&!firstRoute&&!journey?state.mapPresence:absentPresence);
 const [profileId,openProfile]=useState<string>();
 const [material,setMaterial]=useState<{code:string;name:string}>();
 const [prepOpen261,setPrepOpen261]=useState(false);
 useEffect(()=>{if(!visible||!preparation261Enabled||browseRegion)setPrepOpen261(false);},[visible,preparation261Enabled,browseRegion]);
 const readOnly=!!journey;
 const [loadedLandmarks,setLoadedLandmarks]=useState(new Set<string>());
 const profileEquipment=useGameStore(state=>visible&&profileId?
   (state.liveResidents??state.snapshot?.residents)?.find(p=>p.id===profileId)?.equipment:undefined);
 const veilId=useId().replace(/:/g,"")+"-known220";
 const firstKnown=firstRoute&&!readOnly?destinations.find(p=>p.discovered===true&&!p.locked&&p.id!=="shelter"&&p.point)?.point:undefined;
 const firstPair=firstKnown?[{x:points[0].x*W,y:points[0].y*H},{x:firstKnown.x*W,y:firstKnown.y*H}] as const:undefined;
 const map=useWorldCamera(visible,firstPair),viewRef=useRef(map.view),renderFrame=useRef(()=>{}),swipe=useRef<number>(),closeButton=useRef<HTMLButtonElement>(null);
 viewRef.current=map.view;
 const busyRef=useRef(busy),visibleRef=useRef(visible),rendererState=useRef(()=>{});
 useLayoutEffect(()=>{
   busyRef.current=busy;visibleRef.current=visible;rendererState.current();
   if(!visible)markTravel137("map-park");
 },[busy,visible]);
 const weatherRef=useRef(conditions);weatherRef.current=conditions;
 const mount=useRef<HTMLDivElement>(null),admission=useRef({mire:false,ridge:false});
 const [localActive,setLocalActive]=useState<string>(),[render,setRender]=useState("static"),[baseReady,setBaseReady]=useState(false);
 const activeId=onSelect?selected??undefined:localActive;
 const active=points.findIndex(p=>p.art===activeId);
 const setSelection=(id:string|undefined)=>{setLocalActive(id);onSelect?.(id);};
 const basePainted=useRef(false);
 const [rendererCanStart,allowRenderer]=useState(!privateAssets);
 useEffect(()=>{
  if(rendererCanStart||!visible)return;
  // Slow/missing image: keep the original procedural map available.
  const timer=window.setTimeout(()=>allowRenderer(true),1100);
  return()=>window.clearTimeout(timer);
 },[rendererCanStart,visible]);
 useEffect(()=>{
  if(!baseReady||rendererCanStart||!visible)return;
  let second=0;
  const first=requestAnimationFrame(()=>{second=requestAnimationFrame(()=>{
   performance.mark("shron-map:ground-frame");allowRenderer(true);
  });});
  return()=>{cancelAnimationFrame(first);cancelAnimationFrame(second);};
 },[baseReady,rendererCanStart,visible]);
 const [status,setStatus]=useState<Record<number,{label:string;goal?:string;knownEnemy?:string}>>({});
 useEffect(()=>{
  if(browseRegion||!visible||active<1||!(active===1?mire.open:ridge.open))return;
  const abort=new AbortController();
  const show=(label:string,goal?:string,knownEnemy?:string)=>{if(!abort.signal.aborted)setStatus(old=>({...old,[active]:{label,goal,knownEnemy}}));};
  if(active===1){void request<Mire>("/v063/mire",token,undefined,abort.signal).then(p=>{
   show(p.status==="complete"?"Глава завершена":p.status==="decision"?"Босс побеждён":p.bossDiscovered?"Босс обнаружен":"Расследование",p.objective,p.bossDiscovered||["decision","complete"].includes(p.status)?world093BossArt.mire.name:undefined);
  }).catch(()=>{});}
  else {void request<{step:string;objective?:string}>("/v067/ridge",token,undefined,abort.signal).then(p=>{
   show(p.step==="complete"?"Глава завершена":["decision","report"].includes(p.step)?"Босс побеждён":["tower_prep","battle"].includes(p.step)?"Босс обнаружен":"Расследование",p.objective,["tower_prep","battle","decision","report","complete"].includes(p.step)?world093BossArt.ridge.name:undefined);
  }).catch(()=>{});}
  return()=>abort.abort();
 },[visible,active,token,mire.open,ridge.open,browseRegion]);
 // The ground, destinations and route controls are independently useful.
 // Don't let decorative module parse, Canvas init or optional decodes take
 // the first interaction frame, including when the existing map is parked.
 useEffect(()=>{
  const host=mount.current;if(!host||!rendererCanStart)return;
  let cancelled=false,loading=false,timer:number|undefined,dispose:(()=>void)|undefined;
  const eligible=()=>isForeground136()&&visibleRef.current&&!busyRef.current;
  const schedule=()=>{
   if(cancelled||loading||dispose)return;
   if(!eligible()){window.clearTimeout(timer);timer=undefined;return;}
   if(timer!==undefined)return;
   timer=window.setTimeout(()=>{
    timer=undefined;
    if(cancelled||!eligible())return;
    loading=true;
    performance.mark("shron-map:pixi-import-start");
    void import("./worldAtmosphere148").then(({mountWorldAtmosphere148})=>{
     if(cancelled)return;
     performance.mark("shron-map:pixi-import-end");
     // If the player left while the code loaded, register the original
     // foreground/park gates; they won't start the renderer while hidden.
     dispose=mountWorldAtmosphere148({host,points,W,H,viewRef,weatherRef,admission,basePainted,visibleRef,busyRef,renderFrame,rendererState,setRender});
    }).catch(()=>{if(!cancelled)setRender("static");});
   },privateAssets?400:0);
  };
  rendererState.current=schedule;
  const unsubscribe=subscribeForeground136(schedule);
  schedule();
  return()=>{cancelled=true;window.clearTimeout(timer);unsubscribe();rendererState.current=()=>{};dispose?.();};
 },[rendererCanStart]);
 useEffect(()=>renderFrame.current(),[map.view,baseReady]);
 useLayoutEffect(()=>{
  if(!visible)return;
  performance.mark("shron-map:shell");
  const previous=document.activeElement instanceof HTMLElement?document.activeElement:null;
  closeButton.current?.focus({preventScroll:true});
  const old=document.body.style.overflow;
  document.body.style.overflow="hidden";
  return()=>{document.body.style.overflow=old;if(previous?.isConnected)previous.focus({preventScroll:true});};
 },[visible]);
 const controlsMarked=useRef(false);
 useLayoutEffect(()=>{
  if(!visible){controlsMarked.current=false;return;}
  if(map.view.width<=1||controlsMarked.current)return;
  controlsMarked.current=true;
  performance.mark("shron-map:controls-ready");
 },[visible,map.view.width]);
 const [sheetDrag, setSheetDrag]=useState(0),[details,setDetails]=useState(false);
 const [durationOpen,setDurationOpen]=useState(false),[duration,setDuration]=useState<{stop:string;mode:number}>();
 const [insets,setInsets]=useState({top:64,bottom:56});
 const topBar=useRef<HTMLDivElement>(null),controls=useRef<HTMLDivElement>(null);
 useEffect(()=>{
  const top=topBar.current,foot=controls.current;if(!top||!foot)return;
  const measure=()=>setInsets({top:Math.max(58,top.getBoundingClientRect().bottom-14),bottom:Math.max(40,window.innerHeight-foot.getBoundingClientRect().top+3)});
  const ro=new ResizeObserver(measure);ro.observe(top);ro.observe(foot);measure();
  return()=>ro.disconnect();
 },[]);
 useEffect(()=>{setDetails(false);setDurationOpen(false);setDuration(undefined);setMaterial(undefined);},[activeId,visible]);
 const fixed:MapDestination[]=points.map((p,i)=>{
  const entry=i===1?mire:ridge,huntKey=i===2?"ridge":"mire";
  const admitted=i===0||!!entry.open||!!entry.reopen||!!hunt?.[huntKey];
  const state=status[i], title=p.title, known=entry.open?state?.knownEnemy:undefined;
  const art=i===0?world093StoryArt.home:i===1?world093StoryArt.mire:world093StoryArt.ridge;
  return {id:p.art,discovered:admitted,title,point:{x:p.x,y:p.y}, image:i===0?art.cardArt:known?(i===1?world093BossArt.mire.cardArt:world093BossArt.ridge.cardArt):privateAssets?art.cardArt:undefined, enemy:i>0?known:undefined,
   goal:i>0&&!!entry.reopen, side:false,
   intro:i===0?"Здесь можно отдохнуть и подготовиться к походу.":entry.open?(state?.goal??(entry.reopen?"Продолжи начатый путь.":"Сверь цель и припасы перед дорогой.")):undefined,
   locked:admitted?undefined:i===2?"Заверши болотное расследование и сдай отчёт.":"Поговори с Бориславом и продолжи расследование.",
   details:state?.label?[state.label]:undefined,
   primary:i===0?{label:"К очагу",action:home}:entry.open?{label:entry.reopen?"Продолжить путь":"Отправиться в путь",action:entry.action}:undefined,
   alternatives:i>0&&hunt?.[huntKey]?[{id:"hunt:"+huntKey,label:"Выйти на охоту",action:hunt[huntKey]!}]:[],
  };
 });
 const knownIds=readOnly&&journey?new Set(knownJourneyStops163(journey)):undefined;
 const stops=visibleMapStops220([...(firstRoute?fixed.slice(0,1):fixed).map(p=>({...p,...destinations.find(d=>d.id===p.id),point:destinations.find(d=>d.id===p.id)?.point??p.point})),...destinations.filter(d=>!fixed.some(p=>p.id===d.id))],knownIds)
  .map(stop=>{
   const marked=stop.id===storyGoal?{...stop,goal:true}:stop;
   if(readOnly){
    // No admission spoilers or action shortcuts from the expedition view.
    // These are current/visited or explicitly offered outgoing map markers.
    const {locked,primary,storyAction,alternatives,gatherAction,travelDurations,requirements,enemy,marshPoints,details,...visibleStop}=marked;
    return {...visibleStop,locked:undefined,primary:undefined,storyAction:undefined,alternatives:[],gatherAction:undefined,travelDurations:undefined,requirements:[],enemy:undefined,marshPoints:undefined,details:[]};
   }
   return browseRegion?{...marked,primary:undefined,storyAction:undefined,gatherAction:undefined,travelDurations:undefined,alternatives:[],...(stop.id===browseRegion?{locked:undefined}:{})}:marked;
  });

 const knownLandmarks=stops.filter(s=>points.some(p=>p.art===s.id)).map(s=>s.id).join(",");
 admission.current={mire:stops.some(s=>s.id==="swamp_gate"),ridge:stops.some(s=>s.id==="belltower")};
 useEffect(()=>{if(visible){rendererState.current();renderFrame.current();}},[knownLandmarks,visible]);
 useEffect(()=>{if(visible&&activeId&&!stops.some(s=>s.id===activeId))setSelection(undefined);},[visible,activeId,stops.map(s=>s.id).join(",")]);
 const located=stops.filter((p):p is MapDestination&{point:NonNullable<MapDestination["point"]>}=>!!p.point).map(p=>({...p,cx:map.view.x+p.point.x*W*map.view.scale,cy:map.view.y+p.point.y*H*map.view.scale}));
 const links=visibleMapLinks220(located,readOnly&&journey?observedLinks163(journey):undefined);

 const objects:Record<string,NonNullable<ReturnType<typeof landmarkBox>>>={};
 if(visible&&world102Enabled){
  const fixedArt=points.filter(p=>stops.some(s=>s.id===p.art)).map(p=>{
   const w=p.w*map.view.scale;
   return {x:map.view.x+p.x*W*map.view.scale-w/2,y:map.view.y+p.y*H*map.view.scale-w*p.anchor,w,h:w};
  });
  const ordered=[...located].filter(p=>!p.locked&&p.cx>=0&&p.cy>=0&&p.cx<map.view.width&&p.cy<map.view.height)
    .sort((a,b)=>Number(!!b.goal)-Number(!!a.goal));
  for(const p of ordered){
   const others=located.filter(q=>p.id!==q.id).map(q=>({x:q.cx-22,y:q.cy-22,w:44,h:44}));
   const art=landmarkBox(p.cx,p.cy,map.view.scale,p.id,[...fixedArt,...others,...Object.values(objects).map(a=>a.visual)]);
   if(art)objects[p.id]=art;
  }
 }
 const labels=labelLayout(located,map.view.width,map.view.height,insets.top,insets.bottom,Object.entries(objects)
   .filter(([id])=>loadedLandmarks.has(id)).map(([,landmark])=>landmark.visual));
 const current=stops.find(p=>p.id===activeId);
 const admitted=stops.filter(p=>p.point&&!p.locked).map(p=>p.id).join(",");
 const [presenceClock,setPresenceClock]=useState(0);
 useEffect(()=>{
   if(!visible)return;
   const now=Date.now()/1000;
   const next=Math.min(...roster.map(p=>p.activityUntil??Infinity).filter(t=>t>now));
   if(!Number.isFinite(next))return;
   const timer=setTimeout(()=>setPresenceClock(t=>t+1),Math.max(20,(next-now)*1000+25));
   return()=>clearTimeout(timer);
 },[roster,visible,presenceClock]);
 const presence=useMemo(()=>presentByStop154(roster,new Set(admitted.split(","))),[roster,admitted,presenceClock,visible]);
 // The same accepted region painting as the journey, only for the known
 // selected normal route; preserve specific chapter/boss art. No prefetch.
 const cardPlate=current?.primary?.id==="depart-road"?locationPlate221({region:current.id}):undefined;
 const selectedCardArt=cardPlate?contentAsset147("/assets/shron221-private/backgrounds/"+cardPlate.id+".webp"):current?.image;
 const here=current?presence.get(current.id):undefined;
 const profile=visible?here?.find(p=>p.id===profileId):undefined;
 useEffect(()=>{if(profileId&&!profile)openProfile(undefined);},[profileId,profile]);
 const requirements=current?.requirements??[];
 const travelDurations=current?.primary?.id==="depart-road"?current.travelDurations??[]:[];
 const selectedDuration=travelDurations.find(d=>d.mode===(duration?.stop===current?.id?duration?.mode:0))??travelDurations[0];
 const complete=requirements.filter(item=>item.met).length;
 const brief=useRef<HTMLDivElement>(null);
 useEffect(()=>{
  if(!visible)return;
  if(brief.current)brief.current.scrollTop=0;
  if(!activeId || map.view.width<=1)return;
  if(firstRoute&&!readOnly&&located.length===2)return;
  const point=located.find(stop=>stop.id===activeId);
  if(point&&(point.cy<insets.top+32||point.cy>map.view.height*.52||point.cx<36||point.cx>map.view.width-36))
   map.center(point.point.x*W,point.point.y*H,Math.max(1.28,map.view.zoom),.43);
  // Only selection and viewport resize refocus the camera, never a pan/pinch frame.
 },[visible,activeId,map.view.width,map.view.height]);
 const zoomMap702A=(step:number)=>{
  const v=map.view;
  if(v.width<=1||v.scale<=0)return;
  map.center((v.width*.5-v.x)/v.scale,(v.height*.49-v.y)/v.scale,Math.max(1,Math.min(2.4,v.zoom+step)),.49);
 };
 const closeSheet=()=>{setMaterial(undefined);openProfile(undefined);setSelection(undefined);setSheetDrag(0);swipe.current=undefined;};
 const select=(point:ScreenPoint)=>setSelection(point.id);
 const onCancel=()=>{if(material)setMaterial(undefined);else if(current)closeSheet();else home();};
 const closeMap=()=>{setMaterial(undefined);setSelection(undefined);home();};
 const markBaseReady=()=>{
  if(basePainted.current)return;
  basePainted.current=true;
  performance.mark("shron-map:base-paint");
  setBaseReady(true);
 };
 return createPortal(<section hidden={!visible} className="world079" data-world702a data-first-route142={firstRoute||undefined} data-world-readonly163={readOnly||undefined} aria-label={readOnly?"Карта текущего пути":"Живая карта долины"} role="dialog" aria-modal={visible||undefined} tabIndex={-1}
  onKeyDown={e=>{if(e.key==="Escape"&&!(e.target as HTMLElement).closest("dialog[open]")){e.stopPropagation();onCancel();}}}>
  <div ref={map.surface} className="world079__map" data-render={baseReady?"private-art":render} data-renderer={render} data-world-part={conditions?.part} data-world-weather={conditions?.weather} data-zoom={map.view.zoom.toFixed(3)}
   data-offset-x={map.view.x.toFixed(2)} data-offset-y={map.view.y.toFixed(2)} {...map.gestures}>
   {privateAssets&&<img className="world079__ground" src={baseUrl} alt="" draggable={false} width={W} height={H}
    fetchPriority="high" onLoad={markBaseReady} onError={()=>allowRenderer(true)}
    style={{opacity:baseReady?1:0,transform:`translate3d(${map.view.x}px,${map.view.y}px,0) scale(${map.view.scale})`}}/>}
   {/* Fixed landmark art is a normal, immediately requested image. It is
       no longer delayed behind Pixi initialization or decoded twice.
       Only known stops may request their own landmark. */}
   {visible&&privateAssets&&points.filter(p=>stops.some(s=>s.id===p.art)).map(p=>
    <img key={p.art} className="world230-fixed-landmark" data-landmark230={p.art}
     src={contentAsset147("/assets/world078-private/world_map_"+p.art+".webp")}
     alt="" draggable={false} decoding="async" fetchPriority={firstRoute?"high":"low"}
     style={{left:map.view.x+p.x*W*map.view.scale,top:map.view.y+p.y*H*map.view.scale,
      width:p.w*map.view.scale,height:p.w*map.view.scale,transform:`translate(-50%, -${p.anchor*100}%)`}}
     onError={e=>{e.currentTarget.hidden=true;}}/>
   )}
   <div ref={mount} className="world079__canvas" aria-hidden="true"/>
   <svg className="world220__veil" aria-hidden="true" width={W} height={H} viewBox={`0 0 ${W} ${H}`}
    style={{transform:`translate3d(${map.view.x}px,${map.view.y}px,0) scale(${map.view.scale})`}}>
    <defs>
     <linearGradient id={veilId+"-tone"} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#162321"/><stop offset="1" stopColor="#101b1a"/></linearGradient>
     <radialGradient id={veilId+"-clear"}>
      <stop offset="0" stopColor="black"/><stop offset=".69" stopColor="black"/>
      <stop offset=".84" stopColor="black" stopOpacity=".6"/><stop offset="1" stopColor="black" stopOpacity="0"/>
     </radialGradient>
     <mask id={veilId} maskUnits="userSpaceOnUse" x="0" y="0" width={W} height={H} style={{maskType:"luminance"}}>
      <rect width={W} height={H} fill="white"/>
      {/* Black clears fog; transparency at the edge blends into unknown terrain.
          Static vector gradient, no blur filter, ticker or added bitmap. */}
      {[{w:125,a:.22},{w:102,a:.40},{w:80,a:1}].map(layer=><g key={layer.w} fill="none" stroke="black" opacity={layer.a} strokeLinecap="round">
       {links.map(({from,to})=><path key={from.id+":"+to.id} d={`M ${from.point.x*W} ${from.point.y*H-22} L ${to.point.x*W} ${to.point.y*H-22}`} strokeWidth={layer.w}/>)}
      </g>)}
      {located.map(p=><ellipse key={p.id} cx={p.point.x*W} cy={p.point.y*H-28} rx={159} ry={175} fill={`url(#${veilId}-clear)`}/>)}
     </mask>
    </defs>
    <rect width={W} height={H} fill={`url(#${veilId}-tone)`} mask={`url(#${veilId})`}/>
   </svg>
   <svg className="world093__routes" aria-hidden="true" width={map.view.width} height={map.view.height}>
    {links.map(({from,to:p})=>{
     if(readOnly)return <path key={p.id} data-journey-link163={p.id} data-link220-from={from.id} data-link220-to={p.id} d={`M ${from.cx} ${from.cy} L ${p.cx} ${p.cy}`}/>;
     const bend=Math.max(-36,Math.min(36,(p.cx-from.cx)*.33));
     return <path key={p.id} data-link220-from={from.id} data-link220-to={p.id} data-closed={!!p.locked} data-side={!!p.side} data-goal={!!p.goal}
      d={`M ${from.cx} ${from.cy} Q ${(from.cx+p.cx)/2+bend} ${(from.cy+p.cy)/2+bend} ${p.cx} ${p.cy}`}/>;
    })}

   </svg>
   {world102Enabled&&<div className="world102__landmarks" aria-hidden="true">
     {Object.entries(objects).map(([id,a])=><img key={id} src={a.src} alt="" draggable={false} decoding="async" fetchPriority="low"
       data-world-landmark={id} data-ready={loadedLandmarks.has(id)}
       style={{left:a.x,top:a.y,width:a.w,height:a.h}}
       onLoad={()=>setLoadedLandmarks(old=>old.has(id)?old:new Set([...old,id]))}
       onError={()=>setLoadedLandmarks(old=>{if(!old.has(id))return old;const next=new Set(old);next.delete(id);return next;})}/>)}
   </div>}
   {located.map(p=>{
    const fixedIndex=points.findIndex(i=>i.art===p.id),allowed=!p.locked;
    const storyTarget=p.id===storyGoal;
    const materialTarget=allowed&&!browseRegion&&trackedStops.includes(p.id);
    const count=presence.get(p.id)?.length??0;
    const landmark=!!objects[p.id]&&loadedLandmarks.has(p.id);
    const currentHero=journey?.currentId===p.id;
    const state=currentHero?"Ты здесь":p.id==="shelter"?(readOnly?"Изба":"Здесь"):readOnly?(journey?.mapVisited163?.some(v=>v.regionId===p.id)?"Посещено":"Известная тропа"):!allowed?p.storyAction?.id==="open-shrine178"?"Личный сюжетный путь":p.primary?"Нужно подготовиться":"Закрыто":p.goal?"Цель":status[fixedIndex]?.label??"Доступно";
    const mark=state==="Босс обнаружен"?"danger":p.goal?"quest":"available";
    const label=labels[p.id];
    const offscreen=p.cx<10||p.cx>map.view.width-10||p.cy<insets.top-13||p.cy>map.view.height-insets.bottom+12;
    return <button key={p.id} type="button" className="world079__point world093__point" data-area={p.id} data-world-location={p.id} data-locked={!allowed}
     data-current163={currentHero||undefined} data-visited163={journey?.mapVisited163?.some(v=>v.regionId===p.id)||undefined} data-goal={!!p.goal} data-goal-target141={storyTarget?p.id:undefined} data-material-goal160={materialTarget||undefined} data-side={!!p.side} data-object={!!p.point.object} data-landmark={landmark||undefined} data-motif={mapMotifs[p.id]} tabIndex={offscreen?-1:0}
     style={{"--x":p.cx+"px","--y":p.cy+"px"} as CSSProperties}
     aria-label={p.title+" · "+(storyTarget?"Сюжетная цель · ":"")+(materialTarget?"Сырьё для рецепта · ":"")+state+(count?" · Игроков: "+count:"")} aria-pressed={p.id===activeId}
     onClick={e=>{if(e.detail===0||map.allowTap())select(p);}}>
     <span className="world079__marker">{landmark?null:p.point.object?<img className="world093__object" alt="" width="34" height="34" draggable={false} loading={offscreen?"lazy":"eager"} decoding="async" fetchPriority="low" src={p.point.object}/>:
      privateAssets&&allowed?<img alt="" width="28" height="28" draggable={false} src={contentAsset147("/assets/world078-private/world_map_marker_"+mark+".webp")}/>:p.point.marker??(allowed?"◆":"•")}
      {storyTarget&&<HearthSigil171 className="campaign171-map-sigil"/>}
      {count>0&&<span className="map154-count" aria-hidden="true" data-map-presence-count={count}>{count}</span>}</span>
     {label&&<b className="world093__point-label" style={{left:label.left,top:label.top,width:label.width}}>{p.label??p.title}</b>}
    </button>;
   })}
  </div>
  <div ref={topBar} className="world079__top">
   <h2><Plate681>Карта долины</Plate681>{readOnly&&<small>Текущий поход · просмотр</small>}</h2>
   {conditions&&<WorldBadge130 conditions={conditions} location="map"/>}
   <button ref={closeButton} type="button" aria-label={readOnly?"Закрыть карту пути":"Закрыть карту"} onClick={closeMap}>✕</button>
  </div>
  <div ref={controls} className="world079__controls">
   {!current&&<>
    <button type="button" data-world702-zoom="out" onClick={()=>zoomMap702A(-.3)} disabled={map.view.zoom<=1.001} aria-label="Отдалить карту">−</button>
    <button type="button" data-world702-zoom="in" onClick={()=>zoomMap702A(.3)} disabled={map.view.zoom>=2.399} aria-label="Приблизить карту">+</button>
   </>}
   {readOnly&&journey?<button type="button" onClick={()=>{
      const place=located.find(p=>p.id===journey.currentId);if(place){setSelection(place.id);map.center(place.point.x*W,place.point.y*H,Math.max(1.28,map.view.zoom),.43);}
    }} aria-label="Показать текущее место">◆ Здесь</button>:
    <button type="button" onClick={()=>{closeSheet();map.center(points[0].x*W,points[0].y*H);}} aria-label="Центрировать на избе">⌂</button>}
   {!readOnly&&trails&&<button type="button" onClick={trails}>Ближние тропы</button>}
   {!readOnly&&!browseRegion&&extraActions.map(a=><button type="button" key={a.id??a.label} data-map-action={a.id} data-world-action={a.id} onClick={a.action} disabled={busy||a.disabled}>{a.label}</button>)}
   {!readOnly&&!browseRegion&&preparation261Enabled&&!current&&<button type="button" data-map-action="preparation261" disabled={busy} onClick={()=>setPrepOpen261(true)}>Припасы и изба</button>}
  </div>
  {current&&<section className="world079__sheet world078-sheet world093__sheet" data-area-sheet={current.id}
   style={{"--drag":sheetDrag+"px"} as CSSProperties} aria-label={current.title}>
   <header className="world093__sheet-header">
   <div className="world093__card-head"
    onPointerDown={e=>{swipe.current=e.clientY;e.currentTarget.setPointerCapture(e.pointerId);}}
    onPointerMove={e=>{if(swipe.current!==undefined)setSheetDrag(Math.max(0,e.clientY-swipe.current));}}
    onPointerUp={e=>{if(swipe.current!==undefined&&e.clientY-swipe.current>48)closeSheet();else{swipe.current=undefined;setSheetDrag(0);}}}
    onPointerCancel={()=>{swipe.current=undefined;setSheetDrag(0);}}>
     {selectedCardArt&&<img key={selectedCardArt} className="world079__sheet-art" alt="" draggable={false} src={selectedCardArt} decoding="async" onError={e=>{
       const im=e.currentTarget;if(cardPlate&&current.image&&!im.dataset.fallback065){im.dataset.fallback065="true";im.src=current.image;}else im.hidden=true;
     }}/>}
     <div><h3><Plate681>{current.title}</Plate681></h3>
      {current.id===storyGoal&&<span className="world093__campaign-label"><HearthSigil171/>Последний очаг</span>}
      {(current.danger||current.goal)&&<div className="world093__badge">{current.goal&&current.id!==storyGoal?"◆ Цель":""}{current.goal&&current.id!==storyGoal&&current.danger?" · ":""}{current.danger}</div>}
     </div>
    </div>
    <button className="world079__sheet-close" aria-label="Свернуть сведения" type="button" onClick={closeSheet}>⌄</button>
   </header>
   {!!departureNotice&&!readOnly&&!browseRegion&&<p className="world065__notice" data-road-rejected065 role="status">{departureNotice}</p>}
   <div ref={brief} className="world093__brief" role="region" tabIndex={0} aria-label="Сведения о выбранной области">
    {current.locked&&<p className="world093__lock">{current.locked}</p>}
    {durationOpen&&travelDurations.length>1&&<fieldset className="world065__durations" aria-label="Дальность похода">
      <legend>Дальность похода</legend>
      {travelDurations.map(d=><label key={d.mode} data-road-duration065={d.mode}><input type="radio" name="road-duration065" checked={selectedDuration?.mode===d.mode}
       disabled={busy} onChange={()=>{setDuration({stop:current.id,mode:d.mode});setDurationOpen(false);}}/><span>{d.label}</span></label>)}
    </fieldset>}
    {current.id===storyGoal&&storyObjective&&<p className="world093__intro" data-campaign171-map-objective data-expanded><b>{storyObjective.action}</b>{storyObjective.where.replace(/^Карта\s*·\s*/iu,"").trim()!==current.title&&<><br/>{storyObjective.where}</>}</p>}
    {current.intro&&!(current.id===storyGoal&&storyObjective?.action.trim()===current.intro.trim())&&<p className="world093__intro" data-expanded>{current.intro}</p>}
    {!readOnly&&!!here?.length&&<MapResidents players={here} onPick={openProfile}/>}
    {journey&&<JourneyMapNotes163 journey={journey} selection={current.id}/>}
    {!current.locked&&!browseRegion&&trackedStops.includes(current.id)&&<p className="world160__gather" data-material-sheet160>Здесь можно искать сырьё для отслеживаемого рецепта.</p>}
    {!!requirements.length&&<section className="world141__requirements" aria-label="Условия маршрута" data-expanded={details||undefined}>
     <header><strong>{complete===requirements.length?"Все условия выполнены":"Условия маршрута"}</strong><small>{complete}/{requirements.length}{complete<requirements.length&&" · Осталось "+(requirements.length-complete)}</small></header>
     <ul>{requirements.map(({label,met},index)=><li key={index} hidden={met&&!details} data-route-requirement141={met?"met":"pending"}>
      <span className="world141__requirement-mark" role="checkbox" aria-checked={met} aria-label={label} aria-readonly="true">{met?"✓":""}</span>
      <span aria-hidden="true">{label}</span>
     </li>)}</ul>
    </section>}
    {visible&&!firstRoute&&!browseRegion&&current.id!=="shelter"&&!current.locked&&current.primary&&inventory&&!current.primary.disabled&&!current.primary.id?.includes("resume")&&!/продолжить|вернуть|отдохнуть|сверить|оборудовать/iu.test(current.primary.label)&&<GearWarning160 warnings={gearWarnings160(inventory)} onPrepare={prepareGear} disabled={busy} compact/>}
    {current.enemy&&<p className="world093__enemy">Противники: {current.enemy}</p>}
    {!!current.loot?.length&&<div className="world093__loot world163-resource-icons"><small>Возможная добыча</small><ul>{current.loot.map(item=><li key={item.code}>
      <button type="button" data-map-resource163={item.code} aria-label={"Подробнее: "+item.name} onClick={()=>setMaterial(item)}>
        <Goods code={item.code} name={item.name}/>
      </button></li>)}</ul></div>}
    {details&&<div className="world093__details">
     {current.details?.map((t,i)=><p key={i}>{t}</p>)}
     {!!current.marshPoints?.length&&<section className="world146-points" data-mire146-map aria-label="Болотные отметки">
      <h4>Отмечено в Топи · {current.marshPoints.length}/12</h4>
      {current.marshPoints.map(point=><details key={point.id}><summary>{point.title}</summary><p>{point.body}</p></details>)}
     </section>}
     {current.alternatives?.filter(a=>!a.id?.startsWith("hunt:")).map(a=><button type="button" key={a.id??a.label} className="world079__action" data-map-action={a.id} data-world-action={a.id}
      onClick={a.action} disabled={busy||a.disabled}>{a.label}</button>)}
    </div>}
   </div>
   <div className="world093__sheet-actions" data-story-primary={!!current.storyAction&&!readOnly&&!browseRegion||undefined}>
    {current.storyAction&&!readOnly&&!browseRegion&&<Action681 tone="primary" className="world079__action world173__story-action" data-map-action={current.storyAction.id??"story"} data-world-action={current.storyAction.id??"story"}
      disabled={busy||current.storyAction.disabled} onClick={current.storyAction.action}><HearthSigil171/>{current.storyAction.label}</Action681>}
    {current.primary&&<Action681 tone={current.storyAction?"quiet":"primary"} className="world079__action" data-map-action={current.primary.id??"primary"} data-world-action={current.primary.id??"primary"} aria-label={current.id==="shelter"?"Вернуться в избу":undefined} onClick={selectedDuration?.action??current.primary.action}
     disabled={busy||current.primary.disabled}>{current.primary.label}</Action681>}
    {current.gatherAction&&<Action681 icon={<img src="/assets/shron220-private/ui/hand.webp" alt=""/>} className="world079__action world065__gather" data-map-action={current.gatherAction.id} data-world-action={current.gatherAction.id}
     onClick={current.gatherAction.action} disabled={busy||current.gatherAction.disabled}>{current.gatherAction.label}</Action681>}
    {current.alternatives?.filter(a=>a.id?.startsWith("hunt:")).map(a=><Action681 key={a.id} className="world079__action" data-hunt-region={a.id!.slice(5)} data-map-action={a.id} data-world-action={a.id}
     onClick={a.action} disabled={busy||a.disabled}>{a.label}</Action681>)}
   </div>
   {visible&&!readOnly&&!browseRegion&&preparation261Enabled&&<Action681 icon={<img src="/assets/shron217-private/icons/backpack.webp" alt=""/>} className="world065__duration-toggle" data-map-action="preparation261" disabled={busy} onClick={()=>setPrepOpen261(true)}>Подготовить припасы</Action681>}
   {(travelDurations.length>1||complete>0||!!current.marshPoints?.length||!!current.details?.length||current.alternatives?.some(a=>!a.id?.startsWith("hunt:")))&&
    <div className="world065__settings">
     {travelDurations.length>1&&<button className="world065__duration-toggle" type="button" data-map-action="duration065" aria-expanded={durationOpen} disabled={busy}
      onClick={()=>{setDurationOpen(!durationOpen);setDetails(false);if(brief.current)brief.current.scrollTop=0;}}>Дальность: {selectedDuration?.label??"Ближняя тропа"} <span aria-hidden="true">{durationOpen?"⌃":"⌄"}</span></button>}
     {(complete>0||!!current.marshPoints?.length||!!current.details?.length||current.alternatives?.some(a=>!a.id?.startsWith("hunt:")))&&
      <button className="world093__details-toggle" type="button" data-map-action="details" data-world-action="details" aria-expanded={details}
       onClick={()=>{setDetails(!details);setDurationOpen(false);if(brief.current)brief.current.scrollTop=0;}}>{details?"Скрыть":"Подробности"}</button>}
    </div>}
  </section>}
  {visible&&!readOnly&&!browseRegion&&preparation261Enabled&&prepOpen261&&<Preparation261 token={token} close={()=>setPrepOpen261(false)}/>}
  {visible&&current&&material&&<MapMaterialCard163 key={material.code} item={material} location={current.title} bagQty={journey?journey.bag?.[material.code]?.qty??0:undefined} close={()=>setMaterial(undefined)}/>}
  {profile&&!readOnly&&<ResidentProfile key={profile.id} r={{...profile,equipment:profileEquipment}} preset={residentPreset(profile)}
    statusLabel={[activityLabel154(profile.activity),current?.title].filter(Boolean).join(" · ")}
    profession={profile.profession?.name} close={()=>openProfile(undefined)}
    extra={current&&(!browseRegion||browseRegion===current.id)&&!["combat","spirit","rest","wounded"].includes(profile.activity??"")&&
      <CoopInvite156 targetId={profile.id} regionId={current.id} onInvited={()=>{openProfile(undefined);closeMap();}}/>}/>}
 </section>,document.body);
}
