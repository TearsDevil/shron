import {useSyncExternalStore} from "react";
import {version} from "../../package.json";
import {isForeground136,subscribeForeground136} from "./foreground136";

export const clientVersion702=version;
export const VERSION_NOTICE702="Версия игры изменилась. Обновление — в настройках звука.";
type HealthState702={kind:"waiting"|"checking"|"unavailable"}|{kind:"known";server:string};
const waiting:HealthState702={kind:"waiting"},checking:HealthState702={kind:"checking"},unavailable:HealthState702={kind:"unavailable"};
let state:HealthState702=waiting;
const subscribers=new Set<()=>void>(),notified=new Set<string>();
let inFlight:AbortController|undefined,attemptAt=-Infinity,started=false,epoch=0;
const publish=(value:HealthState702)=>{state=value;for(const notify of [...subscribers])notify()};
const subscribe=(notify:()=>void)=>{subscribers.add(notify);return()=>{subscribers.delete(notify)}};
export const readHealth702=()=>state;
export const useVersionHealth702=()=>useSyncExternalStore(subscribe,readHealth702,()=>waiting);
const active=()=>isForeground136()&&navigator.onLine!==false;
const validVersion=(value:unknown):value is string=>typeof value==="string"&&value.length<=64&&/^\d+\.\d+\.\d+(?:\.\d+)?(?:[-+][0-9A-Za-z.-]+)?$/.test(value);
export function mismatch702(s:HealthState702=state):string|null{return s.kind==="known"&&s.server!==clientVersion702?s.server:null}
export function claimNotice702(server:string){
 // Per retained WebView/version pair, without player identity or a server
 // write. The user's explicit reload can still be requested in Settings.
 const k="shron.version702:"+clientVersion702+":"+server;
 if(notified.has(k))return false;
 try{if(sessionStorage.getItem(k))return false;sessionStorage.setItem(k,"1")}catch{}
 notified.add(k);return true;
}
function suspend(){
 ++epoch;inFlight?.abort();inFlight=undefined;publish(waiting);
}
export function checkVersion702(force=false){
 if(!started||!active()||inFlight)return;
 if(!force&&performance.now()-attemptAt<8_000)return;
 attemptAt=performance.now();
 const controller=inFlight=new AbortController(),ticket=++epoch;
 publish(checking);
 const timeout=window.setTimeout(()=>controller.abort(),6_000);
 void fetch("/health",{cache:"no-store",credentials:"omit",headers:{Accept:"application/json"},redirect:"error",signal:controller.signal})
  .then(async r=>{
    if(!r.ok)throw Error("health");
    const payload=await r.json() as {status?:unknown;version?:unknown}|null;
    if(payload?.status!=="ok"||!validVersion(payload.version))throw Error("health");
    if(ticket===epoch&&!controller.signal.aborted&&active())publish({kind:"known",server:payload.version});
  })
  .catch(()=>{if(ticket===epoch&&active())publish(unavailable)})
  .finally(()=>{window.clearTimeout(timeout);if(inFlight===controller)inFlight=undefined});
}
export function startVersionMonitor702(){
 if(started)return ()=>{};
 started=true;
 const changed=()=>{if(active())checkVersion702(true);else suspend()};
 const focus=()=>{if(active())checkVersion702()};
 const offline=()=>suspend();
 const unsubscribe=subscribeForeground136(changed);
 window.addEventListener("online",changed);window.addEventListener("offline",offline);window.addEventListener("focus",focus);
 if(active())checkVersion702(true);
 return ()=>{
   started=false;unsubscribe();window.removeEventListener("online",changed);window.removeEventListener("offline",offline);window.removeEventListener("focus",focus);suspend();
 };
}
