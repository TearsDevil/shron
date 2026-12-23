import {useEffect,useState} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {leshyArt179} from "./leshy179";
import "./heroBody179.css";

// Exact starter presets admitted by characters_030.json. A missing or
// incompatible saved identity never selects a different person's body.
export const heroPresets179={
 preset_m_hunter_0:"MALE",preset_m_wanderer_0:"MALE",preset_m_guardsman_0:"MALE",preset_m_fisherman_0:"MALE",
 preset_f_herbalist_0:"FEMALE",preset_f_craftsman_0:"FEMALE",preset_f_fisher_0:"FEMALE",preset_f_scout_0:"FEMALE",preset_f_leatherworker_0:"FEMALE",
} as const;
export type HeroPreset179=keyof typeof heroPresets179;
export type HeroBodySpec179={src:string;width:number;height:number;ground:[number,number];gender:"MALE"|"FEMALE";sha256:string;bytes:number};
export type HeroBodies179=Partial<Record<HeroPreset179,HeroBodySpec179>>;
const dir="/assets/hero179c/";
const object=(value:unknown):value is Record<string,unknown>=>!!value&&typeof value==="object"&&!Array.isArray(value);
export function canonicalHero179(model?:string,preset?:string):HeroPreset179|undefined{
 if(!preset||!Object.hasOwn(heroPresets179,preset))return;
 const key=preset as HeroPreset179;
 return model?.toUpperCase()===heroPresets179[key]?key:undefined;
}
export function normalizeHeroBodies179(raw:unknown):HeroBodies179|null{
 if(!object(raw)||raw.version!==1||!object(raw.bodies))return null;
 const result:HeroBodies179={};
 for(const [preset,body] of Object.entries(raw.bodies)){
  if(!Object.hasOwn(heroPresets179,preset)||!object(body))return null;
  const key=preset as HeroPreset179;
  if(key!=="preset_m_wanderer_0"&&key!=="preset_f_scout_0")return null; // only the two approved derivatives
  if(body.src!=="body_"+key+".webp"||body.gender!==heroPresets179[key]||typeof body.sha256!=="string"||!/^[a-f0-9]{64}$/i.test(body.sha256)||
     typeof body.width!=="number"||typeof body.height!=="number"||!Number.isInteger(body.width)||!Number.isInteger(body.height)||
     body.width<=0||body.width>768||body.height<=0||body.height>768||typeof body.bytes!=="number"||!Number.isInteger(body.bytes)||body.bytes<=0||body.bytes>256*1024||
     !Array.isArray(body.ground)||body.ground.length!==2||!body.ground.every((n:unknown)=>typeof n==="number"&&Number.isInteger(n))||
     body.ground[0]<=0||body.ground[0]>=body.width||body.ground[1]<=0||body.ground[1]>=body.height)return null;
  result[key]=body as HeroBodySpec179;
 }
 return Object.keys(result).length?result:null;
}
// One manifest read per mounted scene, demand-loaded. No singleton image or
// texture cache, extra animation clock or fetch on each confirmed turn.
export function useHeroBodies179(enabled=true){
 const [bodies,setBodies]=useState<HeroBodies179>();
 useEffect(()=>{
  if(!enabled||!leshyArt179){setBodies(undefined);return;}
  const ac=new AbortController();
  const timer=window.setTimeout(()=>ac.abort(),6500);
  void (async()=>{
   try{
    const response=await fetch(contentAsset147(dir+"manifest.json"),{signal:ac.signal});
    if(!response.ok||!response.headers.get("content-type")?.includes("json"))return;
    const valid=normalizeHeroBodies179(await response.json());
    if(valid&&!ac.signal.aborted)setBodies(valid);
   }catch{/* Saved identity remains represented honestly on failure. */}
   finally{window.clearTimeout(timer);}
  })();
  return()=>{ac.abort();window.clearTimeout(timer);};
 },[enabled]);
 return bodies;
}

