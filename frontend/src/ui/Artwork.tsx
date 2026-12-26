import {useState} from "react";
import {EnergyIcon220} from "./Art220";
import {RarityArt160} from "./RarityArt160";
import {rarity160,rarityLabel160} from "./rarity160";
import {contentAsset147} from "../art/contentAssets147.ts";
import mireTrophy074 from "../mire063/art/gatekeeper-trophy.webp";
import ridgeTrophy074 from "../ridge067/art/ridge_trophy_clapper.webp";
import labels from "./labels042.json";
import names from "./items041.json";
import "./artwork217.css";

const icons: Record<string,string> = names;
const translations:Record<string,string> = {...labels,mire_gatekeeper_sign:"Знак смотрителя гати",ridge_cracked_clapper:"Расколотое било",ridge_watch_felt:"Войлок дозорного",ridge_bell_bronze:"Колокольная бронза",ridge_slate:"Сланец",ridge_wind_cloak:"Ветровая накидка",ridge_signal_mallet:"Сигнальный молоточек",ridge_trail_marker:"Путевая метка",rags:"Ветошь",wolf_sinew:"Волчья жила",...{"knotted_cudgel":"Суковатая дубина","bast_lapti":"Крепкие онучи и лапти","bone_fishing_rod":"Костяная удочка","hearth_torch":"Смоляной факел","forest_snare":"Лесной силок","whetstone_strap":"Точильный ремень с костью","rawhide_satchel":"Укреплённая перемётная сума","spiked_club":"Окованная палица","marsh_crusher":"Костолом Топи","bark_buckler":"Окованный щиток","iron_pick_axe":"Кирка-мотыга","amber_ward_talisman":"Янтарный оберег межи","polearm_pike":"Окованный рогатинник","iron_cleaver":"Кузнечный тесак","ember_brand":"Клеймёный головёшковый посох","field_wrap":"Лыковая повязка","antivenom":"Отвар от яда","tonic":"Знахарский настой","trail_ration":"Паёк дозорного","dried_catch":"Вяленый улов","bark_sign":"Берестяной знак","smith_hammer":"Молот мастера","hunter_spear":"Копьё межи","hide_coat":"Куртка ходока","marsh_boots":"Болотные сапоги","iron_strip":"Железная полоса","wild_game":"Мелкая дичь","fresh_fish":"Свежая рыба"}};
// Distinct night materials use inspected silhouettes of their closest
// existing counterparts; identity and displayed names always stay canonical.
const nightMaterialNames:Record<string,string>={
 watch_black_pin:"Чёрная закалённая шпилька",watch_spring:"Пружина старого засова",
 watch_burnt_cord:"Обугленная тетива",watch_hort_tendon:"Крепкая жила хорта",
 watch_moon_hide:"Серебристый лоскут шкуры",watch_black_fang:"Чёрный зуб ночного зверя",
 watch_bitter_root:"Горький корень",watch_field_resin:"Живица с медовым запахом",
 watch_silver_moss:"Серебристый лекарский мох",
};
const nightMaterialArt:Record<string,string>={
 watch_black_pin:"rusty_nails",watch_spring:"iron_strip",watch_burnt_cord:"bast",
 watch_hort_tendon:"wolf_sinew",watch_moon_hide:"rawhide_strap",watch_black_fang:"wolf_fang",
 watch_bitter_root:"hazel_rod",watch_field_resin:"bog_amber",watch_silver_moss:"bast",
};
Object.assign(translations,nightMaterialNames);
const provisions=new Set(["fresh_fish","trail_ration"]);
const supplies = new Set(["raw_firewood","marsh_ore","rawhide_strap"]);
const forestArt = new Set(["knotted_cudgel","wolf_fang","rusty_nails","bog_amber","dry_branch","starosta_key","bast","marsh_bone"]);
// Only standalone, inspected silhouettes. The remaining 043 crops
// include neighbouring objects or truncated edges.
const craftArt = new Set(["marsh_boots"]);
// Opt-in local previews only. No private source bytes in the repository.
const ridge078 = new Set(["ridge_slate","ridge_trail_marker","ridge_wind_cloak","ridge_signal_mallet","ridge_watch_felt","ridge_bell_bronze"]);
const privateRidge078 = import.meta.env.VITE_RIDGE078_PRIVATE_ICONS==="1";
const huntArt088 = new Set(["hunt_trophy_wolf_pelt","hunt_trophy_leech_gland","hunt_trophy_bell_raven_feather","hunt_trophy_hunter_bone_hook","hunt_trophy_mavka_wreath","hunt_trophy_guard_shard","hunt_trophy_frost_heart","hunt_trophy_watch_badge"]);
const huntArtEnabled = import.meta.env.VITE_SHRON_HUNT088_ART==="1";
const resources218=new Set(["dry_branch","bast","iron_strip","marsh_ore","ridge_slate","ridge_bell_bronze","ridge_watch_felt","ash_dust"]);
const art218Enabled=import.meta.env.VITE_SHRON217_PRIVATE_ART==="1";
const fieldIcons = new Set(["rags","marsh_slime","marsh_crusher","ember_brand","riddle_night_ward"]);
export function readable(text:string){
  return text.replace(/\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b/gi,code=>translations[code]||"находка")
    .replace(/\brags\b/g,"Ветошь").replace(/\b(DARING|FOLKSY|CAUTIOUS|SEER)\b/g,key=>
       ({DARING:"Смелость",FOLKSY:"Общительность",CAUTIOUS:"Осторожность",SEER:"Чутьё"} as Record<string,string>)[key]);
}
const aliases: Record<string,string> = {
  riddle_cudgel:"riddle_knotted_cudgel",rusty_nail:"rusty_nails",Ключ:"starosta_key", Дрова:"raw_firewood", Хворост:"hazel_rod", Лучина:"wood_chips",
  ...Object.fromEntries(Object.entries(names).map(([key,name])=>[name,key]))
};

