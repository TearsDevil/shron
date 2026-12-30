export type Pose="idle"|"warning"|"attack"|"hurt"|"defend"|"defeated";
export type ActionId="start"|"attack"|"heavy"|"guard"|"dodge"|"tonic"|"retreat"|"use";
export type Action={id:ActionId;label:string;cost:number;enabled:boolean;reason?:string;magicLabel?:string};
export type Gear={code:string;name:string;condition?:number|null;visualVariant189?:string;heldAppearance274?:string};
export type Supply={id:string;code:string;name:string;quantity:number;selected:number;effect?:"heal"|"stamina"|"antidote";enabled:boolean;reason?:string};
export type EnemyArtId="deaf_bellringer"|"gatekeeper"|"bog_wraith"|"mavka"|"pilot_leech"|"pilot_marsh_hunter";
export type EnemyProfile={id:"pressure"|"bulwark"|Exclude<EnemyArtId,"gatekeeper"|"deaf_bellringer">;label:string;note:string;name?:string;ordinary?:boolean};
export type CommandOptions={enemyProfile?:EnemyProfile["id"];itemIds?:string[];itemId?:string};
export type TurnEvent={
 id:string;revision:number;type:"damage"|"heal"|"block"|"dodge"|"poison"|"stamina"|"item_debit"|"wear"|"victory"|"defeat"|"opening";
 target:"player"|"enemy"|"item";amount?:number;before?:number;after?:number;code?:string;slot?:string;source?:string;
};
export type Battle={
 magicReceipt201?:{text:string;nativeAction:string;code?:string};
 heroKit186?:import("./hero179d").Hero179dKit;
 renderKit?:Pick<NonNullable<Battle["loadout"]>,"weapon"|"shield"|"armor">|null;
 trait169_notice?:string;turnEvents?:TurnEvent[];commandApplied?:boolean;hero?:{model:"male"|"female";preset?:string};
 revision:number;status:"ready"|"active"|"victory"|"defeat"|"retreated";round:number;
 player:{hp:number;maxHp:number;stamina:number;maxStamina:number;tonics:number;
   effects?:{id:"exposed"|"covered"|"poisoned"|"opening"|"cursed";label:string;turnsRemaining:number}[];
   condition?:{weapon:number|null;armor:number|null};
 };
 enemy:{id?:EnemyArtId;tacticHint?:string;opening?:boolean;profile?:EnemyProfile;name:string;hp:number;maxHp:number;pose:Pose;intent:{id:"strike"|"heavy"|"brace";label:string}};
 loadout?:{profile:"quick"|"balanced"|"heavy";damageType:"blunt"|"slash"|"pierce";attack:number;defense:number;weight:number;initiative:number;weapon?:Gear|null;shield?:Gear|null;armor?:Gear[]};
 enemyProfiles?:EnemyProfile[];
 supplies?:Supply[];inventoryEnabled?:boolean;
 actions:Action[];lastEvent:string|null;reward:null|{code:string;name:string;quantity:number};
};

export class ApiFailure extends Error{
 constructor(readonly status:number, message:string){super(message)}
}

const idKey="shron_combat061_synthetic";
const loopback=["localhost","127.0.0.1","[::1]"];
export const enabled=import.meta.env.DEV && import.meta.env.VITE_SHRON_COMBAT061==="1" && loopback.includes(location.hostname);
function base(){
 const config=(import.meta.env.VITE_API_URL ?? "/api").replace(/\/$/,"");
 if(config==="/api")return config;
 const url=new URL(config,location.origin);
 if(!loopback.includes(url.hostname)||
   !["http:","https:"].includes(url.protocol)||url.username||url.password)
   throw new Error("Пилот запускается только с локальным тестовым сервером.");
 return url.origin+url.pathname.replace(/\/$/,"");
}
async function request<T>(path:string,signal:AbortSignal,token?:string,body?:object):Promise<T>{
 const headers=new Headers({Accept:"application/json"});
 if(token)headers.set("Authorization","Bearer "+token);
 if(body)headers.set("Content-Type","application/json");
 const result=await fetch(base()+path,{signal,headers,cache:"no-store",method:body?"POST":"GET",body:body?JSON.stringify(body):undefined});
 const payload=await result.json().catch(()=>null);
 if(!result.ok)throw new ApiFailure(result.status,typeof payload?.detail==="string"?payload.detail:`Ошибка сервера (${result.status})`);
 if(!payload)throw new Error("Сервер не вернул состояние арены.");
 return payload as T;
}
export async function pilotSession(signal:AbortSignal){
 // Check the backend's explicit 404 gate before creating a synthetic player.
 try{await request<Battle>("/v061/combat",signal)}
 catch(error){if(!(error instanceof ApiFailure)||![401,403].includes(error.status))throw error}

 let id=Number(localStorage.getItem(idKey));
 if(!Number.isSafeInteger(id)||id<1000000000||id>=2000000000){
   id=1000000000+crypto.getRandomValues(new Uint32Array(1))[0]%1000000000;
   localStorage.setItem(idKey,String(id));
 }
 const result=await request<{access_token:string}>("/auth/telegram",signal,undefined,{dev_tg_id:id,dev_name:"Ратибор (арена)",campaign_protocol:228});
 if(!result.access_token)throw new Error("Нет тестовой сессии.");
 return result.access_token;
}
export const readBattle=(token:string,signal:AbortSignal)=>request<Battle>("/v061/combat",signal,token);
export const sendBattle=(token:string,signal:AbortSignal,revision:number,action:ActionId,options:CommandOptions={})=>
 request<Battle>("/v061/combat/command",signal,token,{revision,action,...options});
