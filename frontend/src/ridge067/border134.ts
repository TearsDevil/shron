import {wolfCue133,type RidgeLiveProfile134,type WolfCue133,type WolfClip133} from "./wolf133.ts";

type RidgeBattleActor={player:{hp:number};enemy:{id?:string;hp:number;intent:{id?:string}}};
type Ending="victory"|"defeat"|"retreat";
export const borderVictoryHold134=2000;
export function isRidgeLive134(id?:string):id is RidgeLiveProfile134{
 return id==="slope_wolf"||id==="boundary_guard";
}
export function borderCue134(previous:RidgeBattleActor|undefined,next:RidgeBattleActor|undefined,revision:number,
 confirmed:boolean,at:number,terminal?:Ending,action?:string):WolfCue133|undefined{
 if(!confirmed||terminal==="retreat"||action==="retreat")return;
 if(!previous&&next?.enemy.id==="boundary_guard")return {revision,at,clips:["approach","roar"]};
 if(previous?.enemy.id!=="boundary_guard"||(next&&next.enemy.id!=="boundary_guard"))return;
 const clips:WolfClip133[]=[];
 if(next&&next.enemy.hp<previous.enemy.hp&&next.enemy.hp>0)clips.push("hurt");
 // These are visual presentations of the two authoritative outcomes. A
 // successful flank avoids the brace impact; a new telegraph just crouches.
 if(previous.enemy.intent.id==="thrust")clips.push("incoming");
 if(previous.enemy.intent.id==="brace"&&action!=="flank"&&next&&next.player.hp<previous.player.hp)clips.push("heavy");
 if(terminal==="victory"||next?.enemy.hp===0)clips.push("fall");
 return clips.length?{revision,at,clips}:undefined;
}
export function ridgeCue134(previous:RidgeBattleActor|undefined,next:RidgeBattleActor|undefined,revision:number,
 confirmed:boolean,at:number,terminal?:Ending,action?:string){
 return (previous?.enemy.id??next?.enemy.id)==="boundary_guard"
  ?borderCue134(previous,next,revision,confirmed,at,terminal,action)
  :wolfCue133(previous,next,revision,confirmed,at,terminal,action);
}
