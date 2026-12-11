import React from "react";
import { useGameStore } from "../store/useGameStore";
const tutorial = [
  { label: "Растопить печь", modal: "STOVE" },
  { label: "Разведка опушки", modal: "MAP" },
  { label: "Отпереть люк", modal: null },
  { label: "Смастерить дубину", modal: "WORKBENCH" },
  { label: "Внести припасы", modal: "CHEST" },
] as const;
export const HudOverlay: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const unlockHatch = useGameStore((s) => s.unlockHatch);
  if (!snapshot) return null;
  const { hut, me } = snapshot;
  const hpPct = Math.max(0, Math.min(100, Math.round((me.hp / Math.max(1, me.max_hp)) * 100)));
  const staPct = Math.max(
    0,
    Math.min(100, Math.round((me.stamina / Math.max(1, me.max_stamina)) * 100))
  );
  const step = tutorial[me.onboarding_step];
  return (
    <>
      <div className="hud-top">
        <div className="hud-top-row">
          <div className="phase-badge">
            🏠 {hut.name} • {snapshot.residents.length}/{hut.max_players}
          </div>
          <button type="button" className="phase-badge" onClick={() => setActiveModal("MAP")}>
            {hut.phase === "DAY" ? "☀️ День МСК" : "🌙 Ночь МСК"}
          </button>
        </div>
        <div className="stat-bars">
          <div className="stat-pill">
            <div className="stat-fill" style={{ width: `${hpPct}%`, background: "#b33026" }} />
            ❤️ Здоровье: {me.hp}/{me.max_hp}
          </div>
          <div className="stat-pill">
            <div className="stat-fill" style={{ width: `${staPct}%`, background: "#d49a3a" }} />
            ⚡ Силы: {me.stamina}/{me.max_stamina}
          </div>
        </div>
        {step && (
          <button type="button" className="quest-strip" onClick={() => {
            if (step.modal) setActiveModal(step.modal);
            else void unlockHatch();
          }}>{me.onboarding_step + 1}/5 · {step.label}</button>
        )}
      </div>
      <div className="hud-bottom">
        <button type="button" className="hud-btn" onClick={() => setActiveModal("BAG")}>
          <span>🎒</span>
          <span>Сумка</span>
        </button>
        <button type="button" className="hud-btn" onClick={() => setActiveModal("WORKBENCH")}>
          <span>🔨</span>
          <span>Верстак</span>
        </button>
        <button type="button" className="hud-btn" onClick={() => setActiveModal("CHRONICLE")}>
          <span>📜</span>
          <span>Береста</span>
        </button>
      </div>
    </>
  );
};
