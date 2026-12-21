import {contentAsset147} from "../art/contentAssets147.ts";
import type {MarshPoint146} from "./chronicle097Data";
import {destroyPixiScene139} from "../game/destroyPixiScene139";
import {markTravel137} from "../lifecycle/departure137";
import {acquirePixiLifecycle136} from "../combat061/pixiLifecycle136";
import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {WorldBadge130} from "../world130/WorldBadge130";
import type {HuntRegion} from "../hunt087/api";
import { createPortal } from "react-dom";
import { useWorldCamera } from "./world079Camera";
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { Goods } from "./Artwork";
import { world093Routes, world093Trails, world093StoryArt, world093BossArt } from "./world093Catalog";
import {Application,Ticker,ImageSource,Container,Graphics,Sprite,Texture} from "pixi.js";
import {sceneTextures136} from "../combat061/sceneTextures136";
import { request } from "../api/client";
import type { Mire } from "../mire063/api";
import "./world078.css";
import {makeMapWeather130,type VisualWeather130} from "./weather130";
import {privateWorldArt as privateAssets,worldArtRoot as artRoot,worldGroundUrl as baseUrl} from "./world082Ground";

const W=756,H=1344;
const mapMotifs:Record<string,string>=Object.fromEntries([...Object.values(world093Routes),...Object.values(world093Trails)].map(p=>[p.id,p.motif]));
const points=[
 {title:"Изба",x:.50,y:.522,anchor:.85,w:205,art:"shelter"},
 {title:"Болотные земли",x:.405,y:.733,anchor:.903,w:126,art:"swamp_gate"},
 {title:"Сухой Кряж",x:.63,y:.182,anchor:.938,w:171,art:"belltower"}
] as const;
type Entry={open:boolean; reopen?:boolean; action:()=>void};
export type MapAction={label:string;action:()=>void;disabled?:boolean;id?:string};
export type MapDestination={id:string;title:string;label?:string;point?:{x:number;y:number;marker?:string;object?:string};
 image?:string;danger?:string;intro?:string;enemy?:string;loot?:{code:string;name:string}[];locked?:string;
 details?:string[];marshPoints?:MarshPoint146[];requirements?:{label:string;met:boolean}[];goal?:boolean;side?:boolean;via?:string;primary?:MapAction;alternatives?:MapAction[]};
type Props={visible?:boolean;firstRoute?:boolean;token:string;home:()=>void;trails?:()=>void;mire:Entry;ridge:Entry;busy:boolean;hunt?:Partial<Record<HuntRegion,()=>void>>;
 conditions?:VisualWeather130; storyGoal?:string; destinations?:MapDestination[];selected?:string|null;onSelect?:(id:string|undefined)=>void;extraActions?:MapAction[]};
