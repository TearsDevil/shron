import {ArtMark, inventoryTheme} from "./InventoryArt080";
import materialLabels from "./labels042.json";
import {VoicePoint} from "../voices072/VoicePoint";
import {Practice,forecast} from "./Practice";
import { Goods,readable,Gauge } from "./Artwork";
import {Maintain} from "./Maintain";
import React, { useEffect, useMemo, useRef, useState } from "react";
import { useGameStore } from "../store/useGameStore";
import "../styles/workbench.css";
import type { InventoryItem } from "../types/game";
export const WorkbenchModal: React.FC = () => {
  const token = useGameStore((s) => s.token);
  const snapshot = useGameStore((s) => s.snapshot);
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
  const [repaired, setRepaired]=useState<{name:string;code:string}|null>(null);
  const [busy,setBusy]=useState(false);
  const pending=useRef(false);
  const [receipt,setReceipt]=useState<{item?:InventoryItem; text:string}|null>(null);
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
    () => (snapshot?.me.inventory ?? []).filter((i) => i.category === "RESOURCE" && i.quantity > 0),
    [snapshot]
  );
  if (!snapshot) return null;
  const cellar = snapshot.rooms.find((r) => r.room_code === "cellar_1");
  const wbLevel = cellar?.stations?.workbench ?? 1;
  const catalystUnlocked = wbLevel >= 2;
  const isStep3Tutorial = snapshot.me.onboarding_step === 3;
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
        setReceipt({item:result.item,text:"Готово · в рюкзаке"});
        setBaseId(null);setBindingId(null);setWorkingId(null);setCatalystId(null);
      }else if(result){
        setReceipt({text:result.message||"Сборка не удалась"});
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
  const damaged=snapshot.me.inventory.filter(i=>i.durability<i.max_durability && craftingBook?.catalog.some(r=>r.code===i.template_code&&r.cost?.length));
  const repairItem=damaged.find(i=>i.id===repairId)??damaged[0];
  const repairCost=craftingBook?.catalog.find(r=>r.code===repairItem?.template_code)?.cost??[];
  const firstRiddle = craftingBook?.riddles?.[0];
  return (
    <div className="modal-backdrop" onClick={() => !busy&&setActiveModal("NONE")}>
      <div
        className="oak-modal workbench-modal treasures074 inv080" data-inventory-art={inventoryTheme} role="dialog" aria-modal="true" aria-labelledby="workbench-title"
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" aria-label="Закрыть" className="wax-close" disabled={busy} onClick={() => setActiveModal("NONE")}>
          ✕
        </button>
        <div className="inv081-bench-scroll">
        <header className="bench-header">
          <img src="/assets/056/workbench.png" alt=""/>
          <div><small>Сырая клеть</small><h2 id="workbench-title">Верстак <span>Ур. {wbLevel}</span></h2>
            {token && <VoicePoint token={token} ids={["first_workbench"]} />}</div>
        </header>
        {!isStep3Tutorial&&<div className="stations bench-modes">
          <button type="button" disabled={busy} aria-pressed={!repair} onClick={()=>showRepair(false)}>
            <img src="/assets/041/book.webp" alt=""/>Рецепты
          </button>
          <button type="button" disabled={busy} aria-pressed={repair} onClick={()=>showRepair(true)}>
            <img src="/assets/059/anvil.png" alt=""/>Починка · {damaged.length}
          </button>
        </div>}
        {receipt&&!repair&&<div className="bench-receipt" ref={receiptRef}>
          <div role="status"><strong>{receipt.text}</strong>
            {receipt.item&&<Goods code={receipt.item.template_code} name={receipt.item.name} rarity={receipt.item.rarity}/>}</div>
          {receipt.item&&<button type="button" onClick={()=>setActiveModal("BAG")}>Открыть рюкзак</button>}
        </div>}
        {repair&&<section className="inv080-repair" aria-label="Ремонт снаряжения">
          {repaired&&<div role="status" className="inv080-repair-success"><Goods code={repaired.code} name={repaired.name}/> · Прочность восстановлена</div>}
          {!!damaged.length&&<div className="inv080-repair-pick" aria-label="Повреждённые предметы">{damaged.map(i=><button type="button" className="pack-tile" key={i.id} aria-label={i.name} aria-pressed={repairItem?.id===i.id} onClick={()=>{chooseRepair(i.id);setRepaired(null);}}><Goods code={i.template_code} name={i.name}/></button>)}</div>}
          {repairItem?<div className="inv080-repair-body">
            <div className="inv080-repair-art"><Goods code={repairItem.template_code} name={repairItem.name}/>
             <Gauge type="wear" value={repairItem.durability} max={repairItem.max_durability}/>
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
            <Maintain item_id={repairItem.id} onSuccess={()=>setRepaired({name:repairItem.name,code:repairItem.template_code})}/>
          </div>:<p>Нет вещей для починки.</p>}
        </section>}
        {!repair&&!isStep3Tutorial&&(craftingBook?
          <Practice book={craftingBook} resources={resources} bench={wbLevel} busy={busy} actionDock={actionDock} craft={ids=>void handleCraft(ids)}/>:
          <div className="bench-book-status">
            <p role="status">{bookStatus==="error"?"Не удалось загрузить книгу рецептов.":"Открываем книгу рецептов…"}</p>
            {bookStatus==="error"&&<button type="button" onClick={()=>void reloadBook(true)}>Повторить загрузку</button>}
          </div>)}
        <div className="bench-tools">
          {!isStep3Tutorial&&wbLevel<3&&<details className="bench-extra"><summary>Улучшить верстак</summary><Maintain level={wbLevel}/></details>}
          {repair ? null : firstRiddle ? (
            <details className="bench-extra"><summary>Береста</summary>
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
          <details className="bench-extra bench-manual"><summary>Ручная сборка</summary>
            <div className="wb-grid">
              <div
                className={`wb-slot ${baseItem ? "wb-slot--filled" : ""}`}
                onClick={() => setPickingSlot("BASE")}
              >
                <span style={{ fontSize: 11, opacity: 0.8 }}>1. Основа (обяз.)</span>
                <strong style={{ fontSize: 13 }}>
                  {baseItem ? <Goods code={baseItem.template_code} name={baseItem.genetics.custom_name}/> : "+ Выбрать"}
                </strong>
              </div>
              <div
                className={`wb-slot ${bindingItem ? "wb-slot--filled" : ""}`}
                onClick={() => setPickingSlot("BINDING")}
              >
                <span style={{ fontSize: 11, opacity: 0.8 }}>2. Связка</span>
                <strong style={{ fontSize: 13 }}>
                  {bindingItem
                    ? <Goods code={bindingItem.template_code} name={bindingItem.genetics.custom_name}/>
                    : "+ Выбрать"}
                </strong>
              </div>
              <div
                className={`wb-slot ${workingItem ? "wb-slot--filled" : ""}`}
                onClick={() => setPickingSlot("WORKING")}
              >
                <span style={{ fontSize: 11, opacity: 0.8 }}>3. Рабочая часть</span>
                <strong style={{ fontSize: 13 }}>
                  {workingItem
                    ? <Goods code={workingItem.template_code} name={workingItem.genetics.custom_name}/>
                    : "+ Выбрать"}
                </strong>
              </div>
              <div
                className={`wb-slot ${!catalystUnlocked ? "wb-slot--locked" : catalystItem ? "wb-slot--filled" : ""}`}
                onClick={() => catalystUnlocked && setPickingSlot("CATALYST")}
              >
                <span style={{ fontSize: 11, opacity: 0.8 }}>
                  4. Катализатор {catalystUnlocked ? "" : "🔒 Ур. 2"}
                </span>
                <strong style={{ fontSize: 13 }}>
                  {!catalystUnlocked
                    ? "Нужен апгрейд"
                    : catalystItem
                      ? <Goods code={catalystItem.template_code} name={catalystItem.genetics.custom_name}/>
                      : "+ Выбрать"}
                </strong>
              </div>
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
            <button
              type="button"
              className="iron-btn"
              disabled={busy||!baseItem||!craftingBook||blocked||!!(catalystItem && catalystItem.template_code!=="bog_amber")}
              onClick={() => void handleCraft()}
            >
              Испытать сборку
            </button>
          </details>
        )}
        </div>
        {!repair&&<div className="inv081-craft-dock" ref={setActionDock}>
          {isStep3Tutorial&&<button type="button" className="iron-btn bench-submit" disabled={busy} onClick={()=>void handleCraft()}>Смастерить Суковатую дубину</button>}
        </div>}
      </div>
    </div>
  );
};
