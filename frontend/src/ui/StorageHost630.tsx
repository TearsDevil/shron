import {useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {consumeStorage630Intent} from "./storage630Intent";
import PersonalStorage612 from "./PersonalStorage612";
export default function StorageHost630(){
 const token=useGameStore(s=>s.token),viewer=useGameStore(s=>s.snapshot?.me.id);
 const [slot]=useState(()=>viewer?consumeStorage630Intent(viewer):undefined);
 const close=()=>useGameStore.getState().setActiveModal("NONE");
 if(!token||!viewer||!slot)return <button type="button" onClick={close}>Вернуться в клеть</button>;
 return <PersonalStorage612 token={token} playerId={viewer} open setOpen={v=>{if(!v)close()}} disabled={false} onWorkbench={close} onExit={close} onReconcile={()=>{}} sceneSlot={slot}/>;
}
