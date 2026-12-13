import { Goods,readable } from "./Artwork";
import {Maintain} from "./Maintain";
import React, { useMemo, useState } from "react";
import { useGameStore } from "../store/useGameStore";
import type { InventoryItem } from "../types/game";
export const WorkbenchModal: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const craftingBook = useGameStore((s) => s.craftingBook);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const firstCraft = useGameStore((s) => s.firstCraft);
  const craftItem = useGameStore((s) => s.craftItem);
  const transcribeRiddle = useGameStore((s) => s.transcribeRiddle);
  const [baseId, setBaseId] = useState<string | null>(null);
  const [bindingId, setBindingId] = useState<string | null>(null);
  const [workingId, setWorkingId] = useState<string | null>(null);
  const [catalystId, setCatalystId] = useState<string | null>(null);
  const [pickingSlot, setPickingSlot] = useState<"BASE" | "BINDING" | "WORKING" | "CATALYST" | null>(
    null
  );
  const resources = useMemo(
    () => (snapshot?.me.inventory ?? []).filter((i) => i.category === "RESOURCE"),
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
  const handleCraft = async () => {
    if (isStep3Tutorial) {
      await firstCraft();
      return;
    }
    if (!baseId) return;
    await craftItem({
      base_item_id: baseId,
      binding_item_id: bindingId,
      working_part_item_id: workingId,
      catalyst_item_id: catalystUnlocked ? catalystId : null,
    });
    setBaseId(null);
    setBindingId(null);
    setWorkingId(null);
    setCatalystId(null);
  };
  const firstRiddle = craftingBook?.riddles?.[0];
  return (
    <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
      <div
        className="oak-modal"
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" aria-label="Закрыть" className="wax-close" onClick={() => setActiveModal("NONE")}>
          ✕
        </button>
        <div className="birch-card" style={{ marginBottom: 10 }}>
          <h2 className="modal-title glyph bench">Верстак (Ур. {wbLevel})</h2>
          {wbLevel<3 && <Maintain level={wbLevel}/>}
          <details><summary>Рецепты и материалы</summary>{craftingBook?.catalog.map(r=><p key={r.name}><Goods code={r.name}/> · ур. {r.level}<br/>{readable(r.parts.join(" + "))}</p>)}</details>
          {firstRiddle ? (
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
            </div>
          ) : (
            <p style={{ margin: 0, fontSize: 12.5 }}>
              Соедини Основу, Связку и Рабочую часть. Уровень верстака и редкие материалы повышают
              качество <strong>Q</strong>.
            </p>
          )}
        </div>
        {isStep3Tutorial ? (
          <div className="birch-card">
            <p style={{ margin: "0 0 8px", fontSize: 13 }}>
              У тебя есть <strong>Сухой сук</strong> и <strong>Лыко</strong> — как раз то, о чём
              гласит нацарапанная на стене загадка.
            </p>
            <button type="button" className="iron-btn" onClick={() => void handleCraft()}>
              🔨 Смастерить Суковатую дубину
            </button>
          </div>
        ) : (
          <>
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
              <div className="birch-card" style={{ marginBottom: 8 }}>
                <div style={{ fontSize: 12, fontWeight: 700, marginBottom: 4 }}>
                  Выбери материал из сумки:
                </div>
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
            <button
              type="button"
              className="iron-btn"
              disabled={!baseId}
              onClick={() => void handleCraft()}
            >
              🔨 Смастерить предмет
            </button>
          </>
        )}
      </div>
    </div>
  );
};
