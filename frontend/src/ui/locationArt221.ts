/** Closed portrait location plates. The caller supplies the existing
 * authoritative route region, never a proposed/unopened destination.
 * Narrative illustrations retain priority; none of these plates is a
 * story scene, boss arena, map unlock or server coordinate. */
export type LocationPlate221={id:string;ground:{x:number;y:number;height:number;aspect:number}};
const plate=(id:string,x:number,y:number,height:number):LocationPlate221=>({id,ground:{x,y,height,aspect:756/1344}});
const ordinary:Readonly<Record<string,LocationPlate221>>={
 REG_045_BLACKWOODS:plate("blackwoods",.53,.62,.145),
 REG_045_ROTTEN_MIRE:plate("rotten_mire",.54,.605,.14),
 REG_045_ABANDONED_GRAVEYARD:plate("graveyard",.53,.615,.145),
 REG_045_DEAD_VILLAGE:plate("dead_village",.515,.62,.145),
 REG_045_DROWNED_MILL:plate("drowned_mill",.62,.64,.145),
 REG_045_STONE_MEZHA:plate("stone_mezha",.60,.64,.145),
 REG_045_SHATTERED_IDOL_SHRINE:plate("outer_shrine",.64,.655,.145),
};
const ridgeApproach=plate("dry_ridge",.53,.645,.145);
export const locationArt221Enabled=import.meta.env?.VITE_SHRON221_PRIVATE_ART==="1";
export function locationPlate221({region,land,intro=false,enabled=locationArt221Enabled}:{
 region?:string;land?:string;intro?:boolean;enabled?:boolean;
}):LocationPlate221|undefined{
 if(!enabled||intro)return undefined;
 if(region)return Object.hasOwn(ordinary,region)?ordinary[region]:undefined;
 // The older story/hunt entry has no generic REG_045 route ID. Only its
 // approach changes; ridge-wind, tower, mire and all boss scenes remain.
 return land==="ridge-foot"?ridgeApproach:undefined;
}
