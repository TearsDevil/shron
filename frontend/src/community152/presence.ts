import type {ResidentPublic,ResidentWalk} from "../types/game";
import {rigModel179d} from "../combat061/hero179dModel.ts";

const presets = {
  preset_m_wanderer_0:"MALE", preset_m_fisherman_0:"MALE", preset_m_guardsman_0:"MALE", preset_m_hunter_0:"MALE",
  preset_f_herbalist_0:"FEMALE", preset_f_craftsman_0:"FEMALE", preset_f_fisher_0:"FEMALE", preset_f_scout_0:"FEMALE", preset_f_leatherworker_0:"FEMALE",
} as const;

export function residentPreset({gender, appearance}:Pick<ResidentPublic,"gender"|"appearance">){
  const preset=appearance?.preset as keyof typeof presets|undefined;
  if(preset&&Object.hasOwn(presets,preset)&&(!gender||presets[preset]===gender))return preset;
  // Same gender-aware legacy fallback as the local character, never substitute another saved look.
  return gender==="FEMALE"?"preset_f_scout_0":gender==="MALE"?"preset_m_wanderer_0":undefined;
}
/** Same exact saved identity in room and all current portrait consumers. */
export function roomResidentPreset182(r:Pick<ResidentPublic,"gender"|"appearance">){
  return r.gender==="FEMALE"&&r.appearance?.preset==="preset_f_leatherworker_0"?
    "preset_f_leatherworker_0":residentPreset(r);
}
export function residentInRoom(r:ResidentPublic,self:string,room:string){
  return r.id!==self&&r.is_online&&r.in_home===true&&r.room_location===room;
}
export function replaceResident(rows:ResidentPublic[],r:ResidentPublic){
  const i=rows.findIndex(x=>x.id===r.id);
  if(i<0)return [...rows,r];
  if(rows[i]===r)return rows;
  const next=rows.slice();next[i]=r;return next;
}

export function mergeResident(row:ResidentPublic,prior?:ResidentPublic):ResidentPublic{
  if(!prior||!row.is_online||!row.in_home)return row;
  // The committed endpoint is in the DB before the presentation has walked there.
  // Keep the walk, but take fresh appearance/equipment and presence.
  if(prior.walk&&prior.walk.rev===(row.motion_rev??0))return {...row,
    walk:prior.walk,room_location:prior.room_location,pos_x:prior.pos_x,pos_y:prior.pos_y,activity:prior.activity};
  if((prior.motion_rev??0)>(row.motion_rev??0))return {...row,motion_rev:prior.motion_rev,
    walk:prior.walk,room_location:prior.room_location,pos_x:prior.pos_x,pos_y:prior.pos_y,activity:prior.activity};
  return {...row,activity:prior.activity};
}

export type WalkEvent={id:string;from:string;room:string;end:[number,number];path:[number,number][];rev:number;ms:number;action:string};
export function applyWalk(r:ResidentPublic,m:WalkEvent,now:number):ResidentPublic {
  if(!r.is_online||!r.in_home||(r.motion_rev??-1)>m.rev||r.walk?.rev===m.rev||!m.path.length)return r;
  const from=m.path[0];
  return {...r,activity:undefined,motion_rev:m.rev,room_location:m.from,pos_x:from[0]/540,pos_y:from[1]/960,
    walk:{...m,startedAt:now}};
}
export function finishWalk(r:ResidentPublic,rev:number):ResidentPublic{
  const w=r.walk;
  if(!w||w.rev!==rev)return r;
  return {...r,walk:undefined,room_location:w.room,pos_x:w.end[0]/540,pos_y:w.end[1]/960,
    activity:({bed:"Отдохнул",bench:"У верстака",stove:"У печи",chest:"У ларя",door:"У двери","floor172:station:table172":"У разделочного стола","floor172:station:vat172":"У кожевенного стола","floor172:station:drying172":"У сушильной полки","floor172:chest":"У ларя","floor172:inspect":"У книги","floor174:inspect":"У нижнего прохода","floor174:station:forge174":"У горна","floor174:station:grind174":"У точила","floor174:station:anvil174":"У наковальни","floor174:chest":"У ларя","floor176:inspect":"У знахарской печати","floor176:station:healer":"У лекарского стола","floor176:station:shelf":"У лекарской полки","floor176:station:cauldron":"У котла","floor176:station:ledger":"У журнала","floor176:chest":"У ларя","floor194:inspect":"У древней печати","floor194:altar":"У каменного алтаря"} as Record<string,string>)[w.action]};
}
export function elapsedWalk(w:ResidentWalk,now:number){return Math.max(0,Math.min(w.ms,now-w.startedAt));}

/** Existing room membership remains authoritative; at most one other exact
 * visible actor may share the local room's skeletal atlas budget. An empty
 * confirmed kit is allowed, but absent metadata is never guessed. */
export function nearbyResidentRig182(rows:readonly ResidentPublic[],self:string,room:string,
  position:readonly [number,number],constrained:boolean):string|undefined{
  if(constrained)return undefined;
  return rows.filter(r=>residentInRoom(r,self,room)&&!r.away&&!r.spirit153&&!!r.visual182&&
    !!rigModel179d(r.gender,r.appearance?.preset))
    .map(r=>({id:r.id,d:Math.hypot(r.pos_x*540-position[0],r.pos_y*960-position[1])}))
    .filter(x=>Number.isFinite(x.d)&&x.d<=260)
    .sort((a,b)=>a.d-b.d||a.id.localeCompare(b.id))[0]?.id;
}
