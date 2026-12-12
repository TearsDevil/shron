import React, { useEffect } from "react";
import { ShelterCanvas } from "./game/ShelterCanvas";
import { useGameStore } from "./store/useGameStore";
import { HudOverlay } from "./ui/HudOverlay";
import { BagModal, ChestModal, ChronicleBookModal, MapModal, StoveModal } from "./ui/Modals";
import { WorkbenchModal } from "./ui/WorkbenchModal";
import { MobileShell030 } from "./ui/MobileShell030";
export const App: React.FC = () => {
  const [story, showStory] = React.useState(false);
  const snapshot = useGameStore((s) => s.snapshot);
  const isLoading = useGameStore((s) => s.isLoading);
  const error = useGameStore((s) => s.error);
  const activeModal = useGameStore((s) => s.activeModal);
  const toast = useGameStore((s) => s.toast);
  const chroniclePopup = useGameStore((s) => s.chroniclePopup);
  const initGame = useGameStore((s) => s.initGame);
  const disposeGame = useGameStore((s) => s.disposeGame);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const unlockHatch = useGameStore((s) => s.unlockHatch);
  const moveLocalCharacter = useGameStore((s) => s.moveLocalCharacter);
  const closeChroniclePopup = useGameStore((s) => s.closeChroniclePopup);
  useEffect(() => {
    void initGame();
    return () => disposeGame();
  }, [initGame, disposeGame]);
  if (isLoading) {
    return (
      <div className="tma-shell" style={{ display: "grid", placeItems: "center", padding: 20 }}>
        <div className="birch-card">Зажигаем лучину в избе...</div>
      </div>
    );
  }
  if (error || !snapshot) {
    return (
      <div className="tma-shell" style={{ display: "grid", placeItems: "center", padding: 20 }}>
        <div className="birch-card">
          <h2 className="modal-title">Не удалось открыть избу</h2>
          <p style={{ fontSize: 13 }}>{error || "Нет связи с сервером"}</p>
          <button type="button" className="iron-btn" onClick={() => void initGame()}>
            Попробовать снова
          </button>
        </div>
      </div>
    );
  }
  if (story || snapshot.me.onboarding_step === 0) return <MobileShell030 optional={snapshot.me.onboarding_step > 0} leave={() => showStory(false)} />;
  return (
    <div className={`tma-shell tma-shell--${snapshot.hut.phase.toLowerCase()}`}>
      <ShelterCanvas
        phase={snapshot.hut.phase}
        hasChill={snapshot.me.has_chill}
        onboardingStep={snapshot.me.onboarding_step}
        rooms={snapshot.rooms}
        meId={snapshot.me.id}
        residents={snapshot.residents}
        onOpenModal={setActiveModal}
        onUnlockHatch={() => void unlockHatch()}
        onMoveCharacter={moveLocalCharacter}
      />
      <HudOverlay />
      <button className="open-story" onClick={() => showStory(true)}>Последний очаг</button>
      {activeModal === "STOVE" && <StoveModal />}
      {activeModal === "MAP" && <MapModal />}
      {activeModal === "WORKBENCH" && <WorkbenchModal />}
      {activeModal === "BAG" && <BagModal />}
      {activeModal === "CHEST" && <ChestModal />}
      {activeModal === "CHRONICLE" && <ChronicleBookModal />}
      {chroniclePopup && (
        <div className="modal-backdrop" onClick={closeChroniclePopup}>
          <div className="oak-modal" onClick={(e) => e.stopPropagation()}>
            <button type="button" className="wax-close" onClick={closeChroniclePopup}>
              ✕
            </button>
            <div className="birch-card">
              <h2 className="modal-title">{chroniclePopup.title}</h2>
              <p style={{ fontSize: 13, lineHeight: 1.45 }}>{chroniclePopup.body}</p>
              {chroniclePopup.lootSummary && chroniclePopup.lootSummary.length > 0 && (
                <div style={{ fontSize: 12.5, fontWeight: 700, marginTop: 6 }}>
                  Добыча: {chroniclePopup.lootSummary.join(", ")}
                </div>
              )}
              <button type="button" className="iron-btn" onClick={closeChroniclePopup}>
                Записать на бересту
              </button>
            </div>
          </div>
        </div>
      )}
      {toast && <div className="tactile-toast">{toast}</div>}
    </div>
  );
};
export default App;
