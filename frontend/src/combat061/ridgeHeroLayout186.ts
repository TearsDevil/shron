import type {Hero179dTarget} from "./hero179dContact.ts";
import type {WolfCue133} from "../ridge067/wolf133.ts";
import type {Hero179dCue,Hero179dPose} from "./hero179dMotion.ts";

export type RidgeFoe186 = "boundary_guard"|"slope_wolf"|"bell_raven"|"frost_wanderer"|"lost_watchman";
export const ridgeFoes186 = {
 boundary_guard:{kind:"foe",still:[.46,.57],live:[290/540,153/340],bare:[.46,.36],bareLive:[290/540,95/340]},
 slope_wolf:{kind:"wolf",still:[.40,.43],live:[250/540,145/340],bare:[.40,.36],bareLive:[257/540,122/340]},
 bell_raven:{kind:"raven",still:[.60,.71],bare:[.60,.71]},
 frost_wanderer:{kind:"foe",still:[.5,.56],bare:[.5,.30]},
 lost_watchman:{kind:"foe",still:[.49,.59],bare:[.49,.34]},
} as const;
export const validRidgeFoe186=(id?:string):id is RidgeFoe186=>!!id&&Object.hasOwn(ridgeFoes186,id);
type Box={x:number;y:number;width:number;height:number};
export function ridgeHeroLayout186(w:number,h:number,foe:RidgeFoe186,box:Box,live=false){
 const p=ridgeFoes186[foe],sample=live&&"live" in p?p.live:p.still;
 const tx=box.x+box.width*sample[0],ty=box.y+box.height*sample[1];
 const bs=live&&"bareLive" in p?p.bareLive:p.bare,bx=box.x+box.width*bs[0],by=box.y+box.height*bs[1];
 // Preserve the original 126 foot plane and flank, but reserve a bounded
 // forward corridor so hands and props reach the actual opponent art.
 const left=w*.29,ground=h*(p.kind==="wolf"?(h>=660?.69:.62):(h>=660?.66:.58)),height=Math.min(w*.44,h*.28);
 const target:Hero179dTarget={x:tx,y:ty,maxAdvance:Math.max(0,Math.min(w*.34,tx-left-height*.08)),
  bare:{x:bx,y:by,maxAdvance:Math.max(0,Math.min(w*.38,bx-left-height*.04))}};
 return {left,ground,height,target};
}
type Actor={player:{hp:number;maxHp:number};enemy:{hp:number;id?:string;intent:{id?:string}}};
export function confirmedRidgeCue186(old:Actor|undefined,next:Actor|undefined,revision:number,confirmed:boolean,
 action:string,shield:boolean,at:number,terminal?:"victory"|"defeat"|"retreat",dead=false):Hero179dCue|undefined{
 if(!confirmed||!old||terminal==="retreat"||action==="retreat"||(!next&&!terminal))return;
 const pose:Hero179dPose=action==="attack"?"attack":action==="heavy"?"heavy":action==="guard"||action==="cover"?(shield?"shieldGuard":"guard"):
  action==="dodge"||action==="flank"?"dodge":action==="lure"?"stepBack":["tonic","field_wrap","use"].includes(action)?"consume":"weight";
 const hit=terminal==="victory"||!!next&&next.enemy.hp<old.enemy.hp;
 const damaged=!!next&&next.player.hp<old.player.hp;
 const reaction=terminal==="victory"?"victory":terminal==="defeat"?(dead?"death":"defeat"):damaged?(next!.player.hp*3<=next!.player.maxHp?"severeWound":"hurt"):undefined;
 // Match existing ridge atlas impact markers; no command delay or native
 // attack cadence is changed. Non-live enemies keep the prior 240ms cue.
 const guard=old.enemy.id==="boundary_guard",wolf=old.enemy.id==="slope_wolf";
 const intent=old.enemy.intent.id;
 const contact=guard?(intent==="brace"?560:340):wolf?(intent==="pounce"?470:300):240;
 const reply=(guard||wolf?contact/1.1:contact)+(hit&&(guard||wolf)?(action==="heavy"?450:190)+300/1.1:0);
 const delayMs=terminal==="victory"?(action==="heavy"?630:430):Math.max(hit?(action==="heavy"?460:200):0,reply);
 return {pose,revision,at,hit,...(reaction?{reaction:{pose:reaction as Hero179dPose,delayMs}}:{})};
}

/** Start the accepted foe's hurt/reply clip after the confirmed armed hit.
 * Server clock and result are untouched. Old renderers keep their original cue. */
export function synchronizeRidgeFoe186(cue:WolfCue133|undefined,action:string,old:Actor|undefined,next:Actor|undefined,enabled:boolean){
 if(!cue||!enabled||!old||!next||next.enemy.hp<=0||next.enemy.hp>=old.enemy.hp||!(action==="attack"||action==="heavy"))return cue;
 return {...cue,at:cue.at+(action==="heavy"?450:190),startAfter:true};
}
