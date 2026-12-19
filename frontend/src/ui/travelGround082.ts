export type TravelLand="forest"|"swamp-path"|"swamp-depths"|"gatekeeper"|"ridge-foot"|"ridge-wind"|"ridge-tower";
type Ground={x:number;y:number;height:number;aspect:number};
type Point=readonly [number,number];
// Coordinates in reviewed 562 × 1000 art: trail, boards or stone, never mist/water.
const privateGround:Record<TravelLand,readonly [number,number,number]>={
 forest:[370,614,141],
 "swamp-path":[327,636,130],
 "swamp-depths":[266,578,111],
 gatekeeper:[283,633,133],
 "ridge-foot":[198,654,132],
 "ridge-wind":[206,687,117],
 "ridge-tower":[280,721,127],
};
// Public fallbacks are landscape art, not the same composition as the WebP pack.
const publicGround:Record<string,readonly [number,number,number]>={
 abandoned_well:[684,605,104],
 ancient_sanctum:[641,602,101],
 burnt_graveyard:[642,556,99],
 forest_camp:[659,605,98],
 night_thicket:[628,605,103],
 rotting_marsh:[666,596,96],
};
export function travelGround(land?:TravelLand, scene?:string, privateLoaded=false):Ground{
 if(land&&privateLoaded){
  const [x,y,height]=privateGround[land];
  return {x:x/562,y:y/1000,height:height/1000,aspect:562/1000};
 }
 if(scene&&publicGround[scene]){
  const [x,y,height]=publicGround[scene];
  return {x:x/1280,y:y/720,height:height/720,aspect:1280/720};
 }
 return {x:.52,y:.79,height:.136,aspect:347/231};
}
// Foot pivot of each existing 96×148 source (opaque silhouette: alpha > 70,
// midpoint of the lowest five occupied raster lines). Order idle/walk-0/walk-1.
const soles:Record<string,readonly Point[]>={
 preset_f_craftsman_0:[[52,144],[35,143],[54,142]],
 preset_f_fisher_0:[[51.5,144],[50.5,143],[52.5,144]],
 preset_f_herbalist_0:[[39,144],[38,144],[40.5,143]],
 preset_f_leatherworker_0:[[58,144]],
 preset_f_scout_0:[[56,144],[55,143],[57,144]],
 preset_m_fisherman_0:[[46,144],[40,144],[47,142]],
 preset_m_guardsman_0:[[50.5,144],[33.5,143],[52.5,143]],
 preset_m_hunter_0:[[39,144],[20.5,144],[41,142]],
 preset_m_wanderer_0:[[46,144],[40,144],[47,142]],
};
export function sole(preset:string, frame:number):Point{
 return soles[preset]?.[frame]??soles[preset]?.[0]??[48,144];
}
