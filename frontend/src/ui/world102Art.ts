import {contentAsset147} from "../art/contentAssets147";
/** SHR-ART-048, local approval preview. No art is requested without the opt-in.
 * The record describes existing destinations only; it never creates or unlocks one.
 */
export const world102Enabled = import.meta.env.VITE_SHRON_ART102 === "1";
const root = "/assets/102-private/map/";
type Bounds=readonly [number,number,number,number];
const make = (stem:string, pivotX:number, pivotY:number, width:number, bounds:Bounds) => ({
 src:contentAsset147(root+stem+".webp"), pivotX, pivotY, width, bounds,
});
const art = new Map([
 ["REG_045_BLACKWOODS",make("01_chernolesye", .50,.85,120,[82,119,943,905])],
 ["REG_045_ABANDONED_GRAVEYARD",make("02_abandoned_graveyard", .50,.82,110,[52,141,972,881])],
 ["REG_045_DEAD_VILLAGE",make("03_dead_village", .50,.77,120,[72,235,952,822])],
 ["REG_045_STONE_MEZHA",make("04_stone_boundary", .55,.75,110,[110,263,899,798])],
 ["REG_045_DROWNED_MILL",make("05_drowned_watermill", .50,.84,118,[99,148,926,886])],
 ["REG_045_ROOT_RIFT",make("06_root_rift", .50,.84,118,[47,52,973,968])],
]);
export const world102Landmark=(id:string)=>world102Enabled ? art.get(id) : undefined;

export type MapRect={x:number;y:number;w:number;h:number};
export const touchesMapRect=(a:MapRect,b:MapRect)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;

/** Same focal point at any zoom. Scale a silhouette down before removing its
 * decoration; the underlying 44 px route control never changes. */
export function landmarkBox(x:number,y:number,scale:number,id:string,blocked:MapRect[]){
 const a=world102Landmark(id);
 if(!a)return;
 for(const ratio of [1,.84,.7]){
  const w=Math.min(a.width*scale,112)*ratio,h=w;
  if(w<26)break;
  const box={x:x-w*a.pivotX,y:y-a.pivotY*h,w,h};
  // Keep the square canvas intact; test opaque pixel bounds, not its padding.
  const [l,t,r,b]=a.bounds.map(n=>n/1024);
  const visual={x:box.x+l*w-2,y:box.y+t*h-2,w:(r-l)*w+4,h:(b-t)*h+4};
  if(!blocked.some(rect=>touchesMapRect(visual,rect)))return {...box,src:a.src,visual};
 }
}
