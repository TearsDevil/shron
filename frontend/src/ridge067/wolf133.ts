export const wolfCanvas133={width:540,height:340,groundX:300,groundY:260} as const;
export const wolfClips133=["idle","approach","ready","roar","incoming","heavy","hurt","fall"] as const;
export type WolfClip133=typeof wolfClips133[number];
export type WolfFrame133=[number,number,number,number,number,number,number,number];
type Clip={duration:number;impact:number|null;frames:WolfFrame133[]};
export type RidgeLiveProfile134="slope_wolf"|"boundary_guard";
export type RidgeAtlas134<P extends RidgeLiveProfile134=RidgeLiveProfile134>={version:1;profile:P;complete:true;sourceCount:20;pages:{src:string}[];clips:Record<WolfClip133,Clip>};
export type WolfAtlas133=RidgeAtlas134<"slope_wolf">;
export type WolfCue133={revision:number;at:number;clips:WolfClip133[];startAfter?:boolean};
type State={player:{hp:number};enemy:{id?:string;hp:number;intent:{id?:string}}};

const finite=(v:unknown):v is number=>typeof v==="number"&&Number.isFinite(v);
export function acceptRidgeAtlas134<P extends RidgeLiveProfile134>(input:unknown,profile:P):input is RidgeAtlas134<P>{
 if(!input||typeof input!=="object")return false;
 const a=input as RidgeAtlas134;
 return a.version===1&&a.profile===profile&&a.complete===true&&a.sourceCount===20&&
  Array.isArray(a.pages)&&a.pages.length>=1&&a.pages.length<=6&&
  a.pages.every((p,i)=>p?.src==="foe-"+i+".webp")&&!!a.clips&&
  wolfClips133.every(key=>{
   const clip=a.clips[key];
   return !!clip&&finite(clip.duration)&&clip.duration>0&&clip.duration<=4&&
    (clip.impact===null||(finite(clip.impact)&&clip.impact>=0&&clip.impact<=clip.duration))&&
    Array.isArray(clip.frames)&&clip.frames.length>=3&&clip.frames.length<=160&&clip.frames.every((r,i)=>
     Array.isArray(r)&&r.length===8&&r.every(finite)&&r[0]>=0&&r[0]<=clip.duration+.0001&&
     (i===0?r[0]===0:r[0]>clip.frames[i-1][0])&&
     r.slice(1,6).every(Number.isInteger)&&r[1]>=0&&r[1]<a.pages.length&&
     r[2]>=0&&r[3]>=0&&r[4]>0&&r[5]>0&&
     r[6]>=-wolfCanvas133.groundX&&r[7]>=-wolfCanvas133.groundY&&
     r[6]+r[4]<=wolfCanvas133.width-wolfCanvas133.groundX&&
     r[7]+r[5]<=wolfCanvas133.height-wolfCanvas133.groundY);
  });
}

export function acceptWolf133(input:unknown):input is WolfAtlas133{
 return acceptRidgeAtlas134(input,"slope_wolf");
}

// Dry Ridge has no turn-event array. A fresh server-applied turn resolves the
// *previous* authoritative intent (including a pounce blocked or dodged for 0).
// The next telegraph is only a stance; it can never trigger an attack.
export function wolfCue133(previous:State|undefined,next:State|undefined,revision:number,confirmed:boolean,at:number,
 terminal?:"victory"|"defeat"|"retreat", action?:string):WolfCue133|undefined{
 if(!confirmed||terminal==="retreat"||action==="retreat")return;
 if(!previous&&next?.enemy.id==="slope_wolf")return {revision,at,clips:["approach","roar"]};
 if(previous?.enemy.id!=="slope_wolf"||(next&&next.enemy.id!=="slope_wolf"))return;
 const clips:WolfClip133[]=[];
 if(next&&next.enemy.hp<previous.enemy.hp&&next.enemy.hp>0)clips.push("hurt");
 if(previous.enemy.intent.id==="pounce")clips.push("heavy");
 if(previous.enemy.intent.id==="circle")clips.push((next&&next.player.hp<previous.player.hp)||action==="guard"||action==="cover"?"incoming":"approach");
 if(terminal==="victory"||next?.enemy.hp===0)clips.push("fall");
 return clips.length?{revision,at,clips}:undefined;
}

export const wolfSpeed133=1.1;
export const wolfVictoryHold133=1850;
export function ridgeAtlasPose134(atlas:RidgeAtlas134,cue:WolfCue133|undefined,age:number,ready:boolean,fallen=false):[WolfClip133,number]{
 let t=Math.max(0,age)*wolfSpeed133/1000;
 for(const clip of cue?.clips??[]){
  const d=atlas.clips[clip].duration;
  // A reacting wolf may still counter. Show the start of the flinch rather
  // than delaying the confirmed counter until the entire recovery plays.
  const span=clip==="hurt" && (cue?.clips.length??0)>1 ? Math.min(d,.3):d;
  if(t<span)return [clip,t];
  t-=span;
 }
 if(fallen)return ["fall",atlas.clips.fall.duration];
 const pose=ready?"ready":"idle";
 return [pose,t%atlas.clips[pose].duration];
}

export function wolfPose133(atlas:WolfAtlas133,cue:WolfCue133|undefined,age:number,intent?:string,fallen=false){
 return ridgeAtlasPose134(atlas,cue,age,intent==="pounce",fallen);
}
