import {leshyProfile179,leshyDir179,leshyArt179,normalizeLeshy179,leshyExtent179,type LeshyClip179} from "./leshy179";
import {shishigaClips154,type ShishigaClip154} from "./shishiga154.ts";
import {bellClips151,type BellTurn151,type BellClip151} from "./bellringer151";
import {contentAsset147} from "../art/contentAssets147.ts";
import {gateClips140,type GateClip140,type GatePhase140} from "./gatekeeper140";
import {atlasPages138,atlasViews138} from "./atlasFrames138";
import type {Texture as PixiTexture, Sprite} from "pixi.js";
import type {Battle,TurnEvent} from "./api";
import type {HeroIdentity} from "./heroArt063";

type Side="hero"|"foe";
export type LiveEnemy119="bog_wraith"|"mavka"|"pilot_leech"|"pilot_marsh_hunter"|"gatekeeper"|"deaf_bellringer"|"shishiga"|typeof leshyProfile179;
type ClipName="idle"|"attack"|"heavy"|"guard"|"dodge"|"hurt"|"incoming"|"fall"|"ready"|"evade"|GateClip140|BellClip151|ShishigaClip154|LeshyClip179;
type Row=[number,number,number,number,number,number,number,number];
type Manifest={version:number;profile?:string;sourceCount?:number;complete?:boolean; pages:{src:string}[];clips:Record<string,{duration:number;impact:number|null;frames:Row[]}>};
type Frame={t:number;tex:PixiTexture;x:number;y:number};
type Pack=Partial<Record<ClipName,{duration:number;impact:number|null;frames:Frame[]}>>&{leshyGround?:[number,number];leshyExtent?:ReturnType<typeof leshyExtent179>};
type Pixi=Pick<typeof import("pixi.js"),"Texture"|"Rectangle">;
export type LivingCue={key:string;action:string;events:readonly TurnEvent[];intent?:string;gatePhase?:GatePhase140;bell?:BellTurn151};
export const visual117=import.meta.env?.VITE_SHRON_LIVE117!=="0";
const scenePacks=new WeakMap<(url:string)=>Promise<PixiTexture|null>,Map<string,Promise<Pack|null>>>();
const loaded=new Set<string>();
export const mavka119=import.meta.env?.VITE_SHRON_MAVKA119==="1";
export const leech121=import.meta.env?.VITE_SHRON_LEECH121==="1";
export const hunter127=import.meta.env?.VITE_SHRON_HUNTER127==="1";
export const gatekeeper140=import.meta.env?.VITE_SHRON_GATEKEEPER140==="1";
export const bellringer151=import.meta.env?.VITE_SHRON_BELLRINGER151==="1";
export const shishiga154=import.meta.env?.VITE_SHRON_SHISHIGA154==="1";
const cacheKey=(side:Side,enemy:LiveEnemy119="bog_wraith")=>side==="foe"?"foe:"+enemy:"hero";
export const live117Ready=(side:Side,enemy:LiveEnemy119="bog_wraith")=>visual117&&loaded.has(cacheKey(side,enemy));
export const liveEnemy119=(enemy?:string,mavkaEnabled=mavka119,leechEnabled=leech121,hunterEnabled=hunter127,gateEnabled=gatekeeper140,bellEnabled=bellringer151,shishigaEnabled=shishiga154):LiveEnemy119|undefined=>
 enemy==="shishiga"&&shishigaEnabled?"shishiga":enemy==="deaf_bellringer"&&bellEnabled?"deaf_bellringer":enemy==="gatekeeper"&&gateEnabled?"gatekeeper":enemy==="bog_wraith"?"bog_wraith":enemy==="mavka"&&mavkaEnabled?"mavka":enemy==="pilot_leech"&&leechEnabled?"pilot_leech":enemy==="pilot_marsh_hunter"&&hunterEnabled?"pilot_marsh_hunter":undefined;
export function liveEnemyReady119(id?:string){
 const enemy=liveEnemy119(id);
 return !!enemy&&live117Ready("foe",enemy);
}
const mavkaClips=["idle","incoming","heavy","hurt","fall"];
export function acceptMavka119(f:Pick<Manifest,"version"|"profile"|"sourceCount"|"complete"|"clips">){
 return f.version===1&&f.profile==="mavka"&&f.sourceCount===18&&f.complete===true&&
  !!f.clips&&mavkaClips.every(k=>Number.isFinite(f.clips[k]?.duration)&&f.clips[k].duration>0&&f.clips[k]?.frames?.length>1);
}

