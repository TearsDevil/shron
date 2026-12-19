import {HuntTrophyMark,isHuntTrophy} from "./HuntTrophy088";
import { ArtArrow, inventoryTheme } from "./InventoryArt080";
import {useEffect,useState,useRef} from "react";
import {useGameStore} from "../store/useGameStore";
import {request,gameApi} from "../api/client";
import type {HutSnapshot,ResidentPublic} from "../types/game";
import {duties,HutPhaseActions} from "./HutPhaseActions";
import {Goods,Gauge,itemName} from "./Artwork";
import {HutFold} from "./HutPanels";
import {HutChronicle} from "./Chronicle";
import "../styles/community.css";

function whereabouts(r:ResidentPublic){
 if(r.status==="INFIRMARY")return "В лазарете";
 if(r.status==="RAID")return "В рейде";
 if(r.status==="TUNNEL_NIGHT")return "В подкопе";
 if(r.on_road||r.status==="EXPEDITION")return "На вылазке";
 if(!r.in_home)return "Вне избы";
 if(r.away)return "Отошёл";
 if(r.activity)return r.activity;
 if(r.status==="CRAFTING"||r.room_location==="cellar_1")return "Мастерская";
 return "В избе";
}

let openOnWatch093=false;
export function openWatch093(){
 openOnWatch093=true;
 useGameStore.getState().setActiveModal("COMMUNITY");
}

export function CommunityModal(){
 const {hut,rooms,residents}=useGameStore(s=>s.snapshot!);
 const close=()=>useGameStore.getState().setActiveModal("NONE");
 const [tab,pick]=useState(()=>openOnWatch093?2:0);
 useEffect(()=>{openOnWatch093=false},[]);
 const [chosen,choose]=useState("");
 const active=residents.find(r=>r.id===chosen);
 const here=residents.filter(r=>r.in_home&&r.is_online&&!r.away).length;
 const aid=residents.filter(r=>r.has_chill||r.status==="INFIRMARY").length;
 const open=rooms.filter(r=>r.is_unlocked);
 const chronicle=hut.world_flags.chronicle||[];
 return <div className="modal-backdrop" onClick={close}>
  <div className="oak-modal community" role="dialog" aria-label="Община" onClick={e=>e.stopPropagation()}>
   <button className="wax-close" aria-label="Закрыть" onClick={close}>✕</button>
   <div className="birch-card">
    <h2 className="modal-title">Община · {residents.length}/{hut.max_players}</h2>
    <div className="council" aria-label="Разделы общины">{[
      ["Изба","/assets/058/hearth.png"],["Запасы","/assets/041/chest.webp"],
      [hut.phase==="DAY"?"Обмен":"Дозор","/assets/058/watch.png"],
    ].map(([label,art],i)=><button type="button" className="council-marker" key={i} aria-pressed={tab===i}
      onClick={()=>pick(i)}><img src={art} alt=""/><span>{label}</span></button>)}</div>
    {tab===0 && <>
      <Community repair/>
      <section className="hut-residents">
      <div className="hut-section-heading"><h3>Жители</h3><span className="hut-chip">На связи · {here}</span>
        {aid>0&&<span className="hut-chip hut-danger">Нужна помощь · {aid}</span>}</div>
      <div className="kin">
        {residents.map(r=>{
          const icon=r.on_road||!r.in_home?"journey":r.room_location==="cellar_1"||r.status==="CRAFTING"?"work":hut.phase==="NIGHT"&&r.night_duty!=="SLEEP"?"watch":"hearth";
          return <button key={r.id} type="button" aria-pressed={chosen===r.id} onClick={()=>choose(chosen===r.id?"":r.id)}>
            <span className="kin-face" aria-label={r.is_online?"На связи":"Не в сети"} data-online={r.is_online}><img alt="" src={"/assets/0.3.0/characters/"+(r.appearance?.preset||"preset_m_hunter_0")+".png"}/></span>
            <span><b>{r.name}</b><small>{whereabouts(r)}</small>
              {(r.has_chill||r.status==="INFIRMARY")&&<em>{r.has_chill?"Озноб":"Лечение"}</em>}
            </span>
            <img className="kin-sign" src={"/assets/058/"+icon+".png"} alt=""/>
          </button>
        })}
      </div>
      {active&&<p className="kin-detail" role="status">{active.name} · {active.is_online?"на связи":"не в сети"} · {whereabouts(active)}<br/>Ночью · {duties[active.night_duty]} · Вклад {hut.world_flags.gifts?.[active.id]||0}</p>}
      </section>
      <HutFold title="Устройство избы" badge={`Ярусов: ${open.length}`}>
        <p>Ночная осада · 03, 13 и 21 ч по Москве</p>
        <p>Открыто · {open.map(r=>r.name).join(", ")||"Нет открытых ярусов"}</p>
      </HutFold>
      <HutChronicle lines={chronicle}/>
    </>}
    {tab===1 && <><Stock/><Community/></>}
   </div>
   {tab===2 && <HutPhaseActions/>}
  </div>
 </div>
}

