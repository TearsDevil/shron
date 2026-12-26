import {rotate179d,worldPoint179d,type Point179d,type Rig179d,type Transform179d} from "./hero179dModel.ts";
import {contactSocket179d,contactVector179d,propAngle179d,type ContactProp179d} from "./hero179dContact.ts";
const wrap=(a:number)=>Math.atan2(Math.sin(a),Math.cos(a));
/** Native two-segment far-arm closure, only for the oar. The real main hand
 * remains the authoritative prop anchor. Search the exposed shaft for the
 * nearest anatomically reachable support socket, never stretch a limb. */
export function supportOar209(rig:Rig179d,bones:Map<string,Transform179d>,prop:ContactProp179d,rotation?:number){
 const id=["arm_far_upper","arm_far_fore","hand_far"] as const;
 const [upper,fore,hand]=id.map(k=>rig.parts.find(p=>p.id===k)!);
 const [u,f,h]=id.map(k=>bones.get(k)!);
 const main=contactSocket179d(rig,"main",true),off=contactSocket179d(rig,"off",true);
 const grip=worldPoint179d(rig,bones,main.part,main.point);
 const wrist=bones.get(main.part)!.a;
 const theta=rotation??propAngle179d(prop,wrist),v=contactVector179d(prop),shaft=rotate179d(v[0],v[1],theta);
 const d1:[number,number]=[fore.pivot[0]-upper.pivot[0],fore.pivot[1]-upper.pivot[1]];
 const d2:[number,number]=[hand.pivot[0]-fore.pivot[0],hand.pivot[1]-fore.pivot[1]];
 const l1=Math.hypot(...d1),l2=Math.hypot(...d2),a1=Math.atan2(d1[1],d1[0]),a2=Math.atan2(d2[1],d2[0]);
 const parent=upper.parent?bones.get(upper.parent)!.a:0,offset:[number,number]=[off.point[0]-hand.pivot[0],off.point[1]-hand.pivot[1]];
 let best:{angles:[number,number,number];rank:number;target:Point179d}|undefined;
 // Support hand rides the existing exposed shaft, above the main grip. The
 // second hand may briefly release in extreme poses rather than stretch.
 for(let frac=.11;frac<=.63;frac+=.035){
  const target:Point179d=[grip[0]+shaft[0]*frac,grip[1]+shaft[1]*frac];
  for(const twist of [0,.45,-.45,.9,-.9]){
   const palm=h.a+twist,delta=rotate179d(offset[0],offset[1],palm);
   const x=target[0]-delta[0]-u.x,y=target[1]-delta[1]-u.y;
   const cone=(x*x+y*y-l1*l1-l2*l2)/(2*l1*l2);
   if(Math.abs(cone)>1)continue;
   for(const sign of [-1,1]){
    const bend=Math.acos(cone)*sign;
    const g1=Math.atan2(y,x)-Math.atan2(l2*Math.sin(bend),l1+l2*Math.cos(bend))-a1;
    const g2=g1+a1+bend-a2;
    const local1=wrap(g1-parent),local2=wrap(g2-g1),local3=wrap(palm-g2);
    if(Math.abs(local1)>1.95||Math.abs(local2)>2.35||Math.abs(local3)>1.4)continue;
    const score=wrap(g1-u.a)**2+wrap(g2-f.a)**2+.3*wrap(palm-h.a)**2+.7*Math.abs(frac-.112);
    if(!best||score<best.rank)best={angles:[g1,g2,palm],rank:score,target};
   }
  }
 }
 if(!best)return;
 const [g1,g2,g3]=best.angles;
 const p1=rotate179d(d1[0],d1[1],g1),p2=rotate179d(d2[0],d2[1],g2);
 const current=new Map(bones);
 current.set(upper.id,{...u,a:g1});
 current.set(fore.id,{x:u.x+p1[0],y:u.y+p1[1],a:g2});
 current.set(hand.id,{x:u.x+p1[0]+p2[0],y:u.y+p1[1]+p2[1],a:g3});
 const update=new Set<string>(id);
 for(let i=0;i<rig.parts.length;i++){
  let n=0;for(const p of rig.parts){
   if(update.has(p.id)||!p.parent||!update.has(p.parent))continue;
   const before=bones.get(p.parent)!,after=current.get(p.parent)!,old=bones.get(p.id)!;
   const d=rotate179d(old.x-before.x,old.y-before.y,after.a-before.a);
   current.set(p.id,{x:after.x+d[0],y:after.y+d[1],a:old.a+after.a-before.a});
   update.add(p.id);n++;
  }
  if(!n)break;
 }
 return {bones:current,target:best.target};
}

/** In a fall the oar remains attached at the main socket but is rotated only
 * enough for both ends of the actual measured prop to clear the floor. */
export function oarFallAngle209(angle:number,gripY:number,floorY:number,prop:ContactProp179d){
 const head=contactVector179d(prop);
 const butt:Point179d=[0,prop.height*prop.size*(1-prop.grip[1])];
 const margin=(a:number)=>floorY-gripY-Math.max(rotate179d(head[0],head[1],a)[1],rotate179d(butt[0],butt[1],a)[1]);
 if(margin(angle)>=0)return angle;
 for(let i=1;i<=180;i++)for(const d of [-1,1]){
  const a=angle+d*i*Math.PI/180;if(margin(a)>=0)return a;
 }
 return angle;
}
