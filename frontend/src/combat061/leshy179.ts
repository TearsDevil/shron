/**
 * SHR-DEV-179A: production-independent artistic contract. No texture, rig or
 * placeholder is shipped here. All animation decisions are presentations of
 * acknowledged server state transitions; never infer or resolve a combat turn.
 */
export const leshyProfile179="leshy_bonebreaker" as const;
export const leshyArt179=import.meta.env?.VITE_SHRON_LESHY179==="1";
export const leshyDir179="/assets/live179/";
export const leshyRate179=2.65;
export const leshyClips179=["idle","telegraph","attack","heavy_attack","root_grab","guard","hurt","stagger","phase_transition","fall"] as const;
export type LeshyClip179=typeof leshyClips179[number];
export type LeshyRow179=[number,number,number,number,number,number,number,number];
type Page179={src:string;width:number;height:number;sha256:string};
type Clip179={duration:number;impact:number|null;frames:LeshyRow179[]};
export type LeshyManifest179={version:1;profile:typeof leshyProfile179;sourceCount:number;complete:true;pages:Page179[];ground:[number,number];clips:Record<LeshyClip179,Clip179>};
const record=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const impactClips=new Set<LeshyClip179>(["attack","heavy_attack","root_grab"]);
// The converter may emit the historical living117 names. Canonical and alias
// names together are ambiguous and rejected. For the sole accepted data form
// the normalization is lossless; it does not invent a missing clip.
const aliases:Partial<Record<LeshyClip179,string>>={telegraph:"ready",attack:"incoming",heavy_attack:"heavy",stagger:"stun",phase_transition:"transition"};
export function normalizeLeshy179(raw:unknown):LeshyManifest179|null{
 if(!record(raw)||raw.version!==1||raw.profile!==leshyProfile179||raw.complete!==true||
    typeof raw.sourceCount!=="number"||!Number.isInteger(raw.sourceCount)||raw.sourceCount<20||raw.sourceCount>26||
    !Array.isArray(raw.pages)||raw.pages.length<1||raw.pages.length>6||
    !Array.isArray(raw.ground)||raw.ground.length!==2||!raw.ground.every((n:unknown)=>typeof n==="number"&&Number.isFinite(n)&&Math.abs(n)<1200)||!record(raw.clips))return null;
 const pages=raw.pages as unknown[];
 if(!pages.every((p,i)=>record(p)&&p.src===`foe-${i}.webp`&&typeof p.sha256==="string"&&/^[a-f0-9]{64}$/i.test(p.sha256)&&
     typeof p.width==="number"&&typeof p.height==="number"&&Number.isInteger(p.width)&&Number.isInteger(p.height)&&p.width>0&&p.height>0&&p.width<=2048&&p.height<=2048))return null;
 const actualPages=pages as Page179[],src=raw.clips;
 if(Object.keys(src).length!==leshyClips179.length)return null;
 const clips:Partial<Record<LeshyClip179,Clip179>>={};
 for(const k of leshyClips179){
  const alias=aliases[k];if(alias&&Object.hasOwn(src,k)&&Object.hasOwn(src,alias))return null;
  const c=src[k]??(alias?src[alias]:undefined);
  if(!record(c)||typeof c.duration!=="number"||!Number.isFinite(c.duration)||c.duration<=0||c.duration>8||
     !Array.isArray(c.frames)||c.frames.length<3||c.frames.length>90)return null;
  const duration=c.duration,rows=c.frames as unknown[];
  if(!rows.every((r,i)=>{
   if(!Array.isArray(r)||r.length!==8||r.some(n=>typeof n!=="number"||!Number.isFinite(n)))return false;
   const [t,page,x,y,w,h,dx,dy]=r as LeshyRow179;
   if(t<0||t>duration+.001||i&&t<=(rows[i-1] as LeshyRow179)[0]||!Number.isInteger(page)||page<0||page>=actualPages.length||
      ![x,y,w,h].every(Number.isInteger)||x<0||y<0||w<=0||h<=0||w>640||h>640||Math.abs(dx)>=1200||Math.abs(dy)>=1200)return false;
   return x+w<=actualPages[page].width&&y+h<=actualPages[page].height;
  }))return null;
  const frames=rows as LeshyRow179[];
  if(frames[0][0]!==0||Math.abs(frames.at(-1)![0]-duration)>=.001)return null;
  if(impactClips.has(k)){
   if(typeof c.impact!=="number"||!Number.isFinite(c.impact)||c.impact<=0||c.impact>duration||!frames.some(r=>r[0]===c.impact))return null;
  }else if(c.impact!==null)return null;
  clips[k]={duration,impact:c.impact as number|null,frames};
 }
 return {version:1,profile:leshyProfile179,sourceCount:raw.sourceCount,complete:true,pages:actualPages,ground:raw.ground as [number,number],clips:clips as Record<LeshyClip179,Clip179>};
}
export function acceptLeshy179(raw:unknown){return normalizeLeshy179(raw)!==null}
type Battle179={opening?:boolean|string;enemy:{id:string;hp:number;phase?:{number:number};intent:{id?:string}};player:{hp:number;rooted?:boolean|number}};
export type LeshyCue179={revision:number;at:number;intent?:string;hit:boolean;taken:boolean;rooted:boolean;phaseChanged:boolean;stagger:boolean;blocked:boolean;terminal?:"victory"|"defeat";action?:string};
export function leshyCue179(previous:Battle179|undefined,next:Battle179|undefined,revision:number,confirmed:boolean,at:number,
 terminal?:"victory"|"defeat"|"retreat",action?:string):LeshyCue179|undefined{
 if(!confirmed||previous?.enemy.id!==leshyProfile179||next&&next.enemy.id!==leshyProfile179||terminal==="retreat"||action==="retreat")return;
 // A selected action is not proof of damage: derive reaction from the actual
 // accepted state delta. A root grabbed or phase crossing is also confirmed.
 return {revision,at,intent:previous.enemy.intent.id,hit:terminal==="victory"||!!next&&next.enemy.hp<previous.enemy.hp,
  taken:!!next&&next.player.hp<previous.player.hp||terminal==="defeat",rooted:!!next&&!previous.player.rooted&&!!next.player.rooted,
  phaseChanged:!!next&&next.enemy.phase?.number!==previous.enemy.phase?.number,
  stagger:!!next&&!!next.opening&&!previous.opening&&previous.enemy.intent.id==="leshy_support",
  blocked:!!next&&next.player.hp===previous.player.hp&&(["guard","cover","dodge"].includes(action??"")||!!next.opening&&["flank","lure"].includes(action??"")),
  terminal,action};
}
export const leshyReply179=(intent:string|undefined):LeshyClip179=>
 intent==="leshy_root_grab"||intent==="leshy_root_crush"?"root_grab":
 ["leshy_cleave","leshy_stomp","leshy_shatter","leshy_ravage"].includes(intent??"")?"heavy_attack":"attack";
