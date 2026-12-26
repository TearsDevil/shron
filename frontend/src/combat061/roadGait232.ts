import {bones179d,groundedBones179d,rigSoles179d,rotate179d,type Angles179d,type Rig179d} from "./hero179dModel.ts";
import type {ElderWalk227} from "./elderWalk227.ts";
export const pace232=(model:Rig179d["model"])=>model==="herbalist"?222:model==="guardsman"?294:model==="fisherman"?280:310;
const deg=180/Math.PI;
const clamp=(t:number)=>Math.min(1,Math.max(0,t));
const ease=(t:number)=>t*t*(3-2*t);
export type RoadWalk232=ElderWalk227&{step?:number;idleMs?:number;settled?:boolean};
export type RoadSegment232={offset:number;from:number;length:number;start:number;horizontal:number;facing:number};
/** Project the native route clock into source-pixel footfall distance.
 * Smooth changes in direction across the subdivided camera path, but put
 * both feet down before a true facing reversal. Tiny moves take shorter
 * steps rather than restarting a full stride and sliding. */
export function routeWalk232(segments:readonly RoadSegment232[],totalPx:number,progress:number,cssScale:number,model:Rig179d["model"]):RoadWalk232{
 if(!segments.length||cssScale<=0||totalPx<=0)return {distance:0,weight:0,horizontal:0,settled:true};
 const p=clamp(progress),segment=segments.find(s=>s.offset>=p)??segments[segments.length-1];
 const f=clamp((p-segment.from)/(segment.offset-segment.from||1));
 const at=segment.start+segment.length*f,total=totalPx/cssScale,distance=at/cssScale,remaining=Math.max(0,total-distance);
 const step=Math.min(pace232(model),Math.max(55,total));
 const radius=cssScale*Math.min(70,step*.25);
 let horizontal=0,sum=0,turn=1;
 for(let i=0;i<segments.length;i++){
  const s=segments[i];
  const span=Math.max(0,Math.min(s.start+s.length,at+radius)-Math.max(s.start,at-radius));
  horizontal+=span*s.horizontal;sum+=span;
  if(i&&s.facing!==segments[i-1].facing)turn=Math.min(turn,Math.abs(at-s.start)/Math.max(.01,cssScale*Math.min(135,step*.45)));
 }
 const fade=Math.min(135,Math.max(20,total*.32));
 const weight=Math.min(1,distance/fade,remaining/fade,turn,Math.max(.12,total/135));
 return {distance,weight,horizontal:sum?horizontal/sum:segment.horizontal,step,settled:weight<=0};
}
/** Blend by joint angle, not independent sprite translations. This keeps
 * fitted footwear, apparel and a held object attached to the same skeleton.
 * At exact route ends return the existing peaceful idle frame. */
