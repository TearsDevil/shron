import "../ui/story702.css";
import {Frame681,Plate681,Action681} from "../ui/gameKit681/GameKit681";
import {GearWarning160} from "../ui/GearWarning160";
import type {GearWarning160 as GearWarning} from "../ui/gearPrepIntent160";
import {useState} from "react";
import type {Battle, EnemyProfile, Gear} from "./api";
import {heroFrame,heroIdentity} from "./heroArt063";
import {enemyFrame} from "./enemyArt063";
import {GEAR_ART_062} from "./gearArt062";
import {ArtTrailIcon} from "../ui/TrailIcon095";
import {Goods} from "../ui/Artwork";
import {savedPortrait097} from "../ui/EquipmentHero097";

export const profileNames={quick:"Быстрый",balanced:"Сбалансированный",heavy:"Тяжёлый"};
const supplyEffect={heal:"Восстанавливает здоровье",stamina:"Восстанавливает силы",antidote:"Снимает отравление"};
export const damageNames={blunt:"Дробящий",slash:"Рубящий",pierce:"Колющий"};

export function ItemMark({code,fallback}:{code?:string;fallback:string}){
 const url=code?GEAR_ART_062[code]:undefined;
 const [failed,setFailed]=useState<string>();
 const icon=<ArtTrailIcon name={fallback==="⚔"?"blade":fallback==="✚"?"flask":"bag"}/>;
 return <span className="prep-mark" aria-hidden="true">{url&&failed!==url?<img src={url} alt="" onError={()=>setFailed(url)}/>:code?<><Goods code={code}/><span className="prep179ux-icon-fallback">{icon}</span></>:icon}</span>;
}
function GearSlot({gear,label,condition,fallback}:{gear?:Gear|null;label:string;condition?:number|null;fallback:string}){
 const wear=gear?.condition??condition;
 return <div className="prep-worn"><ItemMark code={gear?.code} fallback={fallback}/><div>
  <small>{label}</small><strong>{gear?.name??"Не надето"}</strong>{wear!=null&&<><progress max={100} value={wear} aria-label={`Состояние ${gear?.name??label}`}/><span aria-hidden="true">{wear}%</span></>}
 </div></div>;
}
export function Prep({battle,picked,choose,start,busy,profile,chooseProfile,story}:{battle:Battle;picked:string[];choose:(id:string,n:number)=>void;start:()=>void;busy:boolean;profile:EnemyProfile["id"];chooseProfile:(p:EnemyProfile["id"])=>void;story?:{warnings?:GearWarning[];enemyName:string;portrait?:string;note?:string;startLabel:string;canStart:boolean}}){
 const [failedPortrait,failPortrait]=useState<string>();
 const model=battle.hero?.model;
 const knownPortrait=model?savedPortrait097(battle.hero?.preset,model==="female"?"FEMALE":"MALE"):undefined;
 const portrait=knownPortrait&&knownPortrait!==failedPortrait?knownPortrait:undefined;
 const load=battle.loadout, action=battle.actions.find(a=>a.id==="start");
 const opponent=battle.enemyProfiles?.find(mode=>mode.id===profile);
 const appearance=opponent?.ordinary&&opponent.id!=="pressure"&&opponent.id!=="bulwark"?opponent.id:"gatekeeper";
 return <section className="combat-prep" aria-label="Подготовка к бою">
  <header className="prep-landmark" data-story702-prep data-full-boss={story&&battle.enemy.id==="gatekeeper"?true:undefined}>
   <img src={story?.portrait??enemyFrame(appearance,"warning").url} alt=""/>
   <div><h1><Plate681>{story?.enemyName??opponent?.name??"Гатейник"}</Plate681></h1><p>{story?.note??(opponent?.ordinary?opponent.note:"Прочитай замах, прежде чем выбрать ход.")}</p></div>
  </header>
  {!story&&!!battle.enemyProfiles?.length&&<fieldset className="prep-enemy-modes"><legend>Противник и манера боя</legend>
   {battle.enemyProfiles.map(mode=><label key={mode.id}><input type="radio" name="enemy-profile" value={mode.id} checked={profile===mode.id}
    onChange={()=>chooseProfile(mode.id)} disabled={busy}/><span><b>{mode.label}</b>{!mode.ordinary&&<small>{mode.note}</small>}</span></label>)}
  </fieldset>}
  <GearWarning160 warnings={story?.warnings}/>
  <Frame681 tone="leather" as="div" className="prep-chest" data-story702-kit><section className="prep-kit" aria-label="Снаряжение героя">
   <div className="prep-section-title"><h2>Снаряжение героя</h2>{load&&<span>{profileNames[load.profile]}</span>}</div>
   <div className="prep-kit-body"><img className="prep-hero" data-portrait={!!portrait||undefined} src={portrait??heroFrame(heroIdentity(battle),"right","idle").url} alt={portrait?"Портрет героя":""} onError={()=>{if(portrait)failPortrait(portrait);}}/>
    <div><GearSlot gear={load?.weapon} label="Оружие" condition={battle.player.condition?.weapon} fallback="⚔"/>
    {load?.armor?.length?load.armor.map((armor,i)=><GearSlot key={`${armor.code}-${i}`} gear={armor} label="Броня" fallback="◇"/>):
    <GearSlot label="Броня" condition={battle.player.condition?.armor} fallback="◇"/>}</div>
   </div>
   {load&&<p className="prep-attributes">Урон: {damageNames[load.damageType].toLocaleLowerCase("ru")} · атака {load.attack} · защита {load.defense}<br/>Вес {load.weight} · инициатива {load.initiative}</p>}
  </section>
  <section className="prep-supplies" aria-label="Расходники">
   <div className="prep-section-title"><h2>Взять в бой</h2>{battle.inventoryEnabled&&<span>{picked.length} / 3</span>}</div>
   {battle.inventoryEnabled ? <>
    {!battle.supplies?.length&&<p>В сумке нет пригодных для боя припасов.</p>}
    {battle.supplies?.map(item=>{
     const count=picked.filter(id=>id===item.id).length;
     return <div className="prep-supply" key={item.id}><ItemMark code={item.code} fallback="✚"/>
     <div><strong>{item.name}</strong><small>{item.reason??`В сумке: ${item.quantity}${item.effect?" · "+(item.code==="field_wrap"?"лечит и защищает на ход":supplyEffect[item.effect]):""}`}</small></div>
     <div className="prep-counter"><button type="button" aria-label={`Убрать: ${item.name}`} disabled={busy||count===0} onClick={()=>choose(item.id,-1)}>−</button>
     <output>{count}</output><button type="button" aria-label={`Взять: ${item.name}`} disabled={busy||!item.enabled||count>=item.quantity||picked.length>=3} onClick={()=>choose(item.id,1)}>+</button></div></div>
    })}
    {!!battle.supplies?.length&&<p>Припасы расходуются только при применении. Выбор нельзя изменить посреди боя.</p>}
   </>:<p>Доступ к сумке в этом режиме выключен.</p>}
  </section></Frame681>
  <div className="prep-footer"><Action681 tone="primary" className="combat-start" data-choice={story?"fight":undefined} disabled={busy||!(story?.canStart??action?.enabled)} onClick={start}><span aria-hidden="true"><ArtTrailIcon name="blade"/></span>{story?.startLabel??action?.label??"Начать бой"}</Action681>
   {action?.reason&&<small>{action.reason}</small>}</div>
 </section>;
}
