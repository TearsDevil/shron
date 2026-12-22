import type {InventoryItem,Trait169} from "../types/game";
import {rarity160} from "./rarity160";
import "./trait169.css";

/** A read-only view of the server-authored individual property, not a second stat system. */
export function TraitCard169({trait,item,heading="Характер вещи",compact=false}:{trait?:Trait169|null;item?:InventoryItem;heading?:string;compact?:boolean}){
 const t=trait??item?.equipment160?.trait169;
 if(!t?.id||!t.name)return null;
 const broken=!!item&&item.max_durability>0&&item.durability<=0;
 return <section className="trait169-card" data-trait169={t.id} data-broken={broken||undefined} aria-label={`${heading}: ${t.name}`}>
   <div className="trait169-head"><span aria-hidden="true">◈</span><div><small>{heading}</small><strong>{t.name}</strong></div></div>
   {!compact&&t.description&&<p className="trait169-lore">{t.description}</p>}
   {t.effect&&<p className="trait169-effect">{t.effect}</p>}
   {t.condition&&<p><b>Когда · </b>{t.condition}</p>}
   {t.limit&&<p><b>Предел · </b>{t.limit}</p>}
   {t.drawback&&<p className="trait169-cost"><b>Цена силы · </b>{t.drawback}</p>}
   {item&&<small className="trait169-status">{broken?"Сломано: свойство не действует.":!item.equipped_slot?"Надень исправную вещь, чтобы воспользоваться свойством.":"Надето · эффект зависит от условий."}</small>}
 </section>;
}

/** Only in confirmed receipt/loot rows. One short CSS effect on mount; no timer, overlay or input lock. */
export function RareReveal169({rarity}:{rarity?:string}){
 const tier=rarity160(rarity);
 if(!tier||!["RARE","EPIC","LEGENDARY","MYTHIC","RELIC"].includes(tier))return null;
 return <span className="trait169-reveal" aria-label="Ценная находка"><span aria-hidden="true"/>Ценная находка</span>;
}
