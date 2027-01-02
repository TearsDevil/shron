import {startVersionMonitor702,VERSION_NOTICE702} from "./lifecycle/versionHealth702";
import "./ui/visual677.css";
import {Wisdom266Host} from "./ui/Wisdom266";
import {DuoHost157} from "./coop157/DuoHost157";
import {CoopHost156} from "./coop156/CoopHost";
import {ProgressNotices230} from "./fate201/Progress230";
import { NightGate, LinkStatus } from "./ui/NightGate";
import {GameNotice} from "./ui/GameUi096";
import {readable} from "./ui/Artwork";
import {openBestiary} from "./ui/bestiary084Link";
import React, { lazy, Suspense, useEffect,useRef } from "react";
import { useGameStore } from "./store/useGameStore";
import { ScoutTravel081 } from "./ui/Travel081";
import { MobileShell030 } from "./ui/MobileShell030";
const modals=()=>import("./ui/Modals");
import {loadBag148} from "./ui/loadBag148";
const Tale201=lazy(()=>import("./fate201/Tale201"));
const Character201=lazy(()=>import("./fate201/Character201"));
const BagModal=lazy(()=>loadBag148().then(m=>({default:m.BagModal})));
const ChestModal=lazy(()=>modals().then(m=>({default:m.ChestModal})));
const ChronicleBookModal=lazy(()=>import("./ui/Chronicle").then(m=>({default:m.ChronicleBookModal})));
const ChronicleBook158=lazy(()=>import("./chronicle158/ChronicleBook158"));
const MapModal=lazy(()=>modals().then(m=>({default:m.MapModal})));
const StoveModal=lazy(()=>modals().then(m=>({default:m.StoveModal})));
const CommunityModal=lazy(()=>import("./ui/Community").then(m=>({default:m.CommunityModal})));
const StorageHost630=lazy(()=>import("./ui/StorageHost630"));
const WorkbenchModal=lazy(()=>import("./ui/WorkbenchModal").then(m=>({default:m.WorkbenchModal})));
// A deferred chunk may be unavailable on a weak connection or after a deploy.
// Keep the live cabin mounted and use the existing notification on failure.
class ModalAssetBoundary extends React.Component<{children:React.ReactNode},{failed:boolean}> {
  state={failed:false};
  static getDerivedStateFromError(){return {failed:true};}
  componentDidCatch(){
    const game=useGameStore.getState();
    game.setActiveModal("NONE");
    game.showToast("Окно не загрузилось. Проверьте связь и заново откройте игру.");
  }
  render(){return this.state.failed?null:this.props.children;}
}
export const App: React.FC = () => {
  const wisdom266Enabled=useGameStore(s=>!!s.snapshot?.wisdom266Enabled);
  const fate201Enabled=useGameStore(s=>s.snapshot?.me.fate201_enabled===true);
  const fate201Saved=useGameStore(s=>s.snapshot?.me.fate201_tale_saved===true);
  const fate201Active=useGameStore(s=>s.snapshot?.me.fate201_tale_active===true);
  const linkedCustody=useGameStore(s=>s.snapshot?.me.fate201_custody286===true);
  const resumedCustody=useRef<string>();
  const fate201Viewer=useGameStore(s=>s.snapshot?.me.id);
  const resumed201=useRef<string>();
  const [quietBuffy245,setQuietBuffy245]=React.useState(false);
  const hasSnapshot = useGameStore((s) => !!s.snapshot);
  const sleeping251=useGameStore(s=>s.snapshot?.me.sleeping251===true&&!s.snapshot.me.sparks153?.spirit);
  const scouting = useGameStore((s) => s.snapshot?.me.status==="EXPEDITION"&&s.snapshot.me.onboarding_step===1);
  const isLoading = useGameStore((s) => s.isLoading);
  const error = useGameStore((s) => s.error);
  const activeModal = useGameStore((s) => s.activeModal);
  const toast = useGameStore((s) => s.toast);
  const chroniclePopup = useGameStore((s) => s.chroniclePopup);
  const initGame = useGameStore((s) => s.initGame);
  const disposeGame = useGameStore((s) => s.disposeGame);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const closeChroniclePopup = useGameStore((s) => s.closeChroniclePopup);
  useEffect(()=>startVersionMonitor702(),[]);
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
  useEffect(()=>{
    if(fate201Viewer&&fate201Enabled&&fate201Active&&!scouting&&resumed201.current!==fate201Viewer){
      resumed201.current=fate201Viewer;
      if(activeModal==="NONE")setActiveModal("TALE201");
    }
  },[fate201Viewer,fate201Enabled,fate201Active,scouting,activeModal,setActiveModal]);
  useEffect(()=>{
    // A linked capture can follow a previous ordinary tale on the same hero.
    // Reconnect must reopen the actual custody run once, not the cabin.
    if(!linkedCustody){resumedCustody.current=undefined;return;}
    if(fate201Viewer&&!scouting&&resumedCustody.current!==fate201Viewer){
      resumedCustody.current=fate201Viewer;
      resumed201.current=fate201Viewer;
      setActiveModal("TALE201");
    }
  },[linkedCustody,fate201Viewer,scouting,setActiveModal]);
  if (isLoading || error || !hasSnapshot) return <NightGate error={error} retry={initGame}/>;
  return (
    <div className="tma-shell" data-visual677="true" data-ui218-art={import.meta.env.VITE_SHRON217_PRIVATE_ART==="1"||undefined}>
      {scouting?<ScoutTravel081/>:<MobileShell030 onQuietBuffy245={setQuietBuffy245}/>}
      <LinkStatus/>
      {!sleeping251&&<ModalAssetBoundary><CoopHost156 /><DuoHost157 /></ModalAssetBoundary>}
      <ModalAssetBoundary key={activeModal}><Suspense fallback={null}>
      {!scouting && activeModal === "COMMUNITY" && <CommunityModal />}
      {!scouting && activeModal === "STOVE" && <StoveModal />}
      {!scouting && activeModal === "MAP" && <MapModal />}
      {!scouting && activeModal === "WORKBENCH" && <WorkbenchModal />}
      {!scouting&&activeModal==="PERSONAL_STORAGE612"&&<StorageHost630/>}
      {!scouting && activeModal === "BAG" && <BagModal />}
      {!scouting && fate201Enabled && activeModal === "CHARACTER201" && <Character201 />}
      {!scouting && (fate201Enabled||fate201Saved) && activeModal === "TALE201" && <Tale201 />}
      {!scouting && activeModal === "CHEST" && <ChestModal />}
      {!scouting && activeModal === "CHRONICLE" && <ChronicleBookModal />}
      {!scouting && activeModal === "COMMUNITY_CHRONICLE" && <ChronicleBook158 key={activeModal}/>}
      </Suspense></ModalAssetBoundary>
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
      {wisdom266Enabled&&!scouting&&<Wisdom266Host key={fate201Viewer} paused={quietBuffy245||sleeping251}/>}
      {!scouting&&<ProgressNotices230 paused={quietBuffy245||sleeping251}/>}
      {toast && <GameNotice className={"tactile-toast"+(toast===VERSION_NOTICE702?" version702-toast":"")}>{readable(toast)}</GameNotice>}
    </div>
  );
};
export default App;
