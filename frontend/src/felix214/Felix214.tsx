import {useEffect,useRef,useState} from "react";
import {useForeground136,isForeground136,subscribeForeground136} from "../lifecycle/foreground136";
import {useLightCombat138,awaitCombatForeground138} from "../combat061/combatBudget138";
import {bones179d,type Rig179d} from "../combat061/hero179dModel";
import type {KeeperRig} from "../keeper209/motion";
import "./felix214.css";

const privateArt=import.meta.env.VITE_FATE201_PRIVATE_ART==="1";
const root="/assets/fate201-private/felix214/";
const portraitKey="felix214/portrait.webp",ghostKey="felix214/ghost.webp";
// Exact accepted brown portraits; facial bruises remain artistic reserve
// until a confirmed event actually records such an injury.
const emotions:Readonly<Record<string,string>>={smirk:"emotions/smirk.webp",fear:"emotions/fear.webp",guilty:"emotions/guilty.webp",laugh:"emotions/laugh.webp",serious:"emotions/serious.webp",whisper:"emotions/whisper.webp"};
export function isFelixBrown214(key?:string){return typeof key==="string"&&Object.values(emotions).some(file=>key==="felix214/"+file)}
export function FelixPortrait214({present,emotion="serious",outfit="green",className=""}:{present:boolean;emotion?:string;outfit?:"green"|"brown";className?:string}){
 const foreground=useForeground136(),[failed,setFailed]=useState(false);
 const file=outfit==="brown"?(emotions[emotion]??emotions.serious):"portrait.webp";
 useEffect(()=>setFailed(false),[file,present]);
 if(!privateArt||!present||!foreground||failed)return null;
 return <img data-felix214-portrait data-felix214-outfit={outfit} data-felix214-emotion={outfit==="brown"?emotion:"neutral"} className={("felix214-portrait "+className).trim()} src={root+file} alt="Феликс Фартовый" width={384} height={384} loading="lazy" decoding="async" onError={()=>setFailed(true)}/>;
}
function FelixGhost214({className=""}:{className?:string}){
 const foreground=useForeground136(),[failed,setFailed]=useState(false);
 if(!privateArt||!foreground||failed)return null;
 return <img data-felix214-ghost className={("felix214-portrait "+className).trim()} src={root+"ghost.webp"} alt="Посмертная тень Феликса" width={384} height={384} loading="lazy" decoding="async" onError={()=>setFailed(true)}/>;
}
export function FelixTalePortrait214({portrait}:{portrait?:string}){
 const emotion=Object.keys(emotions).find(e=>portrait==="felix214/"+emotions[e]);
 return emotion?<FelixPortrait214 present outfit="brown" emotion={emotion}/>:null;
}

