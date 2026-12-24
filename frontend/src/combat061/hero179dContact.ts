import {groundedBones179d,rotate179d,worldPoint179d,type Angles179d,type Point179d,type Rig179d,type Transform179d} from "./hero179dModel.ts";
import {sample179d,duration179d,type Hero179dPose} from "./hero179dMotion.ts";
import {staff183} from "./staff183.ts";
export type Hero179dTarget={x:number;y:number;maxAdvance?:number;lane?:0|1;bare?:{x:number;y:number;maxAdvance:number}};
export type ContactProp179d={width:number;height:number;grip:Point179d;head:Point179d;size:number;pierce:boolean};
export type ContactPose179d={angles:Angles179d;advance:number;tip:Point179d;grip:Point179d;error:number};
export type ContactFrame179d={bones:Map<string,Transform179d>;tip:Point179d;grip:Point179d;advance:number;error:number};
const D=Math.PI/180,R=180/Math.PI;
const wrap=(v:number)=>Math.atan2(Math.sin(v),Math.cos(v));
const lerp=(a:number,b:number,t:number)=>a+(b-a)*t;
const smooth=(x:number)=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x);};
const strikePose=(p:Hero179dPose)=>p==="attack"||p==="heavy"||p==="side";
export const contactTime179d=(p:Hero179dPose)=>p==="heavy"?450:190;
// Contact pixel inside the actual opaque tip/striking surface. Normalized to
// the original art coordinates, no scaled substitute for the pike head.
export const propHeads179d={
 knotted_cudgel:[.56,.06],spiked_club:[.50,.08],iron_cleaver:[.56,.075],
 marsh_crusher:[.81,.18],hunter_spear:[.92,.075],polearm_pike:[.84,.17],ember_brand:staff183.tip
} as const;
export function contactVector179d(prop:ContactProp179d):Point179d{
 return [(prop.head[0]-prop.grip[0])*prop.width*prop.size,(prop.head[1]-prop.grip[1])*prop.height*prop.size];
}
export function propAngle179d(prop:ContactProp179d,wristAngle:number){
 const v=contactVector179d(prop); // the local sword/shaft axis; grip and head both real pixels
 return wristAngle+Math.PI*5/6-Math.atan2(v[0],-v[1]);
}
export const contactSocket179d=(rig:Rig179d,which:"main"|"off",withGrip:boolean)=>
 withGrip&&rig.gripSockets?.[which]?rig.gripSockets[which]:rig.sockets[which];
export function tip179d(rig:Rig179d,bones:Map<string,Transform179d>,prop?:ContactProp179d):{tip:Point179d;grip:Point179d}{
 const s=contactSocket179d(rig,"main",!!prop),grip=worldPoint179d(rig,bones,s.part,s.point);
 const a=bones.get(s.part)!.a;
 if(prop){const v=contactVector179d(prop),d=rotate179d(v[0],v[1],propAngle179d(prop,a));return {grip,tip:[grip[0]+d[0],grip[1]+d[1]]};}
 // Bare hand: the actual near hand's knuckle/finger area, not a fake weapon.
 const d=rotate179d(13,17,a);return {grip,tip:[grip[0]+d[0],grip[1]+d[1]]};
}
/** Solve finite two-joint IK at ONE acknowledged contact, never control
 * server damage. The chosen torso, legs, weight and windup remain authored;
 * advance is bounded by the same-plane flank corridor. Don't stretch arm,
 * rescale a prop, rotate whole hero or teleport across the arena. */
