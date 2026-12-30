/** SHR-DEV-093: visual placement only. This table never unlocks travel.
 *  Coordinates are fractions of the existing 756 × 1344 WORLD_W/WORLD_H.
 *  Expedition IDs are identifiers, not replacement indices for depart:road.
 */
export type World093Motif = "forest" | "bog" | "graves" | "stones" | "village" | "mill" |
  "shrine" | "rift" | "home" | "gate" | "tower";
export type World093RouteArt = {
  id:string; label:string; range:"route"|"trail"|"story"|"home";
  x:number; y:number; art:string; cardArt:string; width:number; anchorY:number;
  motif:World093Motif; short:string; via?:string;
};
type Area = "overgrown_edge" | "rotting_marsh" | "burnt_graveyard" | "ancient_sanctum";
type Regular = "REG_045_BLACKWOODS" | "REG_045_ROTTEN_MIRE" | "REG_045_ABANDONED_GRAVEYARD" |
  "REG_045_DEAD_VILLAGE" | "REG_045_STONE_MEZHA" | "REG_045_DROWNED_MILL" |
  "REG_045_SHATTERED_IDOL_SHRINE" | "REG_045_ROOT_RIFT" | "REG_268_TIKHOVODIE";

const tile = (key:string) => `/assets/0510/${key}.jpg`;
const scene = (key:string) => `/assets/042/bg_${key}.webp`;
const world = (key:string) => `/assets/world078-private/world_map_${key}.webp`;
const travel = (key:string) => `/assets/travel081-private/travel_${key}.webp`;

function route(id:Regular,label:string,x:number,y:number,motif:World093Motif,
  icon:string,cardArt:string,short:string,via:string):World093RouteArt {
  return {id,label,range:"route",x,y,art:tile(icon),cardArt,width:76,anchorY:.84,motif,short,via};
}
function trail(id:Area,label:string,x:number,y:number,motif:World093Motif,
  icon:string,cardArt:string,short:string,via:string):World093RouteArt {
  return {id,label,range:"trail",x,y,art:tile(icon),cardArt,width:62,anchorY:.84,motif,short,via};
}

/** Server Region.name is the currently exposed join key.
 *  Unknown names should use a generic motif, not change or alias command IDs.
 */
export const world093Routes:Record<string,World093RouteArt> = {
  "Чернолесье":route("REG_045_BLACKWOODS","Чернолесье",.206,.353,"forest","forest",scene("forest_camp"),
    "Старая тропа уходит в чащу. У опушки ещё можно найти сухие ветки.","overgrown_edge"),
  "Гнилая топь":route("REG_045_ROTTEN_MIRE","Гнилая топь",.336,.870,"bog","mire",scene("rotting_marsh"),
    "Вода скрывает старый тракт. Под осокой попадаются следы прежних путников.","rotting_marsh"),
  "Заброшенный погост":route("REG_045_ABANDONED_GRAVEYARD","Погост",.211,.574,"graves","crosses",scene("burnt_graveyard"),
    "Кресты покосились, а тропа под золой всё ещё видна.","shelter"),
  "Мёртвая деревня":route("REG_045_DEAD_VILLAGE","Деревня",.774,.529,"village","village",scene("abandoned_well"),
    "Колодец молчит. В опустевших дворах остались следы недавней жизни.","shelter"),
  "Каменная межа":route("REG_045_STONE_MEZHA","Каменная межа",.720,.387,"stones","stones",tile("stones"),
    "Камни стоят там, где дорога меняет направление. На некоторых ещё различимы насечки.","REG_045_BLACKWOODS"),
  "Затопленная мельница":route("REG_045_DROWNED_MILL","Мельница",.763,.779,"mill","mill",tile("mill"),
    "Вода дошла до колеса. За покосившейся стеной ещё видны балки.","REG_045_DEAD_VILLAGE"),
  "Капище расколотого Идола":route("REG_045_SHATTERED_IDOL_SHRINE","Капище",.420,.273,"shrine","idol",scene("ancient_sanctum"),
    "На поляне уцелело каменное основание. От старого идола остались обломки.","REG_045_STONE_MEZHA"),
  "Тиховодье":route("REG_268_TIKHOVODIE","Тиховодье",.583,.895,"village","mill",scene("rotting_marsh"),
    "Тихие берега и уцелевшие ремесленные находки открытого города.","REG_045_ROTTEN_MIRE"),
  "Разлом под корнями":route("REG_045_ROOT_RIFT","Разлом",.252,.155,"rift","rift",tile("rift"),
    "Корни разошлись над щелью в земле. Снизу тянет сырым холодом.","REG_045_STONE_MEZHA"),
};

