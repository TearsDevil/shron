import type {ActionId,Battle,TurnEvent} from "./api";
import neutral from "./art/hero-neutral.svg?url";

type Model = "male"|"female"|"neutral";
export type HeroPose = "idle"|"windup"|"strike"|"guard"|"dodge"|"consume"|"hurt"|"heal"|"defeated";
export type HeroIdentity = {model:Model;weapon:string|null;shield:string|null};
export type HeroFrame = {
 url:string;width:number;height:number;ground:[number,number];scale:number;
};
export type HeroArtSet = HeroIdentity & {direction:"right"|"left";poses:Partial<Record<HeroPose,HeroFrame>>};
// Do not add a drawing unless the model, weapon, shield and viewing direction match.
const approved:readonly HeroArtSet[]=[];
const placeholder:HeroFrame={url:neutral,width:160,height:240,ground:[78,228],scale:.83};
export function heroIdentity(battle?:Battle):HeroIdentity{
 return {model:battle?.hero?.model??"neutral",weapon:battle?.loadout?.weapon?.code??null,shield:battle?.loadout?.shield?.code??null};
}
export function heroFrame(hero:HeroIdentity,direction:HeroArtSet["direction"],pose:HeroPose):HeroFrame{
 const set=approved.find(a=>a.model===hero.model&&a.direction===direction&&a.weapon===hero.weapon&&a.shield===hero.shield);
 return set?.poses[pose]??set?.poses.idle??placeholder;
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
