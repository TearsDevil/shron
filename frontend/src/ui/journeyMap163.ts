import type {Objective141} from "./objective141";
import {world093Routes,world093Trails,world093StoryArt} from "./world093Catalog";

export type JourneyVisited163={id:string;title?:string;regionId?:string};
export type JourneyMap163={
 currentId:string;region:string;visited:readonly string[];mapVisited163?:readonly JourneyVisited163[];
 paths?:readonly {id:string;name:string;regionId?:string}[];landmarks?:readonly {id:string;title:string}[];
 event?:{id?:string;title?:string};goal?:Objective141;progress?:{value:number;max:number};
 bag?:Record<string,{qty:number}>;
};
const allArt=[...Object.values(world093Routes),...Object.values(world093Trails),...Object.values(world093StoryArt)];
export function routeArt163(id:string|undefined){return id?allArt.find(a=>a.id===id):undefined;}
const firstPlaces:Record<string,string>={starosta_cart:"Телега старосты",fallen_birch:"Упавшая берёза",abandoned_well:"Колодец",boundary_stone:"Межевой камень",return_trail:"Обратная тропа"};
export function visitedJourney163(j:JourneyMap163){
 // The list of visited IDs is authoritative even when an older deployment
 // cannot supply titles. Do not invent a future location or a visited route.
 return j.visited.map((id,index)=>{
  const note=j.mapVisited163?.find(v=>v.id===id);
  return {id,index,title:note?.title??firstPlaces[id]??(j.event?.id===id?j.event.title:undefined)??"Осмотренное место "+(index+1),
   regionId:note?.regionId};
 });
}
export function knownJourneyStops163(j:JourneyMap163){
 const visited=visitedJourney163(j);
 const ids=new Set<string>(["shelter",j.currentId]);
 for(const row of visited)if(row.regionId&&routeArt163(row.regionId))ids.add(row.regionId);
 for(const path of j.paths??[])if(path.regionId&&routeArt163(path.regionId))ids.add(path.regionId);
 return Array.from(ids);
}
export function observedLinks163(j:JourneyMap163){
 // Only the *current* server-authorized destination list confirms an actual
 // outgoing connection. Previous entries remain a temporal list rather than
 // fictitious geographic waypoints.
 const links=new Set<string>();
 for(const path of j.paths??[])if(path.regionId&&path.regionId!==j.currentId&&routeArt163(path.regionId))links.add(path.regionId);
 return Array.from(links).map(to=>({from:j.currentId,to}));
}
