import {Action681,Slot681,Nav681,Frame681,Plate681} from "./gameKit681/GameKit681";
import {useForeground136} from "../lifecycle/foreground136";
import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {wantsWatch,resetWatch} from "./modalIntent128";
import {HuntTrophyMark,isHuntTrophy} from "./HuntTrophy088";
import { ArtArrow, inventoryTheme } from "./InventoryArt080";
import {GameButton,GameConfirm,GameHeading,GameItemTile,GameMeter,GameNotice,GameWindow} from "./GameUi096";
import {memo,useCallback,useEffect,useMemo,useState,useRef} from "react";
import {useGameStore} from "../store/useGameStore";
import {request,gameApi} from "../api/client";
import type {HutSnapshot,ResidentPublic} from "../types/game";
import {duties,HutPhaseActions} from "./HutPhaseActions";
import {Goods,itemName} from "./Artwork";
import {residentPreset} from "../community152/presence";
import {contentAsset147} from "../art/contentAssets147";
import {HutFold} from "./HutPanels";
import {CommunityNeeds170} from "./CommunityNeeds170";
import {CommunityOrders252} from "./CommunityOrders252";
import {HutChronicle} from "./Chronicle";
import "../styles/community.css";
import "../styles/community097.css";
import "../styles/community101.css";
import "../styles/chest096.css";
import "./worldBook702.css";
import "./community702a.css";
import {backdrop217} from "../game/sceneArt217";

function whereabouts(r:ResidentPublic){
 if(r.status==="INFIRMARY")return "В лазарете";
 if(r.status==="RAID")return "В рейде";
 if(r.status==="TUNNEL_NIGHT")return "В подкопе";
 if(r.on_road||r.status==="EXPEDITION")return "На вылазке";
 if(!r.in_home)return "Вне избы";
 if(r.away)return "Отошёл";
 if(r.activity)return r.activity;
 if(r.room_location==="butchery_2")return "Мясницкий погреб";
 if(r.room_location==="sanctum_5")return "Запечатанное капище";
 if(r.room_location==="herbalist_4")return "Знахарский чулан";
 if(r.room_location==="smeltery_3")return "Старая плавильня";
 if(r.status==="CRAFTING"||r.room_location==="cellar_1")return "Мастерская";
 return "В избе";
}

