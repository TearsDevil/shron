import { useGameStore } from "../store/useGameStore";
let selected: string|null|undefined;
export function openBestiary(enemyId?:string){
 selected=enemyId??null;
 useGameStore.getState().setActiveModal("CHRONICLE");
}
export function takeBestiaryLink(){
 const pending=selected;
 selected=undefined;
 return pending;
}
