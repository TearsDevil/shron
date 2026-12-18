import type {Battle,Pose,TurnEvent} from "./api";
// Each plate is authored against a canvas whose coordinates refer to the exact source art.
export type RigLayer={url:string;code?:string;x:number;y:number;scale:number;angle:number};
export type RigPose={x:number;angle:number;weapon:number;shield:number};
export const rigPoses={
 idle:{x:0,angle:0,weapon:0,shield:0},
 windup:{x:-.025,angle:-.05,weapon:-.43,shield:.10},
 strike:{x:.085,angle:.08,weapon:.46,shield:-.08},
 guard:{x:0,angle:-.055,weapon:-.16,shield:-.23},
 dodge:{x:-.065,angle:-.08,weapon:-.1,shield:.01},
 consume:{x:0,angle:.04,weapon:-.28,shield:.13},
 hurt:{x:-.035,angle:-.09,weapon:-.16,shield:.09},
 heal:{x:0,angle:.015,weapon:0,shield:.04},
 defeated:{x:-.04,angle:-.46,weapon:-.12,shield:.09},
} as const satisfies Record<string,RigPose>;

export function currentTurnEvents(battle:Battle|undefined):TurnEvent[]{
 const seen=new Set<string>();
 const current=battle?.revision;
 return (battle?.turnEvents??[]).filter(event=>{
   if(event.revision!==current||seen.has(event.id))return false;
   seen.add(event.id);return true;
 });
}
export function currentEnemyPose(pose:Pose,active:boolean,confirmed:boolean):Pose{
 return active&&!confirmed&&["attack","hurt"].includes(pose)?"idle":pose;
}