export function Stock(){
 const stock=useGameStore(s=>s.snapshot!.hut.shared_storage);
 const available=Object.entries(stock).filter(([,n])=>n>0);
 return <div className="stock">{!available.length && <small>Ларь пуст</small>}{available.map(([k,n])=><span key={k}><Goods code={k}/> ×{n}</span>)}</div>
}

const chestTabs=[
  ["Ларь","M3 11h18v9H3z M3 11V8l3-4h12l3 4v3 M9 11v4h6v-4"],
  ["Получить","M3 15v5h18v-5M8 9l4-4 4 4m-4-4v11"],
  ["Рюкзак","M3 15v5h18v-5M8 10l4 4 4-4m-4-5v9"],
] as const;

export function Community({repair=false,stove=false,chest=false}:{repair?:boolean;stove?:boolean;chest?:boolean}){
 const {hut,me}=useGameStore(s=>s.snapshot!);
 const [busy,wait]=useState(false);
 const [note,show]=useState("");
 const floor=hut.next_floor;
 const [mode,change]=useState(0);
 const [chosen,pick]=useState("");
 const pending=useRef(false);
 async function act(code:string){
   if(pending.current)return;
   pending.current=true;
   const token=useGameStore.getState().token!;
   wait(true);
   try{
     const res=await request<{snapshot:HutSnapshot;result:{note:string}}>("/hut/community",token,{code,revision:hut.world_flags.community_rev||0});
     useGameStore.setState({snapshot:res.snapshot});show(res.result.note);if(chest)pick("")
   }catch(e){
     show((e as Error).message);
     const snapshot=await gameApi.getSnapshot(token).catch(()=>null);
     if(snapshot)useGameStore.setState({snapshot});
   }finally{pending.current=false;wait(false)}
 }
 const materials=me.inventory.filter(i=>i.category==="RESOURCE" && i.quantity>0);
 const needBranch=(hut.shared_storage.dry_branch||0)<1;
 if(chest){
   const bag=new Map<string,number>();
   for(const i of materials)bag.set(i.template_code,(bag.get(i.template_code)||0)+i.quantity);
   const entries=mode===2?[...bag]:Object.entries(hut.shared_storage).filter(([,n])=>n>0);
   const trophies=me.inventory.filter(isHuntTrophy);
   const current=entries.find(([k])=>k===chosen);
   const issue=hut.allowance;
   return <div className="coffer-tray treasures074 inv080" data-inventory-art={inventoryTheme}>
     <p className="bag-total074">В рюкзаке · {me.inventory.reduce((n,i)=>n+i.quantity,0)} шт.</p>
     <nav className="chest-tabs" aria-label="Общий ларь">{chestTabs.map(([title,icon],i)=>
       <button type="button" key={title} disabled={busy} aria-pressed={mode===i}
        onClick={()=>{change(i);pick("");show("")}}>
         <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d={icon}/></svg>
         <span>{title}</span>
       </button>)}</nav>
     {mode===1?<div className="transfer-details">
       <strong><Goods code="dry_branch"/> · в ларе {hut.shared_storage.dry_branch||0}</strong>
       {issue?<><p>В день выдаётся один сук. Для печи и двери оставляем {issue.reserve}.</p>
       <p>Можно выдать · {issue.available}</p>
       {issue.reason?<small>{issue.reason}</small>:
       <button type="button" className="iron-btn" disabled={busy||issue.available<1} onClick={()=>act("take_branch")}><ArtArrow reverse/> Взять один в сумку</button>}</>:<p>Выдача пока недоступна</p>}
     </div>:<>
       {mode===2&&<p>Выбери материал из своей сумки</p>}
       <div className="stock pack-grid" aria-label={mode===2?"Материалы рюкзака":"Запасы ларя"}>
         {!entries.length&&<small>{mode===2?"В сумке нет материалов":"Ларь пуст"}</small>}
         {entries.map(([k,n])=><button type="button" className="pack-tile" key={k} disabled={busy}
           aria-label={itemName(k)+" ×"+n} aria-pressed={k===chosen} onClick={()=>pick(chosen===k?"":k)}>
           <Goods code={k}/><b>×{n}</b></button>)}
       </div>
       {mode===2&&trophies.length>0&&<section className="hunt088-collection" aria-label="Личная коллекция">
        <h3>Личная коллекция</h3><p>Трофеи остаются в твоём рюкзаке.</p>
        <ul>{trophies.map(item=><li key={item.id}><HuntTrophyMark code={item.template_code} name={item.genetics.custom_name||item.name}/> <b>×{item.quantity}</b></li>)}</ul>
       </section>}
       {current&&<div className="transfer-details">
         <strong>{itemName(current[0])} · {current[1]} шт.</strong>
         {mode===2&&<button type="button" className="iron-btn" disabled={busy} onClick={()=>act(current[0])}>Внести в ларь · 1 шт. <ArtArrow/></button>}
       </div>}
     </>}
     <div role="status">{note}</div>
   </div>
 }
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
 if(repair){
   const damaged=hut.door_hp<hut.door_max_hp;
   const bench=hut.world_flags.bench_parts||0;
   const hasBranch=materials.some(i=>i.template_code==="dry_branch");
   return <div className="hut-projects">
     <section className="hut-project" aria-label="Ремонт двери">
       <div className="hut-project-heading">
         <img alt="" src={"/assets/042/"+(hut.door_hp?"door":"broken")+".webp"}/>
         <div><h3>{!hut.door_hp?"Дверь выбита":damaged?"Дверь повреждена":"Дверь цела"}</h3>
           <Gauge value={hut.door_hp} max={hut.door_max_hp} type="wear"/></div>
         {damaged&&<span className="hut-chip hut-danger">Нужно сучьев · {Math.ceil((hut.door_max_hp-hut.door_hp)/15)}</span>}
       </div>
       {damaged&&<button className="iron-btn" disabled={busy||needBranch} onClick={()=>act("reinforce")}>
         {needBranch?"Внеси сук в запасы":`Укрепить дверь · +${Math.min(15,hut.door_max_hp-hut.door_hp)} за сук`}</button>}
       <HutFold title="О двери" badge={`Вклад: +${hut.world_flags.repairs053?.[me.id]||0}`}>
         <p>{!hut.door_hp?"При прорыве пропадёт часть общих запасов.":damaged?"Один сухой сук возвращает до 15 прочности.":"Засов крепок. Ремонт не требуется."}</p>
         <p>Твой вклад за всё время · +{hut.world_flags.repairs053?.[me.id]||0} прочности.</p>
       </HutFold>
     </section>
     <section className="hut-project" aria-label="Общая лавка">
       <div className="hut-project-heading">
         <img src="/assets/042/bench.webp" alt=""/>
         <div><h3>Общая лавка</h3><small>{bench<3?"Восстановление сил":"Построена"}</small></div>
         <span className="hut-chip">{bench}/3</span>
       </div>
       {bench<3 ?
         <button className="birch-choice" disabled={busy||!hasBranch} onClick={()=>act("build_bench")}>Отдать сухой сук из сумки</button> :
         <button className="birch-choice" disabled={busy||me.stamina>=me.max_stamina} onClick={()=>act("rest_bench")}>Передохнуть</button>}
       <HutFold title="Как работает лавка">
         <p>Каждый житель сможет раз в сутки восстановить до 15 сил в избе. Новый день в полночь по Москве.</p>
       </HutFold>
     </section>
     {!!note&&<p className="hut-feedback" role="status">{note}</p>}
   </div>
 }
 return <div>
  <small role="status">{note||(hut.world_flags.community_note?"Последнее действие · "+hut.world_flags.community_note:"")}</small>
   {hut.allowance && <HutFold title="Получить сухой сук" badge={`Свободно: ${hut.allowance.available}`}>
     <p>По одному в день. Для печи и двери оставляем {hut.allowance.reserve}.</p>
     {hut.allowance.reason?<small>{hut.allowance.reason}</small>:
       <button className="birch-choice" disabled={busy} onClick={()=>act("take_branch")}>Взять один в сумку</button>}
   </HutFold>}
   <HutFold title="Последние операции">
    {!hut.world_flags.ledger053?.length && <p>Новых записей пока нет.</p>}
    {hut.world_flags.ledger053?.map(({line,delta},i)=><div key={i}>
      <small>{line}</small><div className="stock">{Object.entries(delta).map(([k,n])=>
        <span key={k}><Goods code={k}/> {n>0?"+":""}{n}</span>)}</div></div>)}
   </HutFold>
   <HutFold title="Внести в ларь">
    {!materials.length && <p>В сумке нет материалов.</p>}
    {materials.map(i=><button key={i.id} className="birch-choice" disabled={busy} onClick={()=>act(i.template_code)}>
      <Goods code={i.template_code} name={i.name}/> · 1 из {i.quantity}</button>)}
   </HutFold>
   {floor && <HutFold title={floor.name} badge="Новый ярус">
    <div className="stock">{Object.entries(floor.cost).map(([k,v])=><span key={k}><Goods code={k}/> {hut.shared_storage[k]||0}/{v}</span>)}</div>
    <button className="iron-btn" disabled={busy||Object.entries(floor.cost).some(([k,v])=>(hut.shared_storage[k]||0)<v)} onClick={()=>act("unlock")}>Открыть ярус</button></HutFold>}
 </div>
}
