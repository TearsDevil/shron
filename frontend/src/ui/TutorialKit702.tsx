import {useState} from "react";
import {Goods} from "./Artwork";
import {Action681,Frame681,Meter681,Nav681,Plate681,Slot681} from "./gameKit681/GameKit681";
import type {InventoryItem} from "../types/game";
import {ArtTrailIcon} from "./TrailIcon095";
import "./earlyJourney702.css";

type View="bag"|"gear";
/** The tutorial's server-projected items and first weapon, not the adult bag.
 * No synthetic instance/slot/capacity or equipment action is fabricated. */
export function TutorialKit702({view,items,crafted,equipped,mayEquip,busy,onView,onEquip,onClose}:{
 view:View;items:Record<string,number>;crafted?:InventoryItem;equipped:boolean;mayEquip:boolean;busy:boolean;
 onView:(v:View)=>void;onEquip:()=>void;onClose:()=>void;
}){
 const rows=Object.entries(items).filter(([,quantity])=>quantity>0),[selected,pick]=useState<string>();
 const chosen=rows.find(([name])=>name===selected)??rows[0];
 const held=!!crafted?.equipped_slot||equipped;
 const weaponName=crafted?.name??"Суковатая дубина";
 const gearCode=crafted?.template_code??"knotted_cudgel";
 return <Frame681 tone="leather" as="section" className="story-panel first142-kit early702-kit" data-early702-kit={view} aria-label="Сборы в избе">
  <header className="early702-kit-heading"><Plate681><h2>{view==="bag"?"Рюкзак":"Снаряжение"}</h2></Plate681>{view==="bag"&&<small>{rows.reduce((n,[,q])=>n+q,0)} шт.</small>}</header>
  <Nav681 className="early702-kit-tabs" aria-label="Сборы">
   <Action681 aria-pressed={view==="bag"} onClick={()=>onView("bag")} icon={<ArtTrailIcon name="bag"/>}>Рюкзак</Action681>
   <Action681 aria-pressed={view==="gear"} onClick={()=>onView("gear")} icon={<ArtTrailIcon name="blade"/>}>Снаряжение</Action681>
  </Nav681>
  <div className="early702-kit-body">
   {view==="bag"?(rows.length?<><div className="early702-kit-grid" aria-label="Вещи в рюкзаке">
     {rows.map(([name,qty])=><Slot681 key={name} aria-label={name+" ×"+qty} aria-pressed={chosen?.[0]===name} caption={name} count={qty} onClick={()=>pick(name)}>
      <Goods code={name==="Суковатая дубина"?"knotted_cudgel":name} name={name}/>
     </Slot681>)}
    </div>{chosen&&<p className="early702-kit-item" aria-live="polite"><strong>{chosen[0]}</strong><span>×{chosen[1]}</span></p>}</>:<p className="early702-kit-empty">Рюкзак пока пуст.</p>):
    <div className="early702-gear">
     <div className="early702-hand"><span className="early702-hand-slot" aria-label={held?"Оружие в правой руке":"Правая рука: пусто"}>
      {held?<Goods code={gearCode} name={weaponName}/>:<span aria-hidden="true">—</span>}
     </span><div><b>Правая рука</b><small>{held?weaponName:"Пусто"}</small></div></div>
     {!held&&(crafted||mayEquip)&&<div className="early702-weapon">
      <Goods code={gearCode} name={weaponName}/><div><b>{weaponName}</b><small>Готова к экипировке</small></div>
     </div>}
     {crafted&&<div className="early702-weapon-facts">
       <Meter681 label="Прочность" kind="wear" current={crafted.durability} max={crafted.max_durability}/>
       {typeof crafted.genetics.stats?.dmg_min==="number"&&typeof crafted.genetics.stats?.dmg_max==="number"&&<p>Урон <strong>{crafted.genetics.stats.dmg_min}–{crafted.genetics.stats.dmg_max}</strong></p>}
     </div>}
    </div>}
  </div>
  <div className="early702-kit-actions">
   {view==="gear"&&mayEquip&&<Action681 tone="primary" disabled={busy} onClick={onEquip} icon={<ArtTrailIcon name="hand"/>}>Взять дубину в руку</Action681>}
   <Action681 onClick={onClose} icon={<ArtTrailIcon name="back"/>}>К делу</Action681>
  </div>
 </Frame681>;
}
