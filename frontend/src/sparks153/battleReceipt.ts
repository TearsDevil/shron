import type {Trait169} from "../types/game";
export type LifeOutcome153={
 id:string; severity:"wound"|"heavy_wound"|"death"; lost_spark:boolean; cause:string; place:string;
 enemyId?:string; time:number; epigraph?:string;
 buffyEcho245?:{message:string};
 lastFerry210?:{name:string;message:string;wear:number;cost:Record<string,number>;debt:Record<string,number>};
 loot?:{code:string;quantity:number;name:string}[]; worn?:{code:string;conditionLost:number}[];
};
export type BattleReceipt153={
 kind:"victory"|"defeat"|"retreat"; enemyId?:string; enemyName?:string;
 presentation714?:import("../ui/TerminalBattle714").Presentation714;
 loot?:{code:string;name:string;quantity:number;rarity?:string;display_rarity?:string;art_code?:string;variant?:string;trait169?:Trait169}[]; experience?:number;
};
const opponents:Readonly<Record<string,string>>={
 shishiga:"Шишига",gatekeeper:"Гатейник",deaf_bellringer:"Глухой Звонарь",
 bog_wraith:"Болотник",mavka:"Мавка",pilot_leech:"Пиявочник",pilot_marsh_hunter:"Топяной ловчий",
 slope_wolf:"Крутовой волк",bell_raven:"Колокольный ворон",boundary_guard:"Межевой сторож",
 frost_wanderer:"Инеевый странник",lost_watchman:"Сбитый дозорный",
};
export const opponent153=(id?:string,name?:string)=>name?.trim()||(id&&Object.hasOwn(opponents,id)?opponents[id]:undefined);
export const positiveAmount153=(value?:number)=>typeof value==="number"&&Number.isSafeInteger(value)&&value>0;
export const wounds153={wound:"Ранение",heavy_wound:"Тяжёлая рана",death:"Гибель"} as const;
export function receiptLife153(receipt:BattleReceipt153,life?:LifeOutcome153):LifeOutcome153|undefined{
 if(receipt.kind!=="defeat"||!life)return;
 if(receipt.enemyId&&life.enemyId&&receipt.enemyId!==life.enemyId)return;
 return life;
}
