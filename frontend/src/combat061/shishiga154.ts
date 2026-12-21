/** Visual interpretation only. The cart server reports a scratch, not a second move list. */
export const shishigaClips154=["idle","appear","incoming","heavy","hurt","leave","fall"] as const;
export type ShishigaClip154=typeof shishigaClips154[number];
export type ShishigaOutcome154="victory"|"retreat"|"escape";
type Cue={action:string;events:readonly {type:string;target:string;amount?:number}[]};
type Timing={duration:number;impact:number|null};
const rate=2.65;
const ms=(seconds:number)=>seconds*1000/rate;
const hitTime=ms(.5);
const scratchStart=hitTime+165;

export function shishigaBeat154(cue:Cue|undefined,elapsed:number,arrived:number,
 outcome:ShishigaOutcome154|undefined,timing:(clip:ShishigaClip154)=>Timing|undefined){
 const time=(clip:ShishigaClip154)=>ms(timing(clip)?.duration??0);
 const hit=cue?.events.some(e=>e.type==="damage"&&e.target==="enemy"&&(e.amount??0)>0);
 const scratch=cue?.events.some(e=>e.type==="damage"&&e.target==="player"&&(e.amount??0)>0);
 const replyAt=scratch?scratchStart+ms(timing("incoming")?.impact??.73):undefined;
 const pose=(clip:ShishigaClip154,age:number,visible=true)=>({clip,age,visible,replyAt});
 if(!cue)return outcome?pose("idle",0,false):
  arrived<time("appear")?pose("appear",arrived):pose("idle",arrived-time("appear"));
 if(outcome==="victory"&&hit&&elapsed>=hitTime)return pose("fall",elapsed-hitTime);
 if(outcome==="retreat")return pose("leave",elapsed,elapsed<time("leave"));
 if(scratch&&elapsed>=scratchStart&&elapsed<scratchStart+time("incoming"))
  return pose("incoming",elapsed-scratchStart);
 if(outcome==="escape"&&(!scratch||elapsed>=scratchStart+time("incoming")))
  return pose("leave",elapsed-scratchStart-time("incoming"),elapsed<scratchStart+time("incoming")+time("leave"));
 if(hit&&elapsed>=hitTime&&elapsed<hitTime+time("hurt"))return pose("hurt",elapsed-hitTime);
 return pose("idle",Math.max(0,elapsed));
}
