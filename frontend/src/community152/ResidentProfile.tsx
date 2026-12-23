import {savedHeroPortrait180} from "../combat061/hero179dModel";
import type {ReactNode} from "react";
import {createPortal} from "react-dom";
import {contentAsset147} from "../art/contentAssets147";
import {Goods} from "../ui/Artwork";
import {GameHeading,GameWindow} from "../ui/GameUi096";
import type {ResidentPublic} from "../types/game";
import "./community152.css";

const slots:Record<string,string>={MAIN_HAND:"В руке",OFF_HAND:"Другая рука",BODY:"Корпус",FEET:"Обувь",HEAD:"Голова",BELT:"Пояс",
  BACK:"За спиной",NECK:"На шее",ACCESSORY:"Аксессуар",TRINKET:"Амулет"};

type Subject=Pick<ResidentPublic,"id"|"name"|"gender"|"equipment"> & Partial<Pick<ResidentPublic,"room_location"|"away">>;
export function ResidentProfile({r,preset,close,statusLabel,profession,extra}:{r:Subject;preset?:string;close:()=>void;statusLabel?:string;profession?:string;extra?:ReactNode}){
  const gender=r.gender==="FEMALE"?"Героиня":r.gender==="MALE"?"Герой":undefined;
  const place=r.room_location==="butchery_2"?"Мясницкий погреб":r.room_location==="cellar_1"?"Мастерская":"Общий сруб";
  const presence=statusLabel??(r.away?"Отошёл":place);
  return createPortal(<div className={statusLabel?"map154-profile-overlay":undefined} onClick={e=>e.stopPropagation()}>
    <GameWindow data-remote-profile={r.id} className={"resident152-profile"+(statusLabel?" map154-profile":"")} label={r.name} onClose={close}>{dismiss=><>
      <button type="button" className="wax-close" aria-label="Закрыть" onClick={dismiss}>✕</button>
      <GameHeading title={r.name} eyebrow={gender?gender+" · "+presence:presence}
        art={preset&&<img src={contentAsset147(savedHeroPortrait180(preset)??(preset==="preset_f_leatherworker_0"?"/assets/0.3.0/characters/preset_f_leatherworker_0.png":"/assets/0.3.0/portraits/portrait_"+preset.slice(7,-2)+".png"))}
          alt="" decoding="async" onError={e=>{e.currentTarget.hidden=true}}/>}/>
      {profession&&<p className="map154-profession"><b>Профессия:</b> {profession}</p>}
      {extra}
      <h3>Снаряжение</h3>
      {r.equipment?.length?<ul>{r.equipment.map(gear=><li key={gear.slot}>
        <small>{slots[gear.slot]??"Снаряжение"}</small><Goods code={gear.template_code}/>
      </li>)}</ul>:<p>{r.equipment?"Ничего не надето":"Сведения недоступны"}</p>}
    </>}</GameWindow>
  </div>,document.body);
}
