import {cartArena230} from "./cartArena230.ts";
import type {Hero179dTarget} from "./hero179dContact.ts";
import type {Hero179dCue,Hero179dPose} from "./hero179dMotion.ts";
import type {LivingCue} from "./living117";
import type {EnemyArtId} from "./api";

export type StageEnemy186=EnemyArtId|"shishiga";
type StaticFrame={ground:[number,number];bounds:[number,number,number,number];size:number;axis?:number};
export const liveContact186:Record<StageEnemy186,readonly [number,number]>={
 bog_wraith:[590,435],mavka:[584,435],pilot_leech:[605,435],pilot_marsh_hunter:[581,426],
 gatekeeper:[593,438],deaf_bellringer:[596,429],shishiga:[590,438],
};
export function stageStaticBox186(w:number,h:number,frame:StaticFrame){
 const axis=frame.axis??512,scale=Math.min(w*.68/axis,h*.61/axis)*frame.size;
 const x=Math.max(5+(frame.ground[0]-frame.bounds[0])*scale,Math.min(w-5-(frame.bounds[2]-frame.ground[0])*scale,w*.68));
 const y=h*(h>=660?.66:.59);
 return {x:x-frame.ground[0]*scale,y:y-frame.ground[1]*scale,width:axis*scale,height:axis*scale,scale};
}
/** The opponent remains on its original Pixi coordinate plane. The shared
 * rig is grounded on the corresponding hero plane and solves contact once,
 * against the accepted enemy art, never the command or combat clock. */
export function stageHeroLayout186(w:number,h:number,enemy:StageEnemy186,live:boolean,frame?:StaticFrame,cart=false){
 if(enemy==="shishiga"&&cart){
  const a=cartArena230(w,h),{hero,foe,height,k,ox,oy}=a;
  const x=live?ox+590*k:foe.x-height*.05,y=live?oy+438*k:foe.y-height*.65;
  const bareX=live?ox+633*k:x;
  const target:Hero179dTarget={x,y,maxAdvance:Math.max(0,x-hero.x-height*.05),
   bare:{x:bareX,y:hero.y-height*.60,maxAdvance:Math.max(0,bareX-hero.x-height*.02)}};
  return {left:hero.x,ground:hero.y,height,target};
 }
 const k=Math.min(w/506,h/795,1.05),ox=w*.5-527*k,oy=h*(h>=660?.685:.625)-585*k;
 const height=Math.min(w*.44,h*.46,260*k),ground=h*(h>=660?.66:.59);
 let x:number,y:number;
 if(live){const p=liveContact186[enemy];x=ox+p[0]*k;y=oy+p[1]*k;}
 else if(frame){
  const box=stageStaticBox186(w,h,frame),b=frame.bounds;
  x=box.x+(b[0]+(b[2]-b[0])*.53)*box.scale;
  y=box.y+Math.max(b[1]+(b[3]-b[1])*.32,Math.min(b[1]+(b[3]-b[1])*.79,(ground-height*.60-box.y)/box.scale))*box.scale;
 }else{x=w*.66;y=ground-height*.61;}
 const left=Math.max(w*.285,Math.min(w*.38,x-height*.95));
 // Use an anatomically reachable near surface for a fist rather than
 // pushing the whole actor through the opponent's torso.
 const bareX=enemy==="shishiga"&&live?ox+633*k:x;
 const target:Hero179dTarget={x,y,maxAdvance:Math.max(0,Math.min(w*.38,x-left-height*.05)),
  bare:{x:bareX,y:ground-height*.60,maxAdvance:Math.max(0,Math.min(w*.45,bareX-left-height*.02))}};
 return {left,ground,height,target};
}
export function stageCue186(cue:LivingCue|undefined,revision:number,at:number,shield:boolean,terminal?:"victory"|"defeat",dead=false,enemy?:StageEnemy186):Hero179dCue|undefined{
 if(!cue)return terminal?{pose:terminal==="defeat"&&dead?"death":terminal,revision}:undefined;
 const ev=cue.events;
 const strike=cue.action==="heavy"?450:190;
 const hit=(cue.bell?.hit??0)>0||ev.some(e=>e.type==="damage"&&e.target==="enemy"&&(e.amount??0)>0);
 const damage=(cue.bell?.damage??0)>0||ev.some(e=>e.type==="damage"&&e.target==="player"&&(e.amount??0)>0);
 const action=cue.action;
 const pose:Hero179dPose=action==="heavy"?"heavy":action==="attack"?"attack":action==="guard"?(shield?"shieldGuard":"guard"):action==="dodge"||action==="flank"?"dodge":action==="retreat"?"stepBack":["tonic","use","field_wrap"].includes(action)?"consume":"weight";
 const attacking=pose==="heavy"||pose==="attack";
 const heavy=cue.intent==="heavy"||cue.bell?.intent==="bell"||cue.bell?.intent==="rampage";
 const phase=Math.min(3,Math.max(1,cue.bell?.phaseBefore??cue.gatePhase??1))-1;
 // Actual authored impact markers from the existing foe manifests. Native
 // commands still resolve instantly, independent from this visual timeline.
 const impact=enemy==="gatekeeper"?(heavy?[.51,.60,.46]:[.34,.38,.30])[phase]:
  enemy==="deaf_bellringer"?(heavy?[.64,.67,.69]:[.39,.43,.37])[phase]:
  enemy==="shishiga"?.43:heavy?1.04:.73;
 const reply=(attacking?strike+165:0)+impact*1000/2.65;
 const reaction=terminal==="victory"?"victory":terminal==="defeat"?(dead?"death":"defeat"):damage?"hurt":undefined;
 return {pose,hit,revision,at,reaction:reaction?{pose:reaction,delayMs:terminal==="victory"?Math.max(attacking?strike+220:250,damage?reply+220:0):Math.max(attacking?strike+20:0,reply)}:undefined};
}
export function duoStageLayout186(w:number,h:number,enemy:"gatekeeper"|"bog_wraith",index:number,live:boolean){
 const scale=Math.min(w/595,h/490,.94),floor=h*.76,bossX=w*.73;
 const height=Math.min(w*.42,h*.58),left=w*(index===0?.24:.43),ground=floor+index*11;
 const p=liveContact186[enemy],x=live?bossX+(p[0]-(enemy==="gatekeeper"?618:578))*scale:bossX,y=live?floor+(p[1]-582)*scale:ground-height*.6;
 return {left,ground,height,target:{x,y,maxAdvance:Math.max(0,Math.min(w*.47,x-left-height*.04)),bare:{x,y:ground-height*.60,maxAdvance:Math.max(0,Math.min(w*.49,x-left-height*.02))}}};
}