export const world093Trails:Record<Area,World093RouteArt> = {
  overgrown_edge:trail("overgrown_edge","Опушка",.220,.465,"forest","forest",scene("forest_camp"),
    "Короткая тропа от избы к бурелому и старым колеям.","shelter"),
  rotting_marsh:trail("rotting_marsh","Тропа в топь",.204,.755,"bog","mire",scene("rotting_marsh"),
    "За прибрежной травой начинается ближняя трясина.","shelter"),
  burnt_graveyard:trail("burnt_graveyard","Горелый погост",.236,.664,"graves","crosses",scene("burnt_graveyard"),
    "Пепел лежит между обугленными оградами. Это ближняя тропа, не длинная экспедиция.","REG_045_ABANDONED_GRAVEYARD"),
  ancient_sanctum:trail("ancient_sanctum","Древнее капище",.743,.275,"shrine","idol",scene("ancient_sanctum"),
    "Замшелые камни образуют круг там, где лес редеет.","REG_045_STONE_MEZHA"),
};

/** The three painted landmarks retain their original world coordinates/pivots.
 *  A story point opens the existing quest or resumes it; never instantiate a boss.
 */
export const world093StoryArt:Record<"home"|"mire"|"ridge",World093RouteArt> = {
  home:{id:"shelter",label:"Изба",range:"home",x:.50,y:.522,art:world("shelter"),cardArt:"/assets/01_izba_day.jpg",
    width:205,anchorY:.85,motif:"home",short:"У очага можно перевести дух перед дорогой."},
  mire:{id:"swamp_gate",label:"Болотные земли",range:"story",x:.405,y:.733,art:world("swamp_gate"),cardArt:travel("swamp_depths"),
    width:126,anchorY:.903,motif:"gate",short:"Гати уходят в туман. Здесь начинается расследование Борислава.",via:"shelter"},
  ridge:{id:"belltower",label:"Сухой Кряж",range:"story",x:.63,y:.182,art:world("belltower"),cardArt:travel("ridge_foot"),
    width:171,anchorY:.938,motif:"tower",short:"Дорога поднимается между скал. К вершине ведёт старая каменная тропа.",via:"shelter"},
};

/** Optional art copy, to be used only once the relevant quest confirms discovery. */
export const world093BossArt={
  mire:{name:"Гатейник",cardArt:travel("gatekeeper_approach")},
  ridge:{name:"Глухой Звонарь",cardArt:travel("ridge_belltower")},
} as const;

/** A curated sampling of real positive-probability survival_042 event loot.
 *  These are previews, not guaranteed rewards or a client-side loot table.
 */
export const world093TrailLoot:Record<Area,{code:string;name:string}[]> = {
  overgrown_edge:[{code:"dry_branch",name:"Сухой сук"},{code:"bast",name:"Пучок лыка"},{code:"rusty_nails",name:"Ржавые гвозди"}],
  rotting_marsh:[{code:"marsh_ore",name:"Болотная руда"},{code:"bog_amber",name:"Болотный янтарь"},{code:"wolf_sinew",name:"Волчья жила"},{code:"rusty_nails",name:"Ржавые гвозди"}],
  burnt_graveyard:[{code:"rusty_nails",name:"Ржавые гвозди"},{code:"bone_hook",name:"Костяной крючок"},{code:"bog_amber",name:"Болотный янтарь"}],
  ancient_sanctum:[{code:"bog_amber",name:"Болотный янтарь"},{code:"wolf_sinew",name:"Волчья жила"},{code:"bone_hook",name:"Костяной крючок"}],
};

/** Visual adjacency only; a parent here is not an unlock requirement. */
export const world093Links:ReadonlyArray<readonly [from:string,to:string]> =
  [...Object.values(world093Routes),...Object.values(world093Trails),...Object.values(world093StoryArt)]
    .flatMap(p=>p.via ? [[p.via,p.id] as const] : []);