// Artwork shows plain clothes and one specific, unbroken club. Unknown gear,
// a shield, armour, another weapon, or a different body retains the old rig.
export function acceptLeech121(f:Pick<Manifest,"version"|"profile"|"sourceCount"|"complete"|"clips">){
 return f.version===1&&f.profile==="pilot_leech"&&f.sourceCount===18&&f.complete===true&&
  !!f.clips&&mavkaClips.every(k=>Number.isFinite(f.clips[k]?.duration)&&f.clips[k].duration>0&&f.clips[k]?.frames?.length>1);
}
export function acceptHunter127(f:Pick<Manifest,"version"|"profile"|"sourceCount"|"complete"|"clips">){
 const expected=["idle","ready","incoming","heavy","evade","hurt","fall"];
 return f.version===1&&f.profile==="pilot_marsh_hunter"&&f.sourceCount===20&&f.complete===true&&
  !!f.clips&&Object.keys(f.clips).length===expected.length&&expected.every(k=>{
   const clip=f.clips[k];
   if(!clip||!Number.isFinite(clip.duration)||clip.duration<=0||!Array.isArray(clip.frames)||clip.frames.length<3)return false;
   return clip.frames.every((r,i)=>Array.isArray(r)&&r.length===8&&r.every(Number.isFinite)&&r[0]>=0&&r[0]<=clip.duration+.0001&&(!i||r[0]>clip.frames[i-1][0]));
  })&&f.clips.incoming.impact===.73&&f.clips.heavy.impact===1.04;
}

function jointAtlas(f:Manifest,profile:string,count:number,clips:readonly string[]){
 if(f.version!==1||f.profile!==profile||f.sourceCount!==count||f.complete!==true||!f.clips||
    !Array.isArray(f.pages)||f.pages.length<1||f.pages.length>6||
    f.pages.some((p,i)=>p?.src!==`foe-${i}.webp`)||Object.keys(f.clips).length!==clips.length)return false;
 return clips.every(key=>{
  const c=f.clips[key];
  if(!c||!Number.isFinite(c.duration)||c.duration<=0||c.duration>8||!Array.isArray(c.frames)||c.frames.length<3||c.frames.length>90)return false;
  const attack=/^(incoming|heavy)/.test(key);
  if(attack?(!Number.isFinite(c.impact)||c.impact!<=0||!c.frames.some(r=>r?.[0]===c.impact)):c.impact!==null)return false;
  return c.frames[0]?.[0]===0&&Math.abs(c.frames.at(-1)![0]-c.duration)<.001&&c.frames.every((r,i)=>
   Array.isArray(r)&&r.length===8&&r.every(Number.isFinite)&&r[0]>=0&&(!i||r[0]>c.frames[i-1][0])&&
   Number.isInteger(r[1])&&r[1]>=0&&r[1]<f.pages.length&&r.slice(2,6).every(Number.isInteger)&&
   r[2]>=0&&r[3]>=0&&r[4]>0&&r[5]>0&&r[4]<=640&&r[5]<=640&&Math.abs(r[6])<1200&&Math.abs(r[7])<1200);
 });
}

export const acceptGatekeeper140=(f:Manifest)=>jointAtlas(f,"gatekeeper",24,gateClips140);
export const acceptShishiga154=(f:Manifest)=>jointAtlas(f,"shishiga",24,shishigaClips154);
export const acceptBellringer151=(f:Manifest)=>jointAtlas(f,"bellringer",26,bellClips151);

export function live117Eligible(hero:HeroIdentity,battle?:Battle){
 const weaponCondition=battle?.player.condition?.weapon??battle?.loadout?.weapon?.condition;
 return hero.model==="male"&&hero.weapon==="knotted_cudgel"&&!hero.shield&&
  Array.isArray(battle?.loadout?.armor)&&!battle.loadout.armor.length&&
  typeof weaponCondition==="number"&&weaponCondition>0;
}

