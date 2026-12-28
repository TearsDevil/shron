import {stagePoint219r1,type RoomPoint} from "./roomComposition219r1.ts";
import type {DecisionDelta163} from "../ui/DecisionResult163";
import type {BuffyPortrait246} from "../ui/Buffy246Adornments";
export type BuffyNightReceipt246={id?:string;title?:string;text:string;choice?:string;note?:string;changes:DecisionDelta163[];art?:string;ending?:{id?:string;title:string;text:string}};
export type BuffyNight246={offer:boolean;opened:boolean;revision:number;night:number;total:7;title?:string;text?:string;art?:string;visit?:string;choices:{id:string;label:string}[];receipt?:BuffyNightReceipt246;relations?:{name:string;relation:string}[];portrait245?:BuffyPortrait246;ended?:boolean;shadowOffer?:boolean;shadowReceipt?:BuffyNightReceipt246};
export type BuffyPlace245="bed"|"stove"|"chest"|"hatch"|"bench"|"floor";
export type BuffyActivity245="sleep"|"groom"|"wander"|"purr"|"attention"|"watch";
export type BuffyAction245="feed"|"pet"|"play"|"observe";
export type BuffyProjection245={present:true;id:"buffy";name:string;activity:BuffyActivity245;place:BuffyPlace245;
 mood:string;relation:string;hunger:string;actions:{id:BuffyAction245;label:string}[];revision:number;
 night246?:BuffyNight246|null;instruction?:string;lastResult?:string|null;lastAction?:BuffyAction245|null;lastChanges?:DecisionDelta163[];nextPlace?:BuffyPlace245;nextActivity?:BuffyActivity245;activityEndsAt?:number};
export type BuffyOffer245={id:"buffy245:story";name:string};
export const buffyPlaceText245:Record<BuffyPlace245,string>={bed:"у лежанки",stove:"у печи",chest:"у ларя",hatch:"у люка",bench:"у прохода",floor:"посреди избы"};
export const buffyActivityText245:Record<BuffyActivity245,string>={sleep:"спит",groom:"умывается",wander:"осматривает избу",purr:"мурлычет",attention:"требует внимания",watch:"насторожилась"};
// Logical 540×960 positions, outside furniture and inside LIVING_IZBA_NAVMESH.
// Every pair's segment has been checked against the actual living hut mesh.
// Bench is not upstairs: render beside the passage, not a fictional station.
export const buffyPoints245:Record<BuffyPlace245,RoomPoint>={bed:[268,835],stove:[216,661],chest:[328,641],hatch:[375,742],bench:[355,760],floor:[395,730]};
export const buffyDirections245=["E","SE","S","SW","W","NW","N","NE"] as const;
export type BuffyDirection245=typeof buffyDirections245[number];
export type BuffyAtlas245={src:"/assets/buffy246/sprite.webp";sha256:string;stride:Record<BuffyDirection245,number>};
// No isolated sprite contract was supplied. Keep the renderer unavailable,
// without network requests or an unrelated portrait masquerading as a cat.
// Only reviewed alpha atlas + exact SHA + measured gait stride may enable it.
export const approvedBuffyAtlas245:BuffyAtlas245|undefined=(import.meta.env?.VITE_SHRON245D_PRIVATE_ART==="1")?{
 src:"/assets/buffy246/sprite.webp",sha256:"f1a6f1cdeb30205799c9f2c3717b4e9f5943199225fa3b7264228e8914406e83",
 stride:{E:38.4,SE:19.06803967339856,S:14.4,SW:19.06803967339856,W:38.4,NW:19.06803967339856,N:14.4,NE:19.06803967339855}
}:undefined;
export const catCell245={width:128,height:96,anchorX:64,anchorY:78,cols:8,rows:10};
export const buffyRestFrames245:Record<BuffyActivity245,readonly number[]>={wander:[64,65],sleep:[66,67],groom:[68,69,70,71],purr:[72,73],attention:[74,75],watch:[76,77]};
export function buffyAtlasReady245(atlas:BuffyAtlas245|undefined):atlas is BuffyAtlas245{
 return !!atlas&&atlas.src==="/assets/buffy246/sprite.webp"&&/^[a-f0-9]{64}$/.test(atlas.sha256)&&buffyDirections245.every(d=>Number.isFinite(atlas.stride[d])&&atlas.stride[d]>=8&&atlas.stride[d]<=96);
}
export function buffyPoint245(place:BuffyPlace245,staged:boolean):RoomPoint{
 const p=buffyPoints245[place]??buffyPoints245.floor;return stagePoint219r1(staged?"izba":undefined,p);
}
export function buffyDirection245(dx:number,dy:number):BuffyDirection245{
 const i=Math.round(Math.atan2(dy,dx)/(Math.PI/4));return buffyDirections245[(i+8)%8];
}
export function buffyScale245(y:number){return Math.max(.84,Math.min(1.12,.84+(y-600)/940));}
export function buffyTravel245(a:RoomPoint,b:RoomPoint,elapsed:number,atlas:BuffyAtlas245,ratio:RoomPoint=[1,1],cellWidth=128){
 const dx=b[0]-a[0],dy=b[1]-a[1],distance=Math.hypot(dx*ratio[0],dy*ratio[1]),direction=buffyDirection245(dx*ratio[0],dy*ratio[1]);
 const stride=atlas.stride[direction]*cellWidth/128*buffyScale245((a[1]+b[1])/2);
 const at=Math.max(0,Math.min(1,elapsed*stride*1.35/Math.max(.0001,distance)));
 const point:[number,number]=[a[0]+dx*at,a[1]+dy*at],phase=(distance*at/stride)%1;
 return {point,direction,frame:buffyDirections245.indexOf(direction)*8+Math.floor(phase*8),moving:at<1&&distance>.1};
}

/** Diagonal-first octile path on the real screen plane. Native mesh proof
 * covers every authored anchor pair at actual screen aspect 0.60…1.70. */
export function buffyRoute245(a:RoomPoint,b:RoomPoint,ratio:RoomPoint):RoomPoint[]{
 const dx=(b[0]-a[0])*ratio[0],dy=(b[1]-a[1])*ratio[1],d=Math.min(Math.abs(dx),Math.abs(dy));
 const corner:RoomPoint=[a[0]+Math.sign(dx)*d/ratio[0],a[1]+Math.sign(dy)*d/ratio[1]];
 return ratio[1]/ratio[0]>=.6&&ratio[1]/ratio[0]<=1.7&&d>.001&&Math.hypot((b[0]-corner[0])*ratio[0],(b[1]-corner[1])*ratio[1])>.001?[corner,b]:[b];
}
