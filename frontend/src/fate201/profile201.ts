// Wire contract: only the six public characteristics are accepted by the UI.
// No predictive story rules, secret attributes, or server rolls are projected.
import {request} from "../api/client";

export const statIds201=["strength","dexterity","endurance","intellect","will","charisma"] as const;
export type Stat201=typeof statIds201[number];
export type Delta201=Partial<Record<Stat201,number>>;
export type CharacterStat201={id:Stat201;name:string;value:number;allocated:number;effective?:number};
export const countForm201=(count:number,forms:readonly [string,string,string])=>{
 const n=Math.abs(Math.trunc(count)),last=n%10,lastTwo=n%100;
 return forms[last===1&&lastTwo!==11?0:last>=2&&last<=4&&!(lastTwo>=12&&lastTwo<=14)?1:2];
};
export const pointForm201=(count:number)=>countForm201(count,["очко","очка","очков"]);
export const freePointForm201=(count:number)=>countForm201(count,["свободное очко","свободных очка","свободных очков"]);
export const hourForm201=(count:number)=>countForm201(count,["час","часа","часов"]);
export type CurseMethod201={id:string;label:string;available?:boolean;cost?:string};
export type Curse201={name:string;code?:string;remainingHours?:number;description?:string;recoveryPath?:"ferry_oath211";cureMethods?:CurseMethod201[]};
export type Magic201={name:string;weaponName?:string;description?:string;mode?:string;cost?:string;available?:boolean};
export type LastFerry210={status:"idle"|"armed"|"owed"|"unavailable";enabled:boolean;canArm:boolean;canCancel:boolean;canPay:boolean;uses:number;paid:number;useCost:string;debtCost:string;wearPercent:number;reason?:string|null};
export type CharacterProfile201={
 revision:number;level:number;xp:number;levelBaseXp:number;nextXp:number|null;maxLevel:number;maxStat:number;
 earned:number;unspent:number;stats:CharacterStat201[];
 curses:Curse201[];magic?:Magic201;conditions?:{name:string;code:string}[];
 appearance?:{gender?:"MALE"|"FEMALE";preset?:string;appearance?:{preset?:string};changed?:boolean};
 lastFerry210?:LastFerry210;
 homeBenefits266?:{craftQuality:number;staminaRestSeconds:number};
 weaponDisabled?:boolean;legacyCredit?:{points:number;labels:string[]};
};
export type AllocationPreview201={
 revision:number;delta:Delta201;quote:string;stats:CharacterStat201[];unspent:number;
 level:number;xp:number;nextXp:number|null;levelBaseXp:number;maxLevel:number;maxStat:number;
};