export function buildLiving117(pixi:Pixi,load:(url:string,sha256?:string)=>Promise<PixiTexture|null>,side:Side,enemy:LiveEnemy119="bog_wraith",signal?:AbortSignal){
 const keyId=cacheKey(side,enemy);
 const alternate=side==="foe"&&enemy==="mavka", leech=side==="foe"&&enemy==="pilot_leech";
 const leshy=side==="foe"&&enemy===leshyProfile179;
 const shishiga=side==="foe"&&enemy==="shishiga";
 const bell=side==="foe"&&enemy==="deaf_bellringer";
 const gate=side==="foe"&&enemy==="gatekeeper";
 const hunter=side==="foe"&&enemy==="pilot_marsh_hunter";
 if((alternate&&!mavka119)||(leech&&!leech121)||(hunter&&!hunter127)||(gate&&!gatekeeper140)||(bell&&!bellringer151)||(shishiga&&!shishiga154)||(leshy&&!leshyArt179))return Promise.resolve(null);
 const dir=leshy?leshyDir179:shishiga?"/assets/live154/":bell?"/assets/live151/":gate?"/assets/live140/":hunter?"/assets/live127/":leech?"/assets/live121/":alternate?"/assets/live119/":"/assets/live117/";
 let assets=scenePacks.get(load);
 if(!assets){assets=new Map();scenePacks.set(load,assets);}
 const localPacks=assets;
 if(!localPacks.has(keyId))localPacks.set(keyId,(async()=>{
  const deadline=AbortSignal.timeout(7000);
  const r=await fetch(contentAsset147(dir+side+".json"),{signal:signal&&typeof AbortSignal.any==="function"?AbortSignal.any([signal,deadline]):deadline});
  if(!r.ok||!r.headers.get("content-type")?.includes("json"))return null;
  const raw:unknown=await r.json();
  const validLeshy=leshy?normalizeLeshy179(raw):null;
  if(leshy&&!validLeshy)return null;
  const file=(validLeshy??raw) as Manifest;
  if((alternate&&!acceptMavka119(file))||(leech&&!acceptLeech121(file))||(hunter&&!acceptHunter127(file))||(gate&&!acceptGatekeeper140(file))||(bell&&!acceptBellringer151(file))||(shishiga&&!acceptShishiga154(file))||file.version!==1||!file.clips?.idle||!Array.isArray(file.pages)||!file.pages.length||file.pages.length>6)return null;
  if(file.pages.some(p=>!(new RegExp("^"+side+"-[0-5]\\.webp$")).test(p.src)))return null;
  const pages=await atlasPages138(file.pages.map(p=>dir+p.src),validLeshy?path=>load(path,validLeshy.pages.find(page=>dir+page.src===path)?.sha256):load);
  if(!pages||validLeshy&&pages.some((p,i)=>p.width!==validLeshy.pages[i].width||p.height!==validLeshy.pages[i].height))return null;
  const view=atlasViews138(pixi);
  const clips:Pack=validLeshy?{leshyGround:validLeshy.ground,leshyExtent:leshyExtent179(validLeshy)}:{};
  for(const [key,def] of Object.entries(file.clips)){
   if(def.duration<=0||!Number.isFinite(def.duration)||!def.frames.length)return null;
   const frames:Frame[]=[];
   for(const [t,i,x,y,w,h,dx,dy] of def.frames){
    const base=pages[i];
    if(!base||![t,x,y,w,h,dx,dy].every(Number.isFinite)||w<=0||h<=0||x<0||y<0||x+w>base.width||y+h>base.height)return null;
    frames.push({t,x:dx,y:dy,get tex(){return view(base,x,y,w,h)}});
   }
   clips[key as ClipName]={duration:def.duration,impact:def.impact,frames};
  }
  loaded.add(keyId);return clips;
 })().catch(()=>null).then(pack=>{
  // A transient failure should not disable the atlas for the entire session.
  if(!pack)localPacks.delete(keyId);
  return pack;
 }));
 return localPacks.get(keyId)!;
}
export function livingPlan117(c?:LivingCue,enemy?:LiveEnemy119){
 const e=c?.events??[];
 const hit=e.some(x=>x.type==="damage"&&x.target==="enemy"&&(x.amount??0)>0);
 const taken=e.some(x=>x.type==="damage"&&x.target==="player"&&(x.amount??0)>0&&x.source!=="poison");
 const defend=e.some(x=>(x.type==="dodge"||x.type==="block")&&x.target==="player");
 const heal=e.some(x=>x.type==="heal"&&x.target==="player"&&(x.amount??0)>0);
 // Only confirmed drain during the existing curse action can add its visual beat.
 const curse=enemy==="mavka"&&c?.intent==="heavy"&&e.some(x=>x.type==="stamina"&&x.target==="player"&&x.source==="curse"&&(x.amount??0)>0);
 const poison=enemy==="pilot_leech"&&c?.intent==="heavy"&&e.some(x=>x.type==="poison"&&x.target==="player"&&x.source==="enemy"&&(x.after??0)>0);
 // The old hunter AI owns all damage, defense and escape. A net is the
 // rendering of its confirmed heavy, not a new snare or status effect.
 const isHunter=enemy==="pilot_marsh_hunter";
 const hunterAttack=isHunter&&e.some(x=>x.target==="player"&&(
  (x.type==="damage"&&(x.amount??0)>0&&["enemy","counter","hunt_counter"].includes(x.source??""))||
  (x.type==="dodge"&&x.source==="enemy")||(x.type==="block"&&x.source==="guard")));
 const hunterEvade=isHunter&&e.some(x=>x.type==="dodge"&&x.target==="enemy"&&x.source==="hunter");
 const response=c?.bell?c.bell.reply:isHunter?hunterAttack:taken||defend||curse||poison;
 const isAttack=c?.action==="attack"||c?.action==="heavy";
 const hero=(isAttack?c.action:c?.action==="guard"||c?.action==="dodge"?c.action:undefined) as ClipName|undefined;
 return {hero,hit,taken,defend,heal,response,isAttack,curse,poison,hunterEvade,
  counter:(c?.intent==="heavy"?"heavy":"incoming") as ClipName};
}
const rate=2.65;
export function livingPlayback117(c:LivingCue|undefined,resolvedMs:number,terminal:"victory"|"defeat"|undefined,enemy?:LiveEnemy119,replyAtOverride?:number){
 const p=livingPlan117(c,enemy);
 // Captured contact beats from 116. Compress time visually; never block a command.
 const strike=(c?.action==="heavy"?1.19:.5)*1000/rate;
 const counter=p.isAttack?strike+165:0;
 const reply=replyAtOverride===undefined?(p.counter==="heavy"?1.04:.73)*1000/rate:replyAtOverride-counter;
 const foeDeath=p.isAttack?strike:0;
 const heroDeath=p.response?counter+reply:0;
 const heroClip=terminal==="defeat"&&resolvedMs>=heroDeath?"fall":p.taken&&resolvedMs>=counter+reply?"hurt":p.hero??"idle";
 const foeClip=terminal==="victory"&&resolvedMs>=foeDeath?"fall":p.response&&resolvedMs>=counter?p.counter:p.hit&&resolvedMs>=strike?"hurt":p.hunterEvade&&resolvedMs>=strike?"evade":"idle";
 const phaseHero=heroClip==="fall"?resolvedMs-heroDeath:heroClip==="hurt"?resolvedMs-counter-reply:resolvedMs;
 const phaseFoe=foeClip==="fall"?resolvedMs-foeDeath:foeClip==="heavy"||foeClip==="incoming"?resolvedMs-counter:foeClip==="hurt"||foeClip==="evade"?resolvedMs-strike:resolvedMs;
 return {hero:heroClip as ClipName,foe:foeClip as ClipName,phaseHero,phaseFoe,
  flash:p.hit?resolvedMs-strike:Infinity,counterFlash:p.response&&(p.taken||p.defend||p.curse)?resolvedMs-counter-reply:Infinity,
  poisonFlash:p.poison?resolvedMs-counter-reply:Infinity,
  healFlash:p.heal?resolvedMs:Infinity,heavy:c?.action==="heavy"};
}
export function paintLiving117(sprite:Sprite,pack:Pack,clip:ClipName,age:number,originX:number,originY:number,scale:number,reduced:boolean,bell=false){
 const loop=!!pack.leshyGround&&clip==="guard"||clip==="telegraph"||/^(idle|ready)[23]?$/.test(clip)||clip==="guard3"||bell&&/^guard[23]?$/.test(clip);
 let motion=pack[clip]??pack.idle!;
 let t=Math.max(0,age)*rate/1000;
 if(clip!=="fall"&&!loop&&t>motion.duration){motion=pack.idle!;clip="idle";}
 if(loop||clip==="idle")t=reduced?0:t%motion.duration;
 if(reduced)t=clip==="fall"?motion.duration:0;
 let frame=motion.frames[0];
 for(const next of motion.frames){if(next.t>t+.0001)break;frame=next;}
 sprite.texture=frame.tex;
 sprite.position.set(originX+frame.x*scale,originY+frame.y*scale);
 // Atlas was repacked at 80% of the authored 116 coordinate scale.
 sprite.scale.set(pack.leshyGround?scale:scale/.8);
}
