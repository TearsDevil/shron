import type {SanctumState194} from "../ui/Sanctum194";
import "../ui/sanctum194.css";
import type {HerbalistState176} from "../ui/Herbalist176";
import "../ui/herbalist176.css";
import type {SmelteryState174} from "../ui/Smeltery174";
import "../ui/smeltery174.css";
import type {ButcheryState172} from "../ui/Butchery172";
import "../ui/butchery172.css";
import {HearthSigil171} from "../ui/Campaign171";
import {art045} from "../sparks153/art045";
import {contentAsset147} from "../art/contentAssets147.ts";
import {Stride,routes,wakeStride} from "./Stride";
import type {InventoryItem,ResidentPublic} from "../types/game";
import type {Hero179dKit} from "../combat061/hero179d";
import {rigModel179d} from "../combat061/hero179dModel";
import {useLightCombat138} from "../combat061/combatBudget138";
import {WorldHero182} from "./WorldHero182";
import "./roomFigure182.css";
import React from "react";
import {useGameStore} from "../store/useGameStore";
import {elapsedWalk,nearbyResidentRig182,residentInRoom,roomResidentPreset182} from "../community152/presence";
import {ResidentProfile} from "../community152/ResidentProfile";
import {Goods} from "../ui/Artwork";

export const art = "/assets/0.3.0/";
export const cellarArt = {
  backdrop:"/assets/056/vault.jpg", arch:"/assets/056/arch.png",
  stairs:"/assets/056/stairs.png", workbench:"/assets/056/workbench.png",
} as const;

export type Point = [number,number];
export type Resident124Id = "elder"|"savvana"|"velta";
export const resident124Art:Record<Resident124Id,{sprite:string;portrait:string;point:Point}> = {
  elder:{sprite:"elder_idle_0",portrait:"portrait_elder_borislav",point:[61,673]},
  savvana:{sprite:"preset_f_herbalist_0",portrait:"portrait_f_herbalist",point:[464,756]},
  velta:{sprite:"preset_f_craftsman_0",portrait:"portrait_f_craftsman",point:[388,701]},
};
export const placement = ([x,y]:Point) => ({
  ...feet([x,y] as Point), zIndex:Math.round(y),
  transform:"translate(-50%,-100%) scale("+Math.max(.84,Math.min(1.12,.84+(y-600)/940))+")"
});
export const feet = ([x,y]:Point) => ({left:x/5.4+"%",top:y/9.6+"%"});

// A single loading and movement path for the local player and other residents.
function Figure({preset,moving,covered,remote=false}:{preset:string;moving:boolean;covered:boolean;remote?:boolean}){
  const [failed,fail]=React.useState(false);
  if(failed||preset==="preset_f_leatherworker_0")return <img alt="" src={contentAsset147(art+"characters/"+preset+".png")}/>;
  return <span className="facing" aria-hidden="true"><span className="foot-anchor">
    {/* The pose strip is shared/cached by preset. Only the local hero needs a
        live Canvas2D stride; remote movement uses native keyframes. */}
    {!remote&&<Stride preset={preset} covered={covered}/>}
    <img className="poses" data-walking={moving} src={contentAsset147("/assets/0512/"+preset+".webp")} alt="" onError={()=>fail(true)}/>
  </span></span>;
}


