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

export function savedPortrait097(preset?:string,gender?:"FEMALE"|"MALE"){
 const saved=preset&&Object.hasOwn(portraits,preset)?portraits[preset]:null;
 return saved&&(!gender||saved.gender===gender)?"/assets/0.3.0/portraits/"+saved.asset+".png":undefined;
}

export function EquipmentHero097({preset,gender,silhouette}:{preset?:string;gender?:"FEMALE"|"MALE";silhouette?:string|null}){
 const [failed,setFailed]=useState(false);
 const [fallbackFailed,failFallback]=useState(false);
 const saved=preset&&Object.hasOwn(portraits,preset)?portraits[preset]:null;
 const portrait=saved&&(!gender||saved.gender===gender)&&!failed?saved.asset:null;
 return <div className="kit-figure">
   {portrait?<figure className="kit-hero097">
     <div><img src={"/assets/0.3.0/portraits/"+portrait+".png"} alt="Портрет героя" width={256} height={256}
       decoding="async" onError={()=>setFailed(true)}/></div>
     <figcaption>Облик героя</figcaption>
   </figure>:<span className="kit-silhouette" role="img" aria-label="Силуэт экипировки">
     {silhouette&&!fallbackFailed&&<img src={silhouette} alt="" decoding="async" onError={()=>failFallback(true)}/>}
   </span>}
 </div>;
}
