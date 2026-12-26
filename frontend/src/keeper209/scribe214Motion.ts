import {bones179d,worldPoint179d,type Rig179d,type Point179d,type Angles179d} from '../combat061/hero179dModel';
import type {Clip,KeeperRig} from './motion';
export type ScribeClip=Clip|'write'|'phase';
type F={t:number;a:Angles179d};type C={ms:number;loop?:boolean;impact?:number;frames:F[]};
const f=(t:number,a:Angles179d={}):F=>({t,a});
// Additive joint angles, each track drives its own actual source-pixel segment.
// Feather and FRONT grip share the same transformed hand; the ledger and its FRONT grip similarly share the far wrist.
export const scribeClips:Record<ScribeClip,C>={
 idle:{ms:3600,loop:true,frames:[f(0),f(.46,{torso:1.9,head:-2.6,neck:1,upper_R:-2,fore_R:4,hand_R:-2,upper_L:2,fore_L:-2,thigh_R:-1,shin_R:1,foot_R:0}),f(1)]},
 body:{ms:1450,frames:[f(0),f(.33,{pelvis:-4,torso:8,head:-7,upper_R:-14,fore_R:-18,upper_L:4,fore_L:-12,thigh_R:-13,shin_R:18,foot_R:-5,thigh_L:6,shin_L:-8,foot_L:2}),f(.67,{pelvis:3,torso:5,head:-4,upper_R:8,fore_R:-11,thigh_R:6,shin_R:-8,foot_R:2,thigh_L:-9,shin_L:15,foot_L:-6}),f(1)]},
 head:{ms:1250,frames:[f(0),f(.35,{neck:3,head:11,torso:2}),f(.7,{neck:-3,head:-7,torso:-1}),f(1)]},
 windup:{ms:650,frames:[f(0),f(.5,{torso:-8,head:5,upper_R:18,fore_R:28,hand_R:-12,upper_L:4,fore_L:-7}),f(1,{torso:-8,head:7,upper_R:31,fore_R:42,hand_R:-19,thigh_R:5,shin_R:-5,thigh_L:-4,shin_L:4})]},
 strike:{ms:1180,impact:.55,frames:[f(0),f(.22,{torso:-8,head:6,upper_R:31,fore_R:42,hand_R:-19,upper_L:7,fore_L:-5,thigh_R:5,shin_R:-5,thigh_L:-4,shin_L:4}),f(.55,{pelvis:9,torso:10,head:-13,upper_R:-56,fore_R:-35,hand_R:9,upper_L:8,fore_L:-17,thigh_R:-18,shin_R:27,foot_R:-9,thigh_L:10,shin_L:-13,foot_L:3}),f(.72,{pelvis:5,torso:7,head:-7,upper_R:-40,fore_R:-19,hand_R:3,upper_L:5,fore_L:-11,thigh_R:-10,shin_R:15,foot_R:-5,thigh_L:6,shin_L:-8,foot_L:2}),f(1)]},
 guard:{ms:1050,frames:[f(0),f(.28,{pelvis:-3,torso:-9,head:12,upper_R:-12,fore_R:-37,hand_R:14,upper_L:26,fore_L:16,hand_L:-9,thigh_R:5,shin_R:-4,thigh_L:-4,shin_L:6}),f(.75,{pelvis:-3,torso:-7,head:10,upper_R:-10,fore_R:-32,hand_R:11,upper_L:23,fore_L:14,hand_L:-8,thigh_R:5,shin_R:-4,thigh_L:-4,shin_L:6}),f(1)]},
 hurt:{ms:780,frames:[f(0),f(.23,{pelvis:-4,torso:-16,head:17,upper_R:21,fore_R:13,hand_R:-5,upper_L:-10,fore_L:-14,thigh_R:5,shin_R:-4,thigh_L:-7,shin_L:12,foot_L:-5}),f(.55,{pelvis:2,torso:9,head:-8,upper_R:-12,fore_R:-13,upper_L:8,fore_L:4,thigh_R:-6,shin_R:8,foot_R:-2}),f(1)]},
 write:{ms:1650,frames:[f(0),f(.25,{torso:4,head:12,neck:-2,upper_L:4,fore_L:-12,hand_L:-6,upper_R:-32,fore_R:-24,hand_R:-5}),f(.42,{torso:5,head:13,upper_L:5,fore_L:-13,hand_L:-6,upper_R:-44,fore_R:-17,hand_R:-5}),f(.59,{torso:5,head:10,upper_L:5,fore_L:-13,hand_L:-6,upper_R:-41,fore_R:-22,hand_R:4}),f(.75,{torso:4,head:14,upper_L:4,fore_L:-12,hand_L:-6,upper_R:-45,fore_R:-15,hand_R:-6}),f(1)]},
 phase:{ms:1250,frames:[f(0),f(.3,{pelvis:-4,torso:-13,head:15,neck:3,upper_R:10,fore_R:27,upper_L:18,fore_L:-21,hand_L:7}),f(.65,{pelvis:4,torso:8,head:-9,neck:-2,upper_R:-22,fore_R:-31,upper_L:6,fore_L:-15}),f(1)]},
 defeat:{ms:1660,frames:[f(0),f(.21,{pelvis:7,torso:-13,head:13,upper_R:24,fore_R:10,upper_L:11,fore_L:-6,thigh_R:-17,shin_R:28,foot_R:-11,thigh_L:15,shin_L:-25,foot_L:10}),f(.56,{pelvis:34,torso:12,head:17,upper_R:-31,fore_R:-22,hand_R:11,upper_L:13,fore_L:-23,thigh_R:-26,shin_R:49,foot_R:-13,thigh_L:13,shin_L:-23,foot_L:10}),f(1,{pelvis:90,torso:1,head:10,upper_R:-13,fore_R:-5,hand_R:2,upper_L:57,fore_L:-11,hand_L:-13,thigh_R:-6,shin_R:-35,foot_R:-17,thigh_L:-3,shin_L:6,foot_L:5})]}
};
export const scribeNames=Object.keys(scribeClips) as ScribeClip[];
const smooth=(t:number)=>t*t*(3-2*t);
// The alternate writing prop retains the left wrist bone. Right hand and quill
// are posed against measured page targets, not a translated floating weapon.
const openWrite218:C={ms:1650,frames:[f(0),f(.25,{torso:4,head:12,neck:-2,upper_L:-13.4,fore_L:-23.3,hand_L:-15.1,upper_R:-18.6,fore_R:-38.4,hand_R:6}),f(.42,{torso:4,head:13,upper_L:-11.3,fore_L:-21.6,hand_L:-15.6,upper_R:-19.6,fore_R:-42,hand_R:5.9}),f(.59,{torso:4,head:10,upper_L:-10.6,fore_L:-19.9,hand_L:-15.7,upper_R:-19.3,fore_R:-46.4,hand_R:5.1}),f(.75,{torso:4,head:14,upper_L:-13.4,fore_L:-23.3,hand_L:-15.1,upper_R:-18.6,fore_R:-38.4,hand_R:6}),f(1)]};
export function scribePose(rig:KeeperRig,clip:ScribeClip,elapsed:number,phase=1,openLedger=false){
 const c=clip==='write'&&openLedger?openWrite218:scribeClips[clip],t=c.loop?(elapsed%c.ms)/c.ms:Math.min(1,elapsed/c.ms);let i=1;while(i<c.frames.length-1&&t>c.frames[i].t)i++;
 const a=c.frames[i-1],b=c.frames[i],k=(t-a.t)/(b.t-a.t),q=smooth(k);const angles:Record<string,number>={};
 for(const id of new Set([...Object.keys(a.a),...Object.keys(b.a)]))angles[id]=(a.a[id]??0)+((b.a[id]??0)-(a.a[id]??0))*q;
 const movement=(b.a.torso??0)-(a.a.torso??0),lag=Math.sin(Math.PI*k)*(1-k)*movement;
 // Secondary garment and pendant inertia is local, never world-scale stretching.
 angles.sleeve_R=lag*.45;angles.sleeve_L=-lag*.35;angles.paper_R=lag*.26;angles.paper_L=-lag*.22;angles.pouch_R=lag*.16;angles.pouch_mid=-lag*.18;angles.roll_L=lag*.11;angles.robe_R=lag*.20;angles.robe_L=-lag*.20;angles.mantle_R=lag*.19; angles.mantle_L=-lag*.16;angles.crown=-lag*.10;
 if(phase===2&&clip==='idle'){angles.head=(angles.head??0)+2;angles.fore_L=(angles.fore_L??0)+3;}if(phase>=3&&clip==='idle'){angles.torso=(angles.torso??0)+3;angles.head=(angles.head??0)-5;angles.fore_R=(angles.fore_R??0)-6;}
 const r=rig as unknown as Rig179d,bones=bones179d(r,angles);
 const feet=Object.entries(rig.soles).map(([id,p])=>worldPoint179d(r,bones,id,p));let maxY=Math.max(...feet.map(p=>p[1]));
 if(clip==='defeat'&&t>.3){for(const p of rig.parts)for(const pt of p.supportHull??[]){maxY=Math.max(maxY,worldPoint179d(r,bones,p.id,pt)[1]);}}
 const approach=clip==='strike'?(t<.22?0:t<.55?smooth((t-.22)/.33):t>.76?(1-smooth((t-.76)/.24)):1):0;
 return {bones,dy:rig.ground[1]-maxY,done:!c.loop&&t>=1,t,approach};
}
export function scribePoint(rig:KeeperRig,p:ReturnType<typeof scribePose>,id:string,pt:Point179d):Point179d{const q=worldPoint179d(rig as unknown as Rig179d,p.bones,id,pt);return [q[0],q[1]+p.dy]}
