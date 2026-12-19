import React, { useCallback, useEffect, useRef, useState } from "react";
import { request } from "../api/client";
import { LivingWorldStage, type Point } from "../game/LivingWorldStage";
import { useGameStore } from "../store/useGameStore";
import { NightGate } from "../ui/NightGate";
import { Goods } from "../ui/Artwork";
import "../styles/hearth.css";
import "./sparks092.css";

const endpoint = "/v092/sparks";
const asset = "/assets/sparks092-private/";
const effects = {
  "--sparks092-aura": `url(${asset}navi-aura.webp)`,
  "--sparks092-rite": `url(${asset}rite-glow.webp)`,
} as React.CSSProperties;
const actions = {
  hearth: ["Поддержать очаг", "Удержать тепло"],
  gather: ["Собрать отголоски", "Духовная энергия"],
  help: ["Помочь в избе", "Домашняя работа"],
  prepare: ["Подготовить обряд", "Завершить круг"],
} as const;
type Task = keyof typeof actions;
type Rite = "rite4" | "rite5";
type Kind = "injury" | "trauma" | "loot_loss" | "rescue" | "death" | "revived" | Rite;
type Outcome = {kind: Kind; sparksBefore: number; sparksAfter: number; revision: number; at: number; lootLossPct?: number};
type SparkState = {
  revision: number; sparks: number; serverNow: number; readyAt: number | null; nextNaturalAt: number | null;
  spirit: boolean; cycle: number; usedTasks: Task[]; enabledTasks: Task[]; canRevive: boolean;
  lastOutcome?: Outcome | null; demoControls: boolean; applied?: boolean;
  rituals: Record<Rite, {enabled: boolean; units: number; tokens: number}>;
  riteUnits: number; rareTokens: number;
};
const descriptions: Record<Kind, [string,string]> = {
  injury: ["Ранение", "Ты вернулся в схрон. Рана требует отдыха, но все искры при тебе."],
  trauma: ["Тяжёлая травма", "Ты выжил. Дорога домой далась тяжело, но искры не погасли."],
  loot_loss: ["Добыча осталась на тропе", "Часть походной добычи потеряна. Искра не погасла."],
  rescue: ["Тебя нашли", "Помощь подоспела вовремя. Ты вернулся к очагу без потери искры."],
  death: ["Искра угасла", "Смерть погасила одну искру. Внешность и снаряжение сохранены."],
  revived: ["Искра вернулась", "Ты снова слышишь треск поленьев. Можно продолжить путь."],
  rite4: ["Четвёртая искра", "Обряд укрепил запас искр."],
  rite5: ["Пятая искра", "Редкий обряд вернул последнюю недостающую искру."],
};
function timer(seconds: number) {
  const ticks = Math.max(0, Math.ceil(seconds));
  const two = (n: number) => String(n).padStart(2, "0");
  return `${two(Math.floor(ticks / 3600))}:${two(Math.floor(ticks / 60) % 60)}:${two(ticks % 60)}`;
}

function SparkIcon({lit, extinguishing = false}: {lit: boolean; extinguishing?: boolean}) {
  const [unavailable, setUnavailable] = useState(false);
  return <span aria-hidden="true" className="sparks092-icon" data-lit={lit} data-extinguishing={extinguishing}>
    {unavailable ? <span className="sparks092-icon-fallback">{lit ? "✦" : "◇"}</span>
      : <img alt="" src={asset + (lit ? "spark-lit.webp" : "spark-empty.webp")} onError={() => setUnavailable(true)} />}
  </span>;
}

