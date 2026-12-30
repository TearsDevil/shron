import {useState} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {useForeground136} from "../lifecycle/foreground136";
export const buffy246ArtEnabled=import.meta.env.VITE_SHRON246_PRIVATE_ART==="1";
export type BuffyPortrait246={src:string;name:string};
export type BuffyMotif246={src:string;label:string};
const portraitNames=["kuzmich","ustinya","pustodom","pelageya","savva","mouse-lawyer","luka","tikhon","ulyana"] as const;
const portraits=new Set<string>(portraitNames.map(n=>`/assets/buffy246/npc-${n}.webp`));
const motifs=new Set<string>(["/assets/buffy246/golden-thread-r2.webp","/assets/buffy246/ninth-life.webp"]);
const nights=new Set<string>(Array.from({length:4},(_,i)=>`/assets/buffy246/night-${i}.webp`));
const portraits346=new Set(["varvara","lavr","praskovya","aglaya","efimiya"].map(n=>"/assets/art346-private/npc/"+n+".webp"));
export const knownBuffyPortrait246=(p?:BuffyPortrait246):p is BuffyPortrait246=>!!p&&typeof p.name==="string"&&((buffy246ArtEnabled&&portraits.has(p.src))||(import.meta.env.VITE_SHRON346_PRIVATE_ART==="1"&&portraits346.has(p.src)));
export const knownBuffyMotif246=(p?:BuffyMotif246):p is BuffyMotif246=>buffy246ArtEnabled&&!!p&&motifs.has(p.src)&&typeof p.label==="string";
export const knownBuffyNight246=(p?:string):p is string=>buffy246ArtEnabled&&!!p&&nights.has(p);
// IDs and names are already-known data from the native current scene/receipt.
// This helper does not map story stages to assets; no future content guessed.
export function BuffyPortrait246({portrait}:{portrait?:BuffyPortrait246}){
 const foreground=useForeground136(),[failed,setFailed]=useState(false);
 if(!foreground||failed||!knownBuffyPortrait246(portrait))return null;
 return <figure className="buffy246-npc-portrait" data-buffy246-npc={portrait.src}>
  <img src={contentAsset147(portrait.src)} alt={portrait.name} width={512} height={512} decoding="async" onError={()=>setFailed(true)}/>
  <figcaption>{portrait.name}</figcaption>
 </figure>;
}
export function BuffyMotif246({motif}:{motif?:BuffyMotif246}){
 const foreground=useForeground136(),[failed,setFailed]=useState(false);
 if(!foreground||failed||!knownBuffyMotif246(motif))return null;
 return <figure className="buffy246-motif" data-buffy246-motif={motif.src}>
  <img src={contentAsset147(motif.src)} alt={motif.label} width={96} height={96} loading="lazy" decoding="async" onError={()=>setFailed(true)}/><figcaption>{motif.label}</figcaption>
 </figure>;
}
