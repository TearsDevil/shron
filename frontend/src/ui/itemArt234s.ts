/** Art-only aliases: the inventory identity, quantities and translated labels
 * are NEVER changed by this resolver. These are explicitly inspected temporary
 * stand-ins, not new item artwork. See SHRON_234S_MISSING_ART.md. */
export const materialProxy234s:Readonly<Record<string,string>>={
 watch_black_pin:"forged_spike",watch_spring:"scrap_metal",watch_burnt_cord:"bast",
 watch_hort_tendon:"wolf_sinew",watch_moon_hide:"rags",watch_black_fang:"wolf_fang",
 watch_bitter_root:"hazel_rod",watch_field_resin:"bog_amber",watch_silver_moss:"glowing_moss",
 hunt_trophy_marsh_light:"glowing_moss",
};
export const equipmentBase234s:Readonly<Record<string,string>>={
 "209_last_bank_oar":"ember_brand","160_grip_club":"knotted_cudgel",
 "160_hunter_buckler":"bark_buckler","160_road_coat":"hide_coat",
 "160_firm_lapti":"bast_lapti","160_wolf_coat":"hide_coat",
 "160_raven_boots":"marsh_boots","160_bark_ward":"bark_sign","160_frost_ward":"amber_ward_talisman",
 "160_leech_spear":"hunter_spear","160_marsh_crusher":"marsh_crusher",
 "160_boundary_pike":"polearm_pike","160_watch_cleaver":"iron_cleaver",
 "160_night_pin_shield":"bark_buckler","160_night_cord_belt":"whetstone_strap",
 "160_night_hort_club":"spiked_club","160_night_moon_coat":"hide_coat",
 "160_night_resin_ward":"bark_sign","160_night_moss_boots":"bast_lapti",
 // Keep the genuine bases for worn art and fallback if 250 icons cannot load.
 "160_quiet_step":"bast_lapti","160_second_voice":"bark_sign",
 "160_gate_knocker":"spiked_club","160_last_thaw":"amber_ward_talisman",
 "160_third_rooster":"bark_buckler","160_reed_coat":"hide_coat",
 "250_axe":"iron_cleaver","250_shield":"bark_buckler",
 "250_boots":"marsh_boots","250_ward":"amber_ward_talisman",
};
/** Same known base-silhouette contract as server appearance_120.
 * The label stays the variant's label everywhere except the read-only rig DTO. */
export const baseSilhouetteNames252=Object.freeze({
 "160_night_cord_belt":["Пояс с обугленной тетивой","RARE"],
 "160_night_moon_coat":["Кафтан из серебристых лоскутов","RARE"],
 "160_night_resin_ward":["Лекарский знак на смоле","RARE"],
 "160_night_moss_boots":["Лапти с мягким лекарским мхом","RARE"],
 "160_quiet_step":["Лапти «Не буди»","RARE"],"160_second_voice":["Знак «Второй голос»","RARE"],
 "160_gate_knocker":["Колотушка привратника","RARE"],"160_last_thaw":["Оберег «До первой капели»","EPIC"],
 "160_third_rooster":["Щит «Третьи петухи»","EPIC"],"160_reed_coat":["Кафтан «Брод без имени»","EPIC"],
 "250_axe":["Тесак «Вдовья доля»","RELIC"],"250_shield":["Щит «Седьмой стук»","RELIC"],
 "250_boots":["Сапоги «Без рассвета»","RELIC"],"250_ward":["Оберег «Тёплое место»","RELIC"],
} as const);
export function baseSilhouetteName252(id:string){
 return Object.hasOwn(baseSilhouetteNames252,id)?baseSilhouetteNames252[id as keyof typeof baseSilhouetteNames252]:undefined;
}
const own=(map:Readonly<Record<string,string>>,key:string)=>Object.hasOwn(map,key)?map[key]:undefined;

/** Fixed private icon contract. New art is opt-in and exact only; never turn an
 * arbitrary DTO value into an asset request, alter an inventory identifier, or
 * treat a recipe ID as a new item. Equipment instances normally carry a base
 * template plus the actual variant in genetics/equipment160. */
export const nightIconIds234t=Object.freeze([
 "watch_black_pin","watch_spring","watch_burnt_cord","watch_hort_tendon","watch_moon_hide",
 "watch_black_fang","watch_bitter_root","watch_field_resin","watch_silver_moss","hunt_trophy_marsh_light",
 "160_night_pin_shield","160_night_cord_belt","160_night_hort_club","160_night_moon_coat",
 "160_night_resin_ward","160_night_moss_boots",
] as const);
const knownNightIcons234t=new Set<string>(nightIconIds234t);
export function nightIcon234t(code:string,artCode?:string,variant?:string,enabled=false):string|undefined{
 if(!enabled)return undefined;
 // The real item/variant wins over its optional artwork hint. Recipe products
 // may arrive by the old prepare_ ID; normalize only the exact known targets.
 for(const k of [variant,code,artCode]){
  if(!k)continue;
  const key=k.startsWith("watch_prepare_")?"watch_"+k.slice(14):k;
  if(knownNightIcons234t.has(key))return "/assets/night234t/"+key+".webp";
 }
 return undefined;
}

