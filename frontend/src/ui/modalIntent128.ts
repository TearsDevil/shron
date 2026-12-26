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

// One-shot read-only navigation to the known ferry page, not a story command.
let ferryOath211=false;
export function openFerryOath211(){ferryOath211=true;useGameStore.getState().setActiveModal("TALE201");}
export function takeFerryOath211(){const wanted=ferryOath211;ferryOath211=false;return wanted;}
