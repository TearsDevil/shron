import type {ResidentPublic} from "../types/game";

export type MapPresenceActivity154="explore"|"combat"|"wounded"|"rest"|"spirit"|null;
export type MapPresencePlayer154=Pick<ResidentPublic,"id"|"name"|"gender"|"avatar_variant"|"appearance"> & {
 activity:MapPresenceActivity154;activityUntil?:number|null;location:string|null;profession:{id:string;name:string}|null;
};
const descriptions:Record<NonNullable<MapPresenceActivity154>,string>={
 explore:"Исследует местность",combat:"В бою",wounded:"Ранен",rest:"Отдыхает",spirit:"Дух Нави",
};
export function activityLabel154(activity:MapPresenceActivity154){
 return activity&&Object.hasOwn(descriptions,activity)?descriptions[activity]:undefined;
}
export function presentByStop154(players:readonly MapPresencePlayer154[],admitted:ReadonlySet<string>,now=Date.now()/1000){
 const result=new Map<string,MapPresencePlayer154[]>();
 const seen=new Set<string>();
 for(const player of players){
  if(!player.location||!player.id||seen.has(player.id))continue;
  const location=player.location==="izba"?"shelter":player.location;
  // Do not infer the destination or display markers for unplaced/locked routes.
  if(!admitted.has(location))continue;
  seen.add(player.id);
  const current=player.activityUntil&&player.activityUntil<=now?{...player,activity:null}:player;
  const group=result.get(location);
  if(group)group.push(current);else result.set(location,[current]);
 }
 return result;
}