export function artKeys234s(code:string,artCode:string|undefined,aliases:Readonly<Record<string,string>>,variant?:string):string[]{
 // Server art_code is often the template itself; normalize *after* choosing it.
 // In an upgraded or old save it can be absent/unknown. Fall back to the actual
 // template, not a file guessed from a Russian label or from the rarity frame.
 // A known actual variant takes priority over an optional art hint.
 const keys=[variant&&own(equipmentBase234s,variant)?variant:undefined,artCode,code].filter((x):x is string=>!!x).flatMap(k=>{
  const alias=own(aliases,k)??k;
  const normalized=alias.startsWith("watch_prepare_")?"watch_"+alias.slice(14):alias;
  const base=own(equipmentBase234s,normalized)??own(materialProxy234s,normalized);
  return base?[normalized,base]:[normalized];
 });
 return [...new Set(keys)];
}

// Last-resort local category contours, not depictions of specific treasures.
// SVG is embedded in the JS bundle; no extra downloads, source art or retries.
// Every category has a distinct recognizable silhouette at even 22px.
const contours={
 RESOURCE:"M3 14l3-5 5 1 3-6 5 3 2 7-4 6H7z M4 14l9 1 4 5 M13 15l6-8",
 WEAPON:"M3 20l5-6m-2-2 5 5m-2-4L19 3l2 1-1 3-9 8M2 20l2 2",
 ARMOR:"M7 3l3 2h4l3-2 5 5-4 4-2-2v11H8V10l-2 2-4-4z M10 5l2 5 2-5",
 TOOL:"M3 20l11-12 3 3L6 22z M11 5l3-3 7 6-3 4z",
 CONSUMABLE:"M8 3h8l-1 4v3l5 7a2 2 0 0 1-2 4H6a2 2 0 0 1-2-4l5-7V7z M8 15h8",
 QUEST:"M7 5a4 4 0 1 1 6 3l8 8-2 2-2-2-2 2-2-2 1-1-4-4A4 4 0 0 1 7 5z M8 5h.1",
 RIDDLE:"M5 4h12l2 3v14H7L4 18V4z M8 9h7m-7 4h8m-8 4h5",
 HUNT_TROPHY:"M12 3l3 6 6 1-4 5 1 6-6-3-6 3 1-6-4-5 6-1z",
 BAG:"M8 4h8l-2 5 6 6v6H4v-6l6-6z M10 9h4 M9 17h6",
} as const;
export type GoodsCategory234s=keyof typeof contours;
const inferred:Readonly<Record<string,GoodsCategory234s>>={
 starosta_key:"QUEST",rune_key:"QUEST",wire:"RESOURCE",mire_gatekeeper_sign:"QUEST",ridge_cracked_clapper:"QUEST","213_scribe_quill":"QUEST",
 knotted_cudgel:"WEAPON",spiked_club:"WEAPON",marsh_crusher:"WEAPON",polearm_pike:"WEAPON",iron_cleaver:"WEAPON",ember_brand:"WEAPON",hunter_spear:"WEAPON",
 bast_lapti:"ARMOR",rawhide_satchel:"BAG",hide_coat:"ARMOR",marsh_boots:"ARMOR",bark_buckler:"ARMOR",ridge_wind_cloak:"ARMOR",whetstone_strap:"ARMOR",bark_sign:"ARMOR",amber_ward_talisman:"ARMOR",
 bone_fishing_rod:"TOOL",hearth_torch:"TOOL",forest_snare:"TOOL",iron_pick_axe:"TOOL",smith_hammer:"TOOL",ridge_signal_mallet:"TOOL",ridge_trail_marker:"TOOL",
 field_wrap:"CONSUMABLE",antivenom:"CONSUMABLE",tonic:"CONSUMABLE",trail_ration:"CONSUMABLE",dried_catch:"CONSUMABLE",
};
export function fallbackCategory234s(code:string,category?:string):GoodsCategory234s{
 const base=own(equipmentBase234s,code)??code;
 return (Object.hasOwn(inferred,base)?inferred[base]:undefined)??(code.startsWith("riddle_")?"RIDDLE":code.startsWith("hunt_trophy_")?"HUNT_TROPHY":
   category&&Object.hasOwn(contours,category)?category as GoodsCategory234s:"RESOURCE");
}
const svg=(d:string)=>"data:image/svg+xml,"+encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="${d}" fill="#59482e" stroke="#d5bd8d" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round"/></svg>`);
const categoryIcons=Object.fromEntries(Object.entries(contours).map(([k,d])=>[k,svg(d)])) as Record<GoodsCategory234s,string>;
export const fallbackIcon234s=(code:string,category?:string)=>categoryIcons[fallbackCategory234s(code,category)];
