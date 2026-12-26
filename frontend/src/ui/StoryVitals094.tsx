import "./storyTravel094.css";
import {EnergyIcon220} from "./Art220";

export type StoryVitals094 = {hp:number;maxHp:number;stamina:number;maxStamina:number};
export function StoryMeters094({vitals}:{vitals?:StoryVitals094}){
 if(!vitals)return null; // older API remains compatible; never display fake values
 const entries=[{name:"Здоровье",glyph:"♥",value:vitals.hp,max:vitals.maxHp},
  {name:"Силы",glyph:"✦",value:vitals.stamina,max:vitals.maxStamina}];
 return <div className="story094-vitals" aria-label="Состояние героя">
  {entries.map(({name,glyph,value,max})=><div key={name}>
   <span aria-hidden="true">{name==="Силы"?<EnergyIcon220 size={16}/>:glyph}</span><progress aria-label={name} value={value} max={Math.max(1,max)}/>
   <b>{value}/{max}</b>
  </div>)}
 </div>;
}
