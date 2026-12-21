import {isForeground136,subscribeForeground136} from "../lifecycle/foreground136.ts";
import {useSyncExternalStore} from "react";

type Link=EventTarget&{saveData?:boolean;effectiveType?:string};
type Device={saveData?:boolean;effectiveType?:string;deviceMemory?:number;hardwareConcurrency?:number;reduced?:boolean};
export const conservative138=(d:Device)=>Boolean(d.reduced||d.saveData||
  /^(slow-)?2g$/.test(d.effectiveType??"")||(d.deviceMemory!=null&&d.deviceMemory<=2)||
  (d.hardwareConcurrency!=null&&d.hardwareConcurrency>0&&d.hardwareConcurrency<=2&&d.deviceMemory!=null&&d.deviceMemory<=4));
const nav=()=>navigator as Navigator&{connection?:Link;deviceMemory?:number};
let motionQuery:MediaQueryList|undefined;
const media=()=>motionQuery??=matchMedia("(prefers-reduced-motion: reduce)");
const listeners=new Set<()=>void>();
let stressed=false;
const notify=()=>{for(const listener of listeners)listener();};
function subscribe(fn:()=>void){
 const motion=media(),link=nav().connection;
 listeners.add(fn);motion.addEventListener("change",fn);link?.addEventListener?.("change",fn);
 return()=>{listeners.delete(fn);motion.removeEventListener("change",fn);link?.removeEventListener?.("change",fn);};
}
export function lightCombat138(){
 const d=nav(),link=d.connection;
 return stressed||conservative138({saveData:link?.saveData,effectiveType:link?.effectiveType,
  reduced:media().matches,deviceMemory:d.deviceMemory,hardwareConcurrency:d.hardwareConcurrency});
}
export const useLightCombat138=()=>useSyncExternalStore(subscribe,lightCombat138,()=>false);

// Ignore startup and foreground transitions. One delayed frame is normal;
// sustained poor cadence or a multi-second stall calls for static art.
export function combatFrameBudget138(){
 let start:number|undefined,last:number|undefined,recent:number[]=[];
 return {
  pause(){start=last=undefined;recent=[];},
  frame(now:number){
   start??=now;
   const gap=last===undefined?0:now-last;last=now;
   if(now-start<800)return false;
   recent.push(gap);if(recent.length>8)recent.shift();
   return gap>=1800||recent.filter(ms=>ms>=180).length>=4;
  }
 };
}
export function shedCombat138(){
 if(stressed)return;
 stressed=true;
 // Let the current painter return before React releases its resources.
 setTimeout(notify,0);
}

// A hidden or departed combat must not start another renderer/atlas decoder.
export async function awaitCombatForeground138(signal:AbortSignal){
 if(signal.aborted)return false;
 if(isForeground136())return true;
 return new Promise<boolean>(resolve=>{
  let detach=()=>{};
  const done=(value:boolean)=>{detach();signal.removeEventListener("abort",abort);resolve(value);};
  const abort=()=>done(false);
  const wake=()=>{if(signal.aborted)abort();else if(isForeground136())done(true);};
  detach=subscribeForeground136(wake);
  signal.addEventListener("abort",abort,{once:true});
  wake();
 });
}