// Reuse the room's existing traveller foot and facing element as the
// projection plane. Neither the shared skeleton nor its local gait owns
// coordinates: followRoute and the native y-sort still own world movement.
function RoomFigure182({preset,exactPreset,gender,name,inventory,kit,moving,covered,remote=false,active=true}:{
  preset:string;exactPreset?:string;gender?:string;name?:string;inventory?:readonly InventoryItem[];
  kit?:Hero179dKit;moving:boolean;covered:boolean;remote?:boolean;active?:boolean
}){
  const host=React.useRef<HTMLSpanElement>(null);
  const [size,setSize]=React.useState({width:0,height:0});
  const exact=rigModel179d(gender,exactPreset);
  const eligible=!!exact&&(remote?!!kit:!!inventory);
  React.useLayoutEffect(()=>{
    const node=host.current;
    if(!eligible||!node)return;
    const resize=()=>{
      const width=node.clientWidth,height=node.clientHeight;
      setSize(prior=>prior.width===width&&prior.height===height?prior:{width,height});
    };
    resize();
    if(typeof ResizeObserver==="undefined"){
      window.addEventListener("resize",resize);
      return()=>window.removeEventListener("resize",resize);
    }
    const observer=new ResizeObserver(resize);
    observer.observe(node);
    return()=>observer.disconnect();
  },[eligible]);
  // Unsupported/uncertain identities stay on exactly the established pose
  // strip. The nested fallback for a loading rig is only a CSS pose strip;
  // do not spin up the old Stride canvas concurrently with the shared rig.
  const fallback=<span className="room182-fallback" style={{width:size.width,height:size.height}}>
    <Figure key={preset} preset={preset} moving={moving&&!covered} covered={covered} remote/>
  </span>;
  return <span ref={host} className="facing room182-facing" data-room-hero182={eligible?exactPreset:undefined}
    data-room-hero-remote182={eligible&&remote||undefined}>
    {eligible&&size.width>0&&size.height>0?
      <span className="room182-origin"><WorldHero182 gender={gender} preset={exactPreset} name={name} inventory={inventory} kit={kit}
        height={size.height} moving={moving&&!covered} active={active&&!covered} light={remote} fallback={fallback}/></span>:
      <Figure key={preset} preset={preset} moving={moving&&!covered} covered={covered} remote={remote||eligible}/>}
  </span>;
}

export function followRoute(node:HTMLDivElement,path:Point[],duration:number,elapsed=0){
  const poses=node.querySelector<HTMLElement>(".facing");
  let total=0;
  const frames=path.map(([x,y],i)=>{
    if(i)total+=Math.hypot(x-path[i-1][0],y-path[i-1][1]);
    return {...placement([x,y]),offset:total};
  });
  if(!total||duration<=0)return;
  let sign=poses?.dataset.face==="left"?-1:1;
  const turns=frames.map((frame,i)=>{
    frame.offset/=total;
    const dx=(path[i+1]?.[0]??path[i][0])-path[i][0];
    if(Math.abs(dx)>3)sign=dx<0?-1:1;
    return {offset:frame.offset,transform:"scaleX("+sign+")",easing:"steps(1,end)"};
  });
  const travel=node.animate(frames,{duration,fill:"forwards"});
  if(elapsed>0)travel.currentTime=elapsed;
  const segments=path.slice(1).map(([x,y],i)=>{
    const dx=Math.abs(x-path[i][0]);
    return {offset:frames[i+1].offset,horizontal:dx/(Math.hypot(dx,y-path[i][1])||1)};
  });
  routes.set(node,{travel,length:total,duration,segments});
  wakeStride();
  const release=()=>{if(routes.get(node)?.travel===travel)routes.delete(node)};
  travel.addEventListener("cancel",release,{once:true});
  travel.addEventListener("finish",release,{once:true});
  if(poses){
    const turn=poses.animate(turns,{duration});
    if(elapsed>0)turn.currentTime=elapsed;
    poses.dataset.face=sign===1?"right":"left";
    travel.addEventListener("cancel",()=>turn.cancel(),{once:true});
  }
  return travel;
}

