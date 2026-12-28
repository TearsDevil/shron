import {useState} from "react";
import {rarity160} from "./rarity160";
import "./rarity160.css";

// Static paths are included only when present in the content-addressed build.
// Unapproved/missing packs cause no request; plain color and label remain valid.
const assets={
 COMMON:"/assets/160-rarity/common.webp",UNCOMMON:"/assets/160-rarity/uncommon.webp",
 RARE:"/assets/160-rarity/rare.webp",EPIC:"/assets/160-rarity/epic.webp",
 LEGENDARY:"/assets/160-rarity/legendary.webp",MYTHIC:"/assets/160-rarity/mythic.webp",RELIC:"/assets/160-rarity/relic.webp",
};
function Frame({src}:{src:string}){
 const [failed,fail]=useState(false);
 if(failed)return null;
 return <span className="rarity160-frame" aria-hidden="true"><img src={src} alt="" decoding="async" loading="lazy"
 onError={()=>fail(true)}/></span>;
}
export function RarityArt160({rarity}:{rarity?:string}){
 const level=rarity160(rarity);
 if(!level||level==="TRASH")return null;
 // The new outer frames never reduce the inner illustration to 65%.
 if(import.meta.env.VITE_SHRON256_PRIVATE_ART==="1"&&["COMMON","UNCOMMON","RARE","LEGENDARY"].includes(level))return null;
 const src=assets[level];
 if(!src.startsWith("/assets/by-content/")&&!(import.meta.env.DEV&&import.meta.env.VITE_SHRON_RARITY160_ART==="1"))return null;
 return <Frame key={src} src={src}/>;
}
