import type {Trait169} from "../types/game";
import type {GearWarning160} from "../ui/gearPrepIntent160";
import type {SparksState153} from "../sparks153/model";
import type {LifeOutcome153} from "../sparks153/battleReceipt";
import {request} from "../api/client";
import type {TrophyProgress} from "../ui/HuntTrophy088";
import type {Battle,Supply} from "../combat061/api";

export type HuntRegion="mire"|"ridge";
export type HuntStatus="idle"|"tracks"|"active"|"victory"|"defeat"|"retreated"|"found"|"lost";
export type HuntEnemy={id:string;name:string;region:HuntRegion;trophyProgress?:TrophyProgress};
export type HuntSnapshot={
 magicReceipt201?:{text:string;nativeAction:string;code?:string};
 travelKit182?:import("../combat061/hero179d").Hero179dKit;
 sparks153?:SparksState153;gearWarnings?:GearWarning160[];
 revision:number;status:HuntStatus;regions:Record<HuntRegion,boolean>;enemies:HuntEnemy[];
 enemyId?:string;enemyName?:string;region?:HuntRegion;combat?:Battle & {kind?:HuntRegion;opening?:boolean};supplies:Supply[];applied?:boolean;blocked?:string|null;acceptingNew?:boolean;note?:string;remaining?:number;dailyCap?:number;
 trophyProgress?:TrophyProgress;lifeOutcome153?:LifeOutcome153;
 approaches?:{id:string;label:string;description:string;cost?:number;enabled?:boolean}[];
 receipt?:{loot:{code:string;name:string;quantity:number;kind?:"trophy"|"equipment";rarity?:"rare"|"relic";variant?:string;art_code?:string;guaranteed?:boolean;trait169?:Trait169}[];lost?:number};
};
export const huntRegions:Record<HuntRegion,string>={mire:"Гнилая Топь",ridge:"Сухой Кряж"};
export function readHunt(token:string,signal?:AbortSignal){return request<HuntSnapshot>("/v087/hunt",token,undefined,signal);}
export function actHunt(token:string,revision:number,action:string,options:{enemyId?:string;itemId?:string;itemIds?:string[]},signal?:AbortSignal){
 return request<HuntSnapshot>("/v087/hunt/command",token,{revision,action,...options},signal);
}