export default function Sparks092() {
  const { token, snapshot, error: loginError, initGame, disposeGame } = useGameStore();
  const [state, setState] = useState<SparkState>();
  const newest = useRef<SparkState>();
  const [tick, setTick] = useState(0);
  const mark = useRef(0);
  const [connection, setConnection] = useState("");
  const [receipt, setReceipt] = useState<Outcome>();
  const [details, setDetails] = useState(false);
  const [busy, setBusy] = useState(false);
  const locking = useRef(false);
  const [cab, setCab] = useState<{position?: Point; preset?: string}>();
  const hero = useRef<HTMLDivElement>(null);
  const sceneFrame = useRef<HTMLDivElement>(null);
  const trayFrame = useRef<HTMLElement>(null);
  const cameraLift = useRef(0);
  const panel = useRef<HTMLDialogElement>(null);
  const [returnGlow, setReturnGlow] = useState(false);
  const [cue, setCue] = useState("");
  useEffect(() => { void initGame(); return disposeGame; }, [initGame, disposeGame]);
  const accept = useCallback((next: SparkState) => {
    const old = newest.current;
    if (old && (old.revision > next.revision || (old.revision === next.revision && old.serverNow > next.serverNow))) return;
    newest.current = next;
    mark.current = performance.now();
    setTick(0);
    setState(next);
    setConnection("");
  }, []);
  const sync = useCallback(async (signal?: AbortSignal) => {
    if (!token) return;
    try {
      accept(await request<SparkState>(endpoint, token, undefined, signal));
    } catch (failure) {
      if (!signal?.aborted) setConnection(failure instanceof Error ? failure.message : "Связь прервалась.");
    }
  }, [accept, token]);
  useEffect(() => {
    if (!token) return;
    const pending = new AbortController();
    const wake = () => { if (!document.hidden) void sync(pending.signal); };
    const offline = () => setConnection("Нет связи. После восстановления сверим запись с сервером.");
    wake();
    void request<{position?: Point; preset?: string}>("/v030/snapshot", token, undefined, pending.signal).then(setCab).catch(() => {});
    document.addEventListener("visibilitychange", wake);
    window.addEventListener("online", wake);
    window.addEventListener("offline", offline);
    const id = window.setInterval(wake, 20_000);
    return () => {
      pending.abort();
      window.clearInterval(id);
      document.removeEventListener("visibilitychange", wake);
      window.removeEventListener("online", wake);
      window.removeEventListener("offline", offline);
    };
  }, [sync, token]);
  useEffect(() => {
    if (!state?.readyAt && !state?.nextNaturalAt) return;
    const update = () => setTick(Math.floor((performance.now() - mark.current) / 1000));
    const id = window.setInterval(update, 1000);
    return () => clearInterval(id);
  }, [state?.readyAt, state?.nextNaturalAt]);
  const now = (state?.serverNow ?? 0) + tick;
  const due = !!state && ((!!state.readyAt && !state.canRevive && now >= state.readyAt)
    || (!!state.nextNaturalAt && now >= state.nextNaturalAt));
  useEffect(() => { if (due) void sync(); }, [due, sync]);

  const modal = details || !!receipt;
  useEffect(() => {
    const node = panel.current;
    if (modal && node && !node.open) node.showModal();
    return () => { if (node?.open) node.close(); };
  }, [modal]);
  useEffect(() => {
    if (!returnGlow) return;
    const id = window.setTimeout(() => setReturnGlow(false), 1900);
    return () => clearTimeout(id);
  }, [returnGlow]);

  async function send(action: string) {
    const current = newest.current;
    if (!token || !current || locking.current) return;
    locking.current = true;
    setBusy(true);
    setCue("");
    try {
      const next = await request<SparkState>(endpoint + "/command", token, {revision: current.revision, action});
      const newestRevision = newest.current?.revision ?? 0;
      accept(next);
      if (next.applied === false || next.revision <= current.revision || next.revision < newestRevision) return;
      if (action === "revive" && next.sparks > 0) {
        setDetails(false);
        setReturnGlow(true);
        setCue("Первая искра возвращена.");
      } else if (action.startsWith("demo_") && next.lastOutcome) {
        setDetails(false);
        setReceipt(next.lastOutcome);
      } else if (action in actions) {
        setCue("Часть обряда готова. Время ожидания сократилось.");
      }
    } catch (failure) {
      const notice = failure instanceof Error ? failure.message : "Ответ потерян.";
      await sync(); // A request interrupted after commit is read back, never repeated automatically.
      setConnection(notice + " Состояние можно сверить.");
    } finally {
      locking.current = false;
      setBusy(false);
    }
  }

  // Reframe the existing room, rather than moving the hero off the room's floor.
  // QA controls and the spirit tray change height on each phone.
  const ghostMode = !!state?.spirit && !receipt;
  useEffect(() => {
    const room=sceneFrame.current, traveller=hero.current, tray=trayFrame.current;
    if (!room || !traveller || !tray) return;
    let pending=0;
    const frame=()=>{
      cancelAnimationFrame(pending);
      pending=requestAnimationFrame(()=>{
        const feet=traveller.getBoundingClientRect().bottom+cameraLift.current;
        const obstruction=tray.getBoundingClientRect().top;
        const amount=Math.max(0,Math.min(190,Math.ceil(feet-obstruction+15)));
        if (amount === cameraLift.current) return;
        cameraLift.current=amount;
        room.style.setProperty("--sparks092-lift",amount+"px");
      });
    };
    const observer=new ResizeObserver(frame);
    for(const layer of [room,traveller,tray])observer.observe(layer);
    frame();
    window.addEventListener("resize",frame,{passive:true});
    return ()=>{
      cancelAnimationFrame(pending);
      observer.disconnect();
      window.removeEventListener("resize",frame);
    };
  },[ghostMode,!!state,cab?.position]);
  if (loginError || !snapshot || !token) return <NightGate error={loginError} retry={initGame} />;
  if (!state) return <section className="tma-shell sparks092-failure" aria-live="polite">
    <strong>Экспериментальный стенд</strong>
    <p>{connection ? "Теневой маршрут недоступен. Обычная игра не включит этот режим." : "Сверяем искры у очага…"}</p>
    {connection && <><button type="button" onClick={() => void sync()}>Сверить</button><a href="/">Назад в игру</a></>}
  </section>;

  const ghost = ghostMode;
  const deadline = state.readyAt ?? state.nextNaturalAt;
  const remaining = deadline == null ? "" : timer(deadline - now);
  const {me, hut} = snapshot;
  const preset = cab?.preset ?? me.appearance?.preset ?? (me.gender === "FEMALE" ? "preset_f_scout_0" : "preset_m_wanderer_0");
  const actorPosition: Point = cab?.position ?? [me.pos_x * 540, me.pos_y * 960];
  const equipped = me.inventory.filter(item => item.equipped_slot);
  const openDetails = () => { if (!receipt) setDetails(true); };
  const button = (action: string, label: string, inactive = false) => <button type="button" key={action}
    data-sparks092-action={action} disabled={busy || inactive} onClick={() => void send(action)}>{label}</button>;
  const hud = <><span className="sparks092-flames">{[1,2,3,4,5].map(slot => <SparkIcon key={slot} lit={slot <= state.sparks}
    extinguishing={receipt?.kind === "death" && slot === receipt.sparksBefore}/>)}</span><b>{state.sparks}/5</b></>;
  return <main className="tma-shell hearth sparks092" style={effects} data-sparks092-state={ghost ? "spirit" : "alive"} data-returning={returnGlow}>
    <div ref={sceneFrame} className="sparks092-room" aria-label="Изба">
      <LivingWorldStage descending={false} chestOpen={false} fire={hut.hearth?.state} broken={hut.door_hp === 0}
        room="izba" flags={[]} preset={preset} position={actorPosition} hero={hero} walking={false} night={hut.phase === "NIGHT"}
        others={[]} done={true} move={(action) => {if (action === "stove") openDetails();}} interact={openDetails} />
    </div>
    <div className="sparks092-top">
      <div className="sparks092-player"><small>{ghost ? "МИР НАВИ" : "ПОСЛЕДНИЙ ОЧАГ"}</small><h1>{me.name}</h1></div>
      <button type="button" className="sparks092-hud" aria-label="Подробности об искрах" aria-haspopup="dialog" aria-expanded={details} onClick={openDetails}>{hud}</button>
    </div>
    {state.sparks === 1 && !ghost && <p className="sparks092-last" role="status">Последняя искра. Смерть отправит героя в Навь.</p>}
    {ghost && <p className="sparks092-navi-label">Холодная изба <span>◆</span> Тепло ещё здесь</p>}
    {connection && <div className="sparks092-network" role="status">{connection} <button type="button" onClick={() => void sync()}>Сверить</button></div>}
    <div className="sparks092-return-bloom" aria-hidden="true" />
    {ghost ? <section ref={trayFrame} className="sparks092-tray" aria-label="Занятия в Нави">
      <div className="sparks092-tray-head"><div><small>ВОЗВРАЩЕНИЕ К ОЧАГУ</small><h2>{state.canRevive ? "Обряд готов" : "Собери себя по частям"}</h2></div>
        <span aria-label="Осталось до возвращения" className="sparks092-timer">{state.canRevive ? "Готово" : remaining}</span></div>
      <div className="sparks092-tasks">{(Object.keys(actions) as Task[]).map(task => <button key={task} type="button"
        data-sparks092-action={task} disabled={busy || !state.enabledTasks.includes(task)}
        onClick={() => void send(task)}><strong>{actions[task][0]}</strong><small>{state.usedTasks.includes(task) ? "Выполнено" : actions[task][1]}</small></button>)}</div>
      {button("revive", "Вернуться через очаг", !state.canRevive)}
      {state.demoControls && !state.canRevive && <div className="sparks092-calibrate">{button("advance_12h", "Стенд: +12 ч")}</div>}
    </section> : <section ref={trayFrame} className="sparks092-tray sparks092-tray-live" aria-label="Очаг">
      <div><small>В СХРОНЕ</small><h2>{returnGlow ? "Живой огонь" : "У тлеющего очага"}</h2></div>
      {state.nextNaturalAt != null && <span className="sparks092-regen">Следующая искра <b>{remaining}</b></span>}
      {state.lastOutcome?.kind === "revived" && <a className="sparks092-continue" href="/">Продолжить игру</a>}
      {state.demoControls && <details className="sparks092-tools">
        <summary>Сценарии стенда</summary>
        <div>{button("demo_injury", "Поражение: ранение")}{button("demo_lethal", "Летальный исход")}
          {button("demo_rescue", "Спасение")}{button("demo_trauma", "Тяжёлая травма")}
          {button("demo_loot_loss", "Потеря добычи")}{button("advance_48h", "Стенд: +48 ч")}</div>
      </details>}
    </section>}
    <span className="sparks092-sr" aria-live="polite">{cue}</span>
    {modal && <dialog ref={panel} className="sparks092-dialog" data-sparks092-state={ghost ? "spirit" : "alive"} aria-label={receipt ? "Последствия похода" : "Пять искр"}
      onCancel={(event) => { event.preventDefault(); if (!receipt) setDetails(false); }}>
      {receipt ? <>
        <small>ПОСЛЕДСТВИЯ ПОХОДА</small>
        <h2>{receipt.kind === "death" && receipt.sparksAfter === 0 ? "Последняя искра угасла" : descriptions[receipt.kind][0]}</h2>
        <div className="sparks092-receipt-flames">{hud}</div>
        <p>{receipt.kind === "death" && receipt.sparksAfter === 0 ?
          "Ты погиб. Схрон остался на месте, но теперь ты видишь его из Нави." : descriptions[receipt.kind][1]}</p>
        {receipt.kind === "death" && receipt.sparksAfter === 1 && <p className="sparks092-receipt-warning">Осталась последняя искра.</p>}
        {!!receipt.lootLossPct && <p>Потеря походной добычи в сценарии: {receipt.lootLossPct}%.</p>}
        <button type="button" data-sparks092-ack onClick={() => setReceipt(undefined)}>
          {receipt.kind === "death" && receipt.sparksAfter === 0 ? "Войти в Навь" : "Вернуться в схрон"}</button>
      </> : <>
        <small>ПОСЛЕДНИЙ ОЧАГ</small><h2>Пять искр</h2>
        <div className="sparks092-receipt-flames">{hud}</div>
        <p>Поражение не всегда означает смерть. Ранение, спасение или потеря части добычи не гасят искру.</p>
        <p>{ghost ? `Первый обряд бесплатный. ${state.canRevive ? "Уже можно вернуться." : "До возвращения " + remaining + "."} Добрые дела дают до 12 ч ускорения.`
          : "Одна искра возвращается каждые 48 ч до трёх. Для четвёртой и пятой нужны отдельные обряды."}</p>
        {!!equipped.length && <div className="sparks092-kit" aria-label="Снаряжение сохранено">{equipped.map(item =>
          <span key={item.id} title={item.name}><Goods code={item.template_code} name={item.name} /></span>)}</div>}
        {!ghost && state.sparks >= 3 && state.rituals && <div className="sparks092-rites">
          {state.sparks === 3 && button("rite4", `Четвёртая искра · ${state.rituals.rite4.units} ед.`, !state.rituals.rite4.enabled)}
          {state.sparks === 4 && button("rite5", `Пятая искра · ${state.rituals.rite5.units} ед. и редкий знак`, !state.rituals.rite5.enabled)}
        </div>}
        <button type="button" onClick={() => setDetails(false)}>Закрыть</button>
      </>}
    </dialog>}
  </main>;
}
