import {useGameStore} from "../store/useGameStore";

// Keep navigation available while the destination's component is a lazy chunk.
let equipment=false,watch=false,needs=false;
export const wantsEquipment=()=>equipment;
export const wantsWatch=()=>watch;
export const resetEquipment=()=>{equipment=false};
export const resetWatch=()=>{watch=false};
export const wantsNeeds170=()=>needs;
export const resetNeeds170=()=>{needs=false};
export function openNeeds170(){needs=true;useGameStore.getState().setActiveModal("COMMUNITY");}
export function openEquipment093(){
 equipment=true;
 useGameStore.getState().setActiveModal("BAG");
}
export function openWatch093(){
 watch=true;
 useGameStore.getState().setActiveModal("COMMUNITY");
}
