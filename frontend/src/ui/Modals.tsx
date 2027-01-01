import {Action681} from "./gameKit681/GameKit681";
import "./storage682.css";
import "./visual678.css";
import {useForeground136} from "../lifecycle/foreground136";
import {inventoryTheme} from "./InventoryArt080";
import {Community,Stock} from "./Community";
import React, { useEffect, useState } from "react";
import {GameButton,GameMedallion,GameHeading,GameWindow} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import "./inventory096.css";
import { HutPhaseActions } from "./HutPhaseActions";
import { useGameStore } from "../store/useGameStore";
import type { TraitCode } from "../types/game";
/* 1. Русская печь (Шаг 0 -> 1 обучения и снятие Озноба) */
export const StoveModal: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const stokeStove = useGameStore((s) => s.stokeStove);
  if (!snapshot) return null;
  const step = snapshot.me.onboarding_step;
  const choices: Array<{ code: TraitCode; label: string }> = [
    { code: "DARING", label: "«Пусть суются, кочергой встречу»" },
    { code: "FOLKSY", label: "«Подсаживайся ближе, вместе теплее»" },
    { code: "CAUTIOUS", label: "«Прикрою вьюшку поплотнее, чтобы искры не летели»" },
    { code: "SEER", label: "«Дым стелется по земле — к худой ночи»" },
  ];
  return (
    <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
      <div className="oak-modal" onClick={(e) => e.stopPropagation()}>
        <button type="button" aria-label="Закрыть" className="wax-close" onClick={() => setActiveModal("NONE")}>
          ✕
        </button>
        <div className="birch-card">
          <h2 className="modal-title glyph stove"> Русская печь</h2>
          <p className="room-object-purpose">Согревает избу. Здесь поддерживают огонь и избавляются от озноба.</p>
          {step === 0 ? (
            <>
              <p style={{ fontSize: 13, lineHeight: 1.45 }}>
                В устье печи тлеет последний уголёк. Сосед у окна бурчит:{" "}
                <em>
                  «Смотри, весь дым наружу повалил — как бы лесная тварь на запах не сбежалась»
                </em>
                . Подбросить 3 полена и ответить:
              </p>
              {choices.map((c) => (
                <button
                  key={c.code}
                  type="button"
                  className="birch-choice"
                  onClick={() => void stokeStove(c.code)}
                >
                  {c.label}
                </button>
              ))}
            </>
          ) : (
            <Community stove/>
          )}
        </div>
      </div>
    </div>
  );
};
/* 2. Карта троп долины (Шаг 1 -> 2 вылазка на Заросшую Опушку + 5 локаций) */
export const MapModal: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const startScout = useGameStore((s) => s.startScout);
  const claimScout = useGameStore((s) => s.claimScout);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const foreground=useForeground136();
  const until=Date.parse(snapshot?.me.expedition_ends_at??"");
  useEffect(() => {
    const now=Date.now();setNowMs(now);
    if(!foreground||!Number.isFinite(until)||now>=until)return;
    const id = window.setInterval(() => {
      const time=Date.now();setNowMs(time);
      if(time>=until)window.clearInterval(id);
    }, 500);
    return () => window.clearInterval(id);
  }, [foreground,until]);
  if (!snapshot) return null;
  const { me, hut } = snapshot;
  const endsAtMs = me.expedition_ends_at ? Date.parse(me.expedition_ends_at) : 0;
  const remainingSec = Math.max(0, Math.ceil((endsAtMs - nowMs) / 1000));
  const isExpedition = me.status === "EXPEDITION";
  const locations = [
    { code: "meadow_1", name: "1. Заросшая Опушка", unlocked: true, desc: "Бурелом, лыко, шишиги" },
    { code: "swamp_2", name: "2. Гнилая Топь", unlocked: hut.season_chapter >= 2, desc: "Болотная руда и янтарь" },
    { code: "cemetery_3", name: "3. Горелый Погост", unlocked: hut.season_chapter >= 3, desc: "Угли Жаровника и кости" },
    { code: "sanctum_4", name: "4. Древнее Капище", unlocked: hut.season_chapter >= 4, desc: "Капище Лешего-Костолома" },
  ];
  return (
    <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
      <div
        className="oak-modal"
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" aria-label="Закрыть" className="wax-close" onClick={() => setActiveModal("NONE")}>
          ✕
        </button>
        <div className="birch-card">
          <h2 className="modal-title glyph map"> Берестяная карта долины</h2>
          <p style={{ margin: "0 0 8px", fontSize: 12.5 }}>
            Фаза: <strong>{hut.phase === "DAY" ? "День МСК (разведка)" : "Ночь МСК (осада)"}</strong>
          </p>
          {locations.map((loc) => (
            <div
              key={loc.code}
              style={{
                padding: "8px 10px",
                marginBottom: 6,
                borderRadius: 6,
                border: "1px solid #8a663e",
                background: loc.unlocked ? "rgba(255,247,232,0.85)" : "rgba(40,30,22,0.2)",
                opacity: loc.unlocked ? 1 : 0.65,
              }}
            >
              <div style={{ fontWeight: 700, fontSize: 13 }}>
                {loc.unlocked ? "📍" : "🔒"} {loc.name}
              </div>
              <div style={{ fontSize: 11.5 }}>{loc.desc}</div>
            </div>
          ))}
          {isExpedition ? (
            remainingSec > 0 ? (
              <button type="button" className="iron-btn" disabled>
                ⏳ Выживший на Опушке... ({remainingSec} сек.)
              </button>
            ) : (
              <button type="button" className="iron-btn" onClick={() => void claimScout()}>
                🎒 Вернуться в избу и забрать трофеи
              </button>
            )
          ) : me.onboarding_step === 1 ? (
            <button type="button" className="iron-btn" onClick={() => void startScout()}>
              🌲 Выйти на Заросшую Опушку (30 сек.)
            </button>
          ) : (
            <div style={{ marginTop: 8, fontSize: 12 }}>
              Для дальних рейдов сними печати с глубинных ярусов схрона.
            </div>
          )}
        </div>

      </div>
    </div>
  );
};
/* 4. Общий ларь и коллективный вклад в Схрон (Шаг 4 -> 5 обучения) */
export const ChestModal: React.FC = () => {
  const art348=useGameStore(s=>s.snapshot?.hut.art348)&&import.meta.env.VITE_SHRON346_PRIVATE_ART==="1";
  const me=useGameStore(s=>s.snapshot?.me);
  const setActiveModal=useGameStore(s=>s.setActiveModal);
  const contributeCommunity=useGameStore(s=>s.contributeCommunity);
  if(!me)return null;
  return <GameWindow data-kit682="larder" data-visual678="larder" label="Общий ларь" className="inv080 inv080-chest ui096-chest" data-inventory-art={inventoryTheme} data-inventory101="chest"
   onClose={()=>setActiveModal("NONE")}>
   {close=><div className="birch-card">
    <GameHeading title="Общий ларь" className="ui096-chest-heading" eyebrow="Запасы артели"
     art={<img className="coffer-art" alt="" data-chest348={art348?"open":undefined} src={art348?"/assets/art348-private/chest-open.webp":"/assets/071/e2-chest-open.webp"} width="72" height="60" decoding="async" onError={e=>{if(e.currentTarget.getAttribute("src")!=="/assets/071/e2-chest-open.webp")e.currentTarget.src="/assets/071/e2-chest-open.webp"}}/>}>
      <GameMedallion aria-label="Закрыть" className="wax-close" icon={<TravelIcon name="close"/>} onClick={close}/>
    </GameHeading>
    <p className="room-object-purpose">Общие запасы артели: сюда можно складывать ресурсы и брать их для совместных работ.</p>
    {me.onboarding_step>=5?<Community chest/>:<Stock/>}
    {me.onboarding_step===4&&<>
      <p>Куда вложить <strong>1 ржавый гвоздь</strong> на благо артели?</p>
      <Action681 className="iron-btn" icon={<TravelIcon name="home"/>} onClick={()=>void contributeCommunity("DOOR")}>
        Укрепить Дубовую дверь
      </Action681>
      <Action681 className="iron-btn" icon={<TravelIcon name="road"/>} onClick={()=>void contributeCommunity("BUTCHERY")}>
        Расчистить Мясницкий погреб
      </Action681>
    </>}
   </div>}
  </GameWindow>;
};
