import {beginRequest223,stampResponse223} from "../store/snapshot223";
import type {Campaign171} from "../ui/objective141";
import type {DecisionResult163Data} from "../ui/DecisionResult163";
import type {GearWarning160} from "../ui/gearPrepIntent160";
import type {JourneyRemains155Data} from "../ui/JourneyRemains155";
import type {SparksState153} from "../sparks153/model";
import type {LifeOutcome153} from "../sparks153/battleReceipt";
import {localMireHandoff,mire063Preview} from "./bridge";
import type {StoryVitals094} from "../ui/StoryVitals094";
import type {Battle} from "../combat061/api";

const path="/v063/mire";
const loopback=["localhost","127.0.0.1","[::1]"];
export const enabled=mire063Preview;
const statuses=["locked","available","investigation","prepare","combat","aftermath","return","decision","report","pending","complete","paused"] as const;
export type StoryStatus=typeof statuses[number];
export type Choice={id:string;label:string};
export type Evidence={id:string;name:string;text?:string;icon?:string;benefit?:string;found:boolean};
export type MireTask145 = {id:string;number:number;title:string;summary:string;status:"complete"|"current"|"later"};
export type MireTurn145 = {speaker:string;text:string};
export type MireChapter145 = {
 tasks:MireTask145[];
 clues:{id:string;title:string;text?:string;found:boolean}[];
 current?:Pick<MireTask145,"id"|"number"|"title"|"summary">;
 completed?:boolean;
 dialogue?:{id:string;speaker:string;turns:MireTurn145[];choices:Choice[];answer?:string};
 prepared?:string[];
 archive?:{id:string;speaker:string;turns:MireTurn145[]}[];
};
export type Mire={cardMireTerminal714?:import("../sparks153/battleReceipt").BattleReceipt153;cardMire714?:import("../card405/RoadCard431").RoadView431;travelKit182?:import("../combat061/hero179d").Hero179dKit;campaign171?:Campaign171;trait169_notice?:string;gearWarnings?:GearWarning160[];decisionResult163?:DecisionResult163Data;
 remains155?:JourneyRemains155Data;
 sparks153?:SparksState153;
 vitals?:StoryVitals094;viewerId?:string;revision:number;status:StoryStatus;episode?:string;clues:string[];optional:string[];defeated:string[];visited:string[];
 choices:Choice[];objective:string;note:string;activeEnemy?:string;decision?:string;rewardStatus:string;
 recoverySeconds?:number;atHut?:boolean;bossDiscovered?:boolean;readyForNext?:boolean;commandApplied?:boolean;trophy?:{code:string;name:string;status:string};
 discovery?:string;knowledge?:string;epilogue?:string;decisionLabel?:string;combat?:Battle;bossPhase?:{number:number;label:string};chronicle:string[];
 chapter145?:MireChapter145;lifeOutcome153?:LifeOutcome153;
 episodeData?:{title:string;text:string;scene?:string};evidence?:Evidence[];episodes?:{id:string;title:string}[];
};
export type CommandOptions={itemId?:string;itemIds?:string[]};
export class ApiFailure extends Error{
 constructor(readonly status:number,message:string){super(message)}
}
function base(){
 const config=(import.meta.env.VITE_API_URL??"/api").replace(/\/$/,"");
 if(config==="/api")return config;
 const url=new URL(config,location.origin);
 if(!loopback.includes(url.hostname)||!["http:","https:"].includes(url.protocol)||url.username||url.password)
   throw new Error("Расследование доступно только на локальной тестовой базе.");
 return url.origin+url.pathname.replace(/\/$/,"");
}
async function request<T>(path:string,signal:AbortSignal,token?:string,body?:object):Promise<T>{
 const stamp=beginRequest223(token,!!body);
 const headers=new Headers({Accept:"application/json"});
 if(token)headers.set("Authorization","Bearer "+token);
 if(body)headers.set("Content-Type","application/json");
 const response=await fetch(base()+path,{signal,headers,cache:"no-store",method:body?"POST":"GET",body:body?JSON.stringify(body):undefined});
 const result=await response.json().catch(()=>null);
 if(!response.ok)throw new ApiFailure(response.status,typeof result?.detail==="string"?result.detail:`Ошибка сервера (${response.status})`);
 if(!result)throw new Error("Сервер не вернул состояние расследования.");
 stampResponse223(result,stamp);
 return result as T;
}

export async function session(signal:AbortSignal){
 const fromIzba=localMireHandoff();
 if(fromIzba){
   const current=await request<Mire>(path,signal,fromIzba.token);
   if(current.viewerId!==fromIzba.viewerId)throw new Error("Сеанс другого героя. Вернись в избу.");
   return fromIzba.token;
 }

 try{await request<Mire>(path,signal);throw new Error("Сервер не потребовал авторизацию.");}
 catch(error){if(!(error instanceof ApiFailure)||![401,403].includes(error.status))throw error;}
 const tg=(window as Window&{Telegram?:{WebApp?:{initData?:string}}}).Telegram?.WebApp?.initData;
 // The regular dev entry uses this same synthetic identity. No automatic route completion.
 const result=await request<{access_token:string}>("/auth/telegram",signal,undefined,tg?{init_data:tg,campaign_protocol:228}:{dev_tg_id:100001,campaign_protocol:228});
 if(!result.access_token)throw new Error("Нет тестовой сессии.");
 return result.access_token;
}
export const readMire=(token:string,signal:AbortSignal)=>request<Mire>(path,signal,token);
export const sendMire=(token:string,signal:AbortSignal,revision:number,action:string,options:CommandOptions)=>
 request<Mire>(path+"/command",signal,token,{revision,action,...options});
