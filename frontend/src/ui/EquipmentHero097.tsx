import {ApprovedHero099} from "../hero099/HeroRig099";
import {useHeroLook099,useVisualRig099} from "./useHeroLook099";
import {useState} from "react";

// Only legacy portraits for these saved looks, from game_data/characters_030.json.
// Origin portraits are not appearance selections. Cabin sprites have baked-in tools/weapons.
const portraits:Record<string,{asset:string;gender:"FEMALE"|"MALE"}>={
 preset_m_hunter_0:{asset:"portrait_m_hunter",gender:"MALE"},
 preset_m_wanderer_0:{asset:"portrait_m_wanderer",gender:"MALE"},
 preset_m_guardsman_0:{asset:"portrait_m_guardsman",gender:"MALE"},
 preset_m_fisherman_0:{asset:"portrait_m_fisherman",gender:"MALE"},
 preset_f_herbalist_0:{asset:"portrait_f_herbalist",gender:"FEMALE"},
 preset_f_craftsman_0:{asset:"portrait_f_craftsman",gender:"FEMALE"},
 preset_f_fisher_0:{asset:"portrait_f_fisher",gender:"FEMALE"},
 preset_f_scout_0:{asset:"portrait_f_scout",gender:"FEMALE"},
};

export function EquipmentHero097({preset,gender,silhouette}:{preset?:string;gender?:"FEMALE"|"MALE";silhouette?:string|null}){
 const activeLook=useHeroLook099();
 const look=activeLook?.preset===preset&&activeLook?.gender===gender?activeLook:undefined;
 const approved=useVisualRig099(look,"idle");
 const [failed,setFailed]=useState(false);
 const [fallbackFailed,failFallback]=useState(false);
 const saved=preset&&Object.hasOwn(portraits,preset)?portraits[preset]:null;
 const portrait=saved&&(!gender||saved.gender===gender)&&!failed?saved.asset:null;
 return <div className="kit-figure">
   {look&&approved.key&&<ApprovedHero099 key={approved.key} look={look} pose="idle" onReady={approved.onReady} className="kit-hero-rig099"/>}
   {!approved.shown&&(portrait?<figure className="kit-hero097">
     <div><img src={"/assets/0.3.0/portraits/"+portrait+".png"} alt="Портрет героя" width={256} height={256}
       decoding="async" onError={()=>setFailed(true)}/></div>
     <figcaption>Облик героя</figcaption>
   </figure>:<span className="kit-silhouette" role="img" aria-label="Силуэт экипировки">
     {silhouette&&!fallbackFailed&&<img src={silhouette} alt="" decoding="async" onError={()=>failFallback(true)}/>}
   </span>)}
 </div>;
}
