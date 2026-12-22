import type {CharacterSelf,InventoryItem} from "../types/game";
import type {GearWarning160} from "./gearPrepIntent160";

export type Outcome161 = "victory"|"defeat"|"retreat";
export type AdviceTrigger161 = "defeat"|"hard-victory";
export type Advice161 = {label:string;actionLabel:string;warning?:GearWarning160};
type Vital = {hp?:number;maxHp?:number};
export type ProjectedPiece161 = {code:string;name?:string;condition?:number|null;slot?:string};
export type ProjectedGear161 = {weapon?:ProjectedPiece161|null;armor?:ProjectedPiece161[];shield?:ProjectedPiece161|null};
type Piece = {id?:string;code:string;name?:string;pct:number|null|undefined;projected?:boolean};
type Facts = {weapon:Piece|null|undefined;armor:Piece|null|undefined;shield:Piece|null|undefined;hasMedicine?:boolean};
/** Undefined is not evidence that a piece was absent; allow only confirmed terminal results. */
export function battleTrigger161(result:Outcome161|undefined,vitals?:Vital):AdviceTrigger161|undefined{
 if(result==="defeat")return "defeat";
 return result==="victory"&&Number.isFinite(vitals?.hp)&&Number.isFinite(vitals?.maxHp)&&vitals!.hp!>=0&&vitals!.maxHp!>0&&vitals!.hp!*4<=vitals!.maxHp! ? "hard-victory" : undefined;
}
function repair(kind:string,title:string,p:Piece):Advice161{
 const label=p.pct===0&&p.projected?title+" · прочность 0% в бою.":p.pct===0?title+(kind==="armor"?" сломана.":kind==="shield"?" сломан.":" сломано."):title+" · низкая прочность ("+Math.round(p.pct!)+"%).";
 return {label,actionLabel:"Починить",warning:{code:kind+(p.pct===0?"_broken":"_worn"),label,recipeCode:p.code,action:"repair",itemId:p.id}};
}
function missing(kind:string,label:string,recipeCode:string):Advice161{
 return {label,actionLabel:"Подготовить",warning:{code:kind+"_missing",label,recipeCode,action:"craft"}};
}
function factAdvice(f:Facts):Advice161|undefined{
 if(f.weapon&&f.weapon.pct===0)return repair("weapon","Оружие",f.weapon);
 if(f.weapon===null)return missing("weapon","Оружие не надето.","knotted_cudgel");
 if(f.armor&&f.armor.pct===0)return repair("armor","Нательная броня",f.armor);
 if(f.armor===null)return missing("armor","Нательная броня не надета.","hide_coat");
 if(f.weapon&&typeof f.weapon.pct==="number"&&f.weapon.pct>0&&f.weapon.pct<=35)return repair("weapon","Оружие",f.weapon);
 if(f.armor&&typeof f.armor.pct==="number"&&f.armor.pct>0&&f.armor.pct<=35)return repair("armor","Нательная броня",f.armor);
 if(f.shield&&typeof f.shield.pct==="number"&&f.shield.pct>=0&&f.shield.pct<=35)return repair("shield","Щит",f.shield);
 if(f.shield===null)return missing("shield","Щит не надет.","bark_buckler");
 if(f.hasMedicine===false)return {label:"В рюкзаке нет перевязок и лечебных зелий.",actionLabel:"К рецепту",warning:{code:"preparation",label:"Подготовь перевязки",recipeCode:"field_wrap",action:"craft"}};
}
function piece(i:InventoryItem|undefined):Piece|null{
 return i?{id:i.id,code:i.template_code,name:i.name,pct:Number.isFinite(i.durability)&&i.max_durability>0?Math.max(0,100*i.durability/i.max_durability):undefined}:null;
}
/** Called at the shelter with a signed, post-return inventory. Never infer the cause of the last fight. */
export function homeAdvice161(items:readonly InventoryItem[]):Advice161{
 const worn=(slot:string,valid:(i:InventoryItem)=>boolean)=>items.find(i=>i.quantity>0&&i.equipped_slot===slot&&valid(i));
 const facts:Facts={
  weapon:piece(worn("MAIN_HAND",i=>i.category==="WEAPON")),
  armor:piece(worn("BODY",i=>i.category==="ARMOR")),
  shield:piece(worn("OFF_HAND",i=>i.category==="ARMOR"&&i.template_code==="bark_buckler")),
  hasMedicine:items.some(i=>i.quantity>0&&i.category==="CONSUMABLE"&&["field_wrap","tonic"].includes(i.template_code)),
 };
 return factAdvice(facts)??{label:"Проверь запас лечения перед следующей вылазкой.",actionLabel:"В рюкзак"};
}
function projected(p:ProjectedPiece161|null|undefined):Piece|null|undefined{
 return p==null?p:{code:p.code,name:p.name,pct:Number.isFinite(p.condition)?Math.max(0,p.condition!):undefined,projected:true};
}
/** The battle projection reports percent condition, not raw durability. It can be absent on an old fight. */
export function outcomeAdvice161(reason:AdviceTrigger161,gear?:ProjectedGear161|null,damaged=false):string{
 if(gear){
  const hasSlots=!!gear.armor&&(gear.armor.length===0||gear.armor.every(p=>/^[A-Z_]+$/.test(p.slot??"")));
  const armor=gear.armor?.find(p=>p.slot==="BODY"||p.code==="hide_coat");
  const hint=factAdvice({weapon:projected(gear.weapon),armor:projected(armor??(hasSlots?null:undefined)),shield:projected(gear.shield)});
  if(hint)return hint.label+" "+(hint.warning?.action==="repair"?"Почини после возвращения.":"Подготовься в избе.");
 }
 if(damaged)return "Снаряжение повреждено. Проверь его прочность после возвращения.";
 return reason==="hard-victory"?"Здоровья осталось мало. Восстановись и проверь запас лечения в избе.":"Перед новым боем проверь экипировку и запас лечения в избе.";
}

export type Pending161={viewer:string;key:string;homeReady:boolean};
export type AdviceState161={pending?:Pending161;lastKey?:string};
type HomeMarker161=Pick<CharacterSelf,"id"|"in_home"|"on_road"|"status">;
export function isShelter161(me:HomeMarker161):boolean{
 return me.in_home===true&&me.on_road!==true&&["IDLE","INFIRMARY"].includes(me.status);
}
export function rememberResult161(state:AdviceState161,viewer:string,key:string):AdviceState161{
 const unique=viewer+":"+key;
 return state.lastKey===unique?state:{lastKey:unique,pending:{viewer,key,homeReady:false}};
}
export function readyResultAtHome161(state:AdviceState161,me:HomeMarker161):AdviceState161{
 const pending=state.pending;
 return isShelter161(me)&&pending?.viewer===me.id&&!pending.homeReady?{...state,pending:{...pending,homeReady:true}}:state;
}
export function dismissResult161(state:AdviceState161,pending:Pending161):AdviceState161{
 return state.pending===pending?{...state,pending:undefined}:state;
}
