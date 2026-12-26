/** Closed 217/218 art stays opt-in. Coordinates are expressed in the existing
 * authoritative 540×960 room plane; this module never changes rooms or access.
 * The art is not published by this flag alone. */
export const roomArt217Enabled=import.meta.env.VITE_SHRON217_PRIVATE_ART==="1";
const root="/assets/shron217-private/";
export const art217=(group:string,name:string)=>root+group+"/"+name+".webp";
const rooms:Record<string,string>={
 izba:"izba",cellar_1:"01_cellar",butchery_2:"02_larder",smeltery_3:"03_smeltery",
 herbalist_4:"04_herbalist",sanctum_5:"05_sanctum",
};
export const backdrop217=(room:string)=>roomArt217Enabled&&rooms[room]?art217("backgrounds",rooms[room]):undefined;
const stations:Record<string,string>={workbench:"workbench",drying172:"drying_rack",vat172:"tanning_vat",table172:"butcher_block",forge174:"forge",grind174:"grindstone",shelf:"medicine_shelf",cauldron:"cauldron",altar194:"altar"};
const chests=new Set(["chest","chest172","chest174","chest176"]);
const hatches=new Set(["lower_hatch174","lower_hatch176","lower_hatch194","hatch_stand"]);
/** The atlas has only a closed chest/hatch and cold stations. Preserve the
 * established open-state assets and do not invent alternate item states. */
export function fixtureArt217(id:string,legacy:string,enabled:boolean,chestOpen=false){
 if(!enabled)return legacy;
 if(stations[id])return art217("stations",stations[id]);
 if(chests.has(id)&&!chestOpen)return art217("props","chest");
 if(hatches.has(id)&&legacy.endsWith("/closed.webp"))return art217("props","hatch");
 return legacy;
}
export const edgeArt217=roomArt217Enabled?art217("backgrounds","edge"):undefined;
