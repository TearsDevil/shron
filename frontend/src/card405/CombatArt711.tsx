import {useState} from "react";
import type {CombatCue711} from "./art711";

export function CombatArt711({cue}:{cue:CombatCue711}){
 const [loaded,setLoaded]=useState(false);
 const url=import.meta.env.BASE_URL+"assets/combat-vfx711/"+cue.kind+".webp";
 return <span aria-hidden="true" className="card711-vfx" data-art711-cue={cue.kind} data-side711={cue.side} data-loaded711={loaded}>
  <img src={url} alt="" decoding="async" onLoad={()=>setLoaded(true)} onError={()=>setLoaded(false)}/>
 </span>;
}