export const statDescriptions201:Record<Stat201,{title:string;short:string}> = {
 strength:{title:"Сила",short:"Помогает преодолевать тяжёлые препятствия и действовать силой в приключениях. Усиливает удары оружием в обычных боях. Полезна в карауле."},
 dexterity:{title:"Ловкость",short:"Помогает незаметно пройти, освободиться от пут и аккуратно преодолеть преграды. Помогает экономить силы при уклонении в обычных боях, полезна в карауле и у ловушек."},
 endurance:{title:"Выносливость",short:"Помогает переносить долгий путь и труд при усталости. Снижает расход сил при защите в обычном бою, ускоряет пассивное восстановление сил у очага. Помогает держать караул."},
 intellect:{title:"Разум",short:"Помогает замечать следы, понимать загадки и находить нестандартный выход. Улучшает качество изготовленных вещей. Полезен в лазарете и у ловушек."},
 will:{title:"Воля",short:"Помогает сохранять самообладание при страхе, мороке и испытаниях. Смягчает потерю сил от некоторых действий противника. Помогает в лазарете."},
 charisma:{title:"Обаяние",short:"Помогает договариваться, завоёвывать доверие и менять ход разговора. Полезно в переговорах, преданиях и лазарете; не заставляет людей подчиняться."},
};
const integer=(x:unknown):x is number=>typeof x==="number"&&Number.isSafeInteger(x)&&x>=0;
function projectStats(rows:readonly CharacterStat201[]):CharacterStat201[]{
 if(!Array.isArray(rows))throw new Error("Сведения героя неполны.");
 return statIds201.map(id=>{
  const matches=rows.filter(s=>s?.id===id);
  const s=matches[0];
  if(matches.length!==1||!integer(s?.value)||!integer(s?.allocated))throw new Error("Сведения героя неполны.");
  return {id,name:statDescriptions201[id].title,value:s.value,allocated:s.allocated,effective:integer(s.effective)?s.effective:undefined};
 });
}
export function publicProfile201(raw:CharacterProfile201):CharacterProfile201{
 if(!integer(raw.revision)||!integer(raw.level)||raw.level<1||!integer(raw.maxLevel)||raw.level>raw.maxLevel
   ||!integer(raw.maxStat)||!integer(raw.xp)||!integer(raw.levelBaseXp)||raw.xp<raw.levelBaseXp
   ||!(raw.nextXp===null||(integer(raw.nextXp)&&raw.nextXp>raw.xp))||!integer(raw.earned)||!integer(raw.unspent)||raw.unspent>raw.earned||!Array.isArray(raw.curses))
  throw new Error("Не удалось прочитать сведения героя.");
 // Pick only explicit fields; arbitrary additions do not enter the view.
 const stats=projectStats(raw.stats);
 if(stats.some(s=>s.value>raw.maxStat))throw new Error("Сведения героя неполны.");
 const curses=raw.curses.filter(s=>typeof s?.name==="string").map(s=>({name:s.name,code:s.code,
  ...(typeof s.description==="string"?{description:s.description}:{}),
  ...(s.recoveryPath==="ferry_oath211"?{recoveryPath:"ferry_oath211" as const}:{}),
  ...(typeof s.remainingHours==="number"&&Number.isFinite(s.remainingHours)&&s.remainingHours>=0?{remainingHours:s.remainingHours}:{}),
  ...(Array.isArray(s.cureMethods)?{cureMethods:s.cureMethods.filter(m=>typeof m?.id==="string"&&typeof m?.label==="string").map(m=>({id:m.id,label:m.label,available:m.available===true,...(typeof m.cost==="string"?{cost:m.cost}:{})}))}:{}),
 }));
 const m=raw.magic;
 const magic=m&&typeof m.name==="string"?{name:m.name,weaponName:typeof m.weaponName==="string"?m.weaponName:undefined,description:typeof m.description==="string"?m.description:undefined,mode:typeof m.mode==="string"?m.mode:undefined,cost:typeof m.cost==="string"?m.cost:undefined,available:m.available===true}:undefined;
 const a=raw.appearance,lf=raw.lastFerry210;
 const ferry=lf&&["idle","armed","owed","unavailable"].includes(lf.status)&&typeof lf.useCost==="string"&&typeof lf.debtCost==="string"&&integer(lf.wearPercent)&&integer(lf.uses)&&integer(lf.paid)?{status:lf.status,enabled:lf.enabled===true,canArm:lf.canArm===true,canCancel:lf.canCancel===true,canPay:lf.canPay===true,uses:lf.uses,paid:lf.paid,useCost:lf.useCost,debtCost:lf.debtCost,wearPercent:lf.wearPercent,reason:typeof lf.reason==="string"?lf.reason:undefined}:undefined;
 return {revision:raw.revision,level:raw.level,xp:raw.xp,levelBaseXp:raw.levelBaseXp,nextXp:raw.nextXp,
 maxLevel:raw.maxLevel,maxStat:raw.maxStat,earned:raw.earned,unspent:raw.unspent,stats,curses,magic,...(ferry?{lastFerry210:ferry}:{}),
 conditions:Array.isArray(raw.conditions)?raw.conditions.filter(s=>typeof s?.name==="string"&&typeof s?.code==="string").map(s=>({name:s.name,code:s.code})):undefined,
 ...(raw.homeBenefits266&&integer(raw.homeBenefits266.craftQuality)&&integer(raw.homeBenefits266.staminaRestSeconds)?{homeBenefits266:{craftQuality:raw.homeBenefits266.craftQuality,staminaRestSeconds:raw.homeBenefits266.staminaRestSeconds}}:{}),
 weaponDisabled:raw.weaponDisabled===true,
 ...(raw.legacyCredit&&integer(raw.legacyCredit.points)&&Array.isArray(raw.legacyCredit.labels)?{legacyCredit:{points:raw.legacyCredit.points,labels:raw.legacyCredit.labels.filter(x=>typeof x==="string")}}:{}),
 ...(a?{appearance:{gender:a.gender,preset:a.preset,appearance:a.appearance?.preset?{preset:a.appearance.preset}:undefined,changed:a.changed}}:{})};
}
export const total201=(delta:Delta201)=>statIds201.reduce((n,id)=>n+(delta[id]??0),0);
export function edit201(p:CharacterProfile201,delta:Delta201,id:Stat201,n:number):Delta201{
 const row=p.stats.find(s=>s.id===id);
 if(!row||!(n===1||n===-1))return delta;
 const value=(delta[id]??0)+n;
 if(value<0||row.value+value>p.maxStat||total201(delta)+n>p.unspent)return delta;
 const next={...delta};
 if(value)next[id]=value;else delete next[id];
 return next;
}
export const sameDelta201=(a:Delta201,b:Delta201)=>statIds201.every(id=>(a[id]??0)===(b[id]??0));
export function checkPreview201(p:CharacterProfile201,delta:Delta201,q:AllocationPreview201):AllocationPreview201{
 if(q.revision!==p.revision||typeof q.quote!=="string"||!q.quote||!sameDelta201(delta,q.delta)||
    q.unspent!==p.unspent-total201(delta))throw new Error("Распределение изменилось. Обнови сведения героя.");
 const stats=projectStats(q.stats);
 if(!stats.every(s=>s.value===p.stats.find(x=>x.id===s.id)!.value+(delta[s.id]??0)))
  throw new Error("Распределение изменилось. Обнови сведения героя.");
 return {...q,stats};
}
export function operation201(){
 if(typeof crypto.randomUUID==="function")return crypto.randomUUID();
 const b=crypto.getRandomValues(new Uint8Array(16));b[6]=(b[6]&15)|64;b[8]=(b[8]&63)|128;
 const x=[...b].map(n=>n.toString(16).padStart(2,"0")).join("");
 return x.slice(0,8)+"-"+x.slice(8,12)+"-"+x.slice(12,16)+"-"+x.slice(16,20)+"-"+x.slice(20);
}
export function getProfile201(token:string,signal?:AbortSignal){
 return request<CharacterProfile201>("/v201/character",token,undefined,signal).then(publicProfile201);
}
export function preview201(token:string,p:CharacterProfile201,delta:Delta201,signal?:AbortSignal){
 return request<AllocationPreview201>("/v201/character/preview",token,{revision:p.revision,delta},signal).then(q=>checkPreview201(p,delta,q));
}
export function commit201(token:string,q:AllocationPreview201,operation:string){
 return request<CharacterProfile201>("/v201/character/allocate",token,{revision:q.revision,operation,delta:q.delta,quote:q.quote}).then(publicProfile201);
}

export function cleanse201(token:string,revision:number,operation:string,curse:string,method:string){
 return request<CharacterProfile201>("/v201/character/cleanse",token,{revision,operation,curse,method}).then(publicProfile201);
}

export function lastFerry210(token:string,revision:number,operation:string,action:"arm"|"cancel"|"pay"){
 return request<CharacterProfile201>("/v201/character/last_ferry",token,{revision,operation,action}).then(publicProfile201);
}
