import type {ResidentPublic} from "../types/game";
import React from "react";

export const art = "/assets/0.3.0/";
export type Point = [number,number];
export const feet = ([x,y]:Point) => ({left:x/5.4+"%",top:y/9.6+"%"});

type Props = {
  room:string; flags:string[]; preset?:string; target?:string; position:Point;
  hero:React.RefObject<HTMLDivElement>; walking:boolean; night:boolean;
  others:ResidentPublic[];done:boolean; move:(action:string,goal?:Point)=>void; interact:()=>void; label?:string;
};

export function LivingWorldStage({others,room,flags,preset,target,position,hero,walking,night,done,move,interact,label}:Props) {
  const lit = done || flags.includes("stove_lit");
  const cellar = room === "cellar_1";
  const open = false;
  const look = (preset || "preset_m_wanderer_0").slice(0,-2);
  // The supplied room backgrounds already contain the furniture.
  const object = (id:string, x:number,y:number,width:number,height:number) =>
    (target===id || (done && id!=="south_east")) && <button className={"fixture "+id} style={{...feet([x,y]),width:width/5.4+"%",height:height/9.6+"%"}}
      aria-label={done?id:label} onClick={e=>{e.stopPropagation();done?move(({stairs:"up",workbench:"bench",hatch_stand:"down"} as Record<string,string>)[id]||id):interact()}}><span>◆</span></button>;
  return <div className="hearth-scene" onClick={e=>{if(done){const b=e.currentTarget.getBoundingClientRect();move("walk",[(e.clientX-b.left)*540/b.width,(e.clientY-b.top)*960/b.height])}}}>
    <img className="layer" src={art+"rooms/"+room+"/bg_clean.png"} alt=""/>
    {cellar ? <>
      {object("workbench",151,710,200,124)}
      {object("stairs",300,310,105,156)}
    </> : <>
      {object("door",478,583,91,198)}
      {object("stove",107,550,106,107)}
      {object("chest",246,567,106,88)}
      {object("hatch_stand",303,684,167,66)}
      {object("south_east",396,810,120,74)}
      {target==="south_east" && <span className="wood">🪵</span>}
      {lit && <img className="flames" src={art+"effects/fire_0.png"} alt=""/>}
      {open && <div className="mist">Заросшая опушка</div>}
      <img className="layer" src={art+"rooms/izba/"+(night?"shadow_night":"light_day")+".png"} alt=""/>
      {lit && <img className="layer fire-glow" src={art+"rooms/izba/light_stove_warm.png"} alt=""/>}
      <img className="elder" src={art+"characters/elder_idle_0.png"} alt="Борислав"/>
    </>}
    {done && others.filter(r=>r.pos_y>=.64 && r.pos_y<=.9).map(r=><div className="traveller neighbor" key={r.id} style={feet([r.pos_x*540,r.pos_y*960])}><small>{r.name}</small><img alt="" src={art+"characters/"+(r.appearance?.preset||"preset_m_hunter_0")+".png"}/></div>)}
    <div className="traveller" ref={hero} style={feet(position)}>
      <img src={art+"characters/"+look+(walking?"_walk_0":"_0")+".png"} alt=""/>
      <img className={walking?"walk":"idle"} src={art+"characters/"+look+(walking?"_walk_1":"_idle_1")+".png"} alt=""/>
    </div>
  </div>
}
