import {GameButton} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {useRef,useState} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {HutSnapshot,WorkshopPatch} from "../types/game";
export function Maintain({level,item_id,disabled=false,onSuccess,patch,onBusy}:{level?:number;item_id?:string;disabled?:boolean;onSuccess?:()=>void;patch?:WorkshopPatch;onBusy?:(busy:boolean)=>void}){
  const [busy,lock]=useState(false);
  const pending=useRef(false);
  async function apply(){
    if(pending.current||disabled)return;
    pending.current=true;
    lock(true);onBusy?.(true);
    const s=useGameStore.getState();
    try{
      if(!s.token)return;
      const {snapshot}=await request<{snapshot:HutSnapshot}>("/crafting/maintain",s.token,{level,item_id,patch:!!patch,version:s.craftingBook?.inventory_version});
      useGameStore.setState({snapshot});
      void s.loadCraftingBook(true);
      s.showToast(level?"Верстак улучшен":patch?"Заплата поставлена":"Прочность восстановлена");
      onSuccess?.();
    }catch(err){s.showToast((err as Error).message);void s.loadCraftingBook(true)}
    finally{pending.current=false;lock(false);onBusy?.(false)}
  }
  return <GameButton type="button" disabled={busy||disabled} className="iron-btn" icon={<TravelIcon name="hand"/>} onClick={apply}>{level?"Улучшить · сук × "+2*level+" · гвозди × "+level :patch ? (patch.guided?"Заплата Борислава":"Поставить заплату") : "Починить"}</GameButton>
}
