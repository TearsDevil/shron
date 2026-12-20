import {useSyncExternalStore} from "react";

export type ChronicleProjection097={
  secrets131?:{id:string;title:string;history:string}[];
  detail?:string;discovery?:string;
  relationships?:{name:string;relation:string;task:string}[];
  chapters:{id:"hearth"|"mire"|"ridge";state:"open"|"complete"}[];
  objective:"return"|"travelling"|"ridge_resume"|"mire_resume"|"ridge_report"|"mire_report"|"mire_claim"|
    "recover"|"ridge"|"mire"|"mire_talk"|"mire_legacy"|"forest"|"free";
};
type Reader={viewer:string;projection:ChronicleProjection097;finished:string[];last?:string;place?:string};
let read:Reader|undefined;
const listeners=new Set<()=>void>();
const subscribe=(commit:()=>void)=>{listeners.add(commit);return ()=>{listeners.delete(commit);};};
const snapshot=()=>read;

export function publishChronicle097(next:Reader|undefined){
 if(next===read)return;
 read=next;
 for(const update of listeners)update();
}
export function useChronicle097(viewer?:string){
 const current=useSyncExternalStore(subscribe,snapshot);
 return current?.viewer===viewer?current:undefined;
}
