import type {VisualWeather130} from "../ui/weather130";

/** Select only observed environment and current surface. No new audio assets
 * or rights inference; names are the established 046 mixer inventory. */
export function roadAmbient227(region:string|undefined,title:string|undefined,conditions:VisualWeather130|undefined){
 const rainy=conditions?.weather==="rain"||conditions?.weather==="storm";
 const night=conditions?.part==="night";
 if(rainy)return "rain";
 const place:Record<string,string>={
  REG_045_BLACKWOODS:night?"night":"forest",REG_045_ROTTEN_MIRE:"pond",
  REG_045_ABANDONED_GRAVEYARD:"nav-forest",REG_045_DEAD_VILLAGE:night?"night":"village",
  REG_045_STONE_MEZHA:"mine",REG_045_DROWNED_MILL:"mill",
  REG_045_SHATTERED_IDOL_SHRINE:"nav-presence",REG_045_ROOT_RIFT:"nav-dungeon",
  "Чернолесье":night?"night":"forest","Гнилая топь":"pond","Заброшенный погост":"nav-forest",
  "Мёртвая деревня":night?"night":"village","Каменная межа":"mine","Затопленная мельница":"mill",
  "Капище расколотого Идола":"nav-presence","Разлом под корнями":"nav-dungeon",
 };
 return (region&&place[region])||(title&&place[title])||(night?"night":"forest");
}
export function homeAmbient227(room:string,fire:string|undefined,night:boolean,weather:VisualWeather130["weather"]|undefined,forge:boolean,healer:boolean){
 if(room==="smeltery_3"&&forge)return "forge";
 if(room==="herbalist_4"&&healer)return "campfire";
 if(room!=="izba")return "mine";
 if(["burning","normal","dying","fierce","strong","weak","embers"].includes(fire??""))return "campfire";
 if(weather==="rain"||weather==="storm")return "rain";
 return night?"night":"village";
}