export function CommunityModal(){
 const {hut,rooms}=useGameStore(s=>s.snapshot!);
 const residents=useGameStore(s=>s.liveResidents??s.snapshot!.residents);
 const close=()=>useGameStore.getState().setActiveModal("NONE");
 const [tab,pick]=useState(()=>wantsWatch()?2:0);
 useEffect(resetWatch,[]);
 const [chosen,choose]=useState("");
 const orderAnchor=useRef<HTMLDivElement>(null);
 const active=residents.find(r=>r.id===chosen);
 const here=residents.filter(r=>r.in_home&&r.is_online&&!r.away).length;
 const aid=residents.filter(r=>r.has_chill||r.status==="INFIRMARY").length;
 const open=rooms.filter(r=>r.is_unlocked);
 const chronicle=hut.world_flags.chronicle||[];
 return <GameWindow label="Община" className="community community097" data-art101="community" data-community702="true" data-community702a="true" onClose={close}>{dismiss=><>
   <Frame681 tone="leather" as="div" className="birch-card council097-board">
    <div className="night230-board-head">
      <GameHeading title="Община" eyebrow={`Жители · ${residents.length}/${hut.max_players}`}
       art={<img src="/assets/042/palisade.webp" alt=""/>}/>
      <button className="wax-close" aria-label="Закрыть" onClick={dismiss}>✕</button>
    </div>
    <Nav681 className="council" aria-label="Разделы общины">{[
      ["Изба","/assets/058/hearth.png"],["Запасы","/assets/041/chest.webp"],
      [hut.phase==="DAY"&&!hut.night226?"Обмен":"Дозор","/assets/058/watch.png"],
    ].map(([label,art],i)=><Action681 className="council-marker" key={i} aria-pressed={tab===i}
      onClick={()=>pick(i)} icon={<img src={art} alt=""/>}>{label}</Action681>)}</Nav681>
    {tab===0 && <>
      <section className="community702a-lodge" aria-label="Изба общины">
       <img className="community702a-room" alt="" src={contentAsset147(backdrop217("izba")??"/assets/052/"+(hut.phase==="NIGHT"?"night":"day")+".jpg")}/>
       <div className="community702a-lodge-actions">
        <Action681 icon={<img src="/assets/058/watch.png" alt=""/>} onClick={()=>pick(2)}>{hut.phase==="DAY"&&hut.night226?.morning?"Утренняя сводка":hut.phase==="DAY"&&!hut.night226?"К коробейнику":"Ночной дозор"}</Action681>
        <Action681 icon={<img src="/assets/shron217-private/icons/quest.webp" alt=""/>} onClick={()=>{const button=orderAnchor.current?.querySelector<HTMLButtonElement>(".orders252-summary");if(button?.getAttribute("aria-expanded")==="false")button.click();orderAnchor.current?.scrollIntoView({block:"start",behavior:"instant"});button?.focus({preventScroll:true});}}>Заказы</Action681>
        <Action681 icon={<img src="/assets/041/chest.webp" alt=""/>} onClick={()=>pick(1)}>Общий ларь</Action681>
       </div>
       <Plate681 className="community702a-room-state">{hut.phase==="NIGHT"?"Ночные сутки":"Дневные сутки"} · На связи {here}</Plate681>
      </section>
      <div className="community702a-deeds"><CommunityNeeds170/><div ref={orderAnchor}><CommunityOrders252/></div></div>
      <section className="hut-residents">
      <div className="hut-section-heading"><h3><Plate681>Жители</Plate681></h3><span className="hut-chip">На связи · {here}</span>
        {aid>0&&<span className="hut-chip hut-danger">Нужна помощь · {aid}</span>}</div>
      <div className="kin">
        {residents.map(r=>{
          const icon=r.on_road||!r.in_home?"journey":(r.room_location==="cellar_1"||r.room_location==="butchery_2"||r.room_location==="smeltery_3"||r.room_location==="herbalist_4"||r.room_location==="sanctum_5")||r.status==="CRAFTING"?"work":hut.phase==="NIGHT"&&r.night_duty!=="SLEEP"?"watch":"hearth";
          const preset=residentPreset(r);
          return <GameButton className="kin702-person" key={r.id} aria-pressed={chosen===r.id} onClick={()=>choose(chosen===r.id?"":r.id)}>
            <span className="kin-face" role="img" aria-label={r.is_online?"На связи":"Не в сети"} data-online={r.is_online}>{preset&&<img alt="" src={contentAsset147(savedHeroPortrait180(preset)??("/assets/0.3.0/characters/"+preset+".png"))}/>}</span>
            <span><b>{r.name}</b><small>{whereabouts(r)}</small>
              {(r.has_chill||r.status==="INFIRMARY")&&<em>{r.has_chill?"Озноб":"Лечение"}</em>}
            </span>
            <img className="kin-sign" src={"/assets/058/"+icon+".png"} alt=""/>
          </GameButton>
        })}
      </div>
      {active&&<p className="kin-detail" role="status">{active.name} · {active.is_online?"на связи":"не в сети"} · {whereabouts(active)}<br/>Ночью · {duties[active.night_duty]} · Вклад {hut.world_flags.gifts?.[active.id]||0}</p>}
      </section>
      <Community repair/>
      <HutFold title="Устройство избы" badge={`Ярусов: ${open.length}`}>
        <p>Сутки дня сменяются сутками ночи. Ночные волны · 03:00, 13:00 и 21:00 МСК.</p>
        {hut.night226&&<p>Дневной вклад и назначение поста учитываются без ночного онлайна. Ночные решения принимаешь самостоятельно; запасы избы не разграбляются.</p>}
        <p>Открыто · {open.map(r=>r.name).join(", ")||"Нет открытых ярусов"}</p>
      </HutFold>
      <GameButton data-chron158-open icon={<img src="/assets/041/book.webp" alt=""/>}
       onClick={()=>useGameStore.getState().setActiveModal("COMMUNITY_CHRONICLE")}>Летопись общины</GameButton>
      <HutChronicle lines={chronicle}/>
    </>}
    {tab===1 && <>
      <section className="council097-stores" aria-label="Общие запасы">
        <h3>Общие запасы</h3><Stock/>
      </section>
      <Community/>
    </>}
    {tab===2 && <HutPhaseActions/>}
   </Frame681>
 </>}</GameWindow>;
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

type ChestTrayProps={
 shared:HutSnapshot["hut"]["shared_storage"];
 inventory:HutSnapshot["me"]["inventory"];
 allowance:HutSnapshot["hut"]["allowance"];
 pending:boolean;
 feedback:string;
 act:(code:string,quantities?:Record<string,number>)=>Promise<boolean>;
 depositMaterials:HutSnapshot["hut"]["bulk_deposit_materials"];
 revision:number;
};
const ChestTiles=memo(function ChestTiles({entries,mode,selected,pending,pick}:{
 entries:[string,number][];mode:0|2;selected:ReadonlySet<string>;pending:boolean;pick:(code:string)=>void;
}){
 return <div className="stock pack-grid chest096-grid" aria-label={mode===2?"Материалы рюкзака":"Запасы ларя"}>
  {entries.length===0&&<small>{mode===2?"В сумке нет материалов":"Ларь пуст"}</small>}
  {entries.map(([code,count])=><Slot681 key={code} className="pack-tile" disabled={pending}
   aria-label={itemName(code)+" ×"+count} aria-pressed={selected.has(code)}
   count={count} onClick={()=>pick(code)}><Goods code={code}/></Slot681>)}
 </div>;
});

function ChestTray({shared,inventory,allowance,pending,feedback,act,revision,depositMaterials}:ChestTrayProps){
 const [mode,change]=useState<0|1|2>(0);
 const [selected,select]=useState<string[]>([]);
 const [confirmation,setConfirmation]=useState<{totals:Record<string,number>;revision:number;count:number}|null>(null);
 const [selectionNote,noteSelection]=useState("");
 const pick=useCallback((code:string)=>{
   noteSelection("");
   select(prev=>mode===2&&depositMaterials!==undefined?(prev.includes(code)?prev.filter(key=>key!==code):[...prev,code]):(prev.includes(code)?[]:[code]));
 },[mode,depositMaterials]);
 const [feedbackTab,shownAt]=useState<number>();
 const feedbackVisible=Boolean(feedback)&&feedbackTab===mode;
 const branch=shared.dry_branch||0;
 const {bag,trophies}=useMemo(()=>{
   const totals=new Map<string,number>(), personal:HutSnapshot["me"]["inventory"]=[];
   for(const i of inventory){
     if(!depositMaterials&&i.category==="RESOURCE"&&i.quantity>0)totals.set(i.template_code,(totals.get(i.template_code)||0)+i.quantity);
     if(isHuntTrophy(i))personal.push(i);
   }
   return {bag:depositMaterials?Object.entries(depositMaterials).filter(([,n])=>n>0):[...totals],trophies:personal};
 },[depositMaterials,inventory]);
 const sharedEntries=useMemo(()=>Object.entries(shared).filter(([,n])=>n>0),[shared]);
 const entries=mode===2?bag:sharedEntries;
 const chosen=useMemo(()=>new Set(selected),[selected]);
 const picked=bag.filter(([code])=>chosen.has(code));
 const current=mode===2?(picked.length===1?picked[0]:undefined):entries.find(([code])=>chosen.has(code));
 const count=(rows:[string,number][])=>rows.reduce((sum,[,n])=>sum+n,0);
 const total=count(bag),selectedTotal=count(picked);
 const supportsBulk=depositMaterials!==undefined;
 function perform(code:string,quantities?:Record<string,number>){
   shownAt(mode);noteSelection("");
   void act(code,quantities).then(applied=>{if(applied)select([]);});
 }
 function openConfirm(rows:[string,number][]){
   const amount=count(rows);
   if(pending||!supportsBulk||amount<1)return;
   setConfirmation({totals:Object.fromEntries(rows),revision,count:amount});
 }
 function confirm(){
   if(!confirmation||pending)return;
   setConfirmation(null);
   if(confirmation.revision!==revision||!supportsBulk||
      Object.entries(confirmation.totals).some(([code,n])=>depositMaterials?.[code]!==n)){
     noteSelection("Запасы изменились. Проверь количество и подтверди перенос заново.");
     return;
   }
   perform("deposit_bulk",confirmation.totals);
 }
 return <div className="coffer-tray treasures074 inv080 chest096" data-inventory-art={inventoryTheme} aria-busy={pending}>
  <Nav681 className="chest-tabs chest096-tabs" aria-label="Общий ларь">{chestTabs.map(([title,icon],i)=>
   <Action681 tone={mode===i?"primary":"quiet"} key={title} disabled={pending} aria-pressed={mode===i}
    onClick={()=>{change(i as 0|1|2);select([]);shownAt(-1);noteSelection("");}}>
    <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d={icon}/></svg>
    <span>{title}</span>
   </Action681>)}</Nav681>
  {mode===1?<section className="transfer-details chest096-issue" aria-label="Выдача сухого сука">
   <div className="chest096-issue-title"><Goods code="dry_branch"/><strong>Сухой сук</strong><span>×{branch}</span></div>
   {allowance?<><div className="chest096-allowance">
    <span><b>{allowance.reserve}</b> в резерве</span>
    <span><b>{allowance.available}</b> можно выдать</span>
   </div>
   <p>Один в день. Резерв для печи и двери.</p>
   {allowance.reason?<small className="chest096-limit">{allowance.reason}</small>:
     <Action681 type="button" className="chest096-transfer" icon={<ArtArrow reverse/>} tone="primary" disabled={pending||allowance.available<1} onClick={()=>perform("take_branch")}>Взять один в сумку</Action681>}</>:<p>Выдача пока недоступна</p>}
  </section>:<>
   {mode===2&&<p className="chest096-instruction">Выбери материал из своей сумки</p>}
   <ChestTiles entries={entries} mode={mode} selected={chosen} pending={pending} pick={pick}/>
   {mode===2&&supportsBulk&&<section className="transfer-details chest096-bulk" aria-label="Массовый перенос">
    <p className="chest179ux-selection" aria-live="polite">Выбрано: <b>{selectedTotal}</b> шт.</p>
    <div className="chest096-bulk-actions">
     <Action681 className="chest096-transfer" type="button" tone={selectedTotal?"quiet":"primary"} disabled={pending||!total} onClick={()=>openConfirm(bag)}>Положить всё · {total} шт.</Action681>
     <Action681 className="chest096-transfer" type="button" tone={selectedTotal?"primary":"quiet"} disabled={pending||!selectedTotal} onClick={()=>openConfirm(picked)}>Положить выбранное · {selectedTotal} шт.</Action681>
    </div>
   </section>}
   {current&&<section className="transfer-details chest096-selected" aria-label="Выбранный материал">
    <div><Goods code={current[0]}/><strong>{itemName(current[0])} · {current[1]} шт.</strong></div>
    {mode===2&&<Action681 type="button" className="chest096-transfer" icon={<ArtArrow/>} tone="primary" disabled={pending} onClick={()=>perform(current[0])}>Внести в ларь · 1 шт.</Action681>}
   </section>}
   {mode===2&&trophies.length>0&&<section className="hunt088-collection chest096-collection" aria-label="Личная коллекция">
    <details open={trophies.length<=3}><summary>Личная коллекция · {trophies.length}</summary><p>Трофеи остаются в твоём рюкзаке.</p>
    <ul>{trophies.map(item=><li key={item.id}><HuntTrophyMark code={item.template_code} name={item.genetics.custom_name||item.name}/> <b>×{item.quantity}</b></li>)}</ul></details>
   </section>}
  </>}
  {selectionNote&&<GameNotice className="chest096-feedback">{selectionNote}</GameNotice>}
  {feedbackVisible&&!selectionNote&&<GameNotice className="chest096-feedback">{feedback}</GameNotice>}
  {confirmation&&<GameConfirm title="Перенести материалы в общий ларь?"
   description={`Из рюкзака уйдёт ${confirmation.count} шт.: ${Object.entries(confirmation.totals).map(([code,n])=>itemName(code)+" ×"+n).join(", ")}. Они пополнят общие запасы.`}
   ok="Положить в ларь" busy={pending} onConfirm={confirm} onCancel={()=>setConfirmation(null)}/>}
 </div>;
}

export function Community({repair=false,stove=false,chest=false}:{repair?:boolean;stove?:boolean;chest?:boolean}){
 const {hut,me}=useGameStore(s=>s.snapshot!);
 const [busy,wait]=useState(false);
 const [note,show]=useState("");
 const floor=hut.next_floor;
 const pending=useRef(false);
 const foreground=useForeground136();
 const [tick,setTick]=useState(0);
 const fireClock=useRef({snapshot:hut.hearth,start:performance.now()});
 if(fireClock.current.snapshot!==hut.hearth)fireClock.current={snapshot:hut.hearth,start:performance.now()};
 useEffect(()=>{
   if(!stove||!foreground||!hut.hearth?.seconds)return;
   setTick(performance.now());
   const timer=window.setInterval(()=>setTick(performance.now()),1000);
   return ()=>window.clearInterval(timer);
 },[stove,foreground,hut.hearth]);
 async function act(code:string,quantities?:Record<string,number>){
   if(pending.current)return false;
   pending.current=true;
   const token=useGameStore.getState().token!;
   wait(true);
   if(chest)show("");
   try{
     const res=await request<{snapshot:HutSnapshot;result:{note:string}}>("/hut/community",token,{code,revision:hut.world_flags.community_rev||0,...(quantities?{materials:Object.keys(quantities),quantities}:{})});
     useGameStore.getState().publishSnapshot223(res.snapshot);show(res.result.note);
     return true;
   }catch(e){
     show((e as Error).message);
     const snapshot=await gameApi.getSnapshot(token).catch(()=>null);
     if(snapshot)useGameStore.getState().publishSnapshot223(snapshot);
     return false;
   }finally{pending.current=false;wait(false)}
 }
 if(chest)return <ChestTray shared={hut.shared_storage} inventory={me.inventory} allowance={hut.allowance}
   pending={busy} feedback={note} act={act} revision={hut.world_flags.community_rev||0} depositMaterials={hut.bulk_deposit_materials}/>;
 const materials=me.inventory.filter(i=>i.category==="RESOURCE" && i.quantity>0);
 const needBranch=(hut.shared_storage.dry_branch||0)<1;
 if(stove){
   const fire=hut.hearth;
   if(!fire)return <p>Сверяем состояние печи…</p>;
   const {state,bonus}=fire;
   const seconds=Math.max(0,fire.seconds-Math.max(0,Math.floor((tick-fireClock.current.start)/1000)));
   const sleepSeconds=fire.sleepThermal?480-Math.floor(3*Math.min(300,seconds)/5):300;
   const labels={cold:"Печь остыла",prepared:"Растопка готова",burning:"Дрова горят",dying:"Тлеющие угли",damaged:"Заслонка треснула",weak:"Слабый огонь",normal:"Ровный огонь",strong:"Пламя разгорелось"};
   const label=labels[fire.intensity??state];
   const imageState=fire.intensity==="burning"?"normal":fire.intensity??state;
   const fallback="/assets/052/"+state+".png";
   const picture=import.meta.env.VITE_SHRON227_PRIVATE_ART==="1"&&state!=="damaged"?
     "/assets/shron227-private/atmosphere/stove_"+(imageState==="burning"?"normal":imageState)+".webp":fallback;
   const options=fire.fuelOptions??[{action:"fuel",material:"dry_branch",qty:fire.cost,available:hut.shared_storage.dry_branch||0,label:"Сухой сук"}];
   return <div aria-live="polite" className="hearth226-status">
    <h3>{label}</h3>
    {fire.reinforced347&&<p>Укреплённая заслонка</p>}
    <div className="hearth226-picture"><img alt="" src={picture} onError={e=>{if(e.currentTarget.getAttribute("src")!==fallback)e.currentTarget.src=fallback}}/></div>
    {fire.seconds>0 ? <><p>Тепла ещё на {Math.ceil(seconds/60)} мин. Восстановление на {bonus}% быстрее.</p>
      {fire.repairNeeded&&<small>После затухания понадобится починить заслонку.</small>}</> :
     state==="prepared" ? <button className="birch-choice" disabled={busy} onClick={()=>void act("ignite")}>Высечь искру</button> :
     state==="damaged" ? <><p>Нужен 1 сухой сук из общего ларя.</p><button className="birch-choice" disabled={busy||!(hut.shared_storage.dry_branch||0)} onClick={()=>void act("mend_stove")}>Починить заслонку</button></> :
     <>
      <p>Одна растопка даёт 4 часа огня. Выбери топливо из общего ларя.</p>
      {options.map(o=><button key={o.action} disabled={busy||o.available<o.qty} className="birch-choice" onClick={()=>void act(o.action)}>{o.label} · {o.qty} из {o.available}</button>)}
     </>}
    {fire.seconds>0&&<small>Топливо в ларе: {options.map(o=>o.label+" "+o.available).join(" · ")}</small>}
    {fire.sleepThermal&&<p>Полный сон сейчас · {Math.floor(sleepSeconds/60)}:{String(sleepSeconds%60).padStart(2,"0")}.</p>}
    {fire.firesUntilRepair!==undefined&&<small>Растопок до ремонта · {fire.firesUntilRepair}</small>}
    {(state==="cold"||state==="damaged")&&<><p>Даже без топлива можно отдохнуть на лежанке.</p><button className="birch-choice" onClick={()=>useGameStore.getState().setActiveModal("CHEST")}>Открыть общий ларь</button></>}
    <small role="status">{note}</small>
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
           <GameMeter value={hut.door_hp} max={hut.door_max_hp} label="Прочность"/></div>
         {damaged&&<span className="hut-chip hut-danger">Нужно сучьев · {Math.ceil((hut.door_max_hp-hut.door_hp)/15)}</span>}
       </div>
       {damaged&&<GameButton tone="primary" disabled={busy||needBranch} onClick={()=>act("reinforce")}>
         {needBranch?"Внеси сук в запасы":`Укрепить дверь · +${Math.min(15,hut.door_max_hp-hut.door_hp)} за сук`}</GameButton>}
       {hut.night226?.rewardNames?.watch_black_pin&&hut.door_max_hp-hut.door_hp>15&&<GameButton disabled={busy||!hut.night226.canPrepare||!(hut.shared_storage.watch_black_pin||0)} onClick={()=>act("reinforce_watch_pin")}>
         {!hut.night226.canPrepare?"Для усиления засова вернись к очагу":(hut.shared_storage.watch_black_pin||0)>0?`Укрепить засов · +${Math.min(30,hut.door_max_hp-hut.door_hp)} за шпильку`:"Для усиления засова нужна чёрная шпилька в ларе"}
       </GameButton>}
       <HutFold title="О двери" badge={`Вклад: +${hut.world_flags.repairs053?.[me.id]||0}`}>
         <p>{!hut.door_hp?(hut.night226?"Двери требуется ремонт. Ночной дозор не уничтожает запасы.":"При прорыве пропадёт часть общих запасов."):damaged?"Один сухой сук возвращает до 15 прочности.":"Засов крепок. Ремонт не требуется."}</p>
         {!!hut.night226?.rewardNames?.watch_black_pin&&<p>При серьёзном повреждении чёрная закалённая шпилька из ларя вернёт до 30 прочности. Обычный ремонт сучьями остаётся доступен.</p>}
         <p>Твой вклад за всё время · +{hut.world_flags.repairs053?.[me.id]||0} прочности.</p>
       </HutFold>
     </section>
     <section className="hut-project" aria-label="Общая лавка">
       <div className="hut-project-heading">
         <img src="/assets/042/bench.webp" alt=""/>
         <div><h3>Общая лавка</h3><small>{bench<3?"Восстановление сил":"Построена"}</small></div>
         <GameMeter value={bench} max={3} label="Детали"/>
       </div>
       {bench<3 ?
         <GameButton tone="primary" disabled={busy||!hasBranch} onClick={()=>act("build_bench")}>Отдать сухой сук из сумки</GameButton> :
         <GameButton disabled={busy||me.stamina>=me.max_stamina} onClick={()=>act("rest_bench")}>Передохнуть</GameButton>}
       <HutFold title="Как работает лавка">
         <p>Каждый житель сможет раз в сутки восстановить до 15 сил в избе. Новый день в полночь по Москве.</p>
       </HutFold>
     </section>
     {!!note&&<GameNotice className="hut-feedback">{note}</GameNotice>}
   </div>
 }
 return <div className="council097-ledger">
  {(note||hut.world_flags.community_note)&&<GameNotice>{note||"Последнее действие · "+hut.world_flags.community_note}</GameNotice>}
   {hut.allowance && <HutFold title="Получить сухой сук" badge={`Свободно: ${hut.allowance.available}`}>
     <p>По одному в день. Для печи и двери оставляем {hut.allowance.reserve}.</p>
     {hut.allowance.reason?<small>{hut.allowance.reason}</small>:
       <GameButton tone="primary" disabled={busy} onClick={()=>act("take_branch")}>Взять один в сумку</GameButton>}
   </HutFold>}
   <HutFold title="Последние операции">
    {!hut.world_flags.ledger053?.length && <p>Новых записей пока нет.</p>}
    {hut.world_flags.ledger053?.map(({line,delta},i)=><div key={i}>
      <small>{line}</small><div className="stock">{Object.entries(delta).map(([k,n])=>
        <span key={k}><Goods code={k}/> {n>0?"+":""}{n}</span>)}</div></div>)}
   </HutFold>
   <HutFold title="Внести в ларь">
    {!materials.length && <p>В сумке нет материалов.</p>}
    {materials.map(i=><GameButton key={i.id} className="council097-gift" disabled={busy} onClick={()=>act(i.template_code)}>
      <Goods code={i.template_code} name={i.name} variant={i.equipment160?.id??i.genetics.equipment160} rarity={i.display_rarity??i.rarity}/> · 1 из {i.quantity}</GameButton>)}
   </HutFold>
   {floor?.id==="sanctum_5"&&hut.floor194_enabled?<HutFold title="Запечатанное капище" badge="Последний очаг"><p>Путь откроется после главы «Ключ без замка». Условия прохода проверяются у нижней печати Знахарского чулана.</p></HutFold>:floor?.id==="herbalist_4"&&hut.floor176_enabled?<HutFold title="Знахарский чулан" badge="Последний очаг"><p>Путь откроется после завершения личного расследования «Чужая память». Смета, прежние вклады и восстановительная работа доступны у лечебной печати Старой плавильни.</p></HutFold>:floor?.id==="smeltery_3"&&hut.floor174_enabled?<HutFold title="Старая плавильня" badge="Последний очаг"><p>Путь открывается после расследования Погоста. Смета и вклад доступны у запечатанного спуска в Мясницком погребе.</p></HutFold>:floor?.id==="butchery_2"&&hut.floor172_enabled?<HutFold title="Нижний проход" badge="Последний очаг">
    <p>Путь откроется по личной истории. Поговори с Бориславом и осмотри каменную дверь в Сырой клети. Смету и вклад показывает сама дверь.</p>
   </HutFold>:floor && <HutFold title={floor.name} badge="Новый ярус">
    <div className="stock">{Object.entries(floor.cost).map(([k,v])=><span key={k}><Goods code={k}/> {hut.shared_storage[k]||0}/{v}</span>)}</div>
    <GameButton tone="primary" disabled={busy||Object.entries(floor.cost).some(([k,v])=>(hut.shared_storage[k]||0)<v)} onClick={()=>act("unlock")}>Открыть ярус</GameButton></HutFold>}
 </div>
}
