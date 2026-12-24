import {rigGender179d,type Angles179d,type RigModel179d} from "./hero179dModel.ts";
export const poses179d=["breath","alert","weight","stepForward","stepBack","windup","attack","heavy","side","shieldGuard","guard","dodge","hurt","severeWound","stagger","consume","freeRoots","aidPartner","victory","defeat","death"] as const;
export type Hero179dPose=typeof poses179d[number];
export type Hero179dCue={pose:Hero179dPose;revision:number|string;at?:number;hit?:boolean;delayMs?:number;reaction?:{pose:Hero179dPose;delayMs:number};followUp?:{pose:Hero179dPose;delayMs:number}};
type Support="near"|"far"|"both"|"fall";
type Frame={t:number;angles:Angles179d;step:number;support:Support};
type Clip={ms:number;loop?:boolean;hold?:boolean;impact?:number;frames:Frame[]};
type LimbSet=[number,number,number,number,number,number]; // upper, forearm, wrist, thigh, shin, ankle
type BodySet=[number,number,number]; // pelvis, torso, head
const b=(t:number,body:BodySet,near:LimbSet,far:LimbSet,step=0,support:Support="both",hair=0):Frame=>({
 t,step,support,angles:{pelvis:body[0],torso:body[1],neck:body[2]*.25,head:body[2]*.75,hair,beard:hair*.48,hair_back:hair*.72,hair_front:hair*.42,braid:hair,braid_tip:hair*1.2,shoulder_near:near[0]*.12,shoulder_far:far[0]*.12,
 arm_near_upper:near[0],arm_near_fore:near[1],hand_near:near[2],leg_near_thigh:near[3],leg_near_shin:near[4],foot_near:near[5],
 arm_far_upper:far[0],arm_far_fore:far[1],hand_far:far[2],leg_far_thigh:far[3],leg_far_shin:far[4],foot_far:far[5]}}
);
// All angles are additive to the actual cropped rest anatomy (degrees;
// clockwise positive in Canvas2D), not rotations of a complete sprite.
const idleN:LimbSet=[-17,-61,11,4,-10,5],idleF:LimbSet=[6,-55,12,-7,10,-4];
const idle=(t:number)=>b(t,[0,2,-2],idleN,idleF,0,"both");
const breathing=(t:number,v:number)=>b(t,[0,2+v,-2-v*.5],[-17+v,-61-v,11,4,-10,5],[6+v,-55-v,12,-7,10,-4],0,"both",v*.5);
export const clips179d:Record<Hero179dPose,Clip>={
 breath:{ms:2900,loop:true,frames:[idle(0),breathing(.43,-2),breathing(.7,1),idle(1)]},
 alert:{ms:1200,loop:true,frames:[b(0,[0,4,-7],[-23,-74,12,7,-13,5],[1,-70,4,-10,14,-4]),b(.55,[0,6,-8],[-27,-76,12,7,-13,5],[-2,-74,4,-10,14,-4]),b(1,[0,4,-7],[-23,-74,12,7,-13,5],[1,-70,4,-10,14,-4])]},
 weight:{ms:1550,frames:[idle(0),b(.38,[3,-7,2],[-9,-73,3,-8,17,-6],[13,-62,4,6,-7,-1],0,"near",3),b(.72,[-3,8,-3],[-23,-56,10,12,-21,9],[-2,-62,7,-12,17,-6],0,"far",-3),idle(1)]},
 stepForward:{ms:730,frames:[idle(0),b(.25,[-3,-7,1],[-18,-70,8,-16,22,-7],[18,-48,12,-21,40,-12],8,"near",4),b(.58,[-3,5,-4],[-25,-50,7,12,-17,3],[-2,-76,10,-26,15,8],44,"far",-4),b(1,[0,2,-2],idleN,idleF,66,"both")]},
 stepBack:{ms:730,frames:[idle(0),b(.26,[5,-7,1],[-38,-72,18,19,-19,0],[-4,-65,10,13,-27,9],-12,"far",6),b(.64,[3,-5,1],[-22,-62,8,30,-24,-5],[7,-64,8,-3,15,-8],-48,"near",5),b(1,[0,2,-2],idleN,idleF,-66,"both")]},
 windup:{ms:620,hold:true,frames:[idle(0),b(.4,[3,0,0],[5,-69,-5,2,-17,13],[-13,-61,10,-11,15,-7],0,"far",2),b(1,[5,10,-10],[32,-88,-17,8,-18,8],[-18,-62,10,-11,18,-7],0,"far",5)]},
 attack:{ms:650,impact:.40,frames:[idle(0),b(.22,[-4,-11,5],[23,-83,-8,10,-19,6],[0,-73,-5,-12,20,-5],0,"far",4),b(.4,[3,11,-7],[-83,-17,9,-14,12,5],[-8,-54,4,-10,15,-5],38,"far",-6),b(.61,[2,6,-4],[-79,-36,12,-7,12,0],[8,-63,6,-4,7,-2],32,"far",-4),idle(1)]},
 heavy:{ms:1010,impact:.57,frames:[idle(0),b(.28,[-4,-13,6],[66,-121,-12,6,-20,12],[-22,-77,14,-12,25,-8],0,"far",7),b(.43,[-3,-4,3],[30,-139,7,9,-21,10],[-31,-70,8,-15,27,-8],6,"far",7),b(.57,[4,17,-10],[-70,-7,-13,-15,23,-6],[-9,-33,-5,-14,22,-8],47,"far",-10),b(.78,[3,9,-6],[-52,-30,-4,-9,17,-5],[5,-58,5,-8,18,-6],40,"near",-6),idle(1)]},
 side:{ms:810,impact:.48,frames:[idle(0),b(.23,[-4,-13,5],[49,-48,-6,0,-16,8],[-16,-72,6,-7,19,-9],-12,"far",6),b(.48,[4,14,-9],[-108,-13,21,-20,28,-3],[22,-40,1,-15,18,-5],48,"far",-8),b(.7,[2,7,-4],[-87,-35,12,-10,19,-6],[17,-55,4,-6,13,-6],25,"near",-5),idle(1)]},
 shieldGuard:{ms:720,frames:[idle(0),b(.25,[2,-11,3],[-17,-76,8,-3,-10,11],[-42,-81,13,-19,24,-3],0,"far",3),b(.5,[7,1,-6],[-13,-69,8,4,-12,10],[-35,-69,7,-10,23,-8],-10,"far",5),idle(1)]},
 guard:{ms:630,frames:[idle(0),b(.29,[4,4,-8],[-46,-85,17,11,-20,5],[-31,-90,13,-11,25,-8],0,"both",3),b(.58,[6,8,-8],[-41,-77,14,10,-20,5],[-28,-82,6,-7,20,-5],-8,"far",6),idle(1)]},
 dodge:{ms:660,frames:[idle(0),b(.26,[10,12,-12],[-9,-57,9,25,-44,15],[-2,-50,12,-12,28,-8],-24,"far",8),b(.55,[8,13,-12],[8,-65,10,29,-41,12],[22,-63,1,14,-28,13],-62,"near",11),b(1,[0,2,-2],idleN,idleF,0,"both")]},
 hurt:{ms:540,frames:[idle(0),b(.21,[8,16,-12],[13,-37,6,11,-17,6],[23,-42,8,-5,18,-9],-20,"far",12),b(.53,[5,8,-7],[1,-57,7,16,-30,12],[14,-57,11,-13,24,-8],-10,"near",7),idle(1)]},
 severeWound:{ms:930,hold:true,frames:[idle(0),b(.26,[14,9,-15],[9,-52,7,24,-38,10],[10,-47,5,-4,24,-9],-22,"far",10),b(.61,[3,-23,16],[-28,-102,-16,23,-40,13],[-2,-28,4,-21,34,-8],-7,"both",-5),b(1,[1,-17,15],[-23,-91,-10,17,-30,10],[2,-39,3,-17,30,-8],0,"both",1)]},
 stagger:{ms:850,frames:[idle(0),b(.22,[11,19,-16],[27,-30,-4,24,-29,8],[27,-38,4,-4,20,-4],-24,"near",15),b(.5,[-6,-21,14],[-49,-49,4,-17,23,-5],[-10,-61,12,-14,31,-10],14,"far",-14),b(.75,[5,7,-6],[-3,-65,8,17,-24,6],[14,-51,8,-7,17,-4],-8,"near",6),idle(1)]},
 consume:{ms:920,frames:[idle(0),b(.33,[1,-4,12],[-21,-125,-10,4,-10,5],[13,-47,6,-7,10,-4],0,"both",2),b(.56,[0,4,-12],[-25,-129,-6,4,-10,5],[10,-50,6,-7,10,-4],0,"both",-2),b(.8,[0,-2,6],[-14,-85,8,4,-10,5],[9,-46,8,-7,10,-4]),idle(1)]},
 freeRoots:{ms:1070,frames:[b(0,[2,-10,12],[-11,-73,7,12,-20,6],[3,-76,4,-12,18,-4]),b(.26,[1,-27,24],[-27,-39,3,19,-26,7],[-16,-22,4,-19,33,-10],0,"both",-6),b(.55,[3,-33,26],[-64,-26,10,13,-12,-2],[-50,-25,12,-18,28,-8],0,"both",-9),b(.78,[-2,7,-8],[-76,-40,9,-12,30,-7],[9,-48,7,-4,10,-2],16,"far",8),idle(1)]},
 aidPartner:{ms:1000,frames:[idle(0),b(.27,[0,-16,10],[-46,-53,6,-10,22,-6],[-40,-42,6,-18,27,-8],27,"far",-4),b(.55,[-4,-23,12],[-62,-22,8,-15,29,-8],[-58,-20,10,-20,25,-3],36,"far",-7),b(.8,[6,4,-11],[-24,-84,-5,14,-26,6],[5,-86,-3,-9,15,-3],8,"near",6),idle(1)]},
 victory:{ms:1550,hold:true,frames:[idle(0),b(.33,[1,5,-8],[-54,-99,12,1,-5,3],[-12,-65,4,-4,6,-2],0,"both",3),b(.62,[0,-2,-12],[-83,-72,7,1,-5,3],[-22,-75,7,-4,6,-2],0,"both",-4),b(1,[0,3,-4],[-27,-65,8,0,-4,3],[7,-42,7,-4,6,-2],0,"both",0)]},
 defeat:{ms:1330,hold:true,frames:[idle(0),b(.26,[9,11,-12],[20,-46,9,19,-40,15],[17,-47,10,-1,27,-8],-12,"far",10),b(.64,[6,-33,26],[-38,-31,8,36,-65,9],[-27,-36,5,-35,61,-13],0,"both",-6),b(1,[4,-24,17],[-23,-40,8,40,-72,15],[-23,-53,9,-37,69,-23],0,"both",1)]},
 death:{ms:1520,hold:true,frames:[idle(0),b(.24,[10,17,-17],[30,-34,6,19,-26,8],[9,-40,8,-10,21,-8],-12,"far",10),b(.5,[38,-12,20],[11,-39,8,37,-66,15],[20,-30,5,-25,36,-8],-22,"fall",18),b(.78,[78,8,-8],[32,-18,7,7,-31,12],[16,-27,6,-16,28,-6],-12,"fall",14),b(1,[83,8,-6],[29,-17,6,3,-22,9],[15,-23,5,-11,25,-6],0,"fall",2)]}
};
// Own cloth bones of the older Herbalist, not a motion change to the four
// accepted rigs. The braid already follows the shared hair keyframes; scarf
// and tunic hems add bounded independent inertial deflection around own pivots.
function individualMotion184(model:RigModel179d,angles:Angles179d):Angles179d{
 // Only additive local bone angles; preserve shared time, hit events,
 // limb lengths, world position, and the five accepted motions unchanged.
 if(model==="guardsman"||model==="fisherman"){
  const heavy=model==="guardsman",a=angles;
  const bend=(n:number)=>Math.max(-4,Math.min(4,n));
  const torque=a.torso??0,head=a.head??0,weight=a.pelvis??0;
  return {...a,pelvis:weight*(heavy?1.08:.82),
   torso:torque+bend(torque*(heavy ? .12 : -.14)+(heavy?1.2:-1.5)),
   head:head+bend((heavy ? -.06 : .12)*head),
   leg_near_thigh:(a.leg_near_thigh??0)*(heavy?1.04:.89),
   leg_far_thigh:(a.leg_far_thigh??0)*(heavy?1.04:.89),
   leg_near_shin:(a.leg_near_shin??0)*(heavy?1.02:.91),
   leg_far_shin:(a.leg_far_shin??0)*(heavy?1.02:.91),
   beard:(a.beard??0)*(heavy ? .78 : 1.18),
   hair_near:heavy?0:bend((a.hair??0)*.38),
   hair_far:heavy?0:bend((a.hair??0)*-.27)};
 }
 if(model==="craftsman"||model==="leatherworker"){
  const careful=model==="craftsman",a=angles;
  const clamp=(x:number,n:number)=>Math.max(-n,Math.min(n,x));
  const h=a.hair??0,near=a.leg_near_thigh??0,far=a.leg_far_thigh??0;
  return {...a,torso:(a.torso??0)*(careful ? .94:1.07)+(careful?-1.1:1.1),
   head:(a.head??0)*(careful ? .88:1.06),pelvis:(a.pelvis??0)*(careful ? .92:1.08),
   hair_near:clamp(h*.34,4),hair_far:clamp(h*-.24,4),hair_back:clamp(h*.68,5),
   braid:clamp(h*(careful ? .62:.92),7),braid_tip:clamp(h*(careful ? .76:1.18),8),
   skirt_near:clamp(near*.11+h*.12,2.6),skirt_far:clamp(far*.11-h*.1,2.6),
   skirt_front:clamp((near+far)*.06+h*.14,2.1)};
 }
 if(model!=="herbalist")return angles;
 const clamp=(n:number,b:number)=>Math.max(-b,Math.min(b,n));
 const h=angles.hair??0,near=angles.leg_near_thigh??0,far=angles.leg_far_thigh??0;
 return {...angles,scarf_tail:clamp(h*.75,4.5),
  skirt_near:clamp(near*.11+h*.14,2.6),skirt_far:clamp(far*.11-h*.12,2.6),
  skirt_front:clamp((near+far)*.06+h*.15,2.1)};
}
export function duration179d(pose:Hero179dPose,model:RigModel179d){return clips179d[pose].ms*(rigGender179d(model)==="male"?1.13:.88);}
export function heldPose179d(pose:Hero179dPose){return Boolean(clips179d[pose].hold);}
export function sample179d(pose:Hero179dPose,model:RigModel179d,ms:number,reduced=false){
 const clip=clips179d[pose],duration=duration179d(pose,model);
 let t=reduced?(clip.hold?1:clip.impact??.35):clip.loop?(Math.max(0,ms)%duration)/duration:Math.min(1,Math.max(0,ms)/duration);
 if(!reduced&&clip.impact!==undefined){const mark=pose==="heavy"?450:190;const time=Math.min(duration,Math.max(0,ms));t=time<=mark?clip.impact*time/mark:clip.impact+(1-clip.impact)*(time-mark)/(duration-mark);}
 let a=clip.frames[0],c=clip.frames[clip.frames.length-1];
 for(let i=1;i<clip.frames.length;i++){if(t<=clip.frames[i].t){a=clip.frames[i-1];c=clip.frames[i];break;}}
 const raw=(t-a.t)/Math.max(.0001,c.t-a.t),mix=raw*raw*(3-2*raw);
 const angles:Record<string,number>={};
 for(const key of Object.keys(a.angles)){
  const v=a.angles[key]+(c.angles[key]-a.angles[key])*mix;
  // Female has separate stance: less torso torque, more arm articulation
  // and quicker leg recovery; no gameplay values are involved.
  angles[key]=rigGender179d(model)==="male"?v:key==="torso"?v*.82-3:key.startsWith("arm_")?v*1.07:key.startsWith("leg_")?v*.91:key==="head"?v*.8:key==="hair"||key==="braid"?v*1.45:v;
 }
 return {angles:individualMotion184(model,angles),step:(a.step+(c.step-a.step)*mix)*(rigGender179d(model)==="male"?1:1.08),support:a.support,nextSupport:c.support,supportMix:mix,done:!clip.loop&&t===1};
}

