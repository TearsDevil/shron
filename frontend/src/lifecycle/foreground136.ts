import {useSyncExternalStore} from "react";
import {telegramWebApp} from "../telegram.ts";

// Telegram can minimize a Mini App without hiding the WebView. Neither a
// pageshow nor a visibilitychange can cancel a separate Telegram deactivation.
let pageHidden=false, telegramInactive=false;
let bound:ReturnType<typeof telegramWebApp>;
let last=true;
const listeners=new Set<()=>void>();
const videos=new Map<HTMLVideoElement,string>();
const source=(v:HTMLVideoElement)=>v.getAttribute("src")??v.currentSrc;

export function isForeground136(){
  return typeof document==="undefined" || (!document.hidden&&!pageHidden&&!telegramInactive
    && (bound!==undefined||telegramWebApp()?.isActive!==false));
}

function guardVideo(event:Event){
  if(event.target instanceof HTMLVideoElement&&!isForeground136())event.target.pause();
}

function changed(){
  const active=isForeground136();
  if(active===last)return;
  last=active;
  document.documentElement?.toggleAttribute("data-shron-background",!active);
  if(!active){
    for(const v of document.querySelectorAll("video"))if(!v.paused&&!v.ended){
      videos.set(v,source(v));v.pause();
    }
  }else{
    const saved=[...videos];videos.clear();
    for(const [v,src] of saved)if(v.isConnected&&!v.ended&&source(v)===src){
      void v.play().then(()=>{if(!isForeground136()||!v.isConnected)v.pause()}).catch(()=>{});
    }
  }
  for(const notify of [...listeners])notify();
}

const deactivate=()=>{telegramInactive=true;changed()};
const activate=()=>{telegramInactive=false;changed()};
function bindTelegram(){
  const w=telegramWebApp();
  if(w===bound)return;
  unbindTelegram();
  if(!w?.onEvent||!w.offEvent)return;
  bound=w;
  telegramInactive=w.isActive===false;
  try{
    w.onEvent("deactivated",deactivate);
    w.onEvent("activated",activate);
  }catch{unbindTelegram()}
}
function unbindTelegram(){
  try{bound?.offEvent?.("deactivated",deactivate)}catch{}
  try{bound?.offEvent?.("activated",activate)}catch{}
  bound=undefined;
  telegramInactive=false;
}
const ready=()=>{bindTelegram();changed()};
const hide=()=>{pageHidden=true;changed()};
const show=()=>{pageHidden=false;ready()};
function mount(){
  last=true;
  document.addEventListener("visibilitychange",ready);
  document.addEventListener("DOMContentLoaded",ready);
  document.addEventListener("play",guardVideo,true);
  window.addEventListener("load",ready);
  window.addEventListener("pagehide",hide);
  window.addEventListener("pageshow",show);
  ready();
}
function unmount(){
  document.removeEventListener("visibilitychange",ready);
  document.removeEventListener("DOMContentLoaded",ready);
  document.removeEventListener("play",guardVideo,true);
  window.removeEventListener("load",ready);
  window.removeEventListener("pagehide",hide);
  window.removeEventListener("pageshow",show);
  unbindTelegram();
  document.documentElement?.removeAttribute("data-shron-background");
  videos.clear();
  pageHidden=false;
}

export function subscribeForeground136(notify:()=>void){
  const listener=()=>notify();
  listeners.add(listener);
  if(listeners.size===1&&typeof document!=="undefined")mount();
  return ()=>{
    if(listeners.delete(listener)&&listeners.size===0&&typeof document!=="undefined")unmount();
  };
}
export function useForeground136(){
  return useSyncExternalStore(subscribeForeground136,isForeground136,()=>true);
}