type Props = {
  guideHidden?:boolean; interactionDisabled?:boolean; covered:boolean; descending:boolean; chestOpen:boolean; fire?:string; broken:boolean; room:string; flags:string[]; preset?:string; target?:string; position:Point;
  hero:React.RefObject<HTMLDivElement>; walking:boolean; night:boolean;
  self:string;spirit?:boolean;done:boolean; move:(action:string,goal?:Point)=>void; interact:()=>void; meetElder?:()=>void; elderQuest?:boolean; campaignElder171?:boolean; label?:string;
  floor172?:ButcheryState172;floorTarget172?:string;onFloorGate172?:()=>void;
  floor174?:SmelteryState174;floorTarget174?:string;onFloorGate174?:()=>void;forgeEffect174?:number;
  floor194?:SanctumState194;onFloorGate194?:()=>void;
  floor176?:HerbalistState176;floorTarget176?:string;onFloorGate176?:()=>void;herbalistEffect176?:number;
  visitors?:{id:Resident124Id;name:string;marker:boolean}[];
  greet?:(id:Resident124Id,node:HTMLButtonElement)=>void;
};

export function LivingWorldStage({guideHidden,interactionDisabled,covered,descending,chestOpen,fire,broken,self,spirit,room,flags,preset,target,position,hero,walking,night,done,move,interact,meetElder,elderQuest,campaignElder171,label,visitors,greet,floor172,floorTarget172,onFloorGate172,floor174,floorTarget174,onFloorGate174,forgeEffect174,floor176,floorTarget176,onFloorGate176,herbalistEffect176,floor194,onFloorGate194}:Props) {
  const residents=useGameStore(s=>s.liveResidents??s.snapshot!.residents);
  const local=useGameStore(s=>s.snapshot?.me);
  const [picked,pick]=React.useState<string>();
  const others=done?residents.filter(r=>residentInRoom(r,self,room)):[];
  const profile=covered?undefined:others.find(r=>r.id===picked);
  const sceneCovered=covered||!!profile;
  const constrained=useLightCombat138();
  // The local actor is the only live room ticker. At most one nearby,
  // authoritative remote actor is composed in static/light mode, so an
  // entire hut never mounts all hero atlas sets. Under load retain every
  // resident's exact established sprite and clickable profile instead.
  const nearby=nearbyResidentRig182(others,self,room,position,sceneCovered||constrained);
  React.useEffect(()=>{if(picked&&!profile)pick(undefined);},[picked,profile]);
  const lit = done ? fire==="burning" || fire==="dying" : flags.includes("stove_lit");
  const cellar = room === "cellar_1";
  const butchery=room==="butchery_2";
  const smeltery=room==="smeltery_3";
  const herbalist=room==="herbalist_4";
  const sanctum=room==="sanctum_5";
  const [cauldronHotReady176,setCauldronHotReady176]=React.useState(false);
  React.useEffect(()=>{if(!herbalist)setCauldronHotReady176(false)},[herbalist]);
  const [lidReady,setLidReady]=React.useState(false);
  const [forgeHotReady174,setForgeHotReady174]=React.useState(false);
  React.useEffect(()=>{if(!smeltery)setForgeHotReady174(false)},[smeltery]);
  const titles:Record<string,string>={bed:"Лежанка",door:"Дверь",stove:"Печь",chest:"Общий ларь",hatch_stand:"Спуститься",stairs:"Подняться",workbench:"Верстак"};
  const layered=done&&!cellar&&!butchery&&!smeltery&&!herbalist&&!sanctum;

  const stove=fire==="prepared" || fire==="damaged" ? fire : "cold";
  const layers:Record<string,string>={bed:"bed",door:"door",stove:stove||"cold",chest:chestOpen?"open":"chest",hatch_stand:"hatch"};
  const roomArt = (id:string) => {
    if(id==="hatch_stand")return "/assets/0511/"+(descending&&walking?"descent":"closed")+".webp";
    if(cellar) return cellarArt[id as "stairs"|"workbench"];
    if(id==="chest")return "/assets/071/e2-chest-"+(chestOpen?"open":"closed")+".webp";
    return "/assets/052/"+layers[id]+".png";
  };
  const object = (id:string, x:number,y:number,width:number,height:number,depth=y) =>
    (target===id || (done && id!=="south_east")) && <button className={"fixture "+id+(target===id&&!guideHidden?" focus":"")} style={{...feet([x,y]),zIndex:(layered||cellar)?(id==="hatch_stand"?1:depth):undefined,width:width/5.4+"%",height:height/9.6+"%"}}
      data-goal-fixture141={id} disabled={interactionDisabled} aria-label={done?titles[id]:label} aria-expanded={id==="chest"&&done?chestOpen:undefined} onClick={e=>{e.stopPropagation();if(done&&id==="chest"&&chestOpen)return;done?move(({stairs:"up",workbench:"bench",hatch_stand:"down",bed:"bed_open"} as Record<string,string>)[id]||id):interact()}}>{(cellar||(layered&&layers[id]))&&<>
        {id==="chest"&&layered ? <div className="lid-states">
          <img className="prop" alt="" src="/assets/071/e2-chest-closed.webp"/>
          <img className="prop lid-open" alt="" src="/assets/071/e2-chest-open.webp" fetchPriority="low" decoding="async" onLoad={()=>setLidReady(true)} data-open={chestOpen&&lidReady}/>
        </div> : <img className="prop" alt="" src={contentAsset147(roomArt(id))}/>}
        {id==="stove"&&lit&&<span className="stove-mouth" aria-hidden="true"><img src={contentAsset147(art+"effects/fire_0.png")} alt=""/></span>}
        {id==="door"&&broken&&<img className="splinters" src="/assets/042/broken.webp" alt="Дверь выбита"/>}
      </>}</button>;
  // Same feet/anchor projection and native y-order as the hero and neighbors.
  // Art is composed from already published isolated objects; the backend
  // owns exact collision polygons and movement endpoints.
  const floorProp=(id:string,label:string,src:string,x:number,y:number,w:number,h:number,action:()=>void,depth=y,disabled=false,scale?:number)=>
    <button type="button" className="fixture floor172-fixture" data-goal-fixture141={id} data-floor172-object={id}
      data-floor172-target={floorTarget172===id||undefined} data-floor174-object={(smeltery||id==="lower_hatch174")?id:undefined} data-floor174-target={floorTarget174===id||undefined} data-floor176-object={(herbalist||id==="lower_hatch176")?id:undefined} data-floor176-target={floorTarget176===id||undefined} data-floor194-object={(sanctum||id==="lower_hatch194")?id:undefined} aria-label={label}
      disabled={interactionDisabled||disabled} onClick={e=>{e.stopPropagation();action();}}
      style={{...feet([x,y]),width:w/5.4+"%",height:h/9.6+"%",zIndex:depth}}>
      <img className="floor172-prop" alt="" src={contentAsset147(src)} data-forge174-replaced={id==="forge174"&&floor174?.restored&&forgeHotReady174||undefined} data-cauldron176-replaced={id==="cauldron"&&floor176?.restored&&cauldronHotReady176||undefined} style={scale?{width:scale+"%",height:scale+"%",left:(100-scale)/2+"%",top:(100-scale)/2+"%"}:undefined} decoding="async"/>
      {id==="forge174"&&<img className="forge174-hot" alt="" src={contentAsset147("/assets/174-smeltery/forge-hot.webp")}
        data-show={!!floor174?.restored&&forgeHotReady174} decoding="async" fetchPriority="low" onLoad={()=>setForgeHotReady174(true)} onError={()=>setForgeHotReady174(false)} />}
      {id==="cauldron"&&<img className="cauldron176-hot" alt="" src={contentAsset147("/assets/176-herbalist/cauldron-hot.webp")}
        data-show={!!floor176?.restored&&cauldronHotReady176} decoding="async" fetchPriority="low" onLoad={()=>setCauldronHotReady176(true)} onError={()=>setCauldronHotReady176(false)}/>}
      {id==="anvil174"&&<span className="floor174-anvil-hit" aria-hidden="true"/>}
      {(herbalist||sanctum||id==="lower_hatch176")&&<span className="floor176-hit" aria-hidden="true"/>}
      <img className="floor172-pin" alt="" src="/assets/056/marker.png"/>
      <span className="floor172-object-name" aria-hidden="true">{label}</span>
    </button>;
  const host=visitors?.find(r=>r.id==="elder");
  const guest=(id:Resident124Id,name:string,marker:boolean,old=false)=>{
    const data=resident124Art[id];
    return <button key={id} type="button" className={"elder elder-interact resident124"+(id==="elder"?" mire-npc":"")}
      style={{...feet(data.point),zIndex:data.point[1]}} aria-label={name}
      aria-description={id==="elder"&&campaignElder171?"Цель основной кампании":marker?"Есть поручение":undefined} aria-haspopup="dialog"
      data-resident124={id} data-campaign171-npc={id==="elder"&&campaignElder171||undefined} data-resident-quest={marker||undefined} onClick={e=>{
        e.stopPropagation();
        if(old)meetElder?.();else greet?.(id,e.currentTarget);
      }}>
      <img src={contentAsset147(art+"characters/"+data.sprite+".png")} alt=""/>
      <span className={marker?"voices073-npc-marker":undefined} aria-hidden="true">{id==="elder"&&campaignElder171?<HearthSigil171 className="campaign171-npc-sigil"/>:marker?"◆ ":""}{name}</span>
    </button>;
  };
  return <div data-room182-budget={constrained?"light":"full"} data-spirit153={spirit||undefined} data-scene-covered={sceneCovered||undefined} data-fire={done?fire:undefined} style={spirit&&art045("navi-aura")?{["--navi-art045"]: `url("${art045("navi-aura")}")`} as React.CSSProperties:undefined} data-room172={butchery?"butchery_2":cellar?"cellar_1":undefined} data-room174={smeltery?"smeltery_3":room} data-room194={sanctum?"sanctum_5":undefined} data-room176={herbalist?"herbalist_4":undefined} data-cauldron176-lit={herbalist?Boolean(floor176?.restored):undefined} data-forge174-lit={smeltery?Boolean(floor174?.restored):undefined} className={["hearth-scene",layered?"layered":"",sanctum?"sanctum194":herbalist?"herbalist176":smeltery?"smeltery174":butchery?"butchery172":cellar?"workshop":"izba",night?"night":"day"].join(" ")} onClick={e=>{if(done&&!interactionDisabled){const b=e.currentTarget.getBoundingClientRect();move("walk",[(e.clientX-b.left)*540/b.width,(e.clientY-b.top)*960/b.height])}}}>
    <img className="layer" src={contentAsset147(sanctum?"/assets/194-sanctum/bg.webp":herbalist?"/assets/176-herbalist/bg.webp":smeltery?"/assets/174-smeltery/bg.webp":butchery?"/assets/041/cellar.webp":cellar?cellarArt.backdrop:layered?"/assets/052/"+(night?"night":"day")+".jpg":art+"rooms/"+room+"/bg_clean.png")} alt="" fetchPriority="high" decoding="async"/>
    {sanctum ? <>
      {/* The side arch belongs to the backdrop. Only its return route is interactive. */}
      <button type="button" className="fixture floor172-fixture sanctum194-exit" data-floor194-object="up5" data-goal-fixture141="up5" aria-label="В Знахарский чулан" disabled={interactionDisabled} style={{...feet([120,657]),width:80/5.4+"%",height:78/9.6+"%",zIndex:658}} onClick={e=>{e.stopPropagation();move("up5");}}><img className="floor172-pin" src="/assets/056/marker.png" alt=""/><span className="floor172-object-name">В чулан</span></button>
      {floorProp("altar194","Каменный алтарь","/assets/194-sanctum/altar.webp",401,716,102,69,()=>move("floor194:altar"))}
      {!constrained&&!sceneCovered&&<span className="sanctum194-atmosphere" aria-hidden="true"><i/><i/></span>}
    </> : herbalist ? <>
      {floorProp("up4","В Старую плавильню","/assets/056/stairs.png",326,633,112,101,()=>move("up4"))}
      {floor176?.enabled&&<>
        {floor176.restored&&<span key={"glow"+herbalistEffect176} className={"cauldron176-glow"+(herbalistEffect176?" flare":"")} aria-hidden="true"/>}
        {floorProp("shelf","Лекарская полка","/assets/176-herbalist/shelf.webp",133,716,122,180,()=>move("floor176:station:shelf"))}
        {floorProp("healer","Лекарский стол","/assets/176-herbalist/healer.webp",414,787,142,135,()=>move("floor176:station:healer"))}
        {floorProp("cauldron","Знахарский котёл","/assets/176-herbalist/cauldron-cold.webp",115,819,148,178,()=>move("floor176:station:cauldron"))}
        {floorProp("chest176","Общий ларь",chestOpen?"/assets/056/open.png":"/assets/056/chest.png",431,877,91,89,()=>{if(!chestOpen)move("floor176:chest");})}
        <img className="floor172-occluder" src="/assets/041/book.webp" alt="" style={{...feet([408,749]),width:38/5.4+"%",height:38/9.6+"%",zIndex:788,transform:"translate(-50%,-100%)"}} decoding="async"/>
        {floorProp("ledger","Журнал знахаря","/assets/041/book.webp",301,704,76,76,()=>move("floor176:station:ledger"),704,false,0)}
        <img className="floor172-occluder" src="/assets/041/lantern.webp" alt="" style={{...feet([379,650]),width:42/5.4+"%",height:54/9.6+"%",zIndex:650,transform:"translate(-50%,-100%)"}} decoding="async"/>
        {floor194?.enabled&&onFloorGate194&&floorProp("lower_hatch194",floor194.open&&floor194.eligible?"В Запечатанное капище":"Запечатанный спуск",floor194.open?"/assets/0511/descent.webp":"/assets/0511/closed.webp",112,908,88,floor194.open?99:66,onFloorGate194)}
        {floor176.restored&&!!herbalistEffect176&&<span key={herbalistEffect176} className="cauldron176-steam" aria-hidden="true"><i/><i/></span>}
      </>}
    </> : smeltery ? <>
      {floorProp("up3","В Мясницкий погреб","/assets/056/stairs.png",360,625,103,92,()=>move("up3"))}
      {floor174?.enabled&&<>
        {floor174.restored&&<span key={forgeEffect174} className={"forge174-glow"+(forgeEffect174?" flare":"")} aria-hidden="true"/>}
        {floorProp("forge174","Кузнечный горн","/assets/174-smeltery/forge-cold.webp",118,780,180,240,()=>move("floor174:station:forge174"))}
        {floorProp("grind174","Точильный круг","/assets/174-smeltery/grindstone.webp",418,701,98,98,()=>move("floor174:station:grind174"),701,!floor174.fired)}
        {floorProp("anvil174","Наковальня","/assets/059/anvil.png",412,791,96,126,()=>move("floor174:station:anvil174"))}
        {floorProp("chest174","Общий ларь",chestOpen?"/assets/056/open.png":"/assets/056/chest.png",94,865,91,89,()=>{if(!chestOpen)move("floor174:chest");})}
        <img className="floor172-occluder" src="/assets/041/lantern.webp" alt="" style={{...feet([340,612]),width:44/5.4+"%",height:55/9.6+"%",zIndex:612,transform:"translate(-50%,-100%)"}} decoding="async"/>
        {floor176?.enabled&&onFloorGate176&&floorProp("lower_hatch176",floor176.open&&floor176.marked&&floor176.eligible?"В Знахарский чулан":"Знахарская печать",floor176.open?"/assets/0511/descent.webp":"/assets/0511/closed.webp",393,874,112,floor176.open?130:82,onFloorGate176)}
        {floor174.restored&&!!forgeEffect174&&<span key={forgeEffect174} className="forge174-embers is-live" aria-hidden="true"><i/><i/></span>}
      </>}
    </> : butchery ? <>
      {floorProp("up2","В Сырую клеть","/assets/056/stairs.png",422,620,87,78,()=>move("up2"))}
      {floor172?.enabled&&<>
        {floorProp("ledger172","Книга","/assets/041/book.webp",251,550,76,76,()=>move("floor172:inspect"),550,false,62)}
        {floorProp("drying172","Сушильная полка","/assets/042/shelf.webp",164,678,95,125,()=>move("floor172:station:drying172"))}
        {floorProp("vat172","Кожевенный стол","/assets/059/tanner.png",418,748,140,110,()=>move("floor172:station:vat172"))}
        {floorProp("table172","Разделочный стол","/assets/041/bench.webp",145,769,144,130,()=>move("floor172:station:table172"))}
        {floorProp("chest172","Общий ларь",chestOpen?"/assets/056/open.png":"/assets/056/chest.png",100,846,91,89,()=>{if(!chestOpen)move("floor172:chest");})}
        {floor174?.enabled&&onFloorGate174&&floorProp("lower_hatch174",floor174.open&&floor174.marked&&floor174.eligible?"В плавильню":"Запечатанный спуск",floor174.open?"/assets/0511/descent.webp":"/assets/0511/closed.webp",382,868,120,floor174.open?134:88,onFloorGate174)}
        <img className="floor172-occluder" src="/assets/041/lantern.webp" alt="" style={{...feet([344,575]),width:44/5.4+"%",height:55/9.6+"%",zIndex:575,transform:"translate(-50%,-100%)"}} decoding="async"/>
      </>}
    </> : cellar ? <>
      <img className="vault-arch" alt="" src={cellarArt.arch}/>
      <span className="forge-light" aria-hidden="true"/>
      {object("stairs",243,735,228,203)}
      {object("workbench",120.5,786,181,178)}
      {done&&floor172?.enabled&&onFloorGate172&&floorProp("rune_door172",floor172.open&&floor172.eligible&&floor172.marked?"В погреб":"Каменная дверь",floor172.open?"/assets/0.3.0/objects/door_open.png":"/assets/0.3.0/objects/door_closed.png",floor172.open?469:453,683,floor172.open?184:155,95,onFloorGate172)}
    </> : <>
      {layered ? <>
        <img className="rafters" src="/assets/0511/rafters.webp" alt=""/>
        <img className="wall-shelves" src="/assets/0511/herbs.webp" alt=""/>
        <img className="woodpile" style={{...feet([57,650]),zIndex:652}} src="/assets/0511/woodpile.webp" alt=""/>
        {object("bed",107,868,245,184,856)}
        {object("door",448,612,119,210)}
        {/* The PNG includes lower transparent padding; sort by the plinth,
             not the art anchor, so a hero on the floor in front stays visible. */}
        {object("stove",171,658,182,262,628)}
        {object("chest",341,615,108,104,613)}
        {object("hatch_stand",290,798,152,99)}
      </> : <>
      {object("door",478,583,91,198)}
      {object("stove",107,550,106,107)}
      {object("chest",246,567,106,88)}
      {object("hatch_stand",303,684,167,66)}</>}
      {object("south_east",396,810,120,74)}
      {target==="south_east" && <img className="wood" alt="" src="/assets/041/raw_firewood.webp"/>}
      {!layered && lit && <img className="flames" src={contentAsset147(art+"effects/fire_0.png")} alt=""/>}
      {lit && !layered && <div className="sparks" aria-hidden="true"><i/><i/><i/></div>}
      {!layered && <img className="layer" src={art+"rooms/izba/"+(night?"shadow_night":"light_day")+".png"} alt=""/>}
      {layered && lit && <span className="warm-pool"/>}
      {!layered && lit && <img className="layer fire-glow" src={art+"rooms/izba/light_stove_warm.png"} alt=""/>}
      {layered && host && greet ? guest("elder",host.name,host.marker||!!elderQuest)
        : layered && meetElder ? guest("elder","Борислав",!!elderQuest,true)
        : <img style={layered?{...feet([61,673]),zIndex:673}:{zIndex:681}} className="elder" src={art+"characters/elder_idle_0.png"} alt="Борислав"/>}
      {layered&&greet&&visitors?.filter(v=>v.id!=="elder"&&resident124Art[v.id]).map(v=>guest(v.id,v.name,v.marker))}
    </>}
    <div className="dusk"/>
    {others.map(r=><Neighbor key={r.id} r={r} covered={sceneCovered} pick={pick} live={r.id===nearby}/>)}
    <div className={"traveller"+(spirit?" player153-spirit":"")} ref={hero} style={placement(position)}>
      <RoomFigure182 key={preset} preset={preset||"preset_m_wanderer_0"} exactPreset={local?.appearance?.preset}
        gender={local?.gender} inventory={local?.id===self?local.inventory:undefined} name={local?.name}
        moving={walking} covered={sceneCovered} active={!spirit}/>
    </div>
    {profile&&<ResidentProfile key={profile.id} r={profile} preset={roomResidentPreset182(profile)} close={()=>pick(undefined)}/>}
  </div>
}

