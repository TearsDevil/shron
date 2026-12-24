/** Measured on the accepted 640×1536 RGBA master; crop [268,37,372,1505].
 * No new weapon mechanics. The existing ember_brand is canonically blunt.
 * Real grip and head are normalized to the optimized alpha-bearing crop. */
export const staff183={
 url:"/assets/hero183/ember_brand.webp",
 width:36,height:512,sha256:"62c4bc6a7ed7586630933fd1557285a582458345ace57c70d82819abbdbe8e7c",
 grip:[.5,.6151226158] as const,tip:[.5,.0122615804] as const,
 butt:[.51,.9931880109] as const,angle:Math.PI/2,length:940,family:"blunt",
} as const;

const wrap=(x:number)=>Math.atan2(Math.sin(x),Math.cos(x));
/** Fall only: keep the real measured handle fixed to the hand but limit the
 * painted staff to the floor. No alteration of hit-contact or server timing. */
export function staffFallAngle183(angle:number,gripY:number,floorY:number){
 const x=(staff183.tip[0]-staff183.grip[0])*staff183.width*staff183.length/staff183.height;
 const y=(staff183.tip[1]-staff183.grip[1])*staff183.length;
 const bx=(staff183.butt[0]-staff183.grip[0])*staff183.width*staff183.length/staff183.height;
 const by=(staff183.butt[1]-staff183.grip[1])*staff183.length;
 const clearance=(a:number)=>floorY-gripY-Math.max(x*Math.sin(a)+y*Math.cos(a),bx*Math.sin(a)+by*Math.cos(a));
 if(clearance(angle)>=0)return angle;
 const axis=Math.atan2(y,x),options=[wrap(-axis-angle),wrap(Math.PI-axis-angle)];
 options.sort((a,b)=>Math.abs(a)-Math.abs(b));
 const target=options.find(d=>clearance(angle+d)>=0)??options[0];
 if(clearance(angle+target)<0)return angle+target;
 let lo=0,hi=1;
 for(let i=0;i<16;i++){const mid=(lo+hi)/2;if(clearance(angle+target*mid)>=0)hi=mid;else lo=mid;}
 return angle+target*hi;
}
