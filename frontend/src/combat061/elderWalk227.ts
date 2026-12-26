import {bones179d,rotate179d,rigSoles179d,type Angles179d,type Point179d,type Rig179d} from "./hero179dModel.ts";
const rad=(n:number)=>n*Math.PI/180,deg=(n:number)=>n*180/Math.PI;
const clamp=(n:number,a:number,b:number)=>Math.min(b,Math.max(a,n));
const length=(p:Point179d)=>Math.hypot(...p);
const sub=(a:Point179d,b:Point179d):Point179d=>[a[0]-b[0],a[1]-b[1]];
const angle=(a:Point179d)=>Math.atan2(a[1],a[0]);

/** Older herbwoman has a shorter, deliberately slower gait; this changes
 * only the client visual travel duration, not the server position or path. */
export const roomWalkDuration227=(logicalLength:number,preset?:string)=>Math.ceil(logicalLength*(preset==="preset_f_herbalist_0"?6.8:3.5));
export type ElderWalk227={distance:number;weight:number;horizontal:number};
const stride=245; // source pixels: one supported step, not a second speed stat
export function elderFoot227(walk:ElderWalk227,far:boolean){
 // During support, local foot travels exactly opposite to root translation;
 // during swing it catches up with a shallow raised sole. Mid-stance at
 // route start avoids a snap; weight fades naturally at the actual path ends.
 const raw=(walk.distance/stride+(far?1.5:.5))%2;
 const swing=raw>=1,t=raw%1,phase=swing?t*t*(3-2*t):t;
 const x=(swing?(-.5+phase):(.5-phase))*stride*walk.horizontal*walk.weight;
 const lift=swing?Math.sin(phase*Math.PI)*29*walk.weight:0;
 return {x,lift,swing};
}

/** Two-link IK over the actual anatomical hip, knee, ankle lengths of the
 * accepted herbalist atlas. The foot's own measured sole is authoritative;
 * do not rotate a complete padded rectangle or approximate the skirt as a
 * single leg. No change to combat, other models, inventory or hit geometry. */
export function elderWalkBones227(rig:Rig179d,baseAngles:Angles179d,walk:ElderWalk227){
 const a:Record<string,number>={...baseAngles,pelvis:0};
 const offset:Point179d=[0,39*walk.weight];
 const body=bones179d(rig,a,offset);
 const soles=rigSoles179d(rig);
 for(const side of ["near","far"] as const){
  const thigh=rig.parts.find(p=>p.id==="leg_"+side+"_thigh")!,shin=rig.parts.find(p=>p.id==="leg_"+side+"_shin")!,foot=rig.parts.find(p=>p.id==="foot_"+side)!;
  const hip=body.get(thigh.id)!;
  const neutralUpper=sub(shin.pivot,thigh.pivot),neutralLower=sub(foot.pivot,shin.pivot);
  const target=elderFoot227(walk,side==="far");
  const shoeAngle=rad(-4*target.lift/29);
  const sole=soles[side==="near"?"foot_near":"foot_far"],ankleToSole=rotate179d(...sub(sole,foot.pivot),shoeAngle);
  const desired:Point179d=[sole[0]+target.x-ankleToSole[0]-hip.x,sole[1]-target.lift-ankleToSole[1]-hip.y];
  const l1=length(neutralUpper),l2=length(neutralLower);
  const d=clamp(length(desired),Math.abs(l1-l2)+.001,l1+l2-.001);
  const dir=angle(desired), bend=Math.sign(neutralUpper[0]*neutralLower[1]-neutralUpper[1]*neutralLower[0])||1;
  const upper=dir-bend*Math.acos(clamp((d*d+l1*l1-l2*l2)/(2*d*l1),-1,1));
  const knee:Point179d=[l1*Math.cos(upper),l1*Math.sin(upper)];
  const lower=angle([d*Math.cos(dir)-knee[0],d*Math.sin(dir)-knee[1]]);
  const upperRot=upper-angle(neutralUpper),lowerRot=lower-angle(neutralLower);
  a[thigh.id]=deg(upperRot);a[shin.id]=deg(lowerRot-upperRot);a[foot.id]=deg(shoeAngle-lowerRot);
 }
 return bones179d(rig,a,offset);
}
