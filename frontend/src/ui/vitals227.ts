import {validVitals223,type SelfVitals223} from "../store/snapshot223.ts";

/**
 * QA052: never pair the just-resolved road value with a max from a different
 * response (notably a pre-customization CharacterSelf at 100).
 * A native v030 response includes selfVitals and, for old consumers,
 * heroMax217. When reading older builds, use the whole known pair instead
 * of inventing or clipping a limit.
 */
export function roadVitals227(state:{
 selfVitals?:SelfVitals223;
 heroMax217?:{hp:number;energy:number};
 edge?:{hp:number;energy:number};
}|undefined,player:SelfVitals223):SelfVitals223{
 if(!state?.edge)return player;
 if(validVitals223(state.selfVitals)) return state.selfVitals;
 if(state.heroMax217){
  const pair={...player,hp:state.edge.hp,stamina:state.edge.energy,
    max_hp:state.heroMax217.hp,max_stamina:state.heroMax217.energy};
  if(validVitals223(pair)) return pair;
 }
 // An old story response cannot supply an authoritative maximum. Wait for
 // its matching full character snapshot; don't show an impossible 107/100.
 return player;
}
