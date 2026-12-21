import type {JourneyEdge} from "../ui/Journey094";
import type {TurnEvent} from "./api";
export const shishigaId143="overturned_cart_shishiga";
export const fighting143=(done:boolean,stage:number,e?:JourneyEdge)=>
 !done&&stage===3&&!!e&&e.enemy>0&&e.event?.id===shishigaId143;
export type Exchange143={revision:number;events:TurnEvent[];kind:"strike"|"retreat"};
export function exchange143(before:JourneyEdge,after:JourneyEdge,revision:number):Exchange143{
 const events:TurnEvent[]=[];
 for(const [target,was,now] of [["enemy",before.enemy,after.enemy],["player",before.hp,after.hp]] as const){
  // Fleeing does not cause damage. The foe disappeared from the legacy
  // snapshot when the hero was forced to flee, so omit the unreported blow.
  if(target==="enemy"&&after.shishigaOutcome143==="escape")continue;
  if(was>now)events.push({id:`edge143:${revision}:${target}`,revision,type:"damage",target,amount:was-now,source:target==="player"?"enemy":"strike"});
 }
 return {revision,events,kind:"strike"};
}
