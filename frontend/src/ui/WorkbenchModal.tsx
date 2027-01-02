import {ItemPassport702} from "./ItemIdentity689";
import "./workbench702Recipe.css";
import "./workshop702Surfaces.css";
import {Action681,Meter681} from "./gameKit681/GameKit681";
import "./storage682.css";
import "./visual678.css";
import {Yard335} from "./Yard335";
import {FirstWorkbenchLesson220} from "./FirstWorkbenchLesson220";
import {readWorkbenchLesson220,rememberWorkbenchLesson220,materialRows220,requirements220} from "../workshop160/presentation220";
import {repairQuote249,replacements249} from "../workshop160/repair249";
import {RecipeMaterialRows220} from "./RecipeCards220";
import {Art220} from "./Art220";
import {NavigationArt217} from "./NavigationArt217";
import {localMoment,remark} from "../narrative129/engine";
import {inventoryTheme} from "./InventoryArt080";
import {GameButton, GameHeading, GameMedallion, GameMeter, GameNotice, GameWindow} from "./GameUi096";
import {VoicePoint} from "../voices072/VoicePoint";
import {Practice,forecast,measures} from "./Practice";
import {Goods,itemName} from "./Artwork";
import {Provision125} from "./Provision125";
import {Maintain} from "./Maintain";
import {Cudgel266} from "./Cudgel266";
import React, { lazy, Suspense, useEffect, useMemo, useRef, useState } from "react";
import {EquipmentRecipes160,equipmentBook160,artCode160,rarity160,WorkshopCategories160,WorkshopReceipt160View,WorkshopSalvage160,WorkshopScene160,useWorkshopFavorites160,type WorkshopMode160,type WorkshopArea160,type WorkshopCategory160,type WorkshopFocus160,type WorkshopReceipt160} from "./Workshop160";
import {MaterialSource160, useTrackedRecipe160} from "./RecipeTracking160";
import {pendingWorkbenchFocus160,openGearPrep160} from "./gearPrepIntent160";
import {advice161} from "./workshopAdvice161";
import { useGameStore } from "../store/useGameStore";
import "../styles/workbench.css";
import "../styles/workshop160.css";
import "../styles/repair254-ui.css";
import type { InventoryItem } from "../types/game";
const PersonalStorage612=lazy(()=>import("./PersonalStorage612"));
function RepairPassport702({item}:{item:InventoryItem}){
 const [open,setOpen]=useState(false);
 return <details className="repair249-known bench-extra" onToggle={e=>setOpen(e.currentTarget.open)}>
  <summary>Свойства этой вещи</summary>
  {open&&<ItemPassport702 item={item} loadHistory>
   {measures(item.genetics.stats)&&<p>{measures(item.genetics.stats)}</p>}
   {item.genetics.active_skill&&<small>{item.genetics.active_skill.name??"Особый приём"}</small>}
  </ItemPassport702>}
  <p>Починка сохраняет качество, свойства и саму вещь.</p>
 </details>;
}

