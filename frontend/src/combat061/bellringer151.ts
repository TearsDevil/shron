import {gateRate140,phase140,type GatePhase140,type GateClipMeta140} from "./gatekeeper140.ts";

type Base="idle"|"ready"|"incoming"|"heavy"|"guard";
export type BellClip151=Base|`${Base}${2|3}`|"transition2"|"transition3"|"hurt"|"stun"|"fall";
export type BellTurn151={
 intent:string;phaseBefore:GatePhase140;phaseAfter:GatePhase140;reply:boolean;opening:boolean;
 hit:number;damage:number;healed:number;weaponWear:number;
};
export const bellClips151:readonly BellClip151[]=[
 "idle","ready","incoming","heavy","guard","idle2","ready2","incoming2","heavy2","guard2",
 "idle3","ready3","incoming3","heavy3","guard3","transition2","transition3","hurt","stun","fall",
];
const phaseClip=(base:Base,phase:GatePhase140):BellClip151=>phase===1?base:`${base}${phase}`;
const isHeavy=(intent?:string)=>intent==="bell"||intent==="rampage";
type Terminal="victory"|"defeat"|undefined;

// Visual-only schedule. "rest" and "opening" are not fabricated attacks.
export function bellBeat151(cue:{action:string;bell:BellTurn151}|undefined,ms:number,terminal:Terminal,
 phase:GatePhase140,intent:string|undefined,meta:(clip:BellClip151)=>GateClipMeta140|undefined){
 const age=Math.max(0,ms),turn=cue?.bell,before=phase140(turn?.phaseBefore);
 const attack=cue?.action==="attack"||cue?.action==="heavy";
 const strike=attack?(cue?.action==="heavy"?1.19:.5)*1000/gateRate140:0;
 const replyAt=attack?strike+165:0;
 const swing=phaseClip(isHeavy(turn?.intent)?"heavy":"incoming",before);
 const full=(clip:BellClip151)=>(meta(clip)?.duration??.55)*1000/gateRate140;
 const contact=replyAt+(meta(swing)?.impact??.65)*1000/gateRate140;
 const replyHit=turn?.reply?contact:Infinity;
 const shockAge=turn?.reply&&isHeavy(turn.intent)?age-contact:Infinity;
 const beat=(clip:BellClip151,start:number)=>({clip,age:age-start,replyHit,shockAge});
 const deathAt=turn?.reply?replyAt+full(swing):strike;
 if(terminal==="victory"&&age>=deathAt)return beat("fall",deathAt);
 if(turn?.reply&&age>=replyAt&&age<replyAt+full(swing))return beat(swing,replyAt);
 const transition=turn&&turn.phaseAfter!==before&&(turn.phaseAfter===2||turn.phaseAfter===3)?`transition${turn.phaseAfter}` as const:undefined;
 const react=turn?.opening?"stun":turn?.hit?"hurt":null;
 const reactionAt=turn?.reply?replyAt+full(swing):strike;
 const reactionBeforeReply=turn?.reply&&turn.hit>0&&age>=strike&&age<replyAt;
 if(reactionBeforeReply)return beat("hurt",strike);
 if(react&&!turn?.reply&&age>=reactionAt&&age<reactionAt+full(react))return beat(react,reactionAt);
 const transitionAt=reactionAt+(react&&!turn?.reply?full(react):0);
 if(transition&&age>=transitionAt&&age<transitionAt+full(transition))return beat(transition,transitionAt);
 if(!terminal&&isHeavy(intent))return beat(phaseClip("ready",phase),0);
 if(!terminal&&intent==="listen")return beat(phaseClip("guard",phase),0);
 return beat(phaseClip("idle",phase),0);
}
