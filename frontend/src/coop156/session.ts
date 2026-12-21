import {create} from "zustand";
import {request} from "../api/client";
import {isForeground136} from "../lifecycle/foreground136";

export type CoopAction = "accept"|"decline"|"choose"|"hint"|"leave";
export type CoopSession = {
 id:string; status:"invited"|"active"|"finished"|"declined"|"expired"|"left"; incoming:boolean;
 regionId:string; title:string; minutes:number; risk:string; stage:number; expiresAt:number;
 partner:{id:string;name:string;portrait?:string;preset?:string;gender?:string;online:boolean};
 role?:string;description?:string;privateText?:string;hint?:string;receivedHint?:string;ready?:boolean;partnerReady?:boolean;
 choices?:{id:string;label:string}[];ending?:{title:string;text:string;personal?:string};
};
type Envelope={enabled:boolean;session:CoopSession|null;regions?:string[]};
type CoopState=Envelope&{visible:boolean;busy:boolean;error?:string};
export const useCoop156=create<CoopState>(()=>({enabled:false,session:null,visible:false,busy:false}));
let tokenNow:string|undefined, read:AbortController|undefined, queued=false, seen:string|undefined, generation=0;
let invalidateExpiry:number|undefined;

export function isCoopOpen156(s?:CoopSession|null) {
 return s?.status==="active"||s?.status==="invited";
}
function apply(env:Envelope) {
 const {session,enabled,regions}=env;
 if (!enabled) {
  useCoop156.setState({enabled:false,session:null,regions:undefined,visible:false,error:undefined});
  return;
 }
 const signal = session && (session.status==="active"||session.incoming&&session.status==="invited")
   ? session.id+":"+session.status : undefined;
 const reveal=!!signal && signal!==seen;
 if(signal)seen=signal;
 const previous=useCoop156.getState();
 useCoop156.setState({enabled,session,regions,visible:!!session&&(previous.visible||reveal)});
 window.clearTimeout(invalidateExpiry);
 const serverExpiry=session?.expiresAt;
 if (session&&isCoopOpen156(session)&&serverExpiry&&serverExpiry*1000>Date.now()) {
   invalidateExpiry=window.setTimeout(()=>{if(tokenNow)void refreshCoop156(tokenNow);},Math.min(2_147_483_647,serverExpiry*1000-Date.now()+1000));
 }
}
export function clearCoop156() {
 read?.abort();read=undefined;queued=false;seen=undefined;tokenNow=undefined;generation++;
 window.clearTimeout(invalidateExpiry);
 useCoop156.setState({enabled:false,session:null,regions:undefined,visible:false,busy:false,error:undefined});
}
function setToken(token:string) {
 if(token===tokenNow)return;
 clearCoop156();tokenNow=token;
}
export async function refreshCoop156(token:string,notify=false,invalidate=false) {
 if(!isForeground136())return;
 setToken(token);
 if(read||useCoop156.getState().busy){queued ||= invalidate||notify;return;}
 const controller=read=new AbortController(), revision=generation;
 const timer=window.setTimeout(()=>controller.abort(),6500);
 try {
   const result=await request<Envelope>("/coop156",token,undefined,controller.signal);
   if(token===tokenNow&&revision===generation&&!controller.signal.aborted&&isForeground136()){
     apply(result);
     if(notify)useCoop156.setState({error:undefined});
   }
 } catch(error) {
   if(notify&&token===tokenNow&&revision===generation){
     useCoop156.setState({error:error instanceof Error?error.message:"Не удалось сверить пути."});
   }
 } finally{
   window.clearTimeout(timer);
   if(read===controller){read=undefined;if(queued){queued=false;void refreshCoop156(token);}}
 }
}
export function hideCoop156(){useCoop156.setState({visible:false,error:undefined});}
export function reopenCoop156(){useCoop156.setState({visible:true});}
export function markCoopOffline156(id:string) {
 const state=useCoop156.getState();
 if(state.session?.partner.id===id&&state.session.partner.online)useCoop156.setState({session:{...state.session,partner:{...state.session.partner,online:false}}});
}

async function mutate(token:string,path:string,body:object){
 setToken(token);
 if(useCoop156.getState().busy)return false;
 generation++;
 read?.abort();read=undefined;
 useCoop156.setState({busy:true,error:undefined});
 const controller=new AbortController(), revision=generation;
 const timer=window.setTimeout(()=>controller.abort(),6500);
 try{
   const result=await request<Envelope>(path,token,body,controller.signal);
   if(token!==tokenNow||revision!==generation)return false;
   apply(result);
   return true;
 } catch(error) {
   if(token===tokenNow&&revision===generation) {
     useCoop156.setState({error:controller.signal.aborted?"Ответ не получен. Сверь запись, не повторяя ход.":error instanceof Error?error.message:"Не удалось отправить решение."});
     queued=true;
   }
   return false;
 } finally {
   window.clearTimeout(timer);
   if(token===tokenNow&&revision===generation) {
     useCoop156.setState({busy:false});
     if(queued){queued=false;void refreshCoop156(token);}
   }
 }
}
export async function inviteCoop156(token:string,targetId:string,regionId:string) {
 const accepted=await mutate(token,"/coop156/invite",{targetId,regionId});
 if(accepted)reopenCoop156();
 return accepted;
}
export function commandCoop156(token:string,session:CoopSession,action:CoopAction,choice?:string){
 return mutate(token,"/coop156/command",{sessionId:session.id,stage:session.stage,action,...(choice?{choice}:{})});
}
