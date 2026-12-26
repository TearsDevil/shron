// Request generation and server-owned projection order, shared by every
// transport. Never make HP, item counts, resources or rewards on the client.
export type RequestStamp223={generation:number;serial:number;token?:string;mutation:boolean};
let generation=0,serial=0;
const stamps=new WeakMap<object,RequestStamp223>();
export function resetGeneration223(){generation++;}
export function beginRequest223(token?:string,mutation=false):RequestStamp223{
  return {generation,serial:++serial,token,mutation};
}
export function stampResponse223(value:unknown,stamp:RequestStamp223){
  if(!value||typeof value!=="object")return;
  stamps.set(value,stamp);
  const nested=(value as {snapshot?:unknown}).snapshot;
  if(nested&&typeof nested==="object")stamps.set(nested,stamp);
}
export function requestStamp223(value:object){return stamps.get(value);}
export function currentRequest223(stamp:RequestStamp223|undefined,token:string|null){
  return !!token&&(!stamp||(stamp.generation===generation&&(!stamp.token||stamp.token===token)));
}
export type ProjectionClock223={serverTime?:number;revision?:number;serial:number};
const finite=(n:number|undefined)=>typeof n==="number"&&Number.isFinite(n)?n:undefined;
export function projectionClock223(value:{serverTime?:number;revision?:number},stamp?:RequestStamp223):ProjectionClock223{
  return {serverTime:finite(value.serverTime),revision:finite(value.revision),serial:stamp?.serial??0};
}
// Revision protects committed narrative commands; time separates snapshots
// within one revision (rest, craft, use, trade). Request order only breaks ties
// and handles old protocol fixtures. Never order by response arrival.
export function admitsClock223(previous:ProjectionClock223|undefined,next:ProjectionClock223){
  if(!previous)return true;
  const revisionDelta=previous.revision!==undefined&&next.revision!==undefined?next.revision-previous.revision:0;
  const timeDelta=previous.serverTime!==undefined&&next.serverTime!==undefined?next.serverTime-previous.serverTime:0;
  // A newer committed command wins even after an OS wall-clock correction.
  // Its lower logical sample starts a new timeline; lower revisions never win.
  if(revisionDelta!==0)return revisionDelta>0;
  if(timeDelta!==0)return timeDelta>0;
  return next.serial>=previous.serial;
}
export function advanceClock223(previous:ProjectionClock223|undefined,next:ProjectionClock223):ProjectionClock223{
  return {revision:next.revision??previous?.revision,serverTime:next.serverTime??previous?.serverTime,serial:Math.max(previous?.serial??0,next.serial)};
}
export function newestSparks223<T extends {commandRev?:number;now:number}>(previous:T|undefined,next:T|undefined){
  if(!previous)return next;
  if(!next)return previous;
  return (next.commandRev??0)<(previous.commandRev??0)||next.now<previous.now?previous:next;
}
export type SelfVitals223={hp:number;max_hp:number;stamina:number;max_stamina:number;has_chill?:boolean;status?:import("../types/game").CharacterSelf["status"]};
export const validVitals223=(v:SelfVitals223|undefined):v is SelfVitals223=>!!v&&
  [v.hp,v.max_hp,v.stamina,v.max_stamina].every(Number.isFinite)&&v.max_hp>0&&v.max_stamina>0&&
  v.hp>=0&&v.hp<=v.max_hp&&v.stamina>=0&&v.stamina<=v.max_stamina;
export const RECOVERY_REFRESH223=15_000;
