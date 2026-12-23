/** Pure visual composition in CSS pixels. No combat state, no renderer clock.
 * Reference values come from the accepted 179B foe.json. Its runtime extent
 * may override them when drawing another approved revision. */
export type LeshyExtent179 = {idleTop:number;left:number;right:number;top:number;bottom:number};
export const LESHY_REFERENCE_EXTENT179:Readonly<LeshyExtent179>={idleTop:393,left:248,right:236,top:444,bottom:4};
export const LESHY_HEIGHT_RATIO179=1.42;
export function leshyComposition179(width:number,height:number,extent:LeshyExtent179=LESHY_REFERENCE_EXTENT179,duo=false){
 const w=Math.max(0,width),h=Math.max(0,height);
 // One shared foot plane, below the actors but above the bottom rack. No
 // per-character offset: a small fighter is not made "farther away" in y.
 const floor=Math.max(0,h-(duo?Math.max(7,h*.17):Math.max(7,Math.min(14,h*.04))));
 const bossX=w*(duo?.65:.62),heroXs=duo?[w*.17,w*.38]:[w*.23];
 const left=Math.max(0,bossX-5),right=Math.max(0,w-bossX-5),top=Math.max(0,floor-3),bottom=Math.max(0,h-floor-2);
 const bossScale=Math.max(0,Math.min(w*.67/extent.idleTop,left/extent.left,right/extent.right,top/extent.top,bottom/extent.bottom));
 const bossHeight=extent.idleTop*bossScale,heroHeight=bossHeight/LESHY_HEIGHT_RATIO179;
 return {floor,bossX,heroXs,bossScale,bossHeight,heroHeight};
}
