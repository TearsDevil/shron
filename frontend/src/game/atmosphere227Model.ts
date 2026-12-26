import type {VisualWeather130} from "../ui/weather130";

export const atmosphere227Enabled=import.meta.env?.VITE_SHRON227_PRIVATE_ART==="1";
export const atmosphere227Art=(name:string)=>"/assets/shron227-private/atmosphere/"+name+".webp";
type Layer = {art:string; x:number;y:number;width:number;height:number;opacity:number;motion:"drift"|"rise"|"leaf"|"dust"};
export type Atmosphere227Plan={id:string; layers:readonly Layer[]; rain?:boolean; storm?:boolean};
const layer=(art:string,x:number,y:number,width:number,height:number,opacity:number,motion:Layer["motion"]):Layer=>({art,x,y,width,height,opacity,motion});
/** Only observed local weather and room state enter this list. No hidden event
 * chance, reward, undiscovered location, or boss telegraph enters an effect. */
export function roadAtmosphere227(region:string|undefined,conditions:VisualWeather130|undefined,land?:string,scene?:string):Atmosphere227Plan|undefined{
 if(!conditions)return undefined;
 const {weather,part}=conditions;
 const swamp=region==="REG_045_ROTTEN_MIRE"||land?.startsWith("swamp")||scene==="rotting_marsh";
 const forest=region==="REG_045_BLACKWOODS"||land==="forest";
 const nav=region==="REG_045_ROOT_RIFT"||scene==="ancient_sanctum";
 const dim=part==="night"?.72:1;
 if(weather==="rain"||weather==="storm")return {id:weather,layers:swamp?[layer("swamp_mist",.5,.67,1.08,.24,.3*dim,"drift")]:[],rain:true,storm:weather==="storm"};
 if(weather==="fog")return {id:swamp?"swamp_fog":"fog",layers:[layer("fog_deep",.52,.38,1.08,.36,.52*dim,"drift"),layer(swamp?"swamp_mist":"fog_ground",.48,.67,1.2,.35,.55*dim,"drift")]};
 if(nav)return {id:"rift",layers:[layer("black_plague",.63,.32,.54,.4,.27,"rise")]};
 if(weather==="wind"&&forest)return {id:"wind",layers:[layer("falling_leaves",.45,.42,1,1,.6*dim,"leaf")]};
 if(swamp)return {id:"swamp",layers:[layer("swamp_mist",.52,.68,1.1,.3,.38*dim,"drift")]};
 if(forest&&part!=="night")return {id:"forest",layers:[layer("forest_pollen",.52,.46,.88,.62,.65,"dust")]};
 return undefined;
}
export function roomAtmosphere227(room:string,fire:string|undefined,night:boolean,restoredForge=false):Atmosphere227Plan|undefined{
 if(room==="izba"){
  if(fire==="burning"||fire==="normal"||fire==="fierce"||fire==="strong")return {id:"hearth",layers:[layer("hearth_smoke",.17,.30,.24,.35,.48,"rise"),layer("fire_embers",.17,.44,.17,.22,.54,"dust")]};
  if(fire==="dying"||fire==="embers"||fire==="weak")return {id:"embers",layers:[layer("hearth_smoke",.17,.31,.20,.27,.25,"rise")]};
  return night?undefined:{id:"room_dust",layers:[layer("dust_light",.67,.42,.8,.82,.39,"dust")]};
 }
 if(room==="smeltery_3"&&restoredForge)return {id:"forge",layers:[layer("fire_embers",.2,.48,.30,.46,.44,"dust")]};
 if(room==="sanctum_5")return {id:"sanctum",layers:[layer("fog_ground",.5,.75,1.03,.22,.26,"drift")]};
 return {id:"cellar_dust",layers:[layer("dust_light",.52,.47,.86,.75,.32,"dust")]};
}
