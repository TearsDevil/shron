import {inventoryTheme,isStoryTrophy} from "./InventoryArt080";
import {useEffect,useRef,useState} from "react";
import {Outcome084} from "./Outcome084";
import {Goods} from "./Artwork";
import "../styles/expedition-return.css";

export type ReturnSummary={
  revision:number;
  location:string;
  loot:{code:string;name:string;quantity:number}[];
  defeated:boolean;
  lostOnReturn:number;
  credited:boolean;
  injured?:boolean;
  mireOutcome?:string;
  transactionId?:string;
  community?:{code:string;quantity:number};
};

export function ExpeditionReturnModal({summary,onClose,onOpenBackpack}:{
  summary:ReturnSummary; onClose:()=>void; onOpenBackpack:()=>Promise<void>;
}){
  const dialog=useRef<HTMLDialogElement>(null);
  const close=useRef<HTMLButtonElement>(null);
  const [loading,setLoading]=useState(false);
  const [failed,setFailed]=useState(false);
  const [skipReveal,setSkipReveal]=useState(false);
  useEffect(()=>setSkipReveal(false),[summary.revision]);
  useEffect(()=>{
    const node=dialog.current;
    if(!node)return;
    const previous=document.activeElement;
    if(!node.open)node.showModal();
    close.current?.focus();
    return ()=>{if(node.open)node.close(); if(previous instanceof HTMLElement&&previous.isConnected)previous.focus()};
  },[]);
  const injury=summary.defeated||summary.injured;
  const badge=summary.mireOutcome?({
    A_FULL:"Добыта весть и сырьё", B_PARTIAL:"Ранение и часть добычи",
    C_RETREAT:"Отступление с гати", D_DEFEAT:"Поражение в трясине",
  } as Record<string,string>)[summary.mireOutcome]:injury?"Ранение":summary.loot.length?"Добыча доставлена":"Возврат без добычи";
  const trophy=summary.loot.find(item=>item.quantity>0&&isStoryTrophy(item.code));
  async function openBag(){
    if(loading)return;
    setLoading(true);setFailed(false);
    try{await onOpenBackpack()}catch{setFailed(true);setLoading(false)}
  }
  return <dialog ref={dialog} data-inventory-art={inventoryTheme} className={"return-dialog inv080 inv080-loot"+(injury?" return-injured":"")} aria-labelledby="return-title"
    onCancel={event=>{event.preventDefault();if(!loading)onClose()}}>
    <div className="return-card" data-skip-reveal={skipReveal}>
      <Outcome084 kind={summary.defeated||summary.mireOutcome==="D_DEFEAT"?"defeat":summary.mireOutcome==="C_RETREAT"?"retreat":"home"} label={summary.location} compact/>
      <div className="return-heading"><span>{badge}</span><h2 id="return-title">Вернулся в схрон</h2><p>{summary.location}{summary.credited?" · Маршрут зачтён":""}</p></div>
      <div className="return-scroll">
        {trophy&&<Outcome084 kind="trophy" trophy={trophy}/>}
        <section><h3>В рюкзаке</h3>
          {summary.loot.length?<ul className="return-loot">{summary.loot.map((item,index)=><li data-trophy={isStoryTrophy(item.code)} key={item.code} style={{animationDelay:Math.min(index,8)*65+"ms"}}>
            <Goods code={item.code} name={item.name}/><b>×{item.quantity}</b>{isStoryTrophy(item.code)&&<small>Сюжетный трофей</small>}
          </li>)}</ul>:<p>Ничего не принесено.</p>}
        </section>
        {summary.community&&<section><h3>В общий ларь</h3><Goods code={summary.community.code}/> ×{summary.community.quantity}</section>}
        {(summary.lostOnReturn>0||injury)&&<section><h3>Потери при возвращении</h3>
          {summary.lostOnReturn>0&&<p>Утеряно сырья: {summary.lostOnReturn} ед.</p>}
          {injury&&<p>{summary.defeated?"Ты ранен. Отдохни у печи перед следующим выходом.":"Ты ранен. Проверь прочность снаряжения перед следующим выходом."}</p>}
        </section>}
        {failed&&<p role="status">Не удалось обновить рюкзак. Попробуй ещё раз.</p>}
      </div>
      {summary.loot.length>1&&!skipReveal&&<button type="button" className="inv080-skip" onClick={()=>setSkipReveal(true)}>Показать сразу</button>}
      <nav className="return-actions" aria-label="После похода">
        <button type="button" disabled={loading} onClick={()=>void openBag()}>{loading?"Открываем…":"Открыть рюкзак"}</button>
        <button type="button" disabled={loading} ref={close} onClick={onClose}>Закрыть</button>
      </nav>
    </div>
  </dialog>
}