type ScreenPoint=MapDestination & {point:NonNullable<MapDestination["point"]>;cx:number;cy:number};
type Rect={x:number;y:number;w:number;h:number};
const touches=(a:Rect,b:Rect)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
function labelLayout(stops:ScreenPoint[],width:number,height:number,top:number,bottom:number){
 const result:Record<string,{left:number;top:number;width:number}|undefined>={};
 const occupied=stops.map(p=>({x:p.cx-16,y:p.cy-16,w:32,h:32}));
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

function terrain(){
 const g=new Graphics().rect(0,0,W,H).fill(0x1d3432);
 for(let i=0;i<20;i++){
  const y=i*74,x=W*(.52+.22*Math.sin(i*.62));
  g.ellipse(x,y,390,128).fill(i%3===0?0x2d443a:0x273c36);
 }
 g.moveTo(420,215).bezierCurveTo(150,460,590,555,273,1020).bezierCurveTo(40,1170,550,1270,510,1344)
  .stroke({width:90,color:0x314e51});
 g.moveTo(477,244).bezierCurveTo(292,460,515,584,377,702).bezierCurveTo(270,835,386,917,307,990)
  .stroke({width:6,color:0x988266,alpha:.6});
 for(let i=0;i<110;i++){
  const x=(i*89)%749,y=(i*137)%1325;
  if(points.some(p=>Math.hypot(x-p.x*W,y-p.y*H)<80))continue;
  const h=12+i%14;
  g.poly([x-9,y,x+8,y,x+1,y-h]).fill(i%2?0x172b2a:0x304b42);
 }
 return g;
}

export default function LivingWorldMap({token,home,trails,mire,ridge,busy,hunt,conditions,storyGoal,destinations=[],selected,onSelect,extraActions=[],visible=true,firstRoute=false}:Props){
 const map=useWorldCamera(visible),viewRef=useRef(map.view),renderFrame=useRef(()=>{}),swipe=useRef<number>(),closeButton=useRef<HTMLButtonElement>(null);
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
  if(!visible||active<1||!(active===1?mire.open:ridge.open))return;
  const abort=new AbortController();
  const show=(label:string,goal?:string,knownEnemy?:string)=>{if(!abort.signal.aborted)setStatus(old=>({...old,[active]:{label,goal,knownEnemy}}));};
  if(active===1){void request<Mire>("/v063/mire",token,undefined,abort.signal).then(p=>{
   show(p.status==="complete"?"Глава завершена":p.status==="decision"?"Босс побеждён":p.bossDiscovered?"Босс обнаружен":"Расследование",p.objective,p.bossDiscovered||["decision","complete"].includes(p.status)?world093BossArt.mire.name:undefined);
  }).catch(()=>{});}
  else {void request<{step:string;objective?:string}>("/v067/ridge",token,undefined,abort.signal).then(p=>{
   show(p.step==="complete"?"Глава завершена":["decision","report"].includes(p.step)?"Босс побеждён":["tower_prep","battle"].includes(p.step)?"Босс обнаружен":"Расследование",p.objective,["tower_prep","battle","decision","report","complete"].includes(p.step)?world093BossArt.ridge.name:undefined);
  }).catch(()=>{});}
  return()=>abort.abort();
 },[visible,active,token,mire.open,ridge.open]);
 admission.current={mire:mire.open,ridge:ridge.open};
 useEffect(()=>{
  const host=mount.current;if(!host||!rendererCanStart)return;
  const motion=window.matchMedia("(prefers-reduced-motion: reduce)");
  const connection=(navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string}}).connection;
  const lightweight=(navigator.hardwareConcurrency||4)<4||!!connection?.saveData||/2g/.test(connection?.effectiveType??"");
  const limited=motion.matches||lightweight;
  const app=new Application();
  performance.mark("shron-map:shell");
  const owned=sceneTextures136({ImageSource,Texture});
  const texture=(id:string)=>owned.load(artRoot+id+".webp").then(t=>t??undefined);
  let effectsTimer:number|undefined;
  let dead=false, ready=false,disposed=false,resize:ResizeObserver|undefined;
  let unsubscribe=()=>{};
  let changed=()=>{};
  let detachContext=()=>{};
  let starting=false;
  let lost=false;
  let releaseClocks=()=>{};
  const destroy=()=>{
   if(disposed)return;
   disposed=true;
   window.clearTimeout(effectsTimer);resize?.disconnect();unsubscribe();detachContext();
   motion.removeEventListener("change",changed);rendererState.current=()=>{};renderFrame.current=()=>{};
   if(ready)app.stop();
   owned.stopLoading();releaseClocks();
   // Detach input/rendering immediately. Context release can synchronize with
   // the GPU; keep it out of the map-to-road React commit. Timer is bounded
   // even when a backgrounded WebView suspends animation frames.
   const release=()=>{
    markTravel137("map-release-begin");
    try{if(ready)destroyPixiScene139(app);}
    finally{owned.close();markTravel137("map-release-end");}
   };
   if(ready)window.setTimeout(release,160);else owned.close();
  };
  async function begin(){
   releaseClocks=acquirePixiLifecycle136(Ticker);
   // This map only uses 2D sprites and paths. Keep Pixi animation, but do
   // not synchronously probe/create a WebGL context on the navigation path.
   // Torches, fog and the painted ground do not need a shader.
   await app.init({backgroundAlpha:0,antialias:!limited,autoStart:false,resolution:Math.min(devicePixelRatio||1,limited?1:1.25),
    autoDensity:true,preference:["canvas"]});
   ready=true;
   if(dead){destroyPixiScene139(app);return;}
   performance.mark("shron-map:renderer");
   // Pixi is decorative here; HTML overlays own every gesture. Do not keep
   // Pixi's global pointer listeners/ticker alive behind a hidden map.
   const events=app.renderer.events;
   (events.setTargetElement as (target:HTMLElement|null)=>void).call(events,null);
   app.canvas.setAttribute("aria-hidden","true");host!.appendChild(app.canvas);
   const canvas=app.canvas;
   const lose=()=>{lost=true;app.stop();setRender("static");};
   const restore=()=>{if(dead||disposed)return;lost=false;setRender("pixi");changed();};
   canvas.addEventListener("webglcontextlost",lose);canvas.addEventListener("webglcontextrestored",restore);
   detachContext=()=>{canvas.removeEventListener("webglcontextlost",lose);canvas.removeEventListener("webglcontextrestored",restore);};
   const world=new Container(),camera=new Container(), backdrop=new Container(), landmarks=new Container(), atmosphere=new Container();
   app.stage.addChild(world);world.addChild(camera);camera.addChild(backdrop,landmarks,atmosphere);
   const placeholder=terrain();backdrop.addChild(placeholder);

   const shadow=new Graphics();landmarks.addChild(shadow);
   const weatherLayer=makeMapWeather130(W,H);camera.addChild(weatherLayer.layer);
   const fog:[Container,Container,Container]=[new Container(),new Container(),new Container()];
   const smoke=new Container(), particles=new Graphics(), lockedMist=new Graphics();
   const conceal=new Container();
   const privateLandmark: (Sprite|undefined)[]=[];
   const privateMist: (Sprite|undefined)[]=[];
   atmosphere.addChild(...fog,lockedMist,conceal,smoke,particles);
   const fallbackStructures=new Graphics();landmarks.addChild(fallbackStructures);
   for(const [i,p] of points.entries()){
    const x=p.x*W,y=p.y*H;
    shadow.ellipse(x,y+5,p.w*.35,14).fill({color:0x081517,alpha:.58});
    fallbackStructures.rect(x-p.w*.26,y-p.w*.31,p.w*.52,p.w*.31).fill(0x524a39);
    if(i===2) fallbackStructures.rect(x-23,y-140,46,130).fill(0x43433b);
    fallbackStructures.poly([x-p.w*.32,y-p.w*.31,x,y-p.w*.59,x+p.w*.32,y-p.w*.31]).fill(0x342f2b);
   }
   for(let i=0;i<fog.length;i++){
    const layer=new Graphics();fog[i].addChild(layer);
    for(let n=0;n<7;n++)layer.ellipse(((n*173+i*117)%1120)-210,340+n*128+i*64,170+i*55,28+i*23).fill({color:0xa4c1b6,alpha:.08});
   }
   function place(layer:Container,t:Texture|undefined,x:number,y:number,width:number,ay=.5){
    if(!t)return;const s=new Sprite(t);s.anchor.set(.5,ay);s.position.set(x,y);s.width=width;s.height=width*t.height/t.width;layer.addChild(s);return s;
   }
   let structuresStarted=false, effectsStarted=false;
   const prepareArt=()=>{
    if(!privateAssets||!isForeground136()||lost||busyRef.current||!visibleRef.current)return;
    const refresh=()=>{if(!dead&&!disposed&&isForeground136()&&!lost&&!busyRef.current&&visibleRef.current){draw(0);app.render();}};
    if(!structuresStarted){structuresStarted=true;void Promise.all(points.map(p=>texture(p.art))).then(textures=>{
     if(dead)return;
     for(const [i,p] of points.entries())privateLandmark[i]=place(landmarks,textures[i],p.x*W,p.y*H,p.w,p.anchor);
     if(textures.every(Boolean))fallbackStructures.visible=false;
     refresh();
     performance.mark("shron-map:landmarks");
    });}
    // The map stays interactive while decorative assets upload.
    if(effectsStarted||effectsTimer!==undefined)return;
    effectsTimer=window.setTimeout(()=>{
     effectsTimer=undefined;
     if(dead||!isForeground136()||lost||busyRef.current||!visibleRef.current)return;
     effectsStarted=true;
     void Promise.all(["fog_low","fog_dense","smoke"].map(texture)).then(([low,dense,wisp])=>{
     if(dead)return;
     for(const i of [1,2]){const p=points[i];privateMist[i]=place(conceal,dense,p.x*W,p.y*H-40,425);}
     for(let i=0;i<3;i++){const veil=place(fog[i],i%2?dense:low,W/2,330+i*365,W*1.30);if(veil)veil.alpha=[.21,.17,.27][i];}
     place(smoke,wisp,0,0,124,.86);
     refresh();
     performance.mark("shron-map:effects");
    });},170);
   }
   let time=0;
   const syncView=()=>{const v=viewRef.current;world.scale.set(v.scale);world.position.set(v.x,v.y);placeholder.visible=!basePainted.current;};
   renderFrame.current=()=>{if(!dead&&!disposed&&isForeground136()&&!lost&&!busyRef.current&&visibleRef.current&&!app.ticker.started){draw(0);app.render();}};
   const fit=()=>{if(dead||disposed)return;const {width,height}=host!.getBoundingClientRect();if(!visibleRef.current||!width||!height)return;app.renderer.resize(Math.max(1,width),Math.max(1,height));syncView();if(isForeground136()&&!lost&&!busyRef.current&&visibleRef.current)app.render();};
   resize=new ResizeObserver(fit);resize.observe(host!);fit();
   let mireMist=admission.current.mire?0:1,ridgeMist=admission.current.ridge?0:1;
   const draw=(dt:number)=>{
    if(dead||disposed||!isForeground136()||lost||busyRef.current||!visibleRef.current)return;
    const still=motion.matches;
    time+=still?0:Math.min(dt,.1);
    const k=still?0:time;
    const weather=weatherRef.current?.weather;
    shadow.alpha=Math.min(1,weatherLayer.draw(weatherRef.current,k,still,lightweight));
    const drift=weather==="wind"?1.8:weather==="storm"?1.45:1;
    const fogStrength=weather==="fog"?1.58:weather==="rain"||weather==="storm"?1.17:weather==="clear"?.85:1;
    syncView();
    fog.forEach((f,i)=>{f.alpha=fogStrength>1?1:Math.min(fogStrength,1);f.scale.y=fogStrength;f.x=Math.sin(k*drift/(6+i)+i)*(32+i*15);f.y=Math.cos(k/(10+i)+i)*13;});
    mireMist+=((admission.current.mire?0:1)-mireMist)*.055;
    ridgeMist+=((admission.current.ridge?0:1)-ridgeMist)*.055;
    lockedMist.clear();
    for(const [index,strength] of [[1,mireMist],[2,ridgeMist]] as const){
     const q=points[index];
     const landmark=privateLandmark[index];if(landmark)landmark.alpha=1-strength*.96;
     const veil=privateMist[index];
     if(veil){veil.alpha=strength*.82;veil.x=W*q.x+Math.sin(k/9+index)*26;veil.y=H*q.y-55+Math.cos(k/7+index)*12;}
     else if(strength>.01)for(let j=0;j<11;j++)
      lockedMist.ellipse(W*q.x+Math.sin(k/8+j)*39,H*q.y-45+j*4,166-j*8,105-j*5).fill({color:0x8cafa6,alpha:strength*.046});
    }
    const sx=points[0].x*W-21,sy=points[0].y*H-116;
    smoke.position.set(sx+Math.sin(k/3)*17,sy-(k*13)%48);smoke.alpha=.64-(k*.14)% .45;
    particles.clear().ellipse(336,654,14,9).fill({color:0xe9a75e,alpha:.18+Math.sin(k*2)*.07});
    particles.ellipse(369,664,10,7).fill({color:0xedb068,alpha:.16+Math.sin(k*2+.6)*.06});
    for(let i=0;i<5;i++){
     const life=(k*.23+i*.23)%1;
     particles.ellipse(sx+life*36,sy-life*78,10+life*27,6+life*13).fill({color:0xb8c9bc,alpha:.15*(1-life)});
    }
    for(let i=0;i<(limited?7:16);i++){
     const x=190+(i*39)%425+Math.sin(k+i)*9,y=490+(i*103)%635;
     particles.circle(x,y,1+i%3).fill({color:i%2?0xa9d9c1:0xddc697,alpha:.13+.12*Math.sin(k+i)});
    }
    for(let i=0;i<5;i++){
     const y=712+i*54,x=382-i*8+Math.sin(k+i)*9;
     particles.ellipse(x,y,10+i*3,1.3).fill({color:0xb4ded5,alpha:.13+.08*Math.sin(k*1.6+i)});
    }
    if(!limited&&k%19<4&&k>12){
     const x=((k%19)*216)-58,y=370+Math.sin(k*2)*10;
     particles.moveTo(x-7,y).lineTo(x,y+3).lineTo(x+7,y).stroke({color:0x0d1d1b,width:2});
    }
   };
   app.ticker.maxFPS=limited?16:24;app.ticker.add(tick=>draw(tick.deltaMS/1000));
   changed=()=>{
    if(dead||disposed)return;
    if(!isForeground136()||lost||busyRef.current||!visibleRef.current){app.stop();return;}
    prepareArt();
    if(motion.matches){app.stop();draw(0);app.render();}
    else app.start();
   };
   rendererState.current=changed;setRender("pixi");draw(0);changed();
   performance.mark("shron-map:first-canvas");
   unsubscribe=subscribeForeground136(changed);motion.addEventListener("change",changed);
  }
  const start=()=>{
   if(!isForeground136()||!visibleRef.current||busyRef.current||dead||starting)return;
   starting=true;
   unsubscribe();
   void begin().catch(()=>{if(!dead){destroy();setRender("static");}});
  };
  rendererState.current=start;
  unsubscribe=subscribeForeground136(start);
  start();
  return()=>{dead=true;renderFrame.current=()=>{};destroy();};
 },[rendererCanStart]);
 useEffect(()=>renderFrame.current(),[map.view,baseReady]);
 useLayoutEffect(()=>{
  if(!visible)return;
  const previous=document.activeElement instanceof HTMLElement?document.activeElement:null;
  closeButton.current?.focus({preventScroll:true});
  const old=document.body.style.overflow;
  document.body.style.overflow="hidden";
  return()=>{document.body.style.overflow=old;if(previous?.isConnected)previous.focus({preventScroll:true});};
 },[visible]);
 const [sheetDrag, setSheetDrag]=useState(0),[details,setDetails]=useState(false);
 const [insets,setInsets]=useState({top:64,bottom:56});
 const topBar=useRef<HTMLDivElement>(null),controls=useRef<HTMLDivElement>(null);
 useEffect(()=>{
  const top=topBar.current,foot=controls.current;if(!top||!foot)return;
  const measure=()=>setInsets({top:Math.max(58,top.getBoundingClientRect().bottom-14),bottom:Math.max(40,window.innerHeight-foot.getBoundingClientRect().top+3)});
  const ro=new ResizeObserver(measure);ro.observe(top);ro.observe(foot);measure();
  return()=>ro.disconnect();
 },[]);
 useEffect(()=>setDetails(false),[activeId]);
 const fixed:MapDestination[]=points.map((p,i)=>{
  const entry=i===1?mire:ridge,huntKey=i===2?"ridge":"mire";
  const state=status[i], title=p.title, known=entry.open?state?.knownEnemy:undefined;
  const art=i===0?world093StoryArt.home:i===1?world093StoryArt.mire:world093StoryArt.ridge;
  return {id:p.art,title,point:{x:p.x,y:p.y}, image:i===0?art.cardArt:known?(i===1?world093BossArt.mire.cardArt:world093BossArt.ridge.cardArt):privateAssets?art.cardArt:undefined, enemy:i>0?known:undefined,
   goal:i>0&&!!entry.reopen, side:false,
   intro:i===0?"Здесь можно отдохнуть и подготовиться к походу.":entry.open?(state?.goal??(entry.reopen?"Продолжи начатый путь.":"Сверь цель и припасы перед дорогой.")):undefined,
   locked:i===0||entry.open?undefined:i===2?"Заверши болотное расследование и сдай отчёт.":"Поговори с Бориславом и продолжи расследование.",
   details:state?.label?[state.label]:undefined,
   primary:i===0?{label:"К очагу",action:home}:entry.open?{label:entry.reopen?"Продолжить поход":"Открыть поход",action:entry.action}:undefined,
   alternatives:i>0&&hunt?.[huntKey]?[{id:"hunt:"+huntKey,label:"Выйти на охоту",action:hunt[huntKey]!}]:[],
  };
 });
 const stops=[...(firstRoute?fixed.slice(0,1):fixed).map(p=>({...p,...destinations.find(d=>d.id===p.id),point:destinations.find(d=>d.id===p.id)?.point??p.point})),...destinations.filter(d=>!fixed.some(p=>p.id===d.id))]
  .map(stop=>stop.id===storyGoal?{...stop,goal:true}:stop);
 const located=stops.filter((p):p is MapDestination&{point:NonNullable<MapDestination["point"]>}=>!!p.point).map(p=>({...p,cx:map.view.x+p.point.x*W*map.view.scale,cy:map.view.y+p.point.y*H*map.view.scale}));
 const labels=labelLayout(located,map.view.width,map.view.height,insets.top,insets.bottom);
 const current=stops.find(p=>p.id===activeId);
 const requirements=current?.requirements??[];
 const complete=requirements.filter(item=>item.met).length;
 const brief=useRef<HTMLDivElement>(null);
 useEffect(()=>{
  if(!visible)return;
  if(brief.current)brief.current.scrollTop=0;
  if(!activeId || map.view.width<=1)return;
  const point=located.find(stop=>stop.id===activeId);
  if(point&&(point.cy<insets.top+32||point.cy>map.view.height*.52||point.cx<36||point.cx>map.view.width-36))
   map.center(point.point.x*W,point.point.y*H,Math.max(1.28,map.view.zoom),.43);
  // Only selection and viewport resize refocus the camera, never a pan/pinch frame.
 },[visible,activeId,map.view.width,map.view.height]);
 const closeSheet=()=>{setSelection(undefined);setSheetDrag(0);swipe.current=undefined;};
 const select=(point:ScreenPoint)=>setSelection(point.id);
 const onCancel=()=>{if(current)closeSheet();else home();};
 const closeMap=()=>{setSelection(undefined);home();};
 const markBaseReady=()=>{
  if(basePainted.current)return;
  basePainted.current=true;
  performance.mark("shron-map:base-paint");
  setBaseReady(true);
 };
 return createPortal(<section hidden={!visible} className="world079" data-first-route142={firstRoute||undefined} aria-label="Живая карта долины" role="dialog" aria-modal={visible||undefined} tabIndex={-1}
  onKeyDown={e=>{if(e.key==="Escape"){e.stopPropagation();onCancel();}}}>
  <div ref={map.surface} className="world079__map" data-render={baseReady?"private-art":render} data-renderer={render} data-world-part={conditions?.part} data-world-weather={conditions?.weather} data-zoom={map.view.zoom.toFixed(3)}
   data-offset-x={map.view.x.toFixed(2)} data-offset-y={map.view.y.toFixed(2)} {...map.gestures}>
   {privateAssets&&<img className="world079__ground" src={baseUrl} alt="" draggable={false} width={W} height={H}
    fetchPriority="high" onLoad={markBaseReady} onError={()=>allowRenderer(true)}
    style={{opacity:baseReady?1:0,transform:`translate3d(${map.view.x}px,${map.view.y}px,0) scale(${map.view.scale})`}}/>}
   <div ref={mount} className="world079__canvas" aria-hidden="true"/>
   <svg className="world093__routes" aria-hidden="true" width={map.view.width} height={map.view.height}>
    {located.filter(p=>p.id!=="shelter").map(p=>{
     const from=located.find(o=>o.id===(p.via??"shelter"));
     if(!from||from===p)return null;
     const bend=Math.max(-36,Math.min(36,(p.cx-from.cx)*.33));
     return <path key={p.id} data-closed={!!p.locked} data-side={!!p.side} data-goal={!!p.goal}
      d={`M ${from.cx} ${from.cy} Q ${(from.cx+p.cx)/2+bend} ${(from.cy+p.cy)/2+bend} ${p.cx} ${p.cy}`}/>;
    })}
   </svg>
   {located.map(p=>{
    const fixedIndex=points.findIndex(i=>i.art===p.id),allowed=!p.locked;
    const storyTarget=p.id===storyGoal;
    const state=p.id==="shelter"?"Здесь":!allowed?p.primary?"Нужно подготовиться":"Закрыто":p.goal?"Цель":status[fixedIndex]?.label??"Доступно";
    const mark=state==="Босс обнаружен"?"danger":p.goal?"quest":"available";
    const label=labels[p.id];
    const offscreen=p.cx<10||p.cx>map.view.width-10||p.cy<insets.top-13||p.cy>map.view.height-insets.bottom+12;
    return <button key={p.id} type="button" className="world079__point world093__point" data-area={p.id} data-world-location={p.id} data-locked={!allowed}
     data-goal={!!p.goal} data-goal-target141={storyTarget?p.id:undefined} data-side={!!p.side} data-object={!!p.point.object} data-motif={mapMotifs[p.id]} tabIndex={offscreen?-1:0}
     style={{"--x":p.cx+"px","--y":p.cy+"px"} as CSSProperties}
     aria-label={p.title+" · "+(storyTarget?"Сюжетная цель · ":"")+state} aria-pressed={p.id===activeId}
     onClick={e=>{if(e.detail===0||map.allowTap())select(p);}}>
     <span className="world079__marker">{p.point.object?<img className="world093__object" alt="" width="34" height="34" draggable={false} loading={offscreen?"lazy":"eager"} decoding="async" fetchPriority="low" src={p.point.object}/>:
      privateAssets&&allowed?<img alt="" width="28" height="28" draggable={false} src={contentAsset147("/assets/world078-private/world_map_marker_"+mark+".webp")}/>:p.point.marker??(allowed?"◆":"•")}</span>
     {label&&<b className="world093__point-label" style={{left:label.left,top:label.top,width:label.width}}>{p.label??p.title}</b>}
    </button>;
   })}
  </div>
  <div ref={topBar} className="world079__top">
   <h2>Карта долины</h2>
   {conditions&&<WorldBadge130 conditions={conditions} location="map"/>}
   <button ref={closeButton} type="button" aria-label="Закрыть карту" onClick={closeMap}>✕</button>
  </div>
  <div ref={controls} className="world079__controls">
   <button type="button" onClick={()=>{closeSheet();map.center(points[0].x*W,points[0].y*H);}} aria-label="Центрировать на избе">⌂</button>
   {trails&&<button type="button" onClick={trails}>Ближние тропы</button>}
   {extraActions.map(a=><button type="button" key={a.id??a.label} data-map-action={a.id} data-world-action={a.id} onClick={a.action} disabled={busy||a.disabled}>{a.label}</button>)}
  </div>
  {current&&<section className="world079__sheet world078-sheet world093__sheet" data-area-sheet={current.id}
   style={{"--drag":sheetDrag+"px"} as CSSProperties} aria-label={current.title}>
   <div className="world079__grip" role="presentation"
    onPointerDown={e=>{swipe.current=e.clientY;e.currentTarget.setPointerCapture(e.pointerId);}}
    onPointerMove={e=>{if(swipe.current!==undefined)setSheetDrag(Math.max(0,e.clientY-swipe.current));}}
    onPointerUp={e=>{if(swipe.current!==undefined&&e.clientY-swipe.current>48)closeSheet();else{swipe.current=undefined;setSheetDrag(0);}}}
    onPointerCancel={()=>{swipe.current=undefined;setSheetDrag(0);}}><span/></div>
   <button className="world079__sheet-close" aria-label="Свернуть сведения" type="button" onClick={closeSheet}>⌄</button>
   <div ref={brief} className="world093__brief">
    <div className="world093__card-head">
     {current.image&&<img className="world079__sheet-art" alt="" src={current.image} decoding="async"/>}
     <div><h3>{current.title}</h3>
      {(current.danger||current.goal)&&<div className="world093__badge">{current.goal?"◆ Цель":""}{current.goal&&current.danger?" · ":""}{current.danger}</div>}
      {current.intro&&<p className="world093__intro">{current.intro}</p>}
     </div>
    </div>
    {current.locked&&<p className="world093__lock">{current.locked}</p>}
    {!!requirements.length&&<section className="world141__requirements" aria-label="Условия маршрута">
     <header><strong>Условия маршрута</strong><small>Выполнено {complete} · Осталось {requirements.length-complete}</small></header>
     <ul>{requirements.map(({label,met},index)=><li key={index} data-route-requirement141={met?"met":"pending"}>
      <span className="world141__requirement-mark" role="checkbox" aria-checked={met} aria-label={label} aria-readonly="true">{met?"✓":""}</span>
      <span aria-hidden="true">{label}</span>
     </li>)}</ul>
    </section>}
    {current.enemy&&<p className="world093__enemy">Противники: {current.enemy}</p>}
    {!!current.loot?.length&&<div className="world093__loot"><small>Возможная добыча</small><ul>{current.loot.map(item=><li key={item.code} aria-label={item.name}><Goods code={item.code} name={item.name}/></li>)}</ul></div>}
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
   <div className="world093__sheet-actions">
    {current.primary&&<button className="world079__action" type="button" data-map-action={current.primary.id??"primary"} data-world-action={current.primary.id??"primary"} aria-label={current.id==="shelter"?"Вернуться в избу":undefined} onClick={current.primary.action}
     disabled={busy||current.primary.disabled}>{current.primary.label}</button>}
    {current.alternatives?.filter(a=>a.id?.startsWith("hunt:")).map(a=><button type="button" key={a.id} className="world079__action" data-hunt-region={a.id!.slice(5)} data-map-action={a.id} data-world-action={a.id}
     onClick={a.action} disabled={busy||a.disabled}>{a.label}</button>)}
    {(!!current.marshPoints?.length||!!current.details?.length||current.alternatives?.some(a=>!a.id?.startsWith("hunt:")))&&
     <button className="world093__details-toggle" type="button" data-map-action="details" data-world-action="details" aria-expanded={details} onClick={()=>setDetails(!details)}>{details?"Скрыть":"Подробности"}</button>}
   </div>
  </section>}
 </section>,document.body);
}
