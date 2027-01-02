import {useCallback,useState} from "react";
import {EnergyIcon220} from "./Art220";
import {RarityArt160} from "./RarityArt160";
import {rarity160,rarityLabel160} from "./rarity160";
import {contentAsset147} from "../art/contentAssets147.ts";
import mireTrophy074 from "../mire063/art/gatekeeper-trophy.webp";
import ridgeTrophy074 from "../ridge067/art/ridge_trophy_clapper.webp";
import marshCrusher062 from "../combat061/art/gear062/marsh_crusher.webp?url";
import labels from "./labels042.json";
import names from "./items041.json";
import "./artwork217.css";
import {giftIcon243,giftNames243} from "./itemArt243";
import {buffyIcon246,buffyItemNames246} from "./itemArt246";
import {artKeys234s,baseSilhouetteNames252,equipmentBase234s,fallbackIcon234s,nightIcon234t} from "./itemArt234s";
import {itemBases250,itemCode250,itemIcon250} from "./itemArt250";
import {prepIcon265} from "./itemArt265";
import {cudgelIcon267} from "./itemArt267";
import {itemIcon273} from "./itemArt273";
import {exactItemArt041} from "./art041";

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
Object.assign(translations,nightMaterialNames,giftNames243,buffyItemNames246,{
 "160_night_pin_shield":"Щит с ночной шпилькой","160_night_cord_belt":"Пояс с обугленной тетивой",
 "160_night_hort_club":"Дубина с чёрным зубом","160_night_moon_coat":"Кафтан из серебристых лоскутов",
 "160_night_resin_ward":"Лекарский знак на смоле","160_night_moss_boots":"Лапти с мягким лекарским мхом",
 "hunt_trophy_marsh_light":"Болотный огонёк","213_scribe_quill":"Перо вычеркнутых имён",
 hunt_trophy_wolf_pelt:"Шкура крутового волка",hunt_trophy_leech_gland:"Железа Пиявочника",
 hunt_trophy_bell_raven_feather:"Перо колокольного ворона",hunt_trophy_hunter_bone_hook:"Костяной крюк ловчего",
 hunt_trophy_mavka_wreath:"Увядший венок Мавки",hunt_trophy_guard_shard:"Осколок межевого сторожа",
 hunt_trophy_frost_heart:"Ледяное сердце",hunt_trophy_watch_badge:"Сломанный знак дозора",
 "160_leech_spear":"Копьё болотного промысловика","160_marsh_crusher":"Костолом тлеющей гати",
 "160_boundary_pike":"Рогатина каменной межи","160_watch_cleaver":"Последний караул",
 ...Object.fromEntries(Object.entries(baseSilhouetteNames252).map(([id,[label]])=>[id,label])),wire:"Проволока",
 cudgel_binding266:"Обойма сработанной дубины",bell277:"Гусиный караул",steam277:"Берёзовая припарка",splint261:"Деревянная шина",salve261:"Лечебная мазь",rope261:"Страховочная верёвка",ritual_salt261:"Мешочек обрядовой смеси",smoke261:"Дымовая смесь",clean_water261:"Сосуд с очищенной водой",
});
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
  riddle_cudgel:"riddle_knotted_cudgel",wire:"iron_strip",rusty_nail:"rusty_nails",Ключ:"starosta_key", Дрова:"raw_firewood", Хворост:"hazel_rod", Лучина:"wood_chips",
  ...Object.fromEntries(Object.entries(names).map(([key,name])=>[name,key]))
};

// D5: 80 px per tile, four columns, 5 px transparent inset.
const cells:Record<string,number>={smith_hammer:8,field_wrap:9,antivenom:10,tonic:11,hide_coat:12,
  iron_cleaver:13,hunter_spear:14,whetstone_strap:15,dried_catch:16,wild_game:17,bone_hook:18,wolf_sinew:19};
export function AtlasCell({cell,defer=false,onFail}:{cell:number;defer?:boolean;onFail?:()=>void}){
  // A D5 crop is component geometry, not a screen-specific item-image style.
  // Dialogs portal outside .tma-shell; nested artwork can also be styled as
  // a standalone image. Protect only the inner sheet and crop boundary, not
  // the outer item's sizing, name, rarity, persistence or resource identity.
  const crop=useCallback((node:HTMLSpanElement|null)=>{
    if(!node)return;
    node.style.setProperty("position","relative","important");
    node.style.setProperty("overflow","hidden","important");
  },[]);
  const sheet=useCallback((node:HTMLImageElement|null)=>{
    if(!node)return;
    const geometry:Record<string,string>={position:"absolute",width:"400%",height:"500%",
      "min-width":"0","min-height":"0","max-width":"none","max-height":"none",
      "object-fit":"fill","pointer-events":"none",left:-(cell%4)*100+"%",top:-Math.floor(cell/4)*100+"%"};
    for(const [key,value] of Object.entries(geometry))node.style.setProperty(key,value,"important");
  },[cell]);
  return <span ref={crop} className="atlas-cell" data-atlas703-cell={cell} aria-hidden="true"><img ref={sheet} src="/assets/0515/d5.webp" alt="" decoding="async" loading={defer?"lazy":undefined}
    onError={e=>{if(onFail)onFail();else e.currentTarget.hidden=true;}}/></span>;
}

