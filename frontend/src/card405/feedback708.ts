import {mireP4714,mireCardArt714} from "./mireArt714.ts";
import type {RoadView431} from "./RoadCard431";

export type CardFeedback708=Readonly<{
 revision:number;
 played?:{name:string;id:string;code:string;shieldUsable:boolean;weapon?:string;weaponUsable?:boolean;sourceRole?:string;sourceTemplate?:string;armorUsable?:boolean;exactArt?:string;exactArtP4?:boolean;magicCode?:string};
 enemy:number;health:number;block:number;
 turn?:number;resolvedAttack?:boolean;
 drawn:readonly string[];
 victory?:{enemyName:string};
}>;
type Projection708={revision:number;edge?:{
 card431?:RoadView431;enemy?:number;
 battleOutcome153?:{kind:string;enemyName?:string};
}};

/** Presentation only. Call exclusively for the current, successful command
 * receipt, never a snapshot or a speculative play. The caller checks its
 * request/fence and the returned authoritative revision before invocation. */
export function acceptedCardFeedback708(before:Projection708,after:Projection708,action:string):CardFeedback708|undefined{
 const a=before.edge?.card431,b=after.edge?.card431;
 if(!a||a.blocked||after.revision!==before.revision+1)return;
 const selected=action.startsWith("card431:play:")?a.hand.find(c=>c.id===action.slice("card431:play:".length).split(":")[0]):undefined;
 const end=action==="card431:end";
 const exact=mireP4714(a.version)&&selected?mireCardArt714(selected,{
   weapon:a.sources?.weapon?.template,weaponUsable:(a.sources?.weapon?.durability??0)>0,
   shield:a.sources?.shield?.template,shieldUsable:(a.sources?.shield?.durability??0)>0,
   armor:a.sources?.armor?.template,armorUsable:(a.sources?.armor?.durability??0)>0,
   boots:a.sources?.boots?.template,bootsUsable:(a.sources?.boots?.durability??0)>0}):undefined;
 const art714=mireP4714(a.version)?{exactArtP4:true,...(exact?{exactArt:exact.url}:{}),...(selected?.magicCode?{magicCode:selected.magicCode}:{})}:{};
 if(!selected&&!end)return;
 // Native wins remove the pin immediately. Only the committed native victory
 // receipt, same opponent and zero remaining enemy HP warrant a defeat cue.
 if(!b){
  const receipt=after.edge?.battleOutcome153;
  if(selected&&a.enemyHealth>0&&(after.edge?.enemy??0)===0&&receipt?.kind==="victory"&&receipt.enemyName===a.enemyName)
   return {revision:after.revision,played:{name:selected.name,id:selected.id,code:selected.code,...art714,...(selected.sourceRole?{sourceRole:selected.sourceRole}:{}),...(selected.sourceTemplate?{sourceTemplate:selected.sourceTemplate}:{}),...(selected.code==="parry"?{armorUsable:(a.armorCondition??0)>0&&!!a.sources?.armor?.template&&a.sources.armor.template===selected.sourceTemplate}:{}),shieldUsable:(a.shieldCondition??0)>0,...(a.sources?.weapon?.template?{weapon:a.sources.weapon.template,weaponUsable:(a.weaponCondition??0)>0}:{})},enemy:-a.enemyHealth,health:0,block:0,drawn:[],victory:{enemyName:a.enemyName}};
  return;
 }
 if(b.blocked||a.rulesVersion!==b.rulesVersion||a.enemyName!==b.enemyName)return;
 const played=selected&&!b.hand.some(c=>c.id===selected.id)&&a.turn===b.turn?
    {name:selected.name,id:selected.id,code:selected.code,...art714,...(selected.sourceRole?{sourceRole:selected.sourceRole}:{}),...(selected.sourceTemplate?{sourceTemplate:selected.sourceTemplate}:{}),...(selected.code==="parry"?{armorUsable:(a.armorCondition??0)>0&&!!a.sources?.armor?.template&&a.sources.armor.template===selected.sourceTemplate}:{}),shieldUsable:(a.shieldCondition??0)>0,...(a.sources?.weapon?.template?{weapon:a.sources.weapon.template,weaponUsable:(a.weaponCondition??0)>0}:{})}:undefined;
 const turn=end&&b.turn===a.turn+1?b.turn:undefined;
 if(!played&&!turn)return;
 return {
  revision:after.revision,played,enemy:b.enemyHealth-a.enemyHealth,health:b.health-a.health,
  block:Math.max(0,b.block-a.block),turn,...(turn&&(a.intentCode==="strike"||a.intentCode==="heavy")?{resolvedAttack:true}:{}),
  drawn:turn&&b.trainingRules==="5x3"?b.hand.filter(c=>!a.hand.some(old=>old.id===c.id)).map(c=>c.id):[],
 };
}
