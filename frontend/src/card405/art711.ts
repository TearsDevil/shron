import type {CardFeedback708} from "./feedback708";

const categories711={
 attack:"attack",weapon:"attack",defense:"defense",armor:"defense",
 dodge:"dodge",counter:"counter",tactical:"tactical",spell:"spell",
 curse:"curse",consumable:"consumable",
} as const;
export function categorySymbol711(kind:string):string|undefined{
 return Object.prototype.hasOwnProperty.call(categories711,kind)
  ?"assets/category711/"+categories711[kind as keyof typeof categories711]+".webp":undefined;
}

export type CombatCue711=Readonly<{kind:"hit"|"guard"|"heal";side:"hero"|"enemy"}>;

// Exact physical native release card codes; an unknown or spell card must not
// produce a physical spark merely because an enemy health delta was negative.
const nativePhysical=new Set(["jab","oak","stab","c454_001","c454_002","c454_003","c454_021","c454_022","c454_026","c454_031","c454_038"]);
export function combatCues711(feedback:CardFeedback708|undefined,revision:number,native:boolean):CombatCue711[]{
 if(!native||!feedback||feedback.revision!==revision||feedback.victory)return [];
 const cues:CombatCue711[]=[];
 if(feedback.enemy<0&&feedback.played&&nativePhysical.has(feedback.played.code))
  cues.push({kind:"hit",side:"enemy"});
 if(feedback.health<0&&feedback.turn&&feedback.resolvedAttack)
  cues.push({kind:"hit",side:"hero"});
 if(feedback.block>0&&feedback.played)cues.push({kind:"guard",side:"hero"});
 if(feedback.health>0&&feedback.played)cues.push({kind:"heal",side:"hero"});
 return cues;
}
