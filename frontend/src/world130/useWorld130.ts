import {useEffect,useState} from "react";
import {request} from "../api/client";
import {delayConditions130,readConditions130,type Conditions130} from "./conditions";

/** The story response seeds this view; later clock checks neither read nor mutate a save. */
export function useWorld130(token:string,seed:unknown){
 const [clock,setClock]=useState<Conditions130>();
 useEffect(()=>{
  let stopped=false,timer:number|undefined,nextCheck=0,flight:AbortController|undefined;
  const arm=(ms:number)=>{
   window.clearTimeout(timer);
   nextCheck=Date.now()+ms;
   if(!document.hidden)timer=window.setTimeout(tick,ms);
  };
  async function tick(){
   if(stopped||document.hidden||flight)return;
   if(!navigator.onLine){arm(30_000);return;}
   const controller=flight=new AbortController();
   const timeout=window.setTimeout(()=>controller.abort(),6000);
   try{
    const next=readConditions130(await request<unknown>("/v030/world",token,undefined,controller.signal));
    if(stopped)return;
    if(controller.signal.aborted){arm(60_000);return;}
    if(next){setClock(next);arm(delayConditions130(next.refreshIn));}
    else arm(60_000);
   }catch{
    if(!stopped)arm(60_000);
   }finally{
    window.clearTimeout(timeout);
    if(flight===controller)flight=undefined;
   }
  }
  const wake=()=>{
   window.clearTimeout(timer);
   if(document.hidden)return;
   const left=nextCheck-Date.now();
   if(left<=0)void tick();
   else timer=window.setTimeout(tick,left);
  };
  const initial=readConditions130(seed);
  if(!initial){setClock(undefined);return;}
  setClock(initial);arm(delayConditions130(initial.refreshIn));
  document.addEventListener("visibilitychange",wake);
  window.addEventListener("online",wake);
  return()=>{
   stopped=true;flight?.abort();
   window.clearTimeout(timer);
   document.removeEventListener("visibilitychange",wake);
   window.removeEventListener("online",wake);
  };
 },[token,seed]);
 return clock;
}