export function itemName(code:string,name?:string){
  return name && !/^[a-z0-9_]+$/i.test(name)?readable(name):code==="wire"?translations.wire:icons[aliases[code]||code]||translations[code]||({"209_last_bank_oar":"Весло последнего берега","160_grip_club":"Дубина с плотным хватом","160_hunter_buckler":"Щиток костяного зацепа","160_road_coat":"Дорожный кожаный поддоспешник","160_firm_lapti":"Двойные ходовые лапти","160_wolf_coat":"Куртка волчьей тропы","160_raven_boots":"Сапоги обходчика колоколов","160_bark_ward":"Берестяной знак очага","160_frost_ward":"Оберег последней оттепели"} as Record<string,string>)[code]||(/[а-яё]/i.test(code)?code:"Находка");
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
/** Only known paths. Never fabricate a URL from an unknown item code. */
function itemSources234s(key:string):string[]{
 const fallback=key==="mire_gatekeeper_sign"?mireTrophy074:key==="ridge_cracked_clapper"?ridgeTrophy074:key==="ash_dust"?"/assets/0520/ash_dust.webp":key==="ember_brand"?"/assets/0519/ember_brand.svg":provisions.has(key)?"/assets/059/"+key+".png":
    supplies.has(key)?"/assets/057/"+key+".png":
    forestArt.has(key)?"/assets/055/"+key+".png":
    craftArt.has(key)?"/assets/043/"+key+".webp":
    fieldIcons.has(key)?"/assets/0519/"+key+".svg":
    Object.hasOwn(icons,key)?"/assets/041/"+key+".webp":null;
 const cloak=key==="ridge_wind_cloak"?"/assets/ridge078-private/ridge_wind_cloak.webp":null;
 const privateSrc=cloak??(art218Enabled&&resources218.has(key)?"/assets/shron217-private/resources/"+key+".webp":privateRidge078&&ridge078.has(key)?"/assets/ridge078-private/"+key+".webp":huntArtEnabled&&huntArt088.has(key)?"/assets/hunt088-private/"+key+".webp":null);
 return [privateSrc,cloak?"/assets/hero179r1-accessories/male-ridge_wind_cloak.webp":fallback].filter((x):x is string=>!!x);
}
export function Goods({code,name,rarity,artCode,variant,category,relicPhase,cudgelAppearance267,defer=false}:{code:string;name?:string;rarity?:string;artCode?:string;variant?:string;category?:string;relicPhase?:string;cudgelAppearance267?:string;defer?:boolean}) {
  const [failed,setFailed]=useState<ReadonlySet<string>>(()=>new Set());
  const markFailed=(source:string)=>setFailed(prev=>prev.has(source)?prev:new Set([...prev,source]));
  const accepted250=itemCode250(code,variant);
  const actualVariant=accepted250??(variant&&!Object.hasOwn(itemBases250,variant)&&Object.hasOwn(equipmentBase234s,variant)?variant:(Object.hasOwn(equipmentBase234s,code)?code:undefined));
  const localVariant=actualVariant&&Object.hasOwn(variantArt161,actualVariant)?variantArt161[actualVariant]:null;
  const keys=artKeys234s(code,accepted250?undefined:artCode,aliases,actualVariant);
  const exact250=itemIcon250(code,variant,import.meta.env.VITE_SHRON250_PRIVATE_ART==="1");
  // An exact variant illustration wins; otherwise resolve the known base
  // for an item or recipe. A failed preferred image never removes the socket.
  const canonicalNight=Object.keys(nightMaterialNames).find(k=>nightMaterialNames[k]===code.trim());
  const nightExact=accepted250?undefined:nightIcon234t(canonicalNight??code,artCode,variant,true);
  const giftExact=giftIcon243(code);
  const buffyExact=buffyIcon246(code,import.meta.env.VITE_SHRON246_PRIVATE_ART==="1");
  const learned277=import.meta.env.VITE_SHRON276_PRIVATE_ART!=="1"?undefined:code==="bell277"?"/assets/hearth276-private/bell.webp":code==="steam277"?"/assets/hearth276-private/steam.webp":undefined;
  const named286=variant??code;
  const relic286=import.meta.env.VITE_SHRON286_PRIVATE_ART!=="1"?undefined:named286==="284_bell"?"/assets/banks286-private/bell.webp":named286==="284_blade"?"/assets/banks286-private/blade.webp":undefined;
  const prepExact=relic286??learned277??prepIcon265(code,import.meta.env.VITE_SHRON265_PRIVATE_ART==="1");
  const cudgelExact=cudgelIcon267(code,cudgelAppearance267,import.meta.env.VITE_SHRON267_PRIVATE_ART==="1");
  const exact273=itemIcon273(code,import.meta.env.VITE_SHRON273_PRIVATE_ART==="1");
  const village315=/^story_dv315_(clasp|flute|steed|discs)$/.test(code)?"/assets/village315-private/"+code.slice(12)+".webp":undefined;
  const exact346=import.meta.env.VITE_SHRON346_PRIVATE_ART==="1"&&code==="tikh_gate_hook"?"/assets/art346-private/items/tikh_gate_hook.webp":undefined;
  const exact342=import.meta.env.VITE_SHRON346_PRIVATE_ART!=="1"?undefined:code==="tikh_sluice_ward"?"/assets/art342-private/items/tikh_sluice_ward.webp":(actualVariant??code)==="160_night_moon_coat"?"/assets/art342-private/items/160_night_moon_coat.webp":undefined;
  // Exact owner-approved standalone rags art. Existing vector stays the first
  // fallback and the new raster is never used as another template’s proxy.
  const rags041=code==="rags"?["/assets/art041-approved/rags.webp","/assets/0519/rags.svg"]:[];
  const accepted041=exactItemArt041(code,variant??actualVariant,artCode);
  // Existing complete 160×160 icon, not a rig-layer or rejected K04 cell.
  const crusher062=code==="marsh_crusher"&&(!variant||variant===code)&&(!artCode||artCode===code)?marshCrusher062:undefined;
  // 273 tonic is a canonical base illustration, not a variant. It remains
  // the exact fallback after the newer owner-approved standalone cell.
  const candidates=[...rags041,...(exact342?[exact342]:[]),...(exact346?[exact346]:[]),...(village315?[village315]:[]),...(cudgelExact?[cudgelExact]:[]),...(prepExact?[prepExact]:[]),...(exact250?[exact250]:[]),...(buffyExact?[buffyExact]:[]),...(giftExact?[giftExact]:[]),...(nightExact?[nightExact]:[]),...(localVariant?[localVariant]:[]),...(accepted041?[accepted041]:[]),...(exact273?[exact273]:[]),...(crusher062?[crusher062]:[]),...keys.flatMap(key=>[
    ...(Object.hasOwn(variantArt161,key)?[variantArt161[key]]:[]),
    ...(Object.hasOwn(cells,key)?["atlas:"+cells[key]]:[]),...itemSources234s(key),
  ])];
  const effective=candidates.find(url=>!failed.has(url));
  const contour=fallbackIcon234s(actualVariant??code,category);
  const src=effective?contentAsset147(effective):contour;
  const level=rarity160(rarity);
  const label=itemName(actualVariant??code,name);
  return <span className="goods" data-goods-code={code} data-goods-art={effective?"image":"category"} title={[label,rarityLabel160(level)].filter(Boolean).join(" · ")}>
    <span className={"socket rarity-"+(level || "COMMON")} data-rarity={level} data-ui257-cursed={accepted250?.startsWith("250_")&&["Пробудилась","История открыта","Ожидает решения","Проклятие принято"].includes(relicPhase??"")||undefined}>
      {effective?.startsWith("atlas:")?<AtlasCell cell={Number(effective.slice(6))} defer={defer} onFail={()=>markFailed(effective)}/>:
       effective==="/assets/hero179r1-accessories/male-ridge_wind_cloak.webp"?<span className="cloak217-atlas" data-cloak-fallback aria-hidden="true"><img key={src} src={src} alt="" decoding="async" loading={defer?"lazy":undefined} onError={()=>markFailed(effective)}/></span>:
       <img key={src} src={src} alt="" className={effective?undefined:"goods-category234s"} decoding="async" loading={defer&&effective?"lazy":undefined} onError={effective?()=>markFailed(effective):undefined}/>}
      <RarityArt160 rarity={level}/>
    </span>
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
