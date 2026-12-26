import {useState,type ReactNode} from "react";
import {contentAsset147} from "../art/contentAssets147";
import "./art220.css";

export const art220Enabled=import.meta.env.VITE_SHRON220_PRIVATE_ART==="1";
export type Icon220="walk"|"inspect"|"hand"|"talk"|"home"|"craft"|"weapon"|"wood"|"repair"|"tailor"|"herb"|"cook"|"recipe"|"mastery"|"energy"|"compare"|"track"|"chat"|"favorite"|"write";

/** A real standalone sprite, not an atlas-sized hidden image. An existing icon
 * stays available in the public build, and on asset download/decode failure. */
export function Art220({name,fallback,className="",size=32}:{name:Icon220;fallback?:ReactNode;className?:string;size?:number}){
 const [failed,setFailed]=useState<Icon220>();
 const new221=name==="favorite"||name==="write";
 if(!art220Enabled||(new221&&import.meta.env.VITE_SHRON221_PRIVATE_ART!=="1")||failed===name)return <>{fallback}</>;
 return <img key={name} className={("art220-icon "+className).trim()} data-art220={name}
   src={contentAsset147("/assets/"+(new221?"shron221-private":"shron220-private")+"/ui/"+name+".webp")}
   width={size} height={size} decoding="async" alt="" aria-hidden="true" onError={()=>setFailed(name)}/>;
}

/** Gold lightning denotes stamina everywhere, even without private art. */
export function EnergyIcon220({className="",size=20}:{className?:string;size?:number}){
 return <Art220 name="energy" size={size} className={className} fallback={
  <svg aria-hidden="true" className={("art220-icon energy220-fallback "+className).trim()} width={size} height={size} viewBox="0 0 24 24">
   <path fill="#e7ba4a" stroke="#6b4820" strokeWidth="1.15" strokeLinejoin="round" d="M13.8 1.5 4.2 13.7h7l-1.6 8.8 10.2-13h-7.4z"/>
  </svg>}/>;
}