/** Actual native atlas cells share one coordinate plane, unlike old .8-baked
 * equipment sheets. Ground and offsets are already measured in that plane. */
export function leshyExtent179(m:LeshyManifest179){
 const [gx,gy]=m.ground,rows=Object.values(m.clips).flatMap(c=>c.frames);
 const idleTop=Math.max(1,...m.clips.idle.frames.map(r=>gy-r[7]));
 const left=Math.max(1,...rows.map(r=>gx-r[6]));
 const right=Math.max(1,...rows.map(r=>r[6]+r[4]-gx));
 const top=Math.max(1,...rows.map(r=>gy-r[7]));
 const bottom=Math.max(1,...rows.map(r=>r[7]+r[5]-gy));
 return {idleTop,left,right,top,bottom};
}
export function leshyScale179(extent:ReturnType<typeof leshyExtent179>,height:number,left:number,right:number,top:number,bottom:number){
 return Math.max(.001,Math.min(height/extent.idleTop,left/extent.left,right/extent.right,top/extent.top,bottom/extent.bottom));
}
type Meta179=Pick<Clip179,"duration"|"impact">;
const stance179=(intent?:string):LeshyClip179=>intent==="leshy_support"?"guard":intent&&intent!=="rest"?"telegraph":"idle";
export function staticLeshyClip179(intent:string|undefined,fallen:boolean):LeshyClip179{
 return fallen?"fall":intent==="leshy_root_crush"?"root_grab":stance179(intent);
}
export function leshyBeat179(cue:LeshyCue179|undefined,ms:number,intent:string|undefined,fallen:boolean,
 meta:(clip:LeshyClip179)=>Meta179|undefined){
 const play=(clip:LeshyClip179,start=0)=>({clip,age:Math.max(0,ms-start)});
 const duration=(clip:LeshyClip179)=>(meta(clip)?.duration??1)*1000/leshyRate179;
 if(cue){
  const attack=(cue.taken||cue.rooted||cue.blocked)&&cue.intent!=="rest"&&cue.intent!=="leshy_support";
  const consumed=leshyReply179(cue.intent);
  const heroImpact=cue.action==="heavy"?450:190;
  const replyAt=cue.hit&&!cue.terminal?heroImpact+150:0;
  if(cue.terminal==="victory")return ms>=heroImpact?play("fall",heroImpact):play(stance179(cue.intent));
  if(cue.hit&&ms<heroImpact)return play(stance179(cue.intent));
  if(cue.hit&&ms<heroImpact+150)return play("hurt",heroImpact);
  if(attack&&ms>=replyAt&&ms<replyAt+duration(consumed))return play(consumed,replyAt);
  const next=attack?replyAt+duration(consumed):cue.hit?heroImpact+150:0;
  if(cue.phaseChanged&&ms<next+duration("phase_transition"))return play("phase_transition",next);
  if(cue.stagger&&ms<next+duration("stagger"))return play("stagger",next);
 }
 if(fallen)return {clip:"fall" as const,age:duration("fall")};
 return play(stance179(intent));
}
export function leshyPoseTime179(clip:LeshyClip179,duration:number,ageMs:number,light:boolean){
 if(light)return clip==="fall"?duration:0;
 const t=Math.max(0,ageMs)*leshyRate179/1000;
 return ["idle","telegraph","guard"].includes(clip)?t%duration:Math.min(t,duration);
}

/** A pending command, repeated websocket read, or skipped hidden round is not
 * a newly acknowledged turn. Both renderers use native server evidence only. */
export function freshLeshyRound179(previous:{id:string;round:number;status:string},current:{id:string;round:number;status:string},foreground=true){
 return foreground&&previous.id===current.id&&previous.status==="active"&&current.round===previous.round+1&&["active","victory","defeat","retreated"].includes(current.status);
}
