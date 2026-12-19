import { NightGate, LinkStatus } from "./ui/NightGate";
import {GameNotice} from "./ui/GameUi096";
import {readable} from "./ui/Artwork";
import {openBestiary} from "./ui/bestiary084Link";
import { CommunityModal } from "./ui/Community";
import React, { useEffect } from "react";
import { useGameStore } from "./store/useGameStore";
import { BagModal, ChestModal, ChronicleBookModal, MapModal, StoveModal } from "./ui/Modals";
import { WorkbenchModal } from "./ui/WorkbenchModal";
import { ScoutTravel081 } from "./ui/Travel081";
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
  useEffect(()=>{
    const reveal=(event:Event)=>{
      const id=(event as CustomEvent<unknown>).detail;
      openBestiary(typeof id==="string"&&/^[a-z0-9_]{1,60}$/.test(id)?id:undefined);
    };
    window.addEventListener("shron:open-bestiary-084",reveal);
    return()=>window.removeEventListener("shron:open-bestiary-084",reveal);
  },[]);
  if (isLoading || error || !snapshot) return <NightGate error={error} retry={initGame}/>;
  const scouting=snapshot.me.status==="EXPEDITION"&&snapshot.me.onboarding_step===1;
  return (
    <div className="tma-shell">
      {scouting?<ScoutTravel081/>:<MobileShell030 />}
      <LinkStatus/>
      {!scouting && activeModal === "COMMUNITY" && <CommunityModal />}
      {!scouting && activeModal === "STOVE" && <StoveModal />}
      {!scouting && activeModal === "MAP" && <MapModal />}
      {!scouting && activeModal === "WORKBENCH" && <WorkbenchModal />}
      {!scouting && activeModal === "BAG" && <BagModal />}
      {!scouting && activeModal === "CHEST" && <ChestModal />}
      {!scouting && activeModal === "CHRONICLE" && <ChronicleBookModal />}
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
      {toast && <GameNotice className="tactile-toast">{readable(toast)}</GameNotice>}
    </div>
  );
};
export default App;
