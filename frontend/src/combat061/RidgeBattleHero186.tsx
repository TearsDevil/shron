import {lazy,Suspense,useLayoutEffect,useRef,useState,type ReactNode} from "react";
import {rigModel179d} from "./hero179dModel";
import type {Hero179dCue,Hero179dKit} from "./hero179d";
import {ridgeFoes186,ridgeHeroLayout186,validRidgeFoe186} from "./ridgeHeroLayout186";
import {contentAsset147} from "../art/contentAssets147";
import type {HeroIdentity} from "./heroArt063";

const Rig=lazy(()=>import("./hero179d").then(m=>({default:m.HeroRig179d})));
export function canRidgeHero186(identity:HeroIdentity,enemy:string|undefined,kit:Hero179dKit|undefined){
 return !!kit&&!!rigModel179d(identity.model,identity.preset)&&validRidgeFoe186(enemy);
}
export function RidgeExactFallback186({identity}:{identity:HeroIdentity}){
 return <div className="battle098-ridge-actor"><i/><div><img src={contentAsset147(`/assets/0.3.0/characters/${identity.preset}.png`)} alt="" decoding="async"/></div></div>;
}
type P={identity:HeroIdentity;enemy?:string;name:string;kit?:Hero179dKit;cue?:Hero179dCue;light:boolean;fallback:ReactNode;legacy:ReactNode};
export function RidgeBattleHero186(p:P){
 const host=useRef<HTMLDivElement>(null),[layout,setLayout]=useState<ReturnType<typeof ridgeHeroLayout186>>();
 const exact=canRidgeHero186(p.identity,p.enemy,p.kit);
 useLayoutEffect(()=>{
  if(!exact||!validRidgeFoe186(p.enemy)||!host.current)return;
  const node=host.current,enemy=p.enemy,scene=node.parentElement?.querySelector(".ridge-art");
  if(!scene)return;
  const measure=()=>{
   const r=node.getBoundingClientRect();
   const selectors=".ridge-sprite-"+ridgeFoes186[enemy].kind;
   const foe=Array.from(scene.querySelectorAll<HTMLElement>(selectors)).find(x=>!x.hidden&&x.getBoundingClientRect().width>0);
   if(!foe||!r.width||!r.height)return;
   const box=foe.getBoundingClientRect();
   const next=ridgeHeroLayout186(r.width,r.height,enemy,{x:box.left-r.left,y:box.top-r.top,width:box.width,height:box.height},foe.tagName==="CANVAS");
   setLayout(old=>JSON.stringify(old)===JSON.stringify(next)?old:next);
  };
  measure();
  const resize=typeof ResizeObserver==="undefined"?null:new ResizeObserver(measure);
  resize?.observe(node);resize?.observe(scene);
  // Only observe foe layout changes (not the hero canvas or animation ticks).
  const observer=new MutationObserver(measure);
  observer.observe(scene,{childList:true,subtree:true,attributes:true,attributeFilter:["style","hidden","class"]});
  return()=>{resize?.disconnect();observer.disconnect();};
 },[exact,p.enemy]);
 if(!exact)return <>{p.legacy}</>;
 return <div ref={host} className="ridge-hero126" data-ridge186-hero={p.identity.preset}>
  {layout?<Suspense fallback={p.fallback}><Rig model={p.identity.model} preset={p.identity.preset} name={p.name} kit={p.kit}
   {...layout} cue={p.cue} light={p.light} facing={1} fallback={p.fallback}/></Suspense>:p.fallback}
 </div>;
}