// D5: 80 px per tile, four columns, 5 px transparent inset.
const cells:Record<string,number>={smith_hammer:8,field_wrap:9,antivenom:10,tonic:11,hide_coat:12,
  iron_cleaver:13,hunter_spear:14,whetstone_strap:15,dried_catch:16,wild_game:17,bone_hook:18,wolf_sinew:19};
export function AtlasCell({cell,defer=false}:{cell:number;defer?:boolean}){
  return <span className="atlas-cell" aria-hidden="true"><img src="/assets/0515/d5.webp" alt="" decoding="async" loading={defer?"lazy":undefined}
    style={{left:-(cell%4)*100+"%",top:-Math.floor(cell/4)*100+"%"}}
    onError={e=>{e.currentTarget.hidden=true}}/></span>;
}
export function itemName(code:string,name?:string){
  return name && !/^[a-z0-9_]+$/i.test(name)?readable(name):icons[aliases[code]||code]||translations[code]||({"209_last_bank_oar":"Весло последнего берега","160_grip_club":"Дубина с плотным хватом","160_hunter_buckler":"Щиток костяного зацепа","160_road_coat":"Дорожный кожаный поддоспешник","160_firm_lapti":"Двойные ходовые лапти","160_wolf_coat":"Куртка волчьей тропы","160_raven_boots":"Сапоги обходчика колоколов","160_bark_ward":"Берестяной знак очага","160_frost_ward":"Оберег последней оттепели"} as Record<string,string>)[code]||(/[а-яё]/i.test(code)?code:"Находка");
}
// Only individually accepted variant artwork, never overwrite a canonical template.
const variantArt161:Readonly<Record<string,string>> = {
  "209_last_bank_oar":"/assets/fate201-private/relic209/icon.webp",
  "160_grip_club":"/assets/189-items/160_grip_club-icon.webp",
  "160_hunter_buckler":"/assets/189-items/160_hunter_buckler-icon.webp",
  "160_road_coat":"/assets/161-items/160_road_coat.webp",
  "160_wolf_coat":"/assets/161-items/160_wolf_coat.webp",
  "160_raven_boots":"/assets/187-items/160_raven_boots.webp",
  "160_firm_lapti":"/assets/190-items/160_firm_lapti.webp",
  "bark_sign":"/assets/188-items/bark_sign.webp",
  "160_bark_ward":"/assets/188-items/160_bark_ward.webp",
  "160_frost_ward":"/assets/188-items/160_frost_ward.webp",
  "160_leech_spear":"/assets/191-items/160_leech_spear_ICON.webp",
  "160_marsh_crusher":"/assets/191-items/160_marsh_crusher_ICON.webp",
  "160_boundary_pike":"/assets/191-items/160_boundary_pike_ICON.webp",
  "160_watch_cleaver":"/assets/191-items/160_watch_cleaver_ICON.webp",
};
export function Goods({code,name,rarity,artCode,variant,defer=false}:{code:string;name?:string;rarity?:string;artCode?:string;variant?:string;defer?:boolean}) {
  const [failedVariant,setFailedVariant]=useState<string|null>(null);
  const [failedSource,setFailedSource]=useState<string|null>(null);
  const actualVariant=variant??(Object.hasOwn(variantArt161,code)?code:undefined);
  const localVariant=actualVariant&&Object.hasOwn(variantArt161,actualVariant)?variantArt161[actualVariant]:null;
  const variantSrc=localVariant&&failedVariant!==localVariant?contentAsset147(localVariant):null;
  const canonical191:Readonly<Record<string,string>> = {"209_last_bank_oar":"ember_brand","160_leech_spear": "hunter_spear", "160_marsh_crusher": "marsh_crusher", "160_boundary_pike": "polearm_pike", "160_watch_cleaver": "iron_cleaver"};
  const key = aliases[artCode||code] || artCode || canonical191[code] || nightMaterialArt[code] || code;
  const level=rarity160(rarity);
  const label=itemName(code,name);
  const fallback=key==="mire_gatekeeper_sign"?mireTrophy074:key==="ridge_cracked_clapper"?ridgeTrophy074:key==="ash_dust"?"/assets/0520/ash_dust.webp":key==="ember_brand"?"/assets/hero183/ember_brand.webp":provisions.has(key)?"/assets/059/"+key+".png":
    supplies.has(key)?"/assets/057/"+key+".png":
    forestArt.has(key)?"/assets/055/"+key+".png":
    craftArt.has(key)?"/assets/043/"+key+".webp":
    fieldIcons.has(key)?"/assets/0519/"+key+".svg":
    Object.hasOwn(icons,key)?"/assets/041/"+key+".webp":null;
  // The cloak icon is already tracked and accepted with the public wardrobe, not a new closed source.
  const cloak=(code==="ridge_wind_cloak"||key==="ridge_wind_cloak")?"/assets/ridge078-private/ridge_wind_cloak.webp":null;
  const cloakFallback="/assets/hero179r1-accessories/male-ridge_wind_cloak.webp";
  const privateSrc=cloak??(art218Enabled&&resources218.has(key)?"/assets/shron217-private/resources/"+key+".webp":privateRidge078&&ridge078.has(key)?"/assets/ridge078-private/"+key+".webp":huntArtEnabled&&huntArt088.has(key)?"/assets/hunt088-private/"+key+".webp":null);
  const backup=cloak?cloakFallback:fallback;
  const primary=privateSrc??fallback;
  const effective=primary&&failedSource===primary?backup:primary;
  const src=effective?contentAsset147(effective):null;
  return <span className="goods" title={[label,rarityLabel160(level)].filter(Boolean).join(" · ")}>
    {variantSrc?<span className={"socket rarity-"+(level || "COMMON")} data-rarity={level}>
      <img key={variantSrc} src={variantSrc} alt="" decoding="async" loading={defer?"lazy":undefined} onError={()=>setFailedVariant(localVariant)}/><RarityArt160 rarity={level}/>
    </span>:Object.hasOwn(cells,key)?<span className={"socket rarity-"+(level || "COMMON")} data-rarity={level}><AtlasCell cell={cells[key]} defer={defer}/><RarityArt160 rarity={level}/></span>:src && <span className={"socket rarity-"+(level || "COMMON")} data-rarity={level}>
      {effective===cloakFallback?<span className="cloak217-atlas" data-cloak-fallback aria-hidden="true"><img key={src} src={src} alt="" decoding="async" loading={defer?"lazy":undefined} onError={e=>{e.currentTarget.hidden=true}}/></span>:<img key={src} src={src} alt="" decoding="async" loading={defer?"lazy":undefined}
      onError={e=>{if(effective===primary&&backup&&backup!==primary){setFailedSource(primary)}else e.currentTarget.hidden=true;}}/>}<RarityArt160 rarity={level}/>
    </span>}
    <span className="goods-label">{label}</span>
  </span>;
}

export function Gauge({value,max,type}:{value:number;max:number;type:"heart"|"energy"|"wear"}) {
  const title={heart:"Здоровье",energy:"Силы",wear:"Прочность"}[type];
  return <span className={"gauge "+type} role="meter" aria-label={title} aria-valuenow={value} aria-valuemax={max}>
    {type==="energy"&&<EnergyIcon220 className="gauge220-energy"/>}
    <i style={{width:Math.max(0,Math.min(100,100*value/Math.max(1,max)))+"%"}}/>
    <b>{value} / {max}</b>
  </span>;
}
