import type {RescueIntro224} from "./RescuePrologue224";
import type {Adventure164Record} from "./Adventure164Chronicle";
import type {MireChapter145} from "../mire063/api";
import type {Objective141,Campaign171} from "./objective141";
import {useSyncExternalStore} from "react";

export type MarshPoint146={id:string;title:string;body:string};
type MarshRecord146={id:string;title:string;result:string;followup?:string|null};
export type ChronicleProjection097={
  memory196Enabled?:boolean;
  voicesRead217?:{id:string;title:string;choice:string;response:string}[];
  adventure164?:Adventure164Record[];
  mire146?:{points:MarshPoint146[];quests:(MarshRecord146&{done:boolean;place:string})[];records:MarshRecord146[]};
  chapter145?:MireChapter145;
  secrets131?:{id:string;title:string;history:string}[];
  detail?:string;discovery?:string;
  relationships?:{name:string;relation:string;task:string}[];
  chapters:{id:"hearth"|"mire"|"ridge";state:"open"|"complete"}[];
  objective:"return"|"travelling"|"ridge_resume"|"mire_resume"|"ridge_report"|"mire_report"|"mire_claim"|
    "recover"|"ridge"|"mire"|"mire_talk"|"mire_legacy"|"forest"|"free";
};
type Reader={viewer:string;intro224?:RescueIntro224;projection:ChronicleProjection097;finished:string[];last?:string;place?:string; navigation?:Objective141;followGoal?:()=>void;campaign171?:Campaign171;campaignAway171?:boolean};
let read:Reader|undefined;
const listeners=new Set<()=>void>();
const subscribe=(commit:()=>void)=>{listeners.add(commit);return ()=>{listeners.delete(commit);};};
const snapshot=()=>read;

export function publishChronicle097(next:Reader|undefined){
 if(next===read)return;
 read=next;
 for(const update of listeners)update();
}
/** Only the authenticated voice receipt updates this one known sub-section.
 * The normal story synchronization reconciles the complete chronicle next.
 */
export function publishVoiceNotes230(viewer:string,notes:NonNullable<ChronicleProjection097["voicesRead217"]>){
 if(read?.viewer!==viewer)return;
 publishChronicle097({...read,projection:{...read.projection,voicesRead217:notes}});
}
export function useChronicle097(viewer?:string){
 const current=useSyncExternalStore(subscribe,snapshot);
 return current?.viewer===viewer?current:undefined;
}

// An explicit transition from the road opens Records directly, without a read or a write.
let recordsViewer:string|undefined;
export function requestRecords141(viewer:string){recordsViewer=viewer;}
export function takeRecords141(viewer?:string){
 if(!viewer||recordsViewer!==viewer)return false;
 recordsViewer=undefined;
 return true;
}