export function solveContact179d(rig:Rig179d,pose:Hero179dPose,prop:ContactProp179d|undefined,target:Point179d,maxAdvance:number):ContactPose179d{
 const f=sample179d(pose,rig.model,contactTime179d(pose));
 const base=groundedBones179d(rig,f.angles,f.support,f.step,f.nextSupport,f.supportMix);
 const upper=rig.parts.find(p=>p.id==="arm_near_upper")!,fore=rig.parts.find(p=>p.id==="arm_near_fore")!,hand=rig.parts.find(p=>p.id==="hand_near")!;
 const u=base.get(upper.id)!,pa=upper.parent?base.get(upper.parent)!.a:0;
 const dx=fore.pivot[0]-upper.pivot[0],dy=fore.pivot[1]-upper.pivot[1],fx=hand.pivot[0]-fore.pivot[0],fy=hand.pivot[1]-fore.pivot[1];
 const l1=Math.hypot(dx,dy),l2=Math.hypot(fx,fy),rest1=Math.atan2(dy,dx),rest2=Math.atan2(fy,fx);
 const socket=contactSocket179d(rig,"main",!!prop);
 const handOffset=[socket.point[0]-hand.pivot[0],socket.point[1]-hand.pivot[1]] as Point179d;
 const v=prop?contactVector179d(prop):[13,17] as Point179d;
 const defaultTip=tip179d(rig,base,prop);
 let best={angles:f.angles,advance:0,...defaultTip,error:Math.hypot(target[0]-defaultTip.tip[0],target[1]-defaultTip.tip[1])},bestRank=Infinity;
 // The strike direction varies by actual weapon family and authored move.
 // Spears extend through a mostly horizontal thrust; heavy blunt swings
 // arrive downward, not eternally raised overhead.
 const preference=prop?.pierce?-.08:pose==="heavy"?.28:pose==="side"?.06:-.08;
 for(let advance=0;advance<=maxAdvance+.001;advance+=Math.max(8,maxAdvance/28)){
  for(let n=-9;n<=9;n++){
   const aim=preference+n*.075;
   // Generic art-axis normalized by propAngle; wrist rotation directly
   // controls the anchored grip. The rotation derives from contact, not
   // by arbitrarily turning an item icon toward the foe.
   const wrist=aim-Math.atan2(v[1],v[0]);
   // propAngle local transform maps the measured tip to wrist+60deg
   const actualWrist=prop?aim-Math.PI/3:wrist;
   const tipOffset=rotate179d(v[0],v[1],prop?propAngle179d(prop,actualWrist):actualWrist);
   const handDelta=rotate179d(handOffset[0],handOffset[1],actualWrist);
   const wx=target[0]-advance-tipOffset[0]-handDelta[0]-u.x,wy=target[1]-tipOffset[1]-handDelta[1]-u.y;
   const dist=Math.hypot(wx,wy),cone=(dist*dist-l1*l1-l2*l2)/(2*l1*l2);
   if(Math.abs(cone)>1||dist<1)continue;
   for(const sign of [-1,1]){
    const bend=sign*Math.acos(cone),a1=Math.atan2(wy,wx)-Math.atan2(l2*Math.sin(bend),l1+l2*Math.cos(bend)),a2=a1+bend;
    const g1=wrap(a1-rest1),g2=wrap(a2-rest2),local1=wrap(g1-pa)*R,local2=wrap(g2-g1)*R,localHand=wrap(actualWrist-g2)*R;
    // The image's elbow closes counter-clockwise from a relaxed arm.
    // Restrict shoulder, elbow and wrist to plausible view-plane flexion.
    if(local1< -112||local1>80||local2< -138||local2>44||Math.abs(localHand)>72)continue;
    const delta=wrap(local1*D-(f.angles[upper.id]??0)*D)**2+wrap(local2*D-(f.angles[fore.id]??0)*D)**2+.3*wrap(localHand*D-(f.angles[hand.id]??0)*D)**2;
    const rank=delta*.32+Math.abs(aim-preference)*1.4+advance/Math.max(120,maxAdvance)*.38+(dist>(l1+l2)*.96?.15:0);
    if(rank>=bestRank)continue;
    const angles={...f.angles,[upper.id]:local1,[fore.id]:local2,[hand.id]:localHand};
    const bones=groundedBones179d(rig,angles,f.support,f.step+advance,f.nextSupport,f.supportMix);
    const current=tip179d(rig,bones,prop),error=Math.hypot(target[0]-current.tip[0],target[1]-current.tip[1]);
    if(error>8)continue;
    best={angles,advance,...current,error};bestRank=rank;
   }
  }
 }
 return best;
}
/** Blend the one IK contact pose into the visible authored movement. Both
 * start and end use zero additional advance, mid-swing weight/foot movement
 * is authored; the actor returns to its precise original flank. */
export function contactFrame179d(rig:Rig179d,pose:Hero179dPose,ms:number,reduced:boolean,prop:ContactProp179d|undefined,solution?:ContactPose179d):ContactFrame179d{
 const f=sample179d(pose,rig.model,ms,reduced);
 const duration=duration179d(pose,rig.model),mark=contactTime179d(pose);
 const t=solution&&strikePose(pose)?reduced?1:ms<=mark?smooth(ms/mark):1-smooth((ms-mark)/(duration-mark)):0;
 const angles:Record<string,number>={...f.angles};
 if(solution)for(const id of ["arm_near_upper","arm_near_fore","hand_near"])angles[id]=lerp(angles[id]??0,solution.angles[id]??0,t);
 const advance=(solution?.advance??0)*t;
 const bones=groundedBones179d(rig,angles,f.support,f.step+advance,f.nextSupport,f.supportMix);
 const current=tip179d(rig,bones,prop);
 return {bones,...current,advance,error:solution?.error??-1};
}
