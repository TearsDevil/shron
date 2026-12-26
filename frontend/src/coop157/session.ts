import {create} from "zustand";
import {request} from "../api/client";
import {isForeground136} from "../lifecycle/foreground136";

export type CoopAction = "accept"|"decline"|"cancel"|"attack"|"defend"|"cover"|"distract"|"aid"|"free"|"retreat"|"incantation";
type Piece={code:string;condition:number;slot?:string;name?:string;visualVariant189?:string};
export type Hero = {id:string;name:string;hp:number;maxHp:number;stamina:number;maxStamina:number;down:boolean;defeated:boolean;retreated:boolean;rooted?:boolean;opening?:boolean;renderKit?:{weapon?:Piece|null;shield?:Piece|null;armor?:Piece[];visualAccessories?:Piece[]};art?:{preset?:string;model?:string;weapon?:Piece|null;shield?:Piece|null;armor?:Piece[]}};
export type CoopSession = {
 id:string;status:"invited"|"active"|"victory"|"defeat"|"retreated"|"expired"|"declined"|"cancelled";
 round:number;foe:string;name:string;enemyHp:number;enemyMaxHp:number;phase:number;intent:string;intentLabel?:string;phaseLabel?:string;heroIndex:number;
 heroes:Hero[];canAct:CoopAction[];ownReady:boolean;partnerOnline:boolean;role:"sender"|"recipient";
 magicOffer?:{label:string;cost:number;passiveAction?:CoopAction}; magicReceipt201?:{text:string}; balance159?:1; costs?:Partial<Record<CoopAction,number>>; tacticalHint?:string;
 events:{type:string;actor?:number|"enemy";target?:number|"enemy";value?:number;action?:string;source?:string}[];deadline:number;
};
type Envelope={enabled:boolean;session:CoopSession|null;peers?:{id:string;name:string}[]};
type CoopState=Envelope&{visible:boolean;busy:boolean;error?:string};
export const useCoop157=create<CoopState>(()=>({enabled:false,session:null,visible:false,busy:false}));
let tokenNow:string|undefined, read:AbortController|undefined, queued=false, seen:string|undefined, generation=0;
let invalidateExpiry:number|undefined;

export function isCoopOpen157(s?:CoopSession|null) {
 return s?.status==="active"||s?.status==="invited";
}
function apply(env:Envelope) {
 const {session,enabled,peers}=env;
 if (!enabled) {
  useCoop157.setState({enabled:false,session:null,peers:undefined,visible:false,error:undefined});
  return;
 }
 const signal = session && (session.status==="active"||session.role==="recipient"&&session.status==="invited")
   ? session.id+":"+session.status : undefined;
 const reveal=!!signal && signal!==seen;
 if(signal)seen=signal;
 const previous=useCoop157.getState();
 useCoop157.setState({enabled,session,peers,visible:!!session&&(previous.visible||reveal)});
 window.clearTimeout(invalidateExpiry);
 const raw=session?.deadline; const serverExpiry=raw?(typeof raw==="number"?raw:Date.parse(raw)/1000):undefined;
 if (session&&isCoopOpen157(session)&&serverExpiry&&serverExpiry*1000>Date.now()) {
   invalidateExpiry=window.setTimeout(()=>{if(tokenNow)void refreshCoop157(tokenNow);},Math.min(2_147_483_647,serverExpiry*1000-Date.now()+1000));
 }
}
export function clearCoop157() {
 read?.abort();read=undefined;queued=false;seen=undefined;tokenNow=undefined;generation++;
 window.clearTimeout(invalidateExpiry);
 useCoop157.setState({enabled:false,session:null,peers:undefined,visible:false,busy:false,error:undefined});
}
function setToken(token:string) {
 if(token===tokenNow)return;
 clearCoop157();tokenNow=token;
}
export async function refreshCoop157(token:string,notify=false,invalidate=false) {
 if(!isForeground136())return;
 setToken(token);
 if(read||useCoop157.getState().busy){queued ||= invalidate||notify;return;}
 const controller=read=new AbortController(), revision=generation;
 const timer=window.setTimeout(()=>controller.abort(),6500);
 try {
   const result=await request<Envelope>("/coop157",token,undefined,controller.signal);
   if(token===tokenNow&&revision===generation&&!controller.signal.aborted&&isForeground136()){
     apply(result);
     if(notify)useCoop157.setState({error:undefined});
   }
 } catch(error) {
   if(notify&&token===tokenNow&&revision===generation){
     useCoop157.setState({error:error instanceof Error?error.message:"Не удалось сверить пути."});
   }
 } finally{
   window.clearTimeout(timer);
   if(read===controller){read=undefined;if(queued){queued=false;void refreshCoop157(token);}}
 }
}
export function hideCoop157(){useCoop157.setState({visible:false,error:undefined});}
export function reopenCoop157(){useCoop157.setState({visible:true});}
async function mutate(token:string,path:string,body:object){
 setToken(token);
 if(useCoop157.getState().busy)return false;
 generation++;
 read?.abort();read=undefined;
 useCoop157.setState({busy:true,error:undefined});
 const controller=new AbortController(), revision=generation;
 const timer=window.setTimeout(()=>controller.abort(),6500);
 try{
   const result=await request<Envelope>(path,token,body,controller.signal);
   if(token!==tokenNow||revision!==generation)return false;
   apply(result);
   return true;
 } catch(error) {
   if(token===tokenNow&&revision===generation) {
     useCoop157.setState({error:controller.signal.aborted?"Ответ не получен. Сверь запись, не повторяя ход.":error instanceof Error?error.message:"Не удалось отправить решение."});
     queued=true;
   }
   return false;
 } finally {
   window.clearTimeout(timer);
   if(token===tokenNow&&revision===generation) {
     useCoop157.setState({busy:false});
     if(queued){queued=false;void refreshCoop157(token);}
   }
 }
}
export async function inviteCoop157(token:string,targetId:string){
 const accepted=await mutate(token,"/coop157/invite",{targetId});
 if(accepted)reopenCoop157();
 return accepted;
}
export function commandCoop157(token:string,session:CoopSession,action:CoopAction){
 return mutate(token,"/coop157/command",{sessionId:session.id,round:session.round,action});
}
