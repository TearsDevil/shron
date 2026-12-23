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
 const bossX=w*(duo?.50:.62),heroXs=duo?[w*.145,w*.855]:[w*.23];
 const left=Math.max(0,bossX-5),right=Math.max(0,w-bossX-5),top=Math.max(0,floor-3),bottom=Math.max(0,h-floor-2);
 const bossScale=Math.max(0,Math.min(w*.67/extent.idleTop,left/extent.left,right/extent.right,top/extent.top,bottom/extent.bottom));
 const bossHeight=extent.idleTop*bossScale,heroHeight=bossHeight/LESHY_HEIGHT_RATIO179;
 // Both flanks are distinct and face inwards. These atlas sample points
 // (-80,-215)/(+90,-215) are opaque body pixels in all 39 idle,
 // telegraph, guard and hurt cells of the accepted boss atlas. The
 // renderer receives exact same-plane CSS coordinates, no fake hitbox.
 const heroFacings: Array<1|-1>=duo?[1,-1]:[1];
 const heroTargets=heroXs.map((x,i)=>{
  const facing=heroFacings[i],tx=bossX+(facing===1?-80:90)*bossScale;
  const bx=bossX+(facing===1?-65:85)*bossScale;
  const bare={x:bx,y:floor-165*bossScale,maxAdvance:Math.max(0,Math.min(w*.29,Math.abs(bx-x)-heroHeight*.025))};
  return {x:tx,y:floor-215*bossScale,bare,maxAdvance:Math.max(0,Math.min(w*.25,Math.abs(tx-x)-heroHeight*.13)),lane:i as 0|1};
 });
 return {floor,bossX,heroXs,bossScale,bossHeight,heroHeight,heroFacings,heroTargets};
}
