import {cartArena230} from "./cartArena230";
import {useId,useLayoutEffect,useRef,useState,type CSSProperties} from "react";
import {useForeground136} from "../lifecycle/foreground136";
import type {InventoryItem} from "../types/game";
import type {JourneyEdge} from "../ui/Journey094";
import {DecisionResult163} from "../ui/DecisionResult163";
import {BattleReceipt153} from "../sparks153/BattleReceipt153";
import {Battle098,battlePulse,type BattleAction098} from "./Battle098";
import {Stage} from "./Stage";
import type {Exchange143} from "./firstSkirmishModel143";
import type {HeroIdentity} from "./heroArt063";
import {outfit118} from "./equipment118";
import type {LivingCue} from "./living117";
import {useLightCombat138} from "./combatBudget138";
import {wardrobeKit179e} from "../ui/wardrobe179e";
import "./firstSkirmish143.css";

const art="/assets/bestiary084-private/encounter_shishiga.webp";
const arena="/assets/travel081-private/event_broken_cart.webp";
const outline="M173 129 177 118 186 112 192 102 204 100 210 97 226 102 232 109 244 111 255 118 265 117 278 123 287 133 291 145 300 148 303 162 310 168 313 185 322 193 323 213 330 225 343 239 328 236 334 243 326 244 332 252 318 248 318 257 307 248 308 262 295 251 294 257 282 250 270 263 267 249 258 255 258 239 249 249 247 232 240 233 237 243 232 253 226 256 227 266 223 265 218 257 214 271 209 264 212 251 220 234 231 216 234 206 222 206 213 220 199 226 187 237 178 239 174 249 169 245 170 235 178 227 187 222 198 205 198 191 191 188 188 201 185 197 187 179 180 167 181 156 176 149 175 140Z M288 239 310 235 319 250 333 263 340 276 345 288 342 300 336 303 326 302 325 297 331 292 331 282 319 272 306 266 296 254Z";
type Outcome=NonNullable<JourneyEdge["shishigaOutcome143"]>;
const resultTitle:Record<Outcome,string>={victory:"Шишига повержена",retreat:"Отступление",escape:"Удалось вырваться"};
export function FirstSkirmish143({edge,exchange,preset,model,inventory,busy,guidance,maxHP,maxEnergy,send,onTrail,onSync}:{
 edge:JourneyEdge;exchange?:Exchange143;preset:string;model:"male"|"female";inventory:InventoryItem[];
 busy:boolean;guidance:boolean;maxHP:number;maxEnergy:number;send:(id:string)=>void;onTrail:()=>void;onSync?:()=>void;
}){
 const foreground=useForeground136(),light=useLightCombat138(),clip=useId();
 const stageRef=useRef<HTMLDivElement>(null),[arenaSize,setArenaSize]=useState({width:0,height:0});
 useLayoutEffect(()=>{
  const el=stageRef.current;if(!el)return;
  const resize=()=>{const width=el.clientWidth,height=el.clientHeight;setArenaSize(s=>s.width===width&&s.height===height?s:{width,height});};
  resize();const observer=new ResizeObserver(resize);observer.observe(el);return()=>observer.disconnect();
 },[]);
 const plane=cartArena230(arenaSize.width,arenaSize.height);
 const arenaStyle={backgroundImage:`url(${arena})`,"--cart-hero-x":`${plane.hero.x}px`,"--cart-hero-y":`${plane.hero.y}px`,
 "--cart-hero-h":`${plane.height}px`,"--cart-foe-x":`${plane.foe.x}px`,"--cart-foe-y":`${plane.foe.y}px`,"--cart-foe-h":`${plane.foeHeight}px`} as CSSProperties;

 const won=edge.shishigaOutcome143==="victory",outcome=edge.shishigaOutcome143;
 const active=edge.enemy>0&&!outcome;
 const weapon=inventory.find(i=>i.equipped_slot==="MAIN_HAND");
 const shield=inventory.find(i=>i.equipped_slot==="OFF_HAND"&&i.template_code==="bark_buckler");
 const gear=(i:InventoryItem|undefined)=>i?{code:i.template_code,name:i.name,condition:
  edge.shishigaWear143?.code===i.template_code?edge.shishigaWear143.condition:i.durability}:null;
 const w=gear(weapon),s=gear(shield);
 const identity:HeroIdentity={model,preset,weapon:w&&w.condition>0?w.code:null,shield:s&&s.condition>0?s.code:null};
 const actual=wardrobeKit179e(inventory);
 const heroKit={...actual,weapon:w?{code:w.code,condition:w.condition}:null,shield:s?{code:s.code,condition:s.condition}:null};
 const look=outfit118(identity,{loadout:{weapon:w,shield:s,armor:inventory.filter(i=>i.category==="ARMOR"&&i.equipped_slot).map(i=>gear(i)!)},player:{}});
 const latest:LivingCue|undefined=exchange?{key:String(exchange.revision),action:exchange.kind==="strike"?"attack":"retreat",events:exchange.events}:undefined;
 const pulses=exchange?.events.map(battlePulse).filter(x=>x!=null);
 const retaliation=!!exchange?.events.some(e=>e.target==="player");
 const actions:BattleAction098[]=active?[
  {id:"attack",label:"Ударить",cost:2,enabled:edge.energy>=2,note:"Если Шишига устоит, она ударит в ответ."},
  {id:"retreat",label:"Отступить",note:"Вернуться на тропу и обойти опасное место."},
  {id:"home",label:"Вернуться домой",note:"Завершить вылазку без следующего хода."}
 ]:[{id:"trail",label:"К тропе"},{id:"home",label:"Вернуться домой"}];
 const tutorial=guidance&&active?"Удар тратит 2 силы. Если Шишига устоит, она ударит в ответ. Можно отступить.":null;
 const foeMode=outcome&&!exchange?"gone":won?"vanish":outcome?"leave":exchange?retaliation?"counter":"hit":"appear";
 const fallbackPreset=/^preset_[mf]_[a-z]+_\d+$/.test(preset)?preset:(model==="male"?"preset_m_hunter_0":"preset_f_herbalist_0");
 return <div className="first143" data-first-fight143={outcome??"active"} data-first143-fg={foreground} data-first143-light={light||undefined}>
  <Battle098 backdrop={<div className="first143-stage" ref={stageRef} data-cart-plane230={arenaSize.width>0||undefined} data-retreat-beat143={exchange?.kind==="retreat"||undefined} style={arenaStyle}>
   <Stage fullScene shishigaDuel={active||!!exchange} shishigaOutcome={outcome} hero={identity} heroKit={heroKit} heroPose="idle" revision={exchange?.revision??0}
     active={active||!!outcome} pose="idle" result={won?"victory":undefined}
     livingLook={look} livingCue={latest} heroDamaged={retaliation} reactionId={retaliation?latest?.key:undefined}/>
   <img className="first143-hero-fallback" src={`/assets/0.3.0/characters/${fallbackPreset}.png`} alt="" decoding="async"/>
   <div className="first143-foe-ground" data-gone={!active||undefined}>
    <svg className="first143-foe" data-foe-art143="shishiga" data-foe-beat143={foeMode} key={exchange?.revision??foeMode}
      viewBox="164 95 185 210" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
     <defs><clipPath id={clip}><path transform="translate(6.65 5.2) scale(.974)" d={outline}/></clipPath></defs>
     <image href={art} width="480" height="360" clipPath={`url(#${clip})`}/>
    </svg>
   </div>
  </div>}
  region="Заросшая опушка" enemy={{name:"Шишига",hp:active?edge.enemy:0,maxHp:45,hideHP:!active,
    intent:{label:active?"Ответит на удар":resultTitle[outcome!],tip:tutorial??undefined}}}
  phase={active?"Первое столкновение":"Исход боя"}
  player={{hp:edge.hp,maxHp:maxHP,stamina:edge.energy,maxStamina:maxEnergy}}
  actions={actions} locked={busy} working={busy} onSync={onSync} syncing={busy}
  details={edge.decisionResult163?<DecisionResult163 result={edge.decisionResult163}/>:outcome&&<p>{edge.notice}</p>}
  pulses={active?pulses:undefined}
  feedback={outcome?undefined:edge.decisionResult163?.text??tutorial}
  drawer={outcome&&<div className="first143-result" data-result143={outcome} role="status">
   <BattleReceipt153 receipt={{kind:won?"victory":outcome==="escape"?"defeat":"retreat",enemyId:"shishiga",
    loot:won&&edge.key&&!edge.decisionResult163?[{code:"starosta_key",name:"Ключ старосты",quantity:1}]:undefined}}
    compact note={edge.decisionResult163?undefined:edge.notice} objective={won?"Вернуться в схрон с ключом старосты.":"Вернуться в избу или продолжить поиск на тропе."}/>
   {edge.decisionResult163&&<DecisionResult163 result={edge.decisionResult163}/>}
  </div>}
  onAction={id=>{if(id==="trail"){onTrail();return;}send(id==="attack"?"strike":id);}}/>
 </div>;
}
