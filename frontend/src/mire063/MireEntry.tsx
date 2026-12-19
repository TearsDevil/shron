import {lazy,Suspense,useLayoutEffect,useRef,useState} from "react";
import {VoicePoint} from "../voices072/VoicePoint";
import {request} from "../api/client";
import type {Mire} from "./api";
import type {StoryTransport} from "./MireStory064";
import "./entry.css";

const load=()=>import("./MireStory064");
const Story=lazy(load);
const entryArt="/assets/060/mire-pile-art022.webp";
let prepared=false;

export function warmMireStory(){
 const connection=(navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string}}).connection;
 if(prepared||connection?.saveData||/2g/.test(connection?.effectiveType??""))return;
 const start=()=>{
  prepared=true;
  void load().catch(()=>{prepared=false;});
  const cover=new Image();cover.fetchPriority="low";cover.src=entryArt;
 };
 if(typeof window.requestIdleCallback==="function"){
  const job=window.requestIdleCallback(start);
  return ()=>window.cancelIdleCallback(job);
 }
 const job=window.setTimeout(start,900);
 return ()=>window.clearTimeout(job);
}

type FirstRead={controller:AbortController;used:boolean;result:Promise<Mire>};

export function MireEntry({token,viewerId,onClose,forced,heroPreset}:{
 token:string;viewerId:string;onClose:()=>void;forced:boolean;heroPreset?:string;
}){
 const first=useRef<FirstRead>();
 const [voiceRevision,setVoiceRevision]=useState(0);
 useLayoutEffect(()=>{
  // While React fetches the lazy journal module, fetch the same player's
  // authoritative snapshot. Never cache across closing/reopening the scene.
  const controller=new AbortController();
  const timeout=window.setTimeout(()=>controller.abort(),12000);
  const result=request<Mire>("/v063/mire",token,undefined,controller.signal)
    .finally(()=>window.clearTimeout(timeout));
  result.catch(()=>{/* The mounted journal presents the actual failure. */});
  first.current={controller,result,used:false};
  return ()=>{controller.abort();first.current=undefined;};
 },[token,viewerId]);
 const transport:StoryTransport={
  async read(signal){
   const job=first.current;
   if(!job||job.used||job.controller.signal.aborted)
    return request<Mire>("/v063/mire",token,undefined,signal);
   job.used=true;
   const abort=()=>job.controller.abort();
   if(signal.aborted)abort();
   else signal.addEventListener("abort",abort,{once:true});
   try{const state=await job.result;setVoiceRevision(state.revision);return state;}finally{signal.removeEventListener("abort",abort);}
  },
  send:(revision,action,options,signal,received)=>request<Mire>("/v063/mire/command",token,{revision,action,...options},signal,received).then(next=>{setVoiceRevision(next.revision);return next;}),
 };
 return <Suspense fallback={<main className="mire-entry-loading" role="status" data-mire-loading>
  <div><img src="/assets/055/crest.png" alt=""/><span>Открываем старую гать…</span>
  {!forced&&<button type="button" onClick={onClose}>В избу</button>}</div>
 </main>}>
  <VoicePoint token={token} ids={["gatekeeper_warning","gatekeeper_return"]} version={voiceRevision} where="mire"/>
  <Story key={viewerId} viewerId={viewerId} onClose={onClose} canCloseWhileLoading={!forced} heroPreset={heroPreset} transport={transport}/>
 </Suspense>;
}
