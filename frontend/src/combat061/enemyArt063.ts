import ridgePhase1 from "../ridge067/art/ridge_boss_phase01.webp";
import ridgePhase2 from "../ridge067/art/ridge_boss_phase02.webp";
import ridgeFallen from "../ridge067/art/ridge_boss_defeated.webp";
import ridgeArt from "../ridge067/art/manifest.json";
import ridgeArt2 from "../ridge067/art/manifest-p2.json";
import type {EnemyArtId,Pose} from "./api";
import {bossGeometry} from "./arenaGeometry";
import manifest from "./art/e3/manifest.json";

type Vec = [number,number];
type Frame = {bounds:[number,number,number,number];ground:Vec};
const e3Pose = {idle:"idle",warning:"warning",attack:"attack",hurt:"idle",defend:"idle",defeated:"defeated"} as const;
const files = import.meta.glob("./art/e3/*.webp",{query:"?url",eager:true,import:"default"}) as Record<string,string>;
const gatekeeperFiles=import.meta.glob("./art/gatekeeper-*.webp",{query:"?url",eager:true,import:"default"}) as Record<string,string>;
export function enemyFrame(key:EnemyArtId,pose:Pose,phase?:number):Frame & {url:string;size:number;axis?:number}{
 if(key==="deaf_bellringer"){
  const [url,f]=pose==="defeated"?[ridgeFallen,ridgeArt2.ridge_boss_defeated]:phase===2||phase===3?
    [ridgePhase2,ridgeArt2.ridge_boss_phase02]:[ridgePhase1,ridgeArt.ridge_boss_phase01];
  return {url,size:1.04,axis:768,ground:f.anchorPx as Vec,bounds:f.runtimeAlphaBounds as Frame["bounds"]};
 }
 if(key==="gatekeeper")return {...bossGeometry[pose],url:gatekeeperFiles["./art/gatekeeper-"+pose+".webp"],size:1};
 const chosen=e3Pose[pose], catalog=manifest[key];
 const {bounds:[x0,y0,x1,y1],ground:[gx,gy]}=catalog.poses[chosen];
 return {bounds:[x0,y0,x1,y1],ground:[gx,gy],url:files["./art/e3/"+key+"-"+chosen+".webp"],size:catalog.scale};
}
export const uniqueFrames=(key:EnemyArtId)=>[...new Set((["idle","warning","attack","hurt","defend","defeated"] as const).map(p=>enemyFrame(key,p).url))];
