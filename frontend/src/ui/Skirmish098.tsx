import {useState} from "react";
import leechArt from "../combat061/art/e3/pilot_leech-idle.webp";
import {TravelIcon} from "./TrailIcon095";
import "./skirmish098.css";

// The Shishiga image shipped with the public Bestiary release.
const shishigaArt="/assets/bestiary084-private/encounter_shishiga.webp";
const portraits:Record<string,string>={"шишига":shishigaArt,"болотные пиявочники":leechArt,"пиявочник":leechArt};
export function Skirmish098({name,hp,className}:{name?:string;hp:number;className?:string}){
 const [failed,setFailed]=useState<string>();
 const label=name?.trim()||"Шишига";
 const art=portraits[label.toLocaleLowerCase("ru")];
 return <div className={"skirmish098"+(className?" "+className:"")} role="group" aria-label="Столкновение">
   <div className="skirmish098-foe">
    {art&&art!==failed?<img key={art} src={art} alt="" decoding="async" onError={()=>setFailed(art)}/>
     :<span aria-hidden="true"><TravelIcon name="blade"/></span>}
   </div>
   <div className="skirmish098-caption">
    <h2>{label}</h2><span className="skirmish098-hp" aria-label={"Здоровье противника: "+hp}><i aria-hidden="true">♥</i> {hp}</span>
   </div>
 </div>;
}