type Props={
 model?:string;preset?:string;name:string;spec?:HeroBodySpec179;left:number;ground:number;height:number;
 down?:boolean;rooted?:boolean;className?:string;
};
/** Neutral derivatives show the exact saved base appearance, never pretend a
 * coat, weapon or shield is fitted. The old painted profession sprite is an
 * explicitly labelled identity reference (with its baked props), not the
 * active combat actor. The real entry equipment is shown separately.
 * No fabricated fall or whole-body stretching. */
export function HeroBody179({model,preset,name,spec,left,ground,height,down,rooted,className=""}:Props){
 const key=canonicalHero179(model,preset);
 const body=key&&spec?.src==="body_"+key+".webp"&&spec.gender===heroPresets179[key]?spec:undefined;
 const [loaded,setLoaded]=useState<{url:string;spec:HeroBodySpec179}>();
 const [failedRef,setFailedRef]=useState<string>();
 useEffect(()=>{
  if(!body)return;
  const ac=new AbortController();let url:string|undefined;
  const timer=window.setTimeout(()=>ac.abort(),6500);
  void (async()=>{
   try{
    const response=await fetch(contentAsset147(dir+body.src),{signal:ac.signal});
    if(!response.ok||!response.headers.get("content-type")?.startsWith("image/webp"))return;
    const bytes=await response.arrayBuffer();
    if(bytes.byteLength!==body.bytes)return;
    const hash=await crypto.subtle.digest("SHA-256",bytes);
    if(Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,"0")).join("")!==body.sha256.toLowerCase()||ac.signal.aborted)return;
    url=URL.createObjectURL(new Blob([bytes],{type:"image/webp"}));
    const probe=new Image();probe.src=url;await probe.decode();
    if(probe.naturalWidth===body.width&&probe.naturalHeight===body.height&&!ac.signal.aborted)setLoaded({url,spec:body});
   }catch{/* No unchecked image or different person. */}
   finally{window.clearTimeout(timer);}
  })();
  return()=>{ac.abort();window.clearTimeout(timer);if(url)URL.revokeObjectURL(url);};
 },[body]);
 const neutral=body&&loaded?.spec===body?loaded:undefined;
 const reference=key&&failedRef!==key;
 const w=neutral?neutral.spec.width:96,h=neutral?neutral.spec.height:148;
 const gx=neutral?neutral.spec.ground[0]:48,gy=neutral?neutral.spec.ground[1]:144;
 // The reference illustration is a framed identity card, not an actor.
 // Keep broad 96×148 source portraits inside a separate narrow slot.
 const scale=Math.max(.001,Math.min(height/gy,neutral?Infinity:height*.48/w));
 const render=neutral?"neutral":reference?"reference":"unavailable";
 return <div className={"hero-body179 "+className} style={{left,top:ground}} data-hero-preset={key} data-hero-identity={render==="unavailable"?"unavailable":neutral?"exact":"reference"}
   data-hero-render={render} data-hero-equipment="separate" data-hero-down={down||undefined} data-hero-rooted={rooted||undefined} aria-label={name+": "+(neutral?"основной облик, экипировка показана отдельно":reference?"иллюстрация сохранённого облика, не боевой комплект":"нет подтверждённого изображения")}>
  <span className="hero-body179-shadow" style={{width:Math.max(14,height*.35)}} aria-hidden="true"/>
  {neutral?<img className="hero-body179-neutral" src={neutral.url} alt="" width={w} height={h}
     style={{width:w*scale,height:h*scale,left:-gx*scale,top:-gy*scale}} onError={()=>setLoaded(undefined)}/>:
   reference?<div className="hero-body179-reference" style={{width:w*scale,height:h*scale,left:-gx*scale,top:-gy*scale}}>
    <img src={contentAsset147("/assets/0.3.0/characters/"+key+".png")} alt="" width={w} height={h} decoding="async" onError={()=>setFailedRef(key)}/><small>Облик</small>
   </div>:<span className="hero-body179-missing">Облик недоступен</span>}
 </div>;
}
