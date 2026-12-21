import type {TurnEvent} from "./api";

export type GatePhase140=1|2|3;
type GateBase="idle"|"ready"|"incoming"|"heavy"|"guard";
export type GateClip140=GateBase|`${GateBase}${2|3}`|"hurt"|"fall";
export type GateClipMeta140={duration:number;impact:number|null};
type GateTurn={action:string;events:readonly TurnEvent[];intent?:string;gatePhase?:GatePhase140};
type Terminal="victory"|"defeat"|undefined;

// Visual timing only. Built from the consumed intent, not the next telegraph.
export const gateRate140=2.65;
export const phase140=(n?:number):GatePhase140=>n===2||n===3?n:1;
const phaseClip=(base:GateBase,phase:GatePhase140):GateClip140=>phase===1?base:`${base}${phase}`;
export const gateClips140: readonly GateClip140[]=[
 "idle","ready","incoming","heavy","guard","idle2","ready2","incoming2","heavy2","guard2",
 "idle3","ready3","incoming3","heavy3","guard3","hurt","fall"
];

export function gateBeat140(
 cue:GateTurn|undefined,ms:number,terminal:Terminal,phase:GatePhase140,intent:string|undefined,
 meta:(clip:GateClip140)=>GateClipMeta140|undefined
){
 const age=Math.max(0,ms), prev=cue?.gatePhase??phase;
 const has=(type:TurnEvent["type"],target:TurnEvent["target"],source?:string)=>cue?.events.some(e=>
   e.type===type&&e.target===target&&(!source||e.source===source)&&((e.amount??0)>0||type==="block"||type==="dodge"));
 const hit=has("damage","enemy"), guard=has("block","enemy","brace")||cue?.intent==="brace"&&prev!==3&&(cue.action==="attack"||cue.action==="heavy");
 const taken=has("damage","player","enemy")||has("damage","player","recoil");
 const replied=taken||has("dodge","player","enemy")||has("block","player","guard");
 const attacking=cue?.action==="attack"||cue?.action==="heavy";
 const strike=attacking?(cue?.action==="heavy"?1.19:.5)*1000/gateRate140:0;
 const replyAt=attacking?strike+165:0;
 const replyClip=phaseClip(cue?.intent==="heavy"?"heavy":"incoming",prev);
 const exchange=meta(replyClip);
 const replyHit=replyAt+(exchange?.impact??(cue?.intent==="heavy"?1.04:.73))*1000/gateRate140;
 const duration=(clip:GateClip140)=>1000*(meta(clip)?.duration??.55)/gateRate140;
 const beat=(clip:GateClip140,start:number)=>({clip,age:age-start,replyHit:replied?replyHit:Infinity,flash:hit?age-strike:Infinity});
 if(terminal==="victory"&&age>=strike)return beat("fall",strike);
 if(replied&&age>=replyAt&&age<=replyAt+duration(replyClip))return beat(replyClip,replyAt);
 if(cue&&(guard||hit)){
  const impact=guard?phaseClip("guard",prev):"hurt";
  if(age>=strike&&age<(replied?replyAt:strike+duration(impact)))return beat(impact,strike);
 }
 // A reload initializes from the current phase and next intent only. It
 // never uses the persisted turn-event list as an animation command.
 if(!terminal&&intent==="heavy")return beat(phaseClip("ready",phase),0);
 if(!terminal&&intent==="brace"&&phase===3)return beat("guard3",0);
 return beat(phaseClip("idle",phase),0);
}
