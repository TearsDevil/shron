/** Visibility is a read-only projection of existing admission, not a new game gate.
 * Temporary gear/fatigue/recovery restrictions do NOT erase a discovered route.
 * Current/visited/offered journey markers have their own authoritative projection. */
type Located={id:string;discovered?:boolean;point?:{x:number;y:number};via?:string};
export function visibleMapStops220<T extends Located>(stops:readonly T[],journey?:ReadonlySet<string>):T[]{
 return stops.filter(stop=>journey?journey.has(stop.id):stop.id==="shelter"||stop.discovered===true);
}
export function regularMapDiscovered220(lock:string|undefined,personalAdmission:boolean):boolean{
 return lock===""||personalAdmission;
}
export function trailMapDiscovered220(index:number,season:number,id:string,shortMire:boolean,shortGraveyard:boolean):boolean{
 return index<season||id==="rotting_marsh"&&shortMire||id==="burnt_graveyard"&&shortGraveyard;
}
export function visibleMapLinks220<T extends Located>(stops:readonly T[],journeyLinks?:readonly {from:string;to:string}[]){
 const byId=new Map(stops.filter(s=>s.point).map(s=>[s.id,s]));
 const candidates=journeyLinks??stops.filter(s=>s.id!=="shelter").map(s=>({from:s.via??"shelter",to:s.id}));
 return candidates.flatMap(link=>{
  const from=byId.get(link.from),to=byId.get(link.to);
  return from&&to&&from!==to?[{from,to}]:[];
 });
}
