import type {ResidentPublic} from "../types/game";
import React from "react";

export const art = "/assets/0.3.0/";
export type Point = [number,number];
export const placement = ([x,y]:Point) => ({
  ...feet([x,y] as Point), zIndex:Math.round(y),
  transform:"translate(-50%,-100%) scale("+Math.max(.84,Math.min(1.12,.84+(y-600)/940))+")"
});
export const feet = ([x,y]:Point) => ({left:x/5.4+"%",top:y/9.6+"%"});

type Props = {
  descending:boolean; chestOpen:boolean; fire?:string; broken:boolean; room:string; flags:string[]; preset?:string; target?:string; position:Point;
  hero:React.RefObject<HTMLDivElement>; walking:boolean; night:boolean;
  others:ResidentPublic[];done:boolean; move:(action:string,goal?:Point)=>void; interact:()=>void; label?:string;
};

export function LivingWorldStage({descending,chestOpen,fire,broken,others,room,flags,preset,target,position,hero,walking,night,done,move,interact,label}:Props) {
  const lit = done ? fire==="burning" || fire==="dying" : flags.includes("stove_lit");
  const cellar = room === "cellar_1";
  const titles:Record<string,string>={bed:"Отдохнуть на лежанке",door:"Дверь",stove:"Печь",chest:"Общий ларь",hatch_stand:"Спуститься",stairs:"Подняться",workbench:"Верстак"};
  const look = (preset || "preset_m_wanderer_0").slice(0,-2);
  const [frame,change]=React.useState(0);
  React.useEffect(()=>{
    change(0);
    if(matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    const interval=window.setInterval(()=>change(i=>1-i),walking?180:1150);
    return ()=>clearInterval(interval);
  },[walking,look]);
  const layered=done&&!cellar;

  const stove=["burning","dying","prepared","damaged"].includes(fire||"")?fire:"cold";
  const layers:Record<string,string>={bed:"bed",door:"door",stove:stove||"cold",chest:chestOpen?"open":"chest",hatch_stand:"hatch"};
  const roomArt = (id:string) => {
    if(id==="hatch_stand")return "/assets/0511/"+(descending&&walking?"descent":"closed")+".webp";
    if(cellar) return "/assets/056/"+id+".png";
    return (id==="chest"?"/assets/056/":"/assets/052/")+layers[id]+".png";
  };
  const object = (id:string, x:number,y:number,width:number,height:number) =>
    (target===id || (done && id!=="south_east")) && <button className={"fixture "+id+(target===id?" focus":"")} style={{...feet([x,y]),zIndex:(layered||cellar)?(id==="hatch_stand"?1:y):undefined,width:width/5.4+"%",height:height/9.6+"%"}}
      aria-label={done?titles[id]:label} onClick={e=>{e.stopPropagation();done?move(({stairs:"up",workbench:"bench",hatch_stand:"down"} as Record<string,string>)[id]||id):interact()}}>{(cellar||(layered&&layers[id]))&&<>
        <img className="prop" alt="" src={roomArt(id)}/>
        {id==="stove"&&lit&&<span className="flames"/>}
        {id==="door"&&broken&&<img className="splinters" src="/assets/042/broken.webp" alt="Дверь выбита"/>}
      </>}</button>;
  return <div data-fire={done?fire:undefined} className={["hearth-scene",layered?"layered":"",cellar?"workshop":"izba",night?"night":"day"].join(" ")} onClick={e=>{if(done){const b=e.currentTarget.getBoundingClientRect();move("walk",[(e.clientX-b.left)*540/b.width,(e.clientY-b.top)*960/b.height])}}}>
    <img className="layer" src={cellar?"/assets/056/vault.jpg":layered?"/assets/052/"+(night?"night":"day")+".jpg":art+"rooms/"+room+"/bg_clean.png"} alt=""/>
    {cellar ? <>
      <img className="vault-arch" alt="" src="/assets/056/arch.png"/>
      <span className="forge-light" aria-hidden="true"/>
      {object("stairs",243,735,228,203)}
      {object("workbench",120.5,786,181,178)}
    </> : <>
      {layered ? <>
        <img className="rafters" src="/assets/0511/rafters.webp" alt=""/>
        <img className="wall-herbs" src="/assets/0511/herbs.webp" alt=""/>
        <img className="woodpile" src="/assets/0511/woodpile.webp" alt=""/>
        {object("bed",97,852,208,161)}
        {object("door",448,612,119,210)}
        {object("stove",91,632,182,262)}
        {object("chest",261,696,108,104)}
        {object("hatch_stand",290,798,152,99)}
      </> : <>
      {object("door",478,583,91,198)}
      {object("stove",107,550,106,107)}
      {object("chest",246,567,106,88)}
      {object("hatch_stand",303,684,167,66)}</>}
      {object("south_east",396,810,120,74)}
      {target==="south_east" && <img className="wood" alt="" src="/assets/041/raw_firewood.webp"/>}
      {!layered && lit && <img className="flames" src={art+"effects/fire_0.png"} alt=""/>}
      {lit && <div className="sparks" aria-hidden="true"><i/><i/><i/></div>}
      {!layered && <img className="layer" src={art+"rooms/izba/"+(night?"shadow_night":"light_day")+".png"} alt=""/>}
      {layered && lit && <span className="warm-pool"/>}
      {!layered && lit && <img className="layer fire-glow" src={art+"rooms/izba/light_stove_warm.png"} alt=""/>}
      <img style={{zIndex:layered?659:681}} className="elder" src={art+"characters/elder_idle_0.png"} alt="Борислав"/>
    </>}
    <div className="dusk"/>
    {done && others.map(r=><Neighbor key={r.id} r={r}/>)}
    <div className="traveller" ref={hero} style={placement(position)}>
      <img data-walking={walking} src={art+"characters/"+look+
        (walking?"_walk_"+frame:frame?"_idle_1":"_0")+".png"} alt=""/>
    </div>
  </div>
}

function Neighbor({r}:{r:ResidentPublic}){
  const ref=React.useRef<HTMLDivElement>(null);
  const [frame,setFrame]=React.useState(0);
  const walk=r.walk;
  React.useLayoutEffect(()=>{
    if(!walk||!ref.current||!walk.ms||matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    const {path,ms}=walk;
    let distance=0;
    const frames=path.map(([x,y],i)=>{
      if(i)distance+=Math.hypot(x-path[i-1][0],y-path[i-1][1]);
      return {...placement([x,y]),offset:distance};
    });
    if(!distance)return;
    frames.forEach(f=>f.offset/=distance);
    const motion=ref.current.animate(frames,{duration:ms,fill:"forwards"});
    const timer=window.setInterval(()=>setFrame(f=>1-f),170);
    return ()=>{clearInterval(timer);motion.cancel()};
  },[walk]);
  const preset=r.appearance?.preset||"preset_m_hunter_0";
  const left=walk&&walk.path[0][0]>walk.path[walk.path.length-1][0];
  return <div className="traveller neighbor" data-away={!!r.away} data-chill={r.has_chill} ref={ref} style={placement([r.pos_x*540,r.pos_y*960])}>
    <small>{r.name}{r.has_chill?" · озноб":""}{r.away?" · отошёл":!walk&&r.activity?" · "+r.activity:""}</small>
    <img style={{transform:left?"scaleX(-1)":undefined}} alt="" src={art+"characters/"+(walk?preset.slice(0,-2)+"_walk_"+frame:preset)+".png"}/>
  </div>
}