const Neighbor=React.memo(function Neighbor({r,covered,pick,live}:{r:ResidentPublic;covered:boolean;pick:(id:string)=>void;live:boolean}){
  const ref=React.useRef<HTMLDivElement>(null);
  const walk=r.walk;
  React.useLayoutEffect(()=>{
    if(covered||!walk||!ref.current||!walk.ms||matchMedia("(prefers-reduced-motion: reduce)").matches)return;
    const motion=followRoute(ref.current,walk.path,walk.ms,elapsedWalk(walk,performance.now()));
    return ()=>motion?.cancel();
  },[walk,covered]);
  const preset=roomResidentPreset182(r);
  const shownGear=r.equipment?.filter(g=>g.slot==="MAIN_HAND"||g.slot==="OFF_HAND"||g.slot==="BODY")??[];
  return <div className={"traveller neighbor"+(r.spirit153?" player153-spirit":"")} data-away={!!r.away} data-chill={r.has_chill} ref={ref} style={placement([r.pos_x*540,r.pos_y*960])}>
    {preset&&<RoomFigure182 key={preset} preset={preset} exactPreset={r.appearance?.preset} gender={r.gender}
      kit={live?r.visual182:undefined} name={r.name} moving={!!walk&&!covered} covered={covered} remote active={live}/>}
    <button className="neighbor152-hit" type="button" aria-label={r.name} aria-haspopup="dialog"
      tabIndex={covered?-1:undefined}
      data-remote-character={r.id} data-remote-preset={preset} data-remote-gender={r.gender} data-away={!!r.away}
      data-remote-room={r.room_location} data-remote-equipment={r.equipment?.map(g=>g.template_code).join(",")}
      onClick={e=>{e.stopPropagation();if(!covered)pick(r.id);}}>
      <small aria-hidden="true">{r.name}{r.has_chill?" · озноб":""}{r.away?" · отошёл":!walk&&r.activity?" · "+r.activity:""}</small>
      {!preset&&<span className="neighbor152-unknown" aria-hidden="true">◆</span>}
      {shownGear.length>0&&<span className="neighbor152-gear" aria-hidden="true">{shownGear.map(g=><Goods key={g.slot} code={g.template_code}/>)}</span>}
    </button>
  </div>;
});
