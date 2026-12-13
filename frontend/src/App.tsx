import {readable} from "./ui/Artwork";
import { CommunityModal } from "./ui/Community";
import React, { useEffect } from "react";
import { useGameStore } from "./store/useGameStore";
import { BagModal, ChestModal, ChronicleBookModal, MapModal, StoveModal } from "./ui/Modals";
import { WorkbenchModal } from "./ui/WorkbenchModal";
import { MobileShell030 } from "./ui/MobileShell030";
export const App: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const isLoading = useGameStore((s) => s.isLoading);
  const error = useGameStore((s) => s.error);
  const activeModal = useGameStore((s) => s.activeModal);
  const toast = useGameStore((s) => s.toast);
  const chroniclePopup = useGameStore((s) => s.chroniclePopup);
  const initGame = useGameStore((s) => s.initGame);
  const disposeGame = useGameStore((s) => s.disposeGame);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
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
  return (
    <div className="tma-shell">
      <MobileShell030 />
      {activeModal === "COMMUNITY" && <CommunityModal />}
      {activeModal === "STOVE" && <StoveModal />}
      {activeModal === "MAP" && <MapModal />}
      {activeModal === "WORKBENCH" && <WorkbenchModal />}
      {activeModal === "BAG" && <BagModal />}
      {activeModal === "CHEST" && <ChestModal />}
      {activeModal === "CHRONICLE" && <ChronicleBookModal />}
      {chroniclePopup && (
        <div className="modal-backdrop" onClick={closeChroniclePopup}>
          <div className="oak-modal" onClick={(e) => e.stopPropagation()}>
            <button type="button" aria-label="Закрыть" className="wax-close" onClick={closeChroniclePopup}>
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
      {toast && <div className="tactile-toast" role="status">{readable(toast)}</div>}
    </div>
  );
};
export default App;
