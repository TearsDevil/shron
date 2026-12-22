import { Goods } from "./Artwork";
import { useRef, useState } from "react";
import { gameApi } from "../api/client";
import { useGameStore } from "../store/useGameStore";
import type { HutSnapshot, NightDuty } from "../types/game";
import { HutFold } from "./HutPanels";
import { GameButton, GameHeading, GameNotice } from "./GameUi096";

export const duties: Record<NightDuty, string> = {
  DOOR_TRAPS: "Засовы и ловушки",
  WATCH_GUARD: "Дозор",
  HEARTH_MEDIC: "Лазарет",
  SLEEP: "Сон",
};
const dutyCards:readonly {code:NightDuty;image:string;summary:string}[] = [
  {code:"DOOR_TRAPS",image:"042/door.webp",summary:"Чинить дверь и ставить ловушки"},
  {code:"WATCH_GUARD",image:"058/watch.png",summary:"Сдерживать натиск"},
  {code:"HEARTH_MEDIC",image:"042/herbs.webp",summary:"Лечить дозорных"},
  {code:"SLEEP",image:"052/bed.png",summary:"Восстанавливать силы и здоровье"},
];
const bosses = [
  { code: "zharovnik", room: "butchery_2", title: "Жаровник", minimum: 2 },
  { code: "leshy_bonebreaker", room: "herbalist_4", title: "Леший-Костолом", minimum: 3 },
];
const priceNames: Record<string, string> = {
  dry_branch: "сухой сук", bast: "лыко", wolf_fang: "волчий клык", rusty_nails: "ржавые гвозди",
};

export function HutPhaseActions() {
  const snapshot = useGameStore((state) => state.snapshot);
  const token = useGameStore((state) => state.token);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState("");
  const pending = useRef(false);
  if (!snapshot || !token) return null;
  const { hut, me, rooms, residents } = snapshot;
  const participants = residents.filter((resident) =>
    hut.world_flags.raid_ready?.[resident.id] === hut.day_number
  ).map((resident) => resident.id);
  const ready = participants.includes(me.id);

  async function perform<T>(
    action: () => Promise<{ snapshot: HutSnapshot; result: T }>,
    describe: (result: T) => string,
  ) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setFeedback("");
    try {
      const { snapshot, result } = await action();
      useGameStore.setState({ snapshot });
      setFeedback(describe(result));
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : "Действие не удалось");
      const fresh=token?await gameApi.getSnapshot(token).catch(()=>null):null;
      if(fresh)useGameStore.setState({snapshot:fresh});
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  return <section className="council097-duty">
    {hut.phase === "DAY" ? <>
      <GameHeading title="Бродячий Коробейник" art={<img alt="" src="/assets/042/basket.webp"/>}/>
      {Object.entries(hut.peddler_stock).map(([code, offer]) => {
        const already=code.startsWith("riddle_")&&(me.inventory.some(i=>i.template_code===code&&i.category==="RIDDLE"&&i.quantity>0)||me.unlocked_recipes.includes(code.slice(7)));
        return (
        <GameButton key={code} disabled={busy || offer.stock < 1 || already}
          onClick={() => void perform(() => gameApi.trade(token, code, hut.day_number, offer.stock), (result) => result.message)}>
          <Goods code={code} name={offer.name}/> · {offer.price_qty} × {priceNames[offer.price_code] ?? "припасы"}
          {already?" · Уже известно":offer.stock > 0 ? ` · Осталось ${offer.stock}` : " · Раскупили"}
        </GameButton>
      )})}
    </> : <>
      <GameHeading title="Ночная стража" art={<img alt="" src="/assets/058/watch.png"/>}/>
      <div className="duty-board" role="group" aria-label="Дежурство" aria-busy={busy}>
        {dutyCards.map(({code,image,summary}) => {
          const selected=me.night_duty===code;
          return <GameButton className="duty-card" key={code} disabled={busy} aria-pressed={selected}
            data-duty={code} onClick={()=>{if(!selected)void perform(() => gameApi.nightDuty(token,code), result=>result.duty_label)}}>
            <img src={"/assets/"+image} alt=""/>
            <span className="duty-card-text"><strong>{duties[code]}</strong><small>{summary}</small>
              {selected&&<span className="duty-mark">✓ Назначено</span>}</span>
          </GameButton>
        })}
      </div>
      {rooms.some((room) => room.room_code === "cellar_1" && room.is_unlocked) && <HutFold title="Подкоп" badge="2 действия">
        <GameButton disabled={busy}
          onClick={() => void perform(() => gameApi.tunnel(token, "FORAGE_NIGHT"), (result) => result.narrative)}>
          Искать добычу через подкоп
        </GameButton>
        <GameButton disabled={busy}
          onClick={() => void perform(() => gameApi.tunnel(token, "SABOTAGE_LEADER"), (result) => result.narrative)}>
          Ослабить следующую волну
        </GameButton>
      </HutFold>}
      <HutFold title="Рейд" badge={`Готовы: ${participants.length}`}>
      <GameButton disabled={busy}
        onClick={() => void perform(() => gameApi.raidReady(token, !ready), () => "")}>
        {ready ? "Отозвать готовность" : "Готов к рейду"} · {participants.length}
      </GameButton>
      {bosses.filter((boss) => rooms.some((room) => room.room_code === boss.room && room.is_unlocked))
        .map((boss) => <GameButton key={boss.code}
          disabled={busy || !ready || participants.length < boss.minimum}
          onClick={() => void perform(() => gameApi.raid(token, boss.code, participants),
            (result) => result.chronicle_pages.join("\n"))}>
          {boss.title}
        </GameButton>)}
      </HutFold>
    </>}
    {feedback && <GameNotice>{feedback}</GameNotice>}
  </section>;
}
