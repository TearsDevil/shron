import type {Battle as MireBattle} from "../combat061/api";
import type {DisplayKit118} from "../combat061/equipment118";
import type {SparksState153} from "../sparks153/model";
import type {BattleReceipt153,LifeOutcome153} from "../sparks153/battleReceipt";
import type {DecisionResult163Data} from "../ui/DecisionResult163";
import type {GearWarning160} from "../ui/gearPrepIntent160";
import type {JourneyRemains155Data} from "../ui/JourneyRemains155";
import type {Campaign171,Evidence171} from "../ui/objective141";
import type {StoryVitals094} from "../ui/StoryVitals094";

export type VisualAccessory179d={code:string;name:string;slot:string;condition:number};
export type GraveChoice173={id:string;label:string;magicLabel?:string;note?:string;enabled?:boolean;cost?:number;warning?:string};
export type GraveBattle173={
 heroKit186?:import("../combat061/hero179d").Hero179dKit;hero?:MireBattle["hero"];renderKit?:(DisplayKit118&{visualAccessories?:VisualAccessory179d[]})|null;status?:string;opening:boolean;
 enemy:{id:string;name:string;hp:number;maxHp:number;phase?:{number:number;label:string};intent:{id?:string;label:string;tip?:string}};
 player:{hp:number;maxHp:number;stamina:number;maxStamina:number;weaponCondition?:number|null;rooted?:boolean|number};
 actions:GraveChoice173[];lastEvent?:string;trait169_notice?:string;round?:number;
};
export type Grave173={magicReceipt201?:{text:string;nativeAction:string;code?:string};speaker?:string;memory196Enabled?:boolean;
 heroAfter186?:import("../combat061/hero179d").Hero179dKit;revision:number;away:boolean;step:string;title:string;text:string;objective?:string;applied?:boolean;note?:string;
 visualAccessories?:VisualAccessory179d[];choices:GraveChoice173[];clues:(Evidence171&{id:string})[];battle?:GraveBattle173|null;
 outcome?:BattleReceipt153|null;lifeOutcome153?:LifeOutcome153;sparks153?:SparksState153;
 vitals?:StoryVitals094;decisionResult163?:DecisionResult163Data;campaign171?:Campaign171;
 art?:string;sites?:{id:string;title:string;visited:boolean}[];location?:"izba"|"cellar_1"|"butchery_2"|"smeltery_3"|"herbalist_4"|"field";currentRoom?:string;region?:string;relic?:Campaign171["relic"];
 remains155?:JourneyRemains155Data;gearWarnings?:GearWarning160[];knowledge?:string;blocked?:string;
};
