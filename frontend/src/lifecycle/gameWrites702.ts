// Read-only busy observation of the existing API transport. Never queue,
// retry, cancel, modify or settle a gameplay request here.
import {useSyncExternalStore} from "react";
let count=0;
const listeners=new Set<()=>void>();
const emit=()=>{for(const listener of [...listeners])try{listener()}catch{/* observation cannot change a native request */}};
export function startGameplayWrite702(){
 count++;emit();let ended=false;
 return ()=>{if(ended)return;ended=true;count--;emit();};
}
export const pendingGameplayWrites702=()=>count;
const subscribe=(listener:()=>void)=>{listeners.add(listener);return()=>{listeners.delete(listener)}};
export const useGameplayWrites702=()=>useSyncExternalStore(subscribe,pendingGameplayWrites702,()=>0);
