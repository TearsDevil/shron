import type {EnemyArtId,Pose} from "./api";
import {bossGeometry} from "./arenaGeometry";
import manifest from "./art/e3/manifest.json";

type Vec = [number,number];
type Frame = {bounds:[number,number,number,number];ground:Vec};
const e3Pose = {idle:"idle",warning:"warning",attack:"attack",hurt:"idle",defend:"idle",defeated:"defeated"} as const;
const files = import.meta.glob("./art/e3/*.webp",{query:"?url",eager:true,import:"default"}) as Record<string,string>;
const gatekeeperFiles=import.meta.glob("./art/gatekeeper-*.webp",{query:"?url",eager:true,import:"default"}) as Record<string,string>;
export function enemyFrame(key:EnemyArtId,pose:Pose):Frame & {url:string;size:number}{
 if(key==="gatekeeper")return {...bossGeometry[pose],url:gatekeeperFiles["./art/gatekeeper-"+pose+".webp"],size:1};
 const chosen=e3Pose[pose], catalog=manifest[key];
 const {bounds:[x0,y0,x1,y1],ground:[gx,gy]}=catalog.poses[chosen];
 return {bounds:[x0,y0,x1,y1],ground:[gx,gy],url:files["./art/e3/"+key+"-"+chosen+".webp"],size:catalog.scale};
}
export const uniqueFrames=(key:EnemyArtId)=>[...new Set((["idle","warning","attack","hurt","defend","defeated"] as const).map(p=>enemyFrame(key,p).url))];
