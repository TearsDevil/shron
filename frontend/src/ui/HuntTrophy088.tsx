import {RarityArt160} from "./RarityArt160";
import {useState} from "react";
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
 const [failed,fail]=useState(false);
 const url=optIn&&!failed&&verified.has(code)?"/assets/hunt088-private/"+code+".webp":"/assets/055/crest.png";
 return <span className="hunt088-trophy-mark"><span className="rarity160-trophy" data-rarity="RARE"><img key={url} alt="" src={url} decoding="async" loading="lazy"
    onError={e=>{if(url.endsWith(".webp"))fail(true);else e.currentTarget.hidden=true;}}/><RarityArt160 rarity="RARE"/></span><span>{name}</span></span>;
}

export function HuntTrophyProgress({progress}:{progress:TrophyProgress}){
 return <p className="hunt088-trophy-progress"><strong>{progress.name}</strong>
  <span>Шанс за победу: {progress.chancePercent.toLocaleString("ru")}% · получено: {progress.owned}</span>
  <span>Побед без трофея: {progress.misses} · гарантированный трофей на {progress.guaranteedAt}-й</span>
 </p>;
}