function settleRoad232(rig:Rig179d,driven:ReturnType<typeof bones179d>,idle:ReturnType<typeof bones179d>,weight:number){
 if(weight>=1)return driven;if(weight<=0)return idle;
 const angles:Record<string,number>={};
 const root=rig.parts.find(p=>!p.parent)!;
 for(const p of rig.parts){
  const a=driven.get(p.id)!.a-(p.parent?driven.get(p.parent)!.a:0);
  const b=idle.get(p.id)!.a-(p.parent?idle.get(p.parent)!.a:0);
  angles[p.id]=(b+Math.atan2(Math.sin(a-b),Math.cos(a-b))*weight)*deg;
 }
 const a=driven.get(root.id)!,b=idle.get(root.id)!;
 const bones=bones179d(rig,angles,[b.x-root.pivot[0]+(a.x-b.x)*weight,b.y-root.pivot[1]+(a.y-b.y)*weight]);
 // No foot below its authored plane during a start/stop blend.
 const soles=rigSoles179d(rig);let correction=-Infinity;
 for(const id of ["foot_near","foot_far"] as const){
  const p=rig.parts.find(p=>p.id===id)!,bone=bones.get(id)!;
  const point=rotate179d(soles[id][0]-p.pivot[0],soles[id][1]-p.pivot[1],bone.a);
  correction=Math.max(correction,bone.y+point[1]-soles[id][1]);
 }
 for(const b of bones.values())b.y-=correction;
 return bones;
}
export function roadBones232(rig:Rig179d,angles:Angles179d,walk:RoadWalk232,idleAngles?:Angles179d){
 const step=walk.step??pace232(rig.model),q=walk.distance/step,w=ease(clamp(walk.weight)),h=clamp(walk.horizontal);
 const phase=Math.PI*q, swing=Math.sin(phase),elder=rig.model==="herbalist";
 if(idleAngles&&w<=0)return groundedBones179d(rig,idleAngles,"both");
 const a:Record<string,number>={...angles,pelvis:0,torso:(elder?2:4)*w+1.3*swing*w,neck:-w,head:-1.8*w};
 const soles=rigSoles179d(rig), legs=[];
 let drop=0;
 // Place each ankle on a narrow line below the pelvis instead of using
 // the wide combat stance as the centre of two independent pendulums.
 for(const side of ["near","far"] as const){
  const near=side==="near",sign=near?1:-1, id=near?"foot_near":"foot_far";
  const thigh=rig.parts.find(p=>p.id==="leg_"+side+"_thigh")!,shin=rig.parts.find(p=>p.id==="leg_"+side+"_shin")!;
  const foot=rig.parts.find(p=>p.id===id)!, sole=soles[id];
  const t=(q+(near?.5:1.5))%2,air=t>=1,u=t%1;
  const advance=air?ease(u)-.5:.5-u;
  const lift=air?Math.sin(Math.PI*u)**2:0;
  const pitch=lift*(12-18*u)*w/deg;
  const [ox,oy]=rotate179d(sole[0]-foot.pivot[0],sole[1]-foot.pivot[1],pitch);
  const target=rig.ground[0]-sign*(26+45*(1-h))+advance*step*h;
  const dx=sole[0]+(target-sole[0])*w-ox-thigh.pivot[0];
  const dy=sole[1]-oy-thigh.pivot[1]-lift*(elder?32:48)*w;
  const ax=shin.pivot[0]-thigh.pivot[0],ay=shin.pivot[1]-thigh.pivot[1];
  const bx=foot.pivot[0]-shin.pivot[0],by=foot.pivot[1]-shin.pivot[1];
  const l=Math.hypot(ax,ay),m=Math.hypot(bx,by);
  drop=Math.max(drop,dy-Math.sqrt(Math.max(0,(l+m)**2-dx*dx)));
  legs.push({thigh,shin,id,dx,dy,l,m,ax,ay,bx,by,pitch});
  // Counter-swing shares the same phase as the foot on the opposite side.
  a['shoulder_'+side]=sign*swing*w;
  a['arm_'+side+'_upper']=-sign*(5+(elder?9:17)*swing*w);
  a['arm_'+side+'_fore']=-9-5*w*(1+sign*swing);
 }
 const y=Math.max(drop,(3+12*swing*swing)*w);
 for(const {thigh,shin,id,dx,dy,l,m,ax,ay,bx,by,pitch} of legs){
  const vy=dy-y,d=Math.max(.01,Math.hypot(dx,vy));
  const angle=Math.atan2(vy,dx)-Math.acos(Math.min(1,Math.max(-1,(d*d+l*l-m*m)/(2*d*l))));
  const upper=angle-Math.atan2(ay,ax);
  const lower=Math.atan2(vy-l*Math.sin(angle),dx-l*Math.cos(angle))-Math.atan2(by,bx);
  a[thigh.id]=upper*deg;
  a[shin.id]=(lower-upper)*deg;
  a[id]=(pitch-lower)*deg;
 }
 const driven=bones179d(rig,a,[0,y]);
 return idleAngles?settleRoad232(rig,driven,groundedBones179d(rig,idleAngles,"both"),Math.min(1,w*2)):driven;
}
