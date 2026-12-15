import {useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {request,gameApi} from "../api/client";
import type {HutSnapshot} from "../types/game";
import {duties,HutPhaseActions} from "./HutPhaseActions";
import {Goods,Gauge} from "./Artwork";

export function CommunityModal(){
 const {hut,rooms,residents}=useGameStore(s=>s.snapshot!);
 const close=()=>useGameStore.getState().setActiveModal("NONE");
 const [tab,pick]=useState(0);
 return <div className="modal-backdrop" onClick={close}>
  <div className="oak-modal community" role="dialog" aria-label="Община" onClick={e=>e.stopPropagation()}>
   <button className="wax-close" aria-label="Закрыть" onClick={close}>✕</button>
   <div className="birch-card">
    <h2 className="modal-title">Община · {residents.length}/{hut.max_players}</h2>
    <div className="defense"><img alt="" src={"/assets/042/"+(hut.door_hp?"door":"broken")+".webp"}/>
     <div>{hut.door_hp?"Дубовая дверь":"Дверь выбита"} <Gauge value={hut.door_hp} max={hut.door_max_hp} type="wear"/>
     <p>{!hut.door_hp?"При прорыве пропадёт часть общих запасов.":hut.door_hp<hut.door_max_hp?"Нужен сухой сук для ремонта.":"Засов крепок."}</p></div>
    </div>
    <div className="council">{["Изба","Запасы",hut.phase==="DAY"?"Обмен":"Дозор"].map((label,i)=>
      <button className="iron-btn" key={i} aria-pressed={tab===i} onClick={()=>pick(i)}>{label}</button>)}</div>
    {tab===0 && <>
      <p>Волны осады ночью в 03, 13 и 21 час по Москве.</p>
      {residents.map(r=><p className="resident" key={r.id}><span>{r.is_online?"● ":"○ "}{r.name} · вклад {hut.world_flags.gifts?.[r.id]||0}</span>
        <b>{r.in_home?duties[r.night_duty]:r.status==="EXPEDITION"?"Разведка":"Вне избы"}</b></p>)}
      <small>Открыто · {rooms.filter(r=>r.is_unlocked).map(r=>r.name).join(", ")}</small>
      <Community repair/>
      <details><summary>Летопись избы</summary>
       {(hut.world_flags.chronicle||["Пока записей нет."]).map((line,i)=><p key={i}>{line}</p>)}
      </details>
    </>}
    {tab===1 && <><Stock/><Community/></>}
   </div>
   {tab===2 && <HutPhaseActions/>}
  </div>
 </div>
}

export function Stock(){
 const stock=useGameStore(s=>s.snapshot!.hut.shared_storage);
 return <div className="stock">{Object.entries(stock).map(([k,n])=><span key={k}><Goods code={k}/> ×{n}</span>)}</div>
}

export function Community({repair=false,stove=false}:{repair?:boolean;stove?:boolean}){
 const {hut,me}=useGameStore(s=>s.snapshot!);
 const [busy,wait]=useState(false);
 const [note,show]=useState("");
 const floor=hut.next_floor;
 async function act(code:string){
   const token=useGameStore.getState().token!;
   wait(true);
   try{
     const res=await request<{snapshot:HutSnapshot;result:{note:string}}>("/hut/community",token,{code,revision:hut.world_flags.community_rev||0});
     useGameStore.setState({snapshot:res.snapshot});show(res.result.note)
   }catch(e){
     show((e as Error).message);
     const snapshot=await gameApi.getSnapshot(token).catch(()=>null);
     if(snapshot)useGameStore.setState({snapshot});
   }finally{wait(false)}
 }
 const materials=me.inventory.filter(i=>i.category==="RESOURCE");
 const needBranch=!hut.shared_storage.dry_branch;
 if(stove){
   const fire=hut.hearth;
   if(!fire)return <p>Сверяем состояние печи…</p>;
   const {state,seconds,bonus}=fire;
   const required=state==='cold'?fire.cost:1;
   const label={cold:"Печь остыла",prepared:"Растопка готова",burning:"Дрова горят",dying:"Угли догорают",damaged:"Заслонка треснула"}[state];
   return <div aria-live="polite">
    <h3>{label}</h3>
    {seconds>0 ? <p>Тепла ещё на {Math.ceil(seconds/60)} мин. Здоровье и силы восстанавливаются на {bonus}% быстрее.</p> :
     state==="prepared" ? <button className="birch-choice" disabled={busy} onClick={()=>void act("ignite")}>Высечь искру</button> :
     <>
      <p>В общем ларе сухих сучьев · {hut.shared_storage.dry_branch||0}</p>
      {(hut.shared_storage.dry_branch||0)<required ? <button className="birch-choice" onClick={()=>useGameStore.getState().setActiveModal("CHEST")}>В ларь · нужно {required}</button> :
       <button disabled={busy} className="birch-choice" onClick={()=>void act(state==="cold"?"fuel":"mend_stove")}>{state==="cold"?"Уложить растопку":"Починить заслонку"} · сухой сук ×{required}</button>}
     </>}
    <small>{note}</small>
   </div>
 }
 return <div>
  <small role="status">{note||hut.world_flags.community_note}</small>
  {repair ? <>
   <h3>Общее дело · укрепить дверь</h3>
   <p>{hut.door_hp===hut.door_max_hp?"Дверь укреплена полностью.":"До полной прочности нужно сучьев · "+Math.ceil((hut.door_max_hp-hut.door_hp)/15)} Твой вклад за всё время · +{hut.world_flags.repairs053?.[me.id]||0} прочности.</p>
   {hut.door_hp<hut.door_max_hp && <button className="iron-btn" disabled={busy||needBranch} onClick={()=>act("reinforce")}>
    {needBranch?"Внеси сук в запасы":`Укрепить дверь · +${Math.min(15,hut.door_max_hp-hut.door_hp)} за сук`}</button>}
   <h3>Общая лавка · {hut.world_flags.bench_parts||0}/3</h3>
   <p>Каждый житель сможет раз в сутки восстановить до 15 сил в избе. Новый день в полночь по Москве.</p>
   {(hut.world_flags.bench_parts||0)<3 ?
    <button className="birch-choice" disabled={busy||!materials.some(i=>i.template_code==="dry_branch")} onClick={()=>act("build_bench")}>Отдать сухой сук из сумки</button> :
    <button className="birch-choice" disabled={busy||me.stamina>=me.max_stamina} onClick={()=>act("rest_bench")}>Передохнуть</button>}
  </> : <>
   {hut.allowance && <details>
     <summary>Получить сухой сук · свободно {hut.allowance.available}</summary>
     <p>По одному в день. Для печи и двери оставляем {hut.allowance.reserve}.</p>
     {hut.allowance.reason?<small>{hut.allowance.reason}</small>:
       <button className="birch-choice" disabled={busy} onClick={()=>act("take_branch")}>Взять один в сумку</button>}
   </details>}
   <details><summary>Последние операции</summary>
    {!hut.world_flags.ledger053?.length && <p>Новых записей пока нет.</p>}
    {hut.world_flags.ledger053?.map(({line,delta},i)=><div key={i}>
      <small>{line}</small><div className="stock">{Object.entries(delta).map(([k,n])=>
        <span key={k}><Goods code={k}/> {n>0?"+":""}{n}</span>)}</div></div>)}
   </details>
   <details><summary>Внести в ларь</summary>
    {!materials.length && <p>В сумке нет материалов.</p>}
    {materials.map(i=><button key={i.id} className="birch-choice" disabled={busy} onClick={()=>act(i.template_code)}>
      <Goods code={i.template_code} name={i.name}/> · 1 из {i.quantity}</button>)}
   </details>
   {floor && <><h3>{floor.name}</h3>
    <div className="stock">{Object.entries(floor.cost).map(([k,v])=><span key={k}><Goods code={k}/> {hut.shared_storage[k]||0}/{v}</span>)}</div>
    <button className="iron-btn" disabled={busy||Object.entries(floor.cost).some(([k,v])=>(hut.shared_storage[k]||0)<v)} onClick={()=>act("unlock")}>Открыть ярус</button></>}
  </>}
 </div>
}
