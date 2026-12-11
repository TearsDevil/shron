import React, { useEffect, useMemo, useState } from "react";
import { IzbaStage } from "./game/IzbaStage";
import type { HotspotId, HutPhase, InventoryItem, ResidentSummary, TraitKey } from "./types/game";

const TRAIT_LABELS: Record<TraitKey, string> = {
  DARING: "Лихой",
  FOLKSY: "Свой в доску",
  CAUTIOUS: "Осторожный",
  SEER: "Ведун",
};

export const App: React.FC = () => {
  const [phase, setPhase] = useState<HutPhase>("DAY");
  const [hasChill, setHasChill] = useState(true);
  const [hatchUnlocked, setHatchUnlocked] = useState(false);
  const [hasKey, setHasKey] = useState(false);
  const [hasCudgel, setHasCudgel] = useState(false);
  const [doorReinforced, setDoorReinforced] = useState(false);

  const [hp] = useState(100);
  const [stamina, setStamina] = useState(100);
  const [traits, setTraits] = useState<Record<TraitKey, number>>({
    DARING: 0,
    FOLKSY: 0,
    CAUTIOUS: 0,
    SEER: 0,
  });

  const [inventory, setInventory] = useState<InventoryItem[]>([
    { id: "init_branch", template_code: "dry_branch", name: "Сухой сук", category: "RESOURCE", quantity: 1 },
  ]);

  const [activeModal, setActiveModal] = useState<"NONE" | "STOVE" | "WORKBENCH" | "BAG" | "CHRONICLE">("NONE");
  const [banner, setBanner] = useState(
    "Холод пробирает до костей. Нажми на «Печь», чтобы развести огонь и снять «Озноб»."
  );
  const [logEntries, setLogEntries] = useState<string[]>([
    "Очнулся в холодной избе старосты, пока за дверью скребётся Мор.",
  ]);

  useEffect(() => {
    const tg = (window as unknown as { Telegram?: { WebApp?: { ready?: () => void; expand?: () => void } } }).Telegram?.WebApp;
    tg?.ready?.();
    tg?.expand?.();
  }, []);

  const activeHint: HotspotId | null = useMemo(() => {
    if (hasChill) return "stove";
    if (!hasKey && !hatchUnlocked) return "door";
    if (hasKey && !hatchUnlocked) return "hatch";
    if (hatchUnlocked && !hasCudgel) return "workbench";
    if (hasCudgel && !doorReinforced) return "chest";
    return null;
  }, [hasChill, hasKey, hatchUnlocked, hasCudgel, doorReinforced]);

  const leadingTrait = useMemo(() => {
    const sorted = (Object.entries(traits) as [TraitKey, number][]).sort((a, b) => b[1] - a[1]);
    return sorted[0][1] > 0 ? TRAIT_LABELS[sorted[0][0]] : "Неокрепший";
  }, [traits]);

  const addItem = (code: string, name: string, category: string, qty = 1, quality?: number, rarity?: string) => {
    setInventory((prev) => {
      const idx = prev.findIndex((x) => x.template_code === code && category === "RESOURCE");
      if (idx >= 0) {
        const copy = [...prev];
        copy[idx] = { ...copy[idx], quantity: copy[idx].quantity + qty };
        return copy;
      }
      return [...prev, { id: `${code}_${Date.now()}_${Math.random()}`, template_code: code, name, category, quantity: qty, quality_score: quality, rarity }];
    });
  };

  const handleSelectHotspot = (id: HotspotId) => {
    if (id === "stove") {
      if (hasChill) {
        setActiveModal("STOVE");
      } else {
        setStamina((s) => Math.min(100, s + 10));
        setBanner("В печи ровно тлеют угли. Выносливость пополнена (+10).");
      }
      return;
    }
    if (id === "door") {
      if (hasChill) {
        setBanner("Сначала согрейся у печи — без огня в лесу долго не протянешь.");
        return;
      }
      if (!hasKey) {
        setHasKey(true);
        setStamina((s) => Math.max(10, s - 15));
        addItem("starosta_key", "Ржавый ключ старосты", "QUEST", 1);
        addItem("dry_branch", "Сухой сук", "RESOURCE", 1);
        addItem("bast", "Пучок лыка", "RESOURCE", 1);
        addItem("rusty_nails", "Ржавые гвозди", "RESOURCE", 1);
        setBanner("На Заросшей Опушке найден Ржавый ключ старосты и сырьё! Нажми на «Люк».");
        setLogEntries((p) => [...p, "Сходил на Заросшую Опушку и добыл ключ старосты."]);
      } else {
        setBanner("Тропа на Опушку уже разведана. Открывай люк в Сырую клеть.");
      }
      return;
    }
    if (id === "hatch") {
      if (!hasKey && !hatchUnlocked) {
        setBanner("Люк заперт. Нужен Ржавый ключ старосты.");
        return;
      }
      setHatchUnlocked(true);
      setBanner("Люк отперт! Нажми на «Верстак» в Сырой клети.");
      setLogEntries((p) => [...p, "Отпер люк и спустился в Сырую клеть."]);
      return;
    }
    if (id === "workbench") {
      if (!hatchUnlocked) {
        setBanner("Сначала открой люк в Сырую клеть.");
        return;
      }
      setActiveModal("WORKBENCH");
      return;
    }
    if (id === "chest") {
      if (hasCudgel && !doorReinforced) {
        setDoorReinforced(true);
        addItem("bog_amber", "Болотный янтарь", "RESOURCE", 1);
        setBanner("Дубовая дверь укреплена! Получен Болотный янтарь.");
        setLogEntries((p) => [...p, "Внёс припасы в общий ларь и укрепил дверь избы."]);
      } else {
        setBanner("Общий ларь избы: хранит припасы на расчистку Мясницкого погреба.");
      }
      return;
    }
    if (id === "tunnel") {
      setBanner("Тайный Подкоп: ночной лаз для диверсий в фазу Ночи.");
    }
  };

  const handleStoveChoice = (trait: TraitKey, bioText: string) => {
    setHasChill(false);
    setStamina((s) => Math.min(100, s + 20));
    setTraits((prev) => ({ ...prev, [trait]: prev[trait] + 1 }));
    setLogEntries((p) => [...p, bioText]);
    setBanner("«Озноб» снят! Теперь нажми на «Дверь», чтобы сходить в разведку на Опушку.");
    setActiveModal("NONE");
  };

  const handleCraftCudgel = () => {
    const branch = inventory.find((i) => i.template_code === "dry_branch" && i.quantity >= 1);
    const bast = inventory.find((i) => i.template_code === "bast" && i.quantity >= 1);
    if (!branch || !bast) {
      setBanner("Нужны Сухой сук (1) и Пучок лыка (1) для сборки Суковатой дубины.");
      return;
    }
    setInventory((prev) =>
      prev
        .map((it) => {
          if (it.id === branch.id || it.id === bast.id) {
            return { ...it, quantity: it.quantity - 1 };
          }
          return it;
        })
        .filter((it) => it.quantity > 0)
    );
    setHasCudgel(true);
    addItem("knotted_cudgel", "Суковатая дубина", "WEAPON", 1, 68, "FINE");
    setLogEntries((p) => [...p, "Собрал на верстаке Суковатую дубину."]);
    setBanner("Собрана Суковатая дубина! Теперь нажми на «Ларь», чтобы укрепить избу.");
    setActiveModal("NONE");
  };

  const residents: ResidentSummary[] = [
    { id: "me", name: "Выживший", avatar_variant: 1, room_location: "izba", pos_x: 0.42, pos_y: 0.34, has_chill: hasChill },
    { id: "ignat", name: "Дед Игнат", avatar_variant: 4, room_location: "izba", pos_x: 0.31, pos_y: 0.32, has_chill: false },
  ];

  return (
    <div className="app-shell">
      <div className="phone-viewport">
        <header className="top-hud">
          <div className="hud-bars">
            <div className="stat-pill">❤ {hp}/100</div>
            <div className="stat-pill">⚡ {stamina}/100</div>
            <div className={`stat-pill ${hasChill ? "chill" : "warm"}`}>
              {hasChill ? "❄ Озноб" : `✦ ${leadingTrait}`}
            </div>
          </div>
          <div className="hud-phase-row">
            <span className="msk-clock">Цикл МСК (смена в 00:00)</span>
            <button className="phase-toggle-btn" onClick={() => setPhase((p) => (p === "DAY" ? "NIGHT" : "DAY"))}>
              {phase === "DAY" ? "☀ День → Ночь" : "☾ Ночь → День"}
            </button>
          </div>
        </header>

        <IzbaStage
          phase={phase}
          hasChill={hasChill}
          hatchUnlocked={hatchUnlocked}
          residents={residents}
          activeHintHotspot={activeHint}
          onSelectHotspot={handleSelectHotspot}
        />

        <div className="story-ticker">{banner}</div>

        <nav className="bottom-dock">
          <button className="dock-btn" onClick={() => setActiveModal("BAG")}>
            <span>🎒</span>
            <span>Сумка ({inventory.reduce((a, b) => a + b.quantity, 0)})</span>
          </button>
          <button className="dock-btn" onClick={() => setActiveModal("CHRONICLE")}>
            <span>📜</span>
            <span>Береста</span>
          </button>
          <button className="dock-btn" onClick={() => handleSelectHotspot("door")}>
            <span>🧭</span>
            <span>Вылазка</span>
          </button>
        </nav>

        {activeModal === "STOVE" && (
          <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
            <div className="tactile-panel" onClick={(e) => e.stopPropagation()}>
              <button className="wax-close-btn" onClick={() => setActiveModal("NONE")}>✕</button>
              <h2 className="panel-title">Русская печь</h2>
              <p className="muted-small">Угли в печи занялись. Как встретишь лихолетье?</p>
              <button className="choice-btn" onClick={() => handleStoveChoice("DARING", "Растопил печь и вызвался биться с Мором в открытую.")}>
                Схватить рогатину и идти в чащу навстречу Мору.
              </button>
              <button className="choice-btn" onClick={() => handleStoveChoice("FOLKSY", "Согрел избу и поладил с выжившими у общего огня.")}>
                Подкинуть полешек, поделиться теплом и сберечь припасы.
              </button>
              <button className="choice-btn" onClick={() => handleStoveChoice("CAUTIOUS", "Разжёг очаг и первым делом проверил крепость избы.")}>
                Сначала осмотреть засовы и не лезть на рожон.
              </button>
              <button className="choice-btn" onClick={() => handleStoveChoice("SEER", "Растопил печь и приметил знаки в колыхании пламени.")}>
                Присмотреться к дыму и шепоту углей.
              </button>
            </div>
          </div>
        )}

        {activeModal === "WORKBENCH" && (
          <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
            <div className="tactile-panel" onClick={(e) => e.stopPropagation()}>
              <button className="wax-close-btn" onClick={() => setActiveModal("NONE")}>✕</button>
              <h2 className="panel-title">Верстак в Сырой клети</h2>
              <p className="muted-small">
                Береста №1: «Срежь сухой сук с орешника, обмотай корой молодой липы — выйдет первый упрямый аргумент».
              </p>
              <button className="iron-action-btn" onClick={handleCraftCudgel}>
                Смастерить: Суковатая дубина (Сухой сук + Лыко)
              </button>
            </div>
          </div>
        )}

        {activeModal === "BAG" && (
          <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
            <div className="tactile-panel" onClick={(e) => e.stopPropagation()}>
              <button className="wax-close-btn" onClick={() => setActiveModal("NONE")}>✕</button>
              <h2 className="panel-title">Сумка выжившего</h2>
              <div className="bag-list">
                {inventory.map((it) => (
                  <div key={it.id} className="bag-row">
                    <strong>{it.name} ×{it.quantity}</strong>
                    {it.rarity && <div className="muted-small">Редкость: {it.rarity} (Q={it.quality_score})</div>}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeModal === "CHRONICLE" && (
          <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
            <div className="tactile-panel" onClick={(e) => e.stopPropagation()}>
              <button className="wax-close-btn" onClick={() => setActiveModal("NONE")}>✕</button>
              <h2 className="panel-title">Характер и записи</h2>
              <div className="traits-grid">
                {(Object.keys(TRAIT_LABELS) as TraitKey[]).map((k) => (
                  <div key={k} className="trait-box">
                    <span>{TRAIT_LABELS[k]}</span>
                    <strong>{traits[k]}</strong>
                  </div>
                ))}
              </div>
              <ul className="bio-list">
                {logEntries.map((line, i) => (
                  <li key={i}>{line}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
