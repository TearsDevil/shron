import {RarityArt160} from "./RarityArt160";
import {useState} from "react";
import {fallbackIcon234s,nightIcon234t} from "./itemArt234s";
import {contentAsset147} from "../art/contentAssets147";
import type {InventoryItem} from "../types/game";
import "./huntTrophy088.css";

export type TrophyProgress={code:string;name:string;chancePercent:number;misses:number;guaranteedAt:number;owned:number};
export const isHuntTrophy=(item:InventoryItem)=>item.quantity>0&&typeof item.genetics.huntTrophy==="string";
const optIn=import.meta.env.VITE_SHRON_HUNT088_ART==="1";
const verified=new Set([
 "hunt_trophy_wolf_pelt","hunt_trophy_leech_gland","hunt_trophy_bell_raven_feather","hunt_trophy_hunter_bone_hook",
 "hunt_trophy_mavka_wreath","hunt_trophy_guard_shard","hunt_trophy_frost_heart","hunt_trophy_watch_badge",
]);
export function HuntTrophyMark({code,name}:{code:string;name:string}){
 const [failed,fail]=useState<ReadonlySet<string>>(()=>new Set());
 const candidate=optIn&&verified.has(code)?"/assets/hunt088-private/"+code+".webp":undefined;
 const nightExact=code==="hunt_trophy_marsh_light"?nightIcon234t(code,undefined,undefined,import.meta.env.VITE_SHRON234T_PRIVATE_ART==="1"):undefined;
 const candidates=[nightExact,candidate,code==="hunt_trophy_marsh_light"?"/assets/041/glowing_moss.webp":"/assets/055/crest.png"].filter((x):x is string=>!!x);
 const asset=candidates.find(path=>!failed.has(path));
 const url=asset?contentAsset147(asset):fallbackIcon234s(code,"HUNT_TROPHY");
 return <span className="hunt088-trophy-mark"><span className="rarity160-trophy" data-rarity="RARE"><img key={url} alt="" src={url} decoding="async" loading="lazy"
    onError={asset?()=>fail(prev=>new Set([...prev,asset])):undefined}/><RarityArt160 rarity="RARE"/></span><span>{name}</span></span>;
}

export function HuntTrophyProgress({progress}:{progress:TrophyProgress}){
 return <p className="hunt088-trophy-progress"><strong>{progress.name}</strong>
  <span>Шанс за победу: {progress.chancePercent.toLocaleString("ru")}% · получено: {progress.owned}</span>
  <span>Побед без трофея: {progress.misses} · гарантированный трофей на {progress.guaranteedAt}-й</span>
 </p>;
}