// Non-combat idle: same anatomy and forward kinematics, no combat cue,
// no step or advance. Both soles stay supported; only small joint motion.
export function sampleWardrobe179e(model:RigModel179d,ms:number,reduced:boolean){
 const t=reduced?0:Math.max(0,ms)/1000;
 const breath=Math.sin(t*Math.PI*2/(rigGender179d(model)==="male"?4.4:3.8)),weight=Math.sin(t*Math.PI*2/8);
 const f=b(0,[weight*1.3,breath*.9-weight*.8,breath*.6+weight*1.25],
  [rigGender179d(model)==="male"?-4+weight:-7+weight,-9-breath*1.3,2,weight*1.4,-weight*1.4,0],
  [4+weight,-6-breath,2,-weight*1.4,weight*1.4,0],
  0,"both",breath*1.2+weight*.6);
 return {angles:individualMotion184(model,f.angles),step:0,support:f.support,nextSupport:f.support,supportMix:0,done:false};
}

// Peaceful locomotion in the existing world coordinate plane. Screen travel
// or room path animation owns translation; the rig never moves game position.
// A complete cycle is continuous and returns to the same neutral geometry;
// light mode always paints the exact supported stance, not a combat pose.
export function sampleWorld182(model:RigModel179d,ms:number,reduced:boolean,pose:Hero179dPose){
 if(reduced||pose!=="stepForward"&&pose!=="hurt")return sampleWardrobe179e(model,ms,reduced);
 const male=rigGender179d(model)==="male";
 if(pose==="hurt"){
  const t=Math.max(0,Math.min(1,ms/duration179d("hurt",model))),s=Math.sin(Math.PI*t),jerk=s*Math.cos(t*Math.PI);
  const f=b(0,[4*jerk,-11*s,10*s],[-6+13*s,-9-19*s,3*s,4*s,-10*s,4*s],
    [3-10*s,-6-15*s,-2*s,-4*s,8*s,-3*s],0,"both",7*jerk);
  return {angles:individualMotion184(model,f.angles),step:0,support:f.support,nextSupport:f.support,supportMix:0,done:t===1};
 }
 const gaitMs=model==="guardsman"?1080:model==="fisherman"?910:model==="craftsman"?900:model==="leatherworker"?830:male?970:850;
 const t=Math.max(0,ms)/gaitMs*Math.PI*2,phase=Math.sin(t),liftNear=Math.max(0,-phase),liftFar=Math.max(0,phase),weight=Math.cos(t);
 const f=b(0,[weight*2.1,3+weight*1.5,-weight*1.4],
  [-5+9*phase,-12-4*liftNear,2-2*phase,phase*11, -liftNear*22, liftNear*10],
  [4-9*phase,-10-4*liftFar,2+2*phase,-phase*11,-liftFar*22,liftFar*10],
  0,"both",Math.sin(t-.7)*3);
 return {angles:individualMotion184(model,f.angles),step:0,support:f.support,nextSupport:f.support,supportMix:0,done:false};
}
