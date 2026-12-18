import {useRef,useState} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {HutSnapshot} from "../types/game";
export function Maintain({level,item_id}:{level?:number;item_id?:string}){
  const [busy,lock]=useState(false);
  const pending=useRef(false);
  async function apply(){
    if(pending.current)return;
    pending.current=true;
    lock(true);
    const s=useGameStore.getState();
    try{
      const {snapshot}=await request<{snapshot:HutSnapshot}>("/crafting/maintain",s.token!,{level,item_id});
      useGameStore.setState({snapshot});
      void s.loadCraftingBook();
      s.showToast(level?"Верстак улучшен":"Прочность восстановлена");
    }catch(err){s.showToast((err as Error).message)}
    finally{pending.current=false;lock(false)}
  }
  return <button disabled={busy} className="iron-btn" onClick={apply}>{level?"Улучшить · сук × "+2*level+" · гвозди × "+level:"Починить"}</button>
}
