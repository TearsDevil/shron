import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {memo} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {residentPreset} from "../community152/presence";
import {activityLabel154,type MapPresencePlayer154} from "./presence";
import "./mapResidents.css";

export const MapResidents=memo(function MapResidents({players,onPick}:{players:MapPresencePlayer154[];onPick:(id:string)=>void}){
 if(!players.length)return null;
 return <section className="map154-roster" aria-label="Игроки здесь">
   <h4>Игроки здесь <small>{players.length}</small></h4>
   <ul>{players.map(player=>{
    const preset=residentPreset(player);
    const subtitle=[activityLabel154(player.activity),player.profession?.name].filter(Boolean).join(" · ");
    return <li key={player.id}><button type="button" className="map154-resident" aria-haspopup="dialog"
      data-map-presence-player={player.id} data-map-presence-activity={player.activity??undefined} data-map-presence-preset={preset}
      onClick={()=>onPick(player.id)}>
     <span className="map154-portrait" aria-hidden="true">
     {preset&&<img src={contentAsset147(savedHeroPortrait180(preset)??("/assets/0.3.0/portraits/portrait_"+preset.slice(7,-2)+".png"))}
        width={36} height={36} alt="" decoding="async" loading="lazy"
        onError={e=>{e.currentTarget.hidden=true}}/>}</span>
     <span className="map154-resident-copy"><b>{player.name}</b>{subtitle&&<small>{subtitle}</small>}</span>
    </button></li>;
   })}</ul>
 </section>;
});
