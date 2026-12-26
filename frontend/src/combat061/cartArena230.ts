/** The accepted cart illustration is 780 × 585. The far wheel occupies
 * source (329..386, 288..398), crate (385..477, 351..432). Both combatants
 * stand on the adjacent road, not on these painted objects. The image and
 * live/fallback actors now use the same cover transform. */
export function cartArena230(w:number,h:number){
 const imageHeight=h*.85;
 const scale=Math.max(w/780,imageHeight/585),x=(w-780*scale)*.8,y=(imageHeight-585*scale)*.5;
 const point=(px:number,py:number)=>({x:x+px*scale,y:y+py*scale});
 const hero=point(487,426),foe=point(597,424);
 const height=170*scale,foeHeight=178*scale;
 // The existing foe atlas at authored scale has a 365px idle silhouette.
 const k=foeHeight/365,ox=foe.x-608*k,oy=foe.y-579*k;
 return {scale,x,y,imageHeight,hero,foe,height,foeHeight,k,ox,oy};
}
