import type {ActionId,Battle,TurnEvent} from "./api";
import neutral from "./art/hero-neutral.svg?url";
import type {RigLayer} from "./heroLayers";
import crusher from "./art/gear062/marsh_crusher.webp?url";
import spear from "./art/gear062/hunter_spear.webp?url";
import buckler from "./art/gear062/bark_buckler.webp?url";

type Model = "male"|"female"|"neutral";
export type HeroPose = "idle"|"windup"|"strike"|"guard"|"dodge"|"consume"|"hurt"|"heal"|"defeated";
export type HeroIdentity = {model:Model;preset?:string;weapon:string|null;shield:string|null};
export type HeroFrame = {
 url:string;width:number;height:number;ground:[number,number];scale:number;
};
export const REQUIRED_E6_POSES=["idle","windup","strike","guard","dodge","consume","hurt","defeated"] as const;
export type HeroArtSet = {model:"male"|"female";weapon:string;shield:string;direction:"right"|"left";
 poses:Record<(typeof REQUIRED_E6_POSES)[number],HeroFrame> & Partial<Record<HeroPose,HeroFrame>>};
// Do not add a drawing unless the model, weapon, shield and viewing direction match.
const approved:readonly HeroArtSet[]=[];
const placeholder:HeroFrame={url:neutral,width:160,height:240,ground:[78,228],scale:.83};
export function heroIdentity(battle?:Battle):HeroIdentity{
 return {model:battle?.hero?.model??"neutral",preset:battle?.hero?.preset,weapon:(battle?.player.condition?.weapon??battle?.loadout?.weapon?.condition)===0?null:battle?.loadout?.weapon?.code??null,shield:battle?.loadout?.shield?.code??null};
}
export function selectApprovedHeroFrame(sets:readonly HeroArtSet[], hero:HeroIdentity,direction:HeroArtSet["direction"],pose:HeroPose):HeroFrame|undefined{
 if(!hero.weapon||!hero.shield||!(hero.model==="male"||hero.model==="female"))return;
 const validFrame=(frame:HeroFrame|undefined):frame is HeroFrame=>!!frame?.url&&Array.isArray(frame.ground)&&frame.ground.length===2&&
  [frame.width,frame.height,frame.ground[0],frame.ground[1],frame.scale].every(Number.isFinite)&&
  frame.width>0&&frame.height>0&&frame.scale>0&&frame.ground[0]>=0&&frame.ground[0]<=frame.width&&frame.ground[1]>=0&&frame.ground[1]<=frame.height;
 const exact=sets.filter(a=>a.model===hero.model&&a.direction===direction&&a.weapon===hero.weapon&&a.shield===hero.shield);
 if(exact.length!==1||!REQUIRED_E6_POSES.every(key=>validFrame(exact[0].poses[key])))return;
 const frame=exact[0].poses[pose];
 return validFrame(frame)?frame:exact[0].poses.idle;
}
export function heroFrame(hero:HeroIdentity,direction:HeroArtSet["direction"],pose:HeroPose):HeroFrame{
 return selectApprovedHeroFrame(approved,hero,direction,pose)??placeholder;
}
export function heroPose(status:Battle["status"]|undefined, action:ActionId|undefined, pending:ActionId|undefined, event:TurnEvent|undefined):HeroPose{
 if(event?.target==="player"&&event.type==="damage")return "hurt";
 if(event?.target==="player"&&event.type==="heal")return "heal";
 if(status==="defeat")return "defeated";
 if(pending==="attack"||pending==="heavy")return "windup";
 switch(action){
   case "attack":case "heavy":return "strike";
   case "guard":return "guard";
   case "dodge":return "dodge";
   case "tonic":case "use":return "consume";
   default:return "idle";
 }
}

type HeldLayer=RigLayer & {code:string};
// Exact existing, transparent item cutouts only. Coordinates use the neutral
// right-facing 160×240 image, never mirror an item into an invented hand.
const heldWeapons:Record<string,Omit<HeldLayer,"code">>={
 knotted_cudgel:{url:"/assets/043/knotted_cudgel.webp",x:125,y:151,scale:.76,angle:.63},
 polearm_pike:{url:"/assets/041/polearm_pike.webp",x:125,y:151,scale:.86,angle:.34},
 spiked_club:{url:"/assets/043/spiked_club.webp",x:125,y:151,scale:.76,angle:.63},
 hunter_spear:{url:spear,x:126,y:153,scale:.80,angle:.34},
 marsh_crusher:{url:crusher,x:126,y:153,scale:.67,angle:.48},
 iron_cleaver:{url:"/assets/043/iron_cleaver.webp",x:125,y:151,scale:.72,angle:.49},
};
export function heldWeapon(identity:HeroIdentity,frame:HeroFrame):HeldLayer|undefined{
 const code=identity.weapon;
 return frame===placeholder&&code&&Object.hasOwn(heldWeapons,code)?{code,...heldWeapons[code]}:undefined;
}
export function heldShield(identity:HeroIdentity,frame:HeroFrame):HeldLayer|undefined{
 return frame===placeholder&&identity.shield==="bark_buckler"
  ?{code:"bark_buckler",url:buckler,x:97,y:133,scale:.33,angle:.08}:undefined;
}
