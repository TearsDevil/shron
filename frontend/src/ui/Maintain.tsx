import {GameButton} from "./GameUi096";
import {Art220} from "./Art220";
import {TravelIcon} from "./TrailIcon095";
import {useRef,useState} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {HutSnapshot,WorkshopPatch} from "../types/game";
import materialLabels from "./labels042.json";
export function Maintain({level,item_id,disabled=false,onSuccess,patch,onBusy,showCost=false,buffyNeedle=false}:{level?:number;item_id?:string;disabled?:boolean;onSuccess?:()=>void;patch?:WorkshopPatch;onBusy?:(busy:boolean)=>void;showCost?:boolean;buffyNeedle?:boolean}){
  const [busy,lock]=useState(false);
  const pending=useRef(false);
  const items=useGameStore(s=>s.snapshot?.me.inventory);
  const item=items?.find(i=>i.id===item_id);
  const cost=item?.repair_cost;
  const price=showCost&&cost?Object.entries(cost).map(([code,qty])=>(materialLabels[code as keyof typeof materialLabels]??code)+" ×"+qty).join(" · "):undefined;
  const missing=!buffyNeedle&&showCost&&cost?Object.entries(cost).some(([code,qty])=>(items??[]).filter(i=>i.category==="RESOURCE"&&!i.equipped_slot&&i.template_code===code).reduce((a,i)=>a+i.quantity,0)<qty):false;
  async function apply(){
    if(pending.current||disabled)return;
    pending.current=true;
    lock(true);onBusy?.(true);
    const s=useGameStore.getState();
    try{
      if(!s.token)return;
      const {snapshot}=await request<{snapshot:HutSnapshot}>("/crafting/maintain",s.token,{level,item_id,patch:!!patch,buffy_needle:buffyNeedle,version:s.craftingBook?.inventory_version});
      useGameStore.getState().publishSnapshot223(snapshot);
      await s.loadCraftingBook(true);
      s.showToast(level?"Верстак улучшен":patch?"Заплата поставлена":"Прочность восстановлена");
      onSuccess?.();
    }catch(err){s.showToast((err as Error).message);window.dispatchEvent(new Event("workshop-sync"));await s.loadCraftingBook(true)}
    finally{pending.current=false;lock(false);onBusy?.(false)}
  }
  return <GameButton type="button" disabled={busy||disabled||missing} className="iron-btn" icon={<Art220 name={level?"craft":"repair"} size={22} fallback={<TravelIcon name="hand"/>}/>} onClick={apply}>{buffyNeedle?"Починить иглой Пелагеи":level?"Улучшить · сук × "+2*level+" · гвозди × "+level :patch ? (patch.guided?"Заплата Борислава":"Поставить заплату") :price?"Починить · "+price:"Починить"}</GameButton>
}
