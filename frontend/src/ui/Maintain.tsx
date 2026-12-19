import {GameButton} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {useRef,useState} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {HutSnapshot} from "../types/game";
export function Maintain({level,item_id,disabled=false,onSuccess}:{level?:number;item_id?:string;disabled?:boolean;onSuccess?:()=>void}){
  const [busy,lock]=useState(false);
  const pending=useRef(false);
  async function apply(){
    if(pending.current||disabled)return;
    pending.current=true;
    lock(true);
    const s=useGameStore.getState();
    try{
      const {snapshot}=await request<{snapshot:HutSnapshot}>("/crafting/maintain",s.token!,{level,item_id});
      useGameStore.setState({snapshot});
      void s.loadCraftingBook();
      s.showToast(level?"Верстак улучшен":"Прочность восстановлена");
      onSuccess?.();
    }catch(err){s.showToast((err as Error).message)}
    finally{pending.current=false;lock(false)}
  }
  return <GameButton type="button" disabled={busy||disabled} className="iron-btn" icon={<TravelIcon name="hand"/>} onClick={apply}>{level?"Улучшить · сук × "+2*level+" · гвозди × "+level:"Починить"}</GameButton>
}
