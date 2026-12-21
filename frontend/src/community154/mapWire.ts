import type {MapPresencePlayer154} from "./presence";

const MAX_HUT_VIEWERS=10;

/** A frame replaces the whole personalized roster. Never merge positions. */
export function mapRoster154(payload:unknown,self?:string):MapPresencePlayer154[]{
 const rows=(payload as {players?:unknown}|null)?.players;
 if(!Array.isArray(rows))return [];
 const found=new Set<string>();
 const next:MapPresencePlayer154[]=[];
 for(const row of rows.slice(0,MAX_HUT_VIEWERS)){
  if(!row||typeof row.id!=="string"||!row.id||row.id===self||found.has(row.id)||
    typeof row.location!=="string"||!row.location||typeof row.name!=="string")continue;
  found.add(row.id);
  next.push(row as MapPresencePlayer154);
 }
 return next;
}
