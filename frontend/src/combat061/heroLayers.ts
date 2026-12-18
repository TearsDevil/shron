import type {Battle,Pose,TurnEvent} from "./api";
// Each plate is authored against a canvas whose coordinates refer to the exact source art.
export type RigLayer={url:string;code?:string;x:number;y:number;scale:number;angle:number};
export type RigPose={x:number;angle:number;weapon:number;shield:number};
export const rigLayerOrder=["body","clothing","armor","weapon","shield","forearm","effects"] as const;
export type RigLayerSlot=(typeof rigLayerOrder)[number];
export const neutralRig={width:160,height:240,facing:"right",ground:[78,228],
 anchors:{body:[78,228],clothing:[78,228],armor:[78,228],weapon:[125,151],
  shield:[97,133],forearm:[125,151],effects:[104,112]}} as const;
export type ModularHeroPack={
 model:"male"|"female"|"neutral"; facing:"right"; ground:[number,number];
 /** Canonical asset equipped in this layer. No aliases, mirrored parts or unavailable poses. */
 poses:Partial<Record<keyof typeof rigPoses,Partial<Record<RigLayerSlot,RigLayer>>>>;
};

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