function FelixIdle214(){
 const light=useLightCombat138(),foreground=useForeground136(),canvas=useRef<HTMLCanvasElement>(null);
 const [failed,setFailed]=useState(false);
 useEffect(()=>{
  if(light||!foreground||!canvas.current)return;
  const node=canvas.current,ctx=node.getContext("2d");if(!ctx){setFailed(true);return;}
  const controller=new AbortController(),signal=controller.signal;
  let bitmap:ImageBitmap|undefined,rig:KeeperRig|undefined,raf=0,frames=0,time=0,last=0;
  let resize:ResizeObserver|undefined;let unsub=()=>{};
  const draw=()=>{
   if(!bitmap||!rig||!isForeground136()||signal.aborted)return;
   const source=rig as unknown as Rig179d;
   // Same FK geometry as all existing heroes and Keeper, gentle upper-body
   // dialogue motion only. Source is a single standing pose, not a walk cycle.
   const a=time/1000,breath=Math.sin(a*1.6),weight=Math.sin(a*.72),nod=Math.sin(a*.94+.8);
   const p=bones179d(source,{torso:breath*.8+weight*.4,head:nod*2.7-breath*.35,arm_near_upper:-breath*1.45-weight*.5,
    arm_near_fore:breath*2.3,hand_near:-breath*1.1,arm_far_upper:breath*.8,arm_far_fore:-breath*1.15,hand_far:breath*.8});
   ctx.clearRect(0,0,node.width,node.height);
   const scale=Math.min(node.height/1220,node.width/460);
   ctx.save();ctx.translate(node.width/2-403*scale, node.height-1215*scale);ctx.scale(scale,scale);
   ctx.fillStyle="#10100e33";ctx.beginPath();ctx.ellipse(408,1215,145,13,0,0,Math.PI*2);ctx.fill();
   for(const part of rig.parts){const bone=p.get(part.id)!;const [x,y,w,h]=part.rect;
    ctx.save();ctx.translate(bone.x,bone.y);ctx.rotate(bone.a);
    ctx.drawImage(bitmap,x,y,w,h,part.origin[0]-part.pivot[0],part.origin[1]-part.pivot[1],w/part.scale,h/part.scale);ctx.restore();}
   ctx.restore();node.dataset.felixFrames=String(++frames);
  };
  function wake(){if(!raf&&!signal.aborted&&bitmap&&isForeground136())raf=requestAnimationFrame(frame);}
  function stop(){if(raf)cancelAnimationFrame(raf);raf=0;last=0;}
  function frame(now:number){raf=0;if(!isForeground136()||signal.aborted)return;
   if(last&&now-last<50){wake();return;}if(last)time+=Math.min(80,now-last);last=now;draw();wake();}
  function layout(){const d=Math.min(devicePixelRatio||1,1.5);node.width=Math.round(node.clientWidth*d);node.height=Math.round(node.clientHeight*d);draw();}
  const close=()=>{controller.abort();stop();unsub();resize?.disconnect();bitmap?.close();bitmap=undefined;node.width=node.height=0;node.dataset.felixTextureBytes="0";};
  async function open(){
   if(!await awaitCombatForeground138(signal))return;
   const r=await fetch(root+"manifest.json",{signal});if(!r.ok)throw Error("manifest");
   const manifest:KeeperRig=await r.json();
   if(manifest.profile!=="felix214_dialogue"||manifest.atlas.src!=="atlas.webp"||manifest.parts.length!==9||manifest.atlas.width*manifest.atlas.height*4>4*1024*1024)throw Error("budget");
   const atlas=await fetch(root+"atlas.webp",{signal});if(!atlas.ok)throw Error("atlas");
   const bytes=await atlas.arrayBuffer();const checksum=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),n=>n.toString(16).padStart(2,"0")).join("");
   if(checksum!==manifest.atlas.sha256||!await awaitCombatForeground138(signal))throw Error("integrity");
   const img=await createImageBitmap(new Blob([bytes],{type:"image/webp"}));
   if(signal.aborted){img.close();return;}
   if(img.width!==manifest.atlas.width||img.height!==manifest.atlas.height){img.close();throw Error("size");}
   bitmap=img;rig=manifest;node.dataset.felixTextureBytes=String(img.width*img.height*4);
   resize=new ResizeObserver(layout);resize.observe(node);unsub=subscribeForeground136(()=>{if(isForeground136())wake();else stop()});layout();wake();
  }
  setFailed(false);
  void open().catch(()=>{if(!signal.aborted){close();setFailed(true)}});
  return close;
 },[light,foreground]);
 if(!foreground)return null;
 if(light||failed)return <img data-felix214-static src={root+"standing.webp"} alt="Феликс Фартовый" loading="lazy" decoding="async" width={416} height={624}/>;
 return <canvas data-felix214-rig ref={canvas} aria-label="Феликс Фартовый — живой облик"/>;
}

export function FelixRoad214({portrait,eventId}:{portrait?:string;eventId?:string}){
 const [expanded,setExpanded]=useState(false);
 const present=portrait===portraitKey;
 // Green master is the canonical roadside outfit. Expand only in three
 // actually standing encounters, never in the trapped / seated / injured pose.
 const standing=eventId==="FELIX212_VOICES"||eventId==="FELIX212_DEBTS"||eventId==="FELIX212_OATH";
 useEffect(()=>setExpanded(false),[eventId]);
 if(!privateArt)return null;
 if(portrait===ghostKey)return <FelixGhost214 className="felix214-road"/>;
 if(!present)return null;
 if(!standing)return <FelixPortrait214 present className="felix214-road"/>;
 return <span className="felix214-road felix214-road-expand" data-felix214-road>
  <button type="button" className="felix214-portrait-button" aria-label="Рассмотреть Феликса" aria-expanded={expanded} onClick={()=>setExpanded(v=>!v)}>
    <FelixPortrait214 present/><small>{expanded?"Скрыть":"Облик"}</small>
  </button>
  {expanded&&<span className="felix214-model felix214-road-model"><FelixIdle214/></span>}
 </span>;
}