export const WorkbenchModal: React.FC = () => {
  const cudgel266Enabled=useGameStore(s=>!!s.snapshot?.cudgel266Enabled);
  const viewer = useGameStore(s=>s.snapshot?.me.id);
  const roomLocation=useGameStore(s=>s.snapshot?.me.room_location);
  const [storage612Open,setStorage612Open]=useState(false);
  const token = useGameStore((s) => s.token);
  const inventory = useGameStore((s) => s.snapshot?.me.inventory);
  const onboardingStep = useGameStore((s) => s.snapshot?.me.onboarding_step);
  const wbLevel = useGameStore((s) => s.snapshot?.rooms.find(r=>r.room_code==="cellar_1")?.stations?.workbench??1);
  const actualWbLevel=useGameStore(s=>s.snapshot?.rooms.find(r=>r.room_code==="cellar_1"&&r.is_unlocked)?.stations?.workbench);
  const craftingBook = useGameStore((s) => s.craftingBook);
  const bookStatus = useGameStore((s) => s.craftingBookStatus);
  const reloadBook = useGameStore((s) => s.loadCraftingBook);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const firstCraft = useGameStore((s) => s.firstCraft);
  const craftItem = useGameStore((s) => s.craftItem);
  const transcribeRiddle = useGameStore((s) => s.transcribeRiddle);
  const tracked=useTrackedRecipe160();
  const [initialIntent]=useState(()=>pendingWorkbenchFocus160());
  const trackedId=tracked?.recipeId??"";
  const [mode,setMode]=useState<WorkshopMode160>(()=>initialIntent?.action==="repair"?"repair":!initialIntent&&trackedId.startsWith("upgrade:")?"upgrade":"craft");
  const [area,setArea]=useState<WorkshopArea160>(()=>!initialIntent&&trackedId.startsWith("gear:")?"gear":!initialIntent&&trackedId.startsWith("supply:")?"supplies":"native");
  const [category,setCategory]=useState<WorkshopCategory160>("all");
  const [focusJob,setFocusJob]=useState<string>();
  const [focusEpoch,setFocusEpoch]=useState(0);
  const [expanded,setExpanded]=useState(Boolean(initialIntent||trackedId));
  const [lesson,setLesson]=useState(()=>!initialIntent&&!trackedId&&!readWorkbenchLesson220(viewer));
  const closeLesson=()=>{rememberWorkbenchLesson220(viewer);setLesson(false)};
  const [more,setMore]=useState(false);
  const [booksOpen,setBooksOpen]=useState(false);
  const [focusMaterial,setFocusMaterial]=useState<string>();
  const [focusRecipe,setFocusRecipe]=useState<string|undefined>(()=>initialIntent?.recipeCode??(!initialIntent&&(trackedId.startsWith("native:")?trackedId.slice(7):trackedId.startsWith("gear:")?trackedId.slice(5):trackedId.startsWith("upgrade:")?trackedId.slice(8):trackedId.startsWith("supply:")?trackedId.slice(7):undefined)||undefined));
  const {favorites,toggle:toggleFavorite}=useWorkshopFavorites160(viewer);
  const repair=mode==="repair";
  const focusPanel=useRef<HTMLDivElement>(null);
  const recipePanel=useRef<HTMLDivElement>(null);
  const selectFocus=(focus:WorkshopFocus160,scroll=true)=>{
    closeLesson();setExpanded(true);setMore(false);setBooksOpen(false);
    setMode(focus.mode);setArea(focus.area??"native");setCategory(focus.category??"all");
    setFocusJob(focus.job);setFocusRecipe(focus.recipe);setFocusMaterial(focus.material);setFocusEpoch(value=>value+1);
    if(focus.repairId)chooseRepair(focus.repairId);
    setReceipt(null);
    if(scroll)requestAnimationFrame(()=>focusPanel.current?.scrollIntoView({block:"start"}));
  };
  const [repairId, chooseRepair]=useState(()=>initialIntent?.action==="repair"?((initialIntent as {itemId?:string})?.itemId??""):"");
  const [repaired, setRepaired]=useState<{name:string;code:string;variant?:string;rarity?:string;quip?:string}|null>(null);
  const [busy,setBusy]=useState(false);
  const pending=useRef(false);
  const [receipt,setReceipt]=useState<WorkshopReceipt160|null>(null);
  const receiptRef=useRef<HTMLDivElement>(null);
  useEffect(()=>{if(receipt&&!repair)receiptRef.current?.scrollIntoView({block:"nearest"});},[receipt,repair]);
  const [baseId, setBaseId] = useState<string | null>(null);
  const [bindingId, setBindingId] = useState<string | null>(null);
  const [workingId, setWorkingId] = useState<string | null>(null);
  const [catalystId, setCatalystId] = useState<string | null>(null);
  const [pickingSlot, setPickingSlot] = useState<"BASE" | "BINDING" | "WORKING" | "CATALYST" | null>(
    null
  );
  const resources = useMemo(
    () => (inventory??[]).filter((i) => i.category === "RESOURCE" && !i.equipped_slot && i.quantity > 0),
    [inventory]
  );
  const personalStock=useMemo(()=>{
    const qty=new Map<string,number>();
    for(const i of resources)qty.set(i.template_code,(qty.get(i.template_code)??0)+i.quantity);
    return [...qty].sort((a,b)=>itemName(a[0]).localeCompare(itemName(b[0]),"ru"));
  },[resources]);
  const damaged=useMemo(()=>{
    return (inventory??[]).filter(i=>i.durability<i.max_durability&&(Object.keys(i.repair_cost??{}).length>0||i.buffyNeedle245));
  },[inventory]);
  if(!inventory)return null;
  const catalystUnlocked=wbLevel>=2;
  const isStep3Tutorial=onboardingStep===3;
  const findItem = (id: string | null): InventoryItem | undefined =>
    resources.find((r) => r.id === id);
  const baseItem = findItem(baseId);
  const bindingItem = findItem(bindingId);
  const workingItem = findItem(workingId);
  const catalystItem = findItem(catalystId);
  const handlePickResource = (item: InventoryItem) => {
    if (pickingSlot === "BASE") setBaseId(item.id);
    if (pickingSlot === "BINDING") setBindingId(item.id);
    if (pickingSlot === "WORKING") setWorkingId(item.id);
    if (pickingSlot === "CATALYST") setCatalystId(item.id);
    setPickingSlot(null);
  };
  const handleCraft=async (ids?:string[],recipe?:NonNullable<typeof craftingBook>["catalog"][number])=>{
    if(pending.current)return;
    if(!isStep3Tutorial&&(bookStatus!=="ready"||!(ids?.[0]||baseItem)))return;
    pending.current=true;
    setBusy(true);
    setReceipt(null);
    try{
      if(isStep3Tutorial){await firstCraft();if(useGameStore.getState().snapshot?.me.onboarding_step!==3)rememberWorkbenchLesson220(viewer);return;}
      const result=await craftItem({
        base_item_id:ids?ids[0]:baseItem!.id,
        binding_item_id:ids?(ids[1]||null):(bindingItem?.id??null),
        working_part_item_id:ids?(ids[2]||null):(workingItem?.id??null),
        catalyst_item_id:!ids&&catalystUnlocked?(catalystItem?.id??null):null,
      });
      if(result?.outcome==="SUCCESS"){
        setReceipt({item:result.item,text:"Готово · в рюкзаке",kind:recipe?.job==="tanner"?"leather":recipe?.job==="herbalist"?"herbs":recipe?.code==="whetstone_strap"?"grind":"forge",quip:onboardingStep===5?remark(viewer,localMoment("craft"),{pool:"gear_crafted"}):undefined});
        setBaseId(null);setBindingId(null);setWorkingId(null);setCatalystId(null);
      }else if(result?.outcome==="FAILED"){
        const pool=result.lost_materials?.length?"gear_failed_loss":"gear_failed";
        setReceipt({text:result.message||"Сборка не удалась",
          quip:onboardingStep===5?remark(viewer,localMoment("craft-failed"),{pool}):undefined});
      }
    }finally{
      setBusy(false);
      pending.current=false;
    }
  };
  const current=craftingBook?.catalog.find(r=>r.slots.every((code,i)=>
    code===([baseItem,bindingItem,workingItem][i]?.template_code??null)));
  const job=craftingBook?.jobs.find(j=>j.id===current?.job);
  const blocked=current && (current.level>wbLevel || !job || job.rank<current.need);
  const repairItem=damaged.find(i=>i.id===repairId)??(initialIntent?.action==="repair"?damaged.find(i=>i.template_code===initialIntent.recipeCode):undefined)??damaged[0];
  const quote=repairItem?repairQuote249(repairItem,inventory):undefined;
  const replacements=repairItem&&quote&&craftingBook?replacements249(repairItem,craftingBook,equipmentBook160(craftingBook)?.recipes??[],quote.stock,wbLevel):[];
  const patch = repairItem && craftingBook?.workshop125?.patches[repairItem.id];
  const patchStock = patch ? resources.filter(i=>i.template_code===patch.code).reduce((sum,i)=>sum+i.quantity,0):0;
  const riddles = craftingBook?.riddles??[];
  const gearBook=equipmentBook160(craftingBook);
  const recipeActive=(mode==="craft"||mode==="favorite"||mode==="upgrade");
  const lessonMaterials=materialRows220(["dry_branch","bast"],new Map(["dry_branch","bast"].map(code=>[code,resources.filter(x=>x.template_code===code).reduce((sum,x)=>sum+x.quantity,0)])));
  const advice=advice161(inventory,craftingBook,gearBook,wbLevel);
  const sectionName=mode==="repair"?"Починка":mode==="salvage"?"Разбор":mode==="upgrade"?"Улучшения":mode==="favorite"?"Избранное":focusJob?craftingBook?.jobs.find(j=>j.id===focusJob)?.name??"Рецепты":"Рецепты";
  const bookName=area==="gear"?"Трофейные изделия":area==="supplies"?"Припасы":"Обычные чертежи";
  const tabs:readonly [WorkshopMode160,string][]=[["craft","Изготовить"],["upgrade","Улучшить"],["salvage","Разобрать"],["favorite","Избранное"],["repair","Починка · "+damaged.length]];
  const pendingEquip=async()=>{
    if(!receipt?.item||busy||pending.current)return;
    const id=receipt.item.id;
    pending.current=true;setBusy(true);
    try{await useGameStore.getState().toggleEquip(id,true);await reloadBook(true);}
    finally{pending.current=false;setBusy(false);}
  };
  return (
    <GameWindow data-kit682="workbench" data-visual678="workbench" data-workbench702={true} label="Верстак" className="workbench-modal treasures074 inv080" data-art100="bench" data-art101="workbench" data-inventory-art={inventoryTheme}
      canClose={!busy} onClose={()=>setActiveModal("NONE")}>
      {close=><>
        <GameMedallion type="button" aria-label="Закрыть" className="wax-close" disabled={busy} onClick={close}>✕</GameMedallion>
        <div className="inv081-bench-scroll">
        <GameHeading title="Верстак" eyebrow={(roomLocation==="storage_648"?"Личная мастерская":"Сырая клеть")+" · Ур. "+wbLevel} className="bench-header" art={import.meta.env.VITE_SHRON346_PRIVATE_ART==="1"&&!isStep3Tutorial&&[1,2,3].includes(actualWbLevel??0)?<img src={"/assets/art342-private/furniture/bench_"+actualWbLevel+".webp"} alt="" decoding="async" onError={e=>{if(!e.currentTarget.src.endsWith("/assets/056/workbench.png"))e.currentTarget.src="/assets/056/workbench.png"}}/>:<NavigationArt217 name="forge" fallback={<img src="/assets/056/workbench.png" alt="" decoding="async"/>}/>}>

        </GameHeading>
        {!isStep3Tutorial&&<>
          {!expanded&&<>

            <WorkshopScene160 choose={selectFocus} busy={busy}/>
            {lesson&&<FirstWorkbenchLesson220 mode="repeat" busy={busy} materials={lessonMaterials} onCraft={()=>selectFocus({mode:"craft",area:"native",recipe:"knotted_cudgel"})} onExit={closeLesson}/>}
            {advice&&<details className="workshop161-recipe-filter"><summary>Совет мастера</summary><section className="workshop161-master-advice" aria-label="Совет мастера">
              <div><p>{advice.text}</p></div>
              <Action681 disabled={busy} onClick={()=>advice.focus?selectFocus(advice.focus):advice.equip?openGearPrep160({code:advice.equip.kind,label:advice.text,recipeCode:advice.equip.item.template_code,action:"craft",itemId:advice.equip.item.id}):undefined}>{advice.action}</Action681>
            </section></details>}
            {!lesson&&<Action681 disabled={busy} icon={<Art220 name="recipe" size={22}/>} onClick={()=>setLesson(true)}>Помощь по ремеслу</Action681>}
            {token&&<VoicePoint token={token} ids={["first_workbench"]}/>}
          </>}
          <div className="workbench702-main-actions" role="group" aria-label="Изготовление и починка">
            <Action681 icon={<Art220 name="craft" size={24}/>} disabled={busy} aria-pressed={expanded&&mode==="craft"} onClick={()=>selectFocus({mode:"craft",area:"native"})}>Рецепты</Action681>
            <Action681 icon={<Art220 name="repair" size={24}/>} disabled={busy} aria-pressed={expanded&&mode==="repair"} onClick={()=>selectFocus({mode:"repair"})}>Починка · {damaged.length}</Action681>
          </div>
          {expanded&&<Action681 className="recipe220-to-stations" disabled={busy} onClick={()=>{setExpanded(false);setMode("craft");setArea("native");setCategory("all");setFocusJob(undefined);setFocusRecipe(undefined);setFocusMaterial(undefined);setFocusEpoch(value=>value+1);setMore(false);setBooksOpen(false);setReceipt(null)}}>‹ Рабочие места</Action681>}
          <details className="workshop161-all-sections" open={more} onToggle={e=>setMore(e.currentTarget.open)}>
            <summary>{expanded?"Сменить раздел · "+sectionName:"Все разделы"}</summary>
            <div className="stations bench-modes workshop160-modes" role="group" aria-label="Разделы мастерской">
              {tabs.map(([id,label])=><Action681 type="button" tone="quiet" key={id}
                disabled={busy} aria-pressed={expanded&&mode===id} onClick={()=>selectFocus({mode:id})}>{label}</Action681>)}
            </div>
          </details>
          {!expanded&&!craftingBook&&<div className="bench-book-status"><p role="status">{bookStatus==="error"?"Не удалось загрузить книгу рецептов.":"Открываем книгу рецептов…"}</p>{bookStatus==="error"&&<Action681 onClick={()=>void reloadBook(true)}>Повторить загрузку</Action681>}</div>}
        </>}
        {receipt&&!repair&&<div ref={receiptRef}><WorkshopReceipt160View receipt={receipt} busy={busy}
          closeBag={()=>setActiveModal("BAG")} back={()=>{setReceipt(null);requestAnimationFrame(()=>recipePanel.current?.scrollIntoView({block:"start"}));}}
          equip={()=>void pendingEquip()}/></div>}
        <div ref={focusPanel} className="workshop160-selected-pane" data-expanded={expanded||undefined}>
        {expanded&&repair&&<section className="inv080-repair" aria-label="Ремонт снаряжения">
          {repaired&&<div role="status" className="inv080-repair-success"><Goods code={repaired.code} name={repaired.name} variant={repaired.variant} rarity={repaired.rarity}/> · Прочность восстановлена{repaired.quip&&<p className="shron129-aside">«{repaired.quip}»</p>}</div>}
          {!!damaged.length&&<div className="inv080-repair-pick" aria-label="Повреждённые предметы">{damaged.map(i=><button type="button" className="repair254-tile" disabled={busy} key={i.id} aria-label={i.name} aria-pressed={repairItem?.id===i.id} onClick={()=>{chooseRepair(i.id);setRepaired(null);}}><Goods code={artCode160(i)} variant={i.equipment160?.id??i.genetics.equipment160} name={i.name} rarity={rarity160(i)} relicPhase={i.equipment160?.relic252?.phase} cudgelAppearance267={i.cudgelAppearance267}/></button>)}</div>}
          {repairItem?<div className="inv080-repair-body">
            <div className="inv080-repair-art repair254-summary"><Goods code={artCode160(repairItem)} variant={repairItem.equipment160?.id??repairItem.genetics.equipment160} name={repairItem.name} rarity={rarity160(repairItem)} relicPhase={repairItem.equipment160?.relic252?.phase} cudgelAppearance267={repairItem.cudgelAppearance267}/>
             <Meter681 label="Прочность" current={repairItem.durability} max={repairItem.max_durability} kind="wear"/>
             {quote?.rows.length&&!(cudgel266Enabled&&repairItem.repair_cost?.cudgel_binding266)?<strong className="repair249-durability">Полная починка: {repairItem.max_durability} / {repairItem.max_durability}</strong>:null}
             {repairItem.equipped_slot&&<small>Надето на героя</small>}
            </div>
            <RepairPassport702 key={repairItem.id} item={repairItem}/>
            {cudgel266Enabled&&repairItem.repair_cost?.cudgel_binding266?<Cudgel266 key={repairItem.id} itemId={repairItem.id} disabled={busy} onBusy={setBusy}/>:<>
            <RecipeMaterialRows220 rows={quote?.rows??[]} label="Цена полной починки" renderSource={row=><MaterialSource160 code={row.code}/>}/>
            {!quote?.rows.length&&<p role="status">Полная починка недоступна.</p>}
            {bookStatus==="ready"&&quote?.rows.length&&!quote.ready&&patch&&patchStock>=patch.quantity
              ?<p role="status">На полную починку пока не хватает материалов. Можно наложить заплату до {patch.target} прочности.</p>:null}
            <Maintain item_id={repairItem.id} disabled={busy||!quote?.ready||bookStatus!=="ready"} onBusy={setBusy} onSuccess={()=>setRepaired({name:repairItem.name,code:repairItem.template_code,variant:repairItem.equipment160?.id??repairItem.genetics.equipment160,rarity:rarity160(repairItem),quip:onboardingStep===5?remark(viewer,localMoment("repair"),{pool:"gear_repaired"}):undefined})}/>
            {repairItem.buffyNeedle245&&<Maintain item_id={repairItem.id} buffyNeedle disabled={busy||bookStatus!=="ready"} onBusy={setBusy}/>}
            {patch&&<details className="bench-extra">
              <summary>Частичная починка</summary>
              <p>{repairItem.durability} → {patch.target} · {patch.name} ×{patch.quantity} · одна заплата до полной починки</p>
              <Maintain item_id={repairItem.id} patch={patch} onBusy={setBusy} disabled={busy||patchStock<patch.quantity||bookStatus!=="ready"}/>
            </details>}
            </>}
            {bookStatus==="ready"&&<section aria-label="Сравнить с изготовлением новой вещи" className="repair249-replacement">
              <h3>Если изготовить новую</h3>
              {replacements.length?replacements.map((replacement,index)=><div key={index} className="repair249-offer">
                {replacements.length>1&&<strong>Вариант {index+1} · {replacement.name}</strong>}
                {replacement.lock&&<p>{replacement.lock}</p>}
                <div className="repair249-new-materials" aria-label="Материалы для новой вещи">{replacement.rows.map(row=><span key={row.code} data-missing={row.have<row.quantity}>
                  <Goods code={row.code} name={row.name}/><small>Есть {row.have} / нужно {row.quantity}</small>
                </span>)}</div>
              </div>):<p>Нет доступного чертежа этой вещи.</p>}
              {replacements.length>0&&<small>Новая вещь может отличаться по качеству и свойствам. Материалы показаны без дополнительных катализаторов.</small>}
            </section>}
          </div>:<p>Нет вещей для починки.</p>}
        </section>}
        {!repair&&!isStep3Tutorial&&(craftingBook?<>
          {mode==="salvage"?<WorkshopSalvage160 book={craftingBook} items={inventory} busy={busy||bookStatus!=="ready"} lock={setBusy}/>:
          recipeActive&&<div ref={recipePanel}>
            {mode==="upgrade"&&<section className="bench-plan workshop160-requirements">
              <h3>Улучшить верстак</h3>
              {wbLevel<3?<><p>Открывает новые рецепты и катализатор. Уровень {wbLevel} → {wbLevel+1}</p>
                <Maintain level={wbLevel} disabled={busy||bookStatus!=="ready"} onBusy={setBusy}/></>:<p>Верстак достиг третьего уровня.</p>}
            </section>}
            {mode==="favorite"&&<p className="workshop160-selection-hint">Избранные рецепты сохраняются для этого героя. Выбери книгу.</p>}
            {expanded&&mode!=="upgrade"&&<details className="workshop161-recipe-filter" open={booksOpen} onToggle={e=>setBooksOpen(e.currentTarget.open)}>
              <summary>Книга · {bookName}</summary>
              <div className="workshop160-book-tabs" role="group" aria-label="Книги рецептов">
               <Action681 disabled={busy} aria-pressed={area==="native"} onClick={()=>{setArea("native");setCategory("all");setFocusRecipe(undefined);setFocusJob(undefined);setBooksOpen(false);}}>Обычные чертежи</Action681>
               {gearBook&&<Action681 disabled={busy} aria-pressed={area==="gear"} onClick={()=>{setArea("gear");setCategory("all");setFocusRecipe(undefined);setBooksOpen(false);}}>Трофейные изделия</Action681>}
               {craftingBook.workshop125&&<Action681 disabled={busy} aria-pressed={area==="supplies"} onClick={()=>{setArea("supplies");setCategory("all");setFocusRecipe(undefined);setBooksOpen(false);}}>Припасы</Action681>}
              </div></details>}
            {expanded&&mode!=="upgrade"&&area!=="supplies"&&<WorkshopCategories160 category={category} choose={setCategory} busy={busy}/>}
            {area==="native"&&mode!=="upgrade"&&<Practice key={focusEpoch} book={craftingBook} resources={resources} items={inventory} bench={wbLevel}
              busy={busy||bookStatus!=="ready"} category={category}
              favorites={favorites} toggleFavorite={toggleFavorite} favoriteOnly={mode==="favorite"} focusJob={focusJob} focusRecipe={focusRecipe} focusMaterial={focusMaterial}
              previewLimit={!expanded?4:undefined} openCatalog={()=>setExpanded(true)} onChooseRecipe={()=>{closeLesson();setExpanded(true)}} craft={(ids,recipe)=>void handleCraft(ids,recipe)}/>}
            {(area==="gear"||mode==="upgrade")&&gearBook&&<EquipmentRecipes160 key={focusEpoch} book={craftingBook} items={inventory}
              category={category} busy={busy||bookStatus!=="ready"} favorites={favorites} toggle={toggleFavorite}
              favoriteOnly={mode==="favorite"} upgradeOnly={mode==="upgrade"} bench={wbLevel} lock={setBusy} receipt={setReceipt}
              focusRecipe={focusRecipe} focusMaterial={focusMaterial}/>}
            {mode==="upgrade"&&!gearBook&&<p>Редкие улучшения пока недоступны.</p>}
            {craftingBook.workshop125&&mode!=="upgrade"&&area==="supplies"&&
              <Provision125 key={area} book={craftingBook} disabled={busy||bookStatus!=="ready"} lock={setBusy} expanded={area==="supplies"} onResult={setReceipt}
                favorites={favorites} toggleFavorite={toggleFavorite} favoriteOnly={mode==="favorite"} focusRecipe={focusRecipe}/>}
          </div>}
        </>:<div className="bench-book-status">
            <p role="status">{bookStatus==="error"?"Не удалось загрузить книгу рецептов.":"Открываем книгу рецептов…"}</p>
            {bookStatus==="error"&&<button type="button" onClick={()=>void reloadBook(true)}>Повторить загрузку</button>}
          </div>)}
        </div>
        {!isStep3Tutorial&&<details className="bench-extra workshop702-supplies"><summary>Запасы и хозяйство</summary>
        {!isStep3Tutorial&&<details className="bench-extra">
          <summary>Личные запасы · {personalStock.length} видов сырья</summary>
          <p>Здесь показано сырьё в сумке. Общий ларь сам по себе не оплачивает ремесло; допустимые материалы и недостача указаны в карточке выбранного рецепта.</p>
          <div className="bench-stock320">{personalStock.map(([code,qty])=><div key={code}><Goods code={code} defer/><b>×{qty}</b></div>)}</div>
        </details>}
        {!isStep3Tutorial&&token&&viewer&&actualWbLevel!==undefined&&<Suspense fallback={null}><PersonalStorage612 token={token} playerId={viewer} open={storage612Open} setOpen={setStorage612Open} disabled={busy} onWorkbench={()=>{void reloadBook(true)}} onExit={()=>setActiveModal("NONE")} onReconcile={()=>{void reloadBook(true)}}/></Suspense>}
        {!isStep3Tutorial&&token&&roomLocation!=="storage_648"&&<Yard335 token={token}/>}
        {!isStep3Tutorial&&cudgel266Enabled&&<Cudgel266 disabled={busy} onBusy={setBusy}/>}
        </details>}
        <div className="bench-tools">
          {expanded&&mode==="craft"&&area==="native"&&riddles.length>0&&(
            <details className="bench-extra"><summary><img src="/assets/041/book.webp" alt="" decoding="async"/>Береста</summary>
            <div style={{ fontSize: 12.5, lineHeight: 1.4 }}>{[...new Map(riddles.map(r=>[r.recipe_code,r])).values()].map(riddle=><div key={riddle.recipe_code}>
              <strong>Береста: {riddle.title}</strong>
              <p style={{ margin: "4px 0", fontStyle: "italic" }}>«{riddle.folklore_text}»</p>
              {riddle.is_solved&&<button type="button" disabled={busy} className="birch-choice"
                onClick={()=>void transcribeRiddle(riddle.recipe_code)}>Сделать копию свитка за 1 лыко</button>}
            </div>)}</div></details>
          )}
        </div>
        {isStep3Tutorial ? (
          <FirstWorkbenchLesson220 mode="legacy" busy={busy} materials={lessonMaterials} onCraft={()=>void handleCraft()} onExit={closeLesson}/>
       ) : expanded&&mode==="craft"&&area==="native"? (
          <details className="bench-extra bench-manual"><summary><img src="/assets/041/knot.webp" alt="" decoding="async"/>Ручная сборка</summary>
            <div className="wb-grid">
              {([
                ["BASE","1. Основа (обяз.)",baseItem],
                ["BINDING","2. Связка",bindingItem],
                ["WORKING","3. Рабочая часть",workingItem],
                ["CATALYST","4. Катализатор",catalystItem],
              ] as const).map(([slot,label,item])=>{
                const locked=slot==="CATALYST"&&!catalystUnlocked;
                return <Action681 type="button" tone="quiet" key={slot} className={`wb-slot ${locked?"wb-slot--locked":item?"wb-slot--filled":""}`}
                  disabled={busy||locked} onClick={()=>setPickingSlot(slot)}>
                  <span>{label}{locked?" · Ур. 2":""}</span>
                  <strong>{locked?"Нужно улучшение":item?<Goods code={item.template_code} name={item.genetics.custom_name} variant={item.equipment160?.id??item.genetics.equipment160} rarity={rarity160(item)} cudgelAppearance267={item.cudgelAppearance267}/>:"+ Выбрать"}</strong>
                </Action681>;
              })}
            </div>
            {pickingSlot && (
              <div className="bench-tutorial" style={{ marginBottom: 8 }}>
                <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 4 }}>
                  Выбери материал из сумки:
                </div>
                <button className="birch-choice" onClick={()=>{
                  if(pickingSlot==="BASE")setBaseId(null);
                  if(pickingSlot==="BINDING")setBindingId(null);
                  if(pickingSlot==="WORKING")setWorkingId(null);
                  if(pickingSlot==="CATALYST")setCatalystId(null);
                  setPickingSlot(null);
                }}>Очистить</button>
                {resources.length === 0 ? (
                  <div style={{ fontSize: 12 }}>Подходящих материалов нет.</div>
                ) : (
                  resources.map((item) => (
                    <button
                      key={item.id}
                      type="button"
                      className="birch-choice"
                      onClick={() => handlePickResource(item)}
                    >
                      <Goods code={item.template_code} name={item.genetics.custom_name} variant={item.equipment160?.id??item.genetics.equipment160} rarity={rarity160(item)} cudgelAppearance267={item.cudgelAppearance267}/> (×{item.quantity})
                    </button>
                  ))
                )}
              </div>
            )}
            {baseId && <p>{current ? <>
              <Goods code={current.code} name={current.name}/> · {job?.name} {current.need} · {requirements220(wbLevel,current.level,"Верстак")}<br/>
              Качество {catalystItem?current.catLow:current.low}–{catalystItem?current.catHigh:current.high} · {forecast(current,!!catalystItem)}
              </> : "Пробная сборка · возможна потеря сырья"}</p>}
            <Action681
              type="button"
              tone="primary"
              className="iron-btn"
              disabled={busy||!baseItem||!craftingBook||bookStatus!=="ready"||blocked||!!(catalystItem && !["bog_amber","tikh_wax"].includes(catalystItem.template_code))}
              onClick={() => void handleCraft()}
            >
              Испытать сборку
            </Action681>
          </details>
        ):null}
        </div>

      </>}
    </GameWindow>
  );
};
