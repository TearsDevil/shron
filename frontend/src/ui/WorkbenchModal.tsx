import {displayRarity} from "./rarity160";
import {localMoment,remark} from "../narrative129/engine";
import {ArtMark, inventoryTheme} from "./InventoryArt080";
import {GameButton, GameHeading, GameMedallion, GameMeter, GameNotice, GameWindow} from "./GameUi096";
import materialLabels from "./labels042.json";
import {VoicePoint} from "../voices072/VoicePoint";
import {Practice,forecast} from "./Practice";
import {Goods} from "./Artwork";
import {Provision125} from "./Provision125";
import {EquipmentCatalog160} from "./EquipmentCatalog160";
import {Maintain} from "./Maintain";
import React, { useEffect, useMemo, useRef, useState } from "react";
import { useGameStore } from "../store/useGameStore";
import "../styles/workbench.css";
import type { InventoryItem } from "../types/game";
export const WorkbenchModal: React.FC = () => {
  const viewer = useGameStore(s=>s.snapshot?.me.id);
  const token = useGameStore((s) => s.token);
  const inventory = useGameStore((s) => s.snapshot?.me.inventory);
  const onboardingStep = useGameStore((s) => s.snapshot?.me.onboarding_step);
  const wbLevel = useGameStore((s) => s.snapshot?.rooms.find(r=>r.room_code==="cellar_1")?.stations?.workbench??1);
  const craftingBook = useGameStore((s) => s.craftingBook);
  const bookStatus = useGameStore((s) => s.craftingBookStatus);
  const reloadBook = useGameStore((s) => s.loadCraftingBook);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const firstCraft = useGameStore((s) => s.firstCraft);
  const craftItem = useGameStore((s) => s.craftItem);
  const transcribeRiddle = useGameStore((s) => s.transcribeRiddle);
  const [actionDock,setActionDock]=useState<HTMLDivElement|null>(null);
  const [repair,showRepair]=useState(false);
  const [repairId, chooseRepair]=useState("");
  const [repaired, setRepaired]=useState<{name:string;code:string;quip?:string}|null>(null);
  const [busy,setBusy]=useState(false);
  const pending=useRef(false);
  const [receipt,setReceipt]=useState<{item?:InventoryItem; text:string;quip?:string}|null>(null);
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
    () => (inventory??[]).filter((i) => i.category === "RESOURCE" && i.quantity > 0),
    [inventory]
  );
  const damaged=useMemo(()=>{
    const repairable=new Set(craftingBook?.catalog.filter(r=>r.cost?.length).map(r=>r.code));
    return (inventory??[]).filter(i=>i.durability<i.max_durability&&repairable.has(i.template_code));
  },[craftingBook?.catalog,inventory]);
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
  const handleCraft=async (ids?:string[])=>{
    if(pending.current)return;
    if(!isStep3Tutorial&&!(ids?.[0]||baseItem))return;
    pending.current=true;
    setBusy(true);
    setReceipt(null);
    try{
      if(isStep3Tutorial){await firstCraft();return;}
      const result=await craftItem({
        base_item_id:ids?ids[0]:baseItem!.id,
        binding_item_id:ids?(ids[1]||null):(bindingItem?.id??null),
        working_part_item_id:ids?(ids[2]||null):(workingItem?.id??null),
        catalyst_item_id:!ids&&catalystUnlocked?(catalystItem?.id??null):null,
      });
      if(result?.outcome==="SUCCESS"){
        setReceipt({item:result.item,text:"Готово · в рюкзаке",quip:onboardingStep===5?remark(viewer,localMoment("craft"),{pool:"gear_crafted"}):undefined});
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
  const repairItem=damaged.find(i=>i.id===repairId)??damaged[0];
  const variantRepair=repairItem?.equipment160?.repair_cost;
  const repairCost=variantRepair?Object.entries(variantRepair).map(([code,n])=>(materialLabels[code as keyof typeof materialLabels]??code)+" × "+n):(craftingBook?.catalog.find(r=>r.code===repairItem?.template_code)?.cost??[]);
  const patch = repairItem && craftingBook?.workshop125?.patches[repairItem.id];
  const patchStock = patch ? resources.filter(i=>i.template_code===patch.code).reduce((sum,i)=>sum+i.quantity,0):0;
  const firstRiddle = craftingBook?.riddles?.[0];
  return (
    <GameWindow label="Верстак" className="workbench-modal treasures074 inv080" data-art100="bench" data-art101="workbench" data-inventory-art={inventoryTheme}
      canClose={!busy} onClose={()=>setActiveModal("NONE")}>
      {close=><>
        <GameMedallion type="button" aria-label="Закрыть" className="wax-close" disabled={busy} onClick={close}>✕</GameMedallion>
        <div className="inv081-bench-scroll">
        <GameHeading title="Верстак" eyebrow="Сырая клеть" className="bench-header" art={<img src="/assets/056/workbench.png" alt="" decoding="async"/>}>
          <span className="bench-level096">Ур. {wbLevel}</span>
          {token && <VoicePoint token={token} ids={["first_workbench"]} />}
        </GameHeading>
        {!isStep3Tutorial&&<div className="stations bench-modes">
          <GameButton type="button" tone="quiet" icon={<img src="/assets/041/book.webp" alt="" decoding="async"/>} disabled={busy} aria-pressed={!repair} onClick={()=>showRepair(false)}>Рецепты</GameButton>
          <GameButton type="button" tone="quiet" icon={<img src="/assets/059/anvil.png" alt="" decoding="async"/>} disabled={busy} aria-pressed={repair} onClick={()=>showRepair(true)}>Починка · {damaged.length}</GameButton>
        </div>}
        {receipt&&!repair&&<div className="bench-receipt" ref={receiptRef}>
          <GameNotice tone={receipt.item?"quiet":"danger"}><strong>{receipt.text}</strong>
            {receipt.item&&<Goods code={receipt.item.template_code} name={receipt.item.name} rarity={displayRarity(receipt.item)} artCode={receipt.item.art_code}/>}</GameNotice>
          {receipt.quip&&<p className="shron129-aside">«{receipt.quip}»</p>}
          {receipt.item&&<GameButton type="button" tone="quiet" onClick={()=>setActiveModal("BAG")}>Открыть рюкзак</GameButton>}
        </div>}
        {repair&&<section className="inv080-repair" aria-label="Ремонт снаряжения">
          {repaired&&<div role="status" className="inv080-repair-success"><Goods code={repaired.code} name={repaired.name}/> · Прочность восстановлена{repaired.quip&&<p className="shron129-aside">«{repaired.quip}»</p>}</div>}
          {!!damaged.length&&<div className="inv080-repair-pick" aria-label="Повреждённые предметы">{damaged.map(i=><button type="button" className="pack-tile" key={i.id} aria-label={i.name} aria-pressed={repairItem?.id===i.id} onClick={()=>{chooseRepair(i.id);setRepaired(null);}}><Goods code={i.template_code} name={i.name} rarity={displayRarity(i)} artCode={i.art_code}/></button>)}</div>}
          {repairItem?<div className="inv080-repair-body">
            <div className="inv080-repair-art"><Goods code={repairItem.template_code} name={repairItem.name} rarity={displayRarity(repairItem)} artCode={repairItem.art_code}/>
             <GameMeter label="Прочность" value={repairItem.durability} max={repairItem.max_durability}/>
             <p>Прочность · {repairItem.durability} → {repairItem.max_durability}</p>
            </div>
            <h3>Материалы для починки</h3>
            <ul className="ingredients">{repairCost.map(cost=>{
              const [name,quantity]=cost.split(/\s*×\s*/);
              const code=Object.entries(materialLabels).find(([,label])=>label===name)?.[0];
              const item=resources.find(i=>code?i.template_code===code:i.name===name);
              const have=item?.quantity??0,need=Number(quantity);
              const known=Number.isFinite(need)&&Boolean(code||item);
              return <li key={cost} data-missing={known?have<need:undefined}>
               {code||item?<Goods code={code||item!.template_code} name={name}/>:<strong>{name}</strong>}
               {known&&have<need&&<ArtMark asset="craft_material_missing"/>}
               <small>{known?have+" / "+need:Number.isFinite(need)?"Нужно: "+need:cost}</small></li>;
            })}</ul>
            <Maintain item_id={repairItem.id} onSuccess={()=>setRepaired({name:repairItem.name,code:repairItem.template_code,quip:onboardingStep===5?remark(viewer,localMoment("repair"),{pool:"gear_repaired"}):undefined})}/>
            {patch&&<details className="bench-extra">
              <summary>Частичная починка</summary>
              <p>{repairItem.durability} → {patch.target} · {patch.name} ×{patch.quantity} · одна заплата до полной починки</p>
              <Maintain item_id={repairItem.id} patch={patch} disabled={patchStock<patch.quantity||bookStatus!=="ready"}/>
            </details>}
          </div>:<p>Нет вещей для починки.</p>}
        </section>}
        {!repair&&!isStep3Tutorial&&(craftingBook?
          <Practice book={craftingBook} resources={resources} bench={wbLevel} busy={busy} actionDock={actionDock} craft={ids=>void handleCraft(ids)}/>:
          <div className="bench-book-status">
            <p role="status">{bookStatus==="error"?"Не удалось загрузить книгу рецептов.":"Открываем книгу рецептов…"}</p>
            {bookStatus==="error"&&<button type="button" onClick={()=>void reloadBook(true)}>Повторить загрузку</button>}
          </div>)}
        <div className="bench-tools">
          {!repair&&!isStep3Tutorial&&craftingBook?.workshop125&&
            <Provision125 book={craftingBook} disabled={busy||bookStatus!=="ready"} lock={setBusy}/>}
          {!repair&&!isStep3Tutorial&&craftingBook&&<EquipmentCatalog160 book={craftingBook} disabled={busy||bookStatus!=="ready"} lock={setBusy}/>}
          {!isStep3Tutorial&&wbLevel<3&&<details className="bench-extra"><summary><img src="/assets/059/anvil.png" alt="" decoding="async"/>Улучшить верстак</summary><Maintain level={wbLevel}/></details>}
          {repair ? null : firstRiddle ? (
            <details className="bench-extra"><summary><img src="/assets/041/book.webp" alt="" decoding="async"/>Береста</summary>
            <div style={{ fontSize: 12.5, lineHeight: 1.4 }}>
              <strong>Береста: {firstRiddle.title}</strong>
              <p style={{ margin: "4px 0", fontStyle: "italic" }}>«{firstRiddle.folklore_text}»</p>
              {firstRiddle.is_solved && (
                <button
                  type="button"
                  className="birch-choice"
                  onClick={() => void transcribeRiddle(firstRiddle.recipe_code)}
                >
                  ✍️ Сделать копию свитка за 1 лыко
                </button>
              )}
            </div></details>
          ) : null}
        </div>
        {repair ? null : isStep3Tutorial ? (
          <div className="bench-tutorial">
            <p style={{ margin: "0 0 8px", fontSize: 13 }}>
              У тебя есть <strong>Сухой сук</strong> и <strong>Лыко</strong> — как раз то, о чём
              гласит нацарапанная на стене загадка.
            </p>
          </div>
        ) : (
          <details className="bench-extra bench-manual"><summary><img src="/assets/041/knot.webp" alt="" decoding="async"/>Ручная сборка</summary>
            <div className="wb-grid">
              {([
                ["BASE","1. Основа (обяз.)",baseItem],
                ["BINDING","2. Связка",bindingItem],
                ["WORKING","3. Рабочая часть",workingItem],
                ["CATALYST","4. Катализатор",catalystItem],
              ] as const).map(([slot,label,item])=>{
                const locked=slot==="CATALYST"&&!catalystUnlocked;
                return <GameButton type="button" tone="quiet" key={slot} className={`wb-slot ${locked?"wb-slot--locked":item?"wb-slot--filled":""}`}
                  disabled={busy||locked} onClick={()=>setPickingSlot(slot)}>
                  <span>{label}{locked?" · Ур. 2":""}</span>
                  <strong>{locked?"Нужно улучшение":item?<Goods code={item.template_code} name={item.genetics.custom_name}/>:"+ Выбрать"}</strong>
                </GameButton>;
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
                      <Goods code={item.template_code} name={item.genetics.custom_name}/> (×{item.quantity})
                    </button>
                  ))
                )}
              </div>
            )}
            {baseId && <p>{current ? <>
              <Goods code={current.code} name={current.name}/> · {job?.name} {current.need} · верстак {current.level}<br/>
              Качество {catalystItem?current.catLow:current.low}–{catalystItem?current.catHigh:current.high} · {forecast(current,!!catalystItem)}
              </> : "Пробная сборка · возможна потеря сырья"}</p>}
            <GameButton
              type="button"
              tone="primary"
              className="iron-btn"
              disabled={busy||!baseItem||!craftingBook||blocked||!!(catalystItem && catalystItem.template_code!=="bog_amber")}
              onClick={() => void handleCraft()}
            >
              Испытать сборку
            </GameButton>
          </details>
        )}
        </div>
        {!repair&&<div className="inv081-craft-dock" ref={setActionDock}>
          {isStep3Tutorial&&<GameButton type="button" tone="primary" className="iron-btn bench-submit" disabled={busy} onClick={()=>void handleCraft()}>Смастерить Суковатую дубину</GameButton>}
        </div>}
      </>}
    </GameWindow>
  );
};
