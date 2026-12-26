import {Peddler168} from "./Peddler168";
import { useRef, useState } from "react";
import {operation201} from "../fate201/profile201";
import { gameApi } from "../api/client";
import { useGameStore } from "../store/useGameStore";
import type { HutSnapshot, NightDuty } from "../types/game";
import { HutFold } from "./HutPanels";
import { GameButton, GameHeading, GameNotice } from "./GameUi096";
import {itemName} from "./Artwork";
import "./night226.css";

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
const participants226=(n:number)=>{const a=n%100,b=n%10;return n+" "+(a>=11&&a<=14?"участников":b===1?"участник":b>=2&&b<=4?"участника":"участников");};
const huts226=(n:number)=>n+" "+(n%10===1&&n%100!==11?"избы":"изб");
const bosses = [
  { code: "zharovnik", room: "butchery_2", title: "Жаровник", minimum: 2 },
  { code: "leshy_bonebreaker", room: "herbalist_4", title: "Леший-Костолом", minimum: 3 },
];
export function HutPhaseActions() {
  const snapshot = useGameStore((state) => state.snapshot);
  const token = useGameStore((state) => state.token);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [magicOffer,setMagicOffer]=useState<{itemId:string;code:string;label:string}|null>(null);
  const pending = useRef(false);
  const raidOp=useRef<{key:string;id:string;boss:string;members:string[]}>();
  const tunnelOp=useRef<{key:string;id:string}>();
  if (!snapshot || !token) return null;
  const { hut, me, rooms, residents } = snapshot;
  const participants = residents.filter((resident) =>
    hut.world_flags.raid_ready?.[resident.id] === hut.day_number
  ).map((resident) => resident.id);
  const ready = participants.includes(me.id);

  const storeKey="shron:raid202:"+me.id;
  if(!raidOp.current&&me.fate201_enabled){try{const old=JSON.parse(sessionStorage.getItem(storeKey)||"null");if(old&&typeof old.key==="string"&&typeof old.id==="string"&&typeof old.boss==="string"&&Array.isArray(old.members))raidOp.current=old;}catch{}}
  // Preserve an unknown-outcome request across reopening this screen.
  // A changed roster/boss deliberately generates a different operation.
  function raidOperation(boss:string){
    const key=JSON.stringify([hut.id,boss,...[...participants].sort()]);
    if(raidOp.current?.key!==key)raidOp.current={key,id:operation201(),boss,members:[...participants]};
    try{sessionStorage.setItem(storeKey,JSON.stringify(raidOp.current));}catch{}
    return raidOp.current.id;
  }
  function acknowledgedRaid(){
    raidOp.current=undefined;
    try{sessionStorage.removeItem("shron:raid202:"+me.id);}catch{}
  }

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
      useGameStore.getState().publishSnapshot223(snapshot);
      setFeedback(describe(result));
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : "Действие не удалось");
      const fresh=token?await gameApi.getSnapshot(token).catch(()=>null):null;
      if(fresh)useGameStore.getState().publishSnapshot223(fresh);
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }

  const watch=hut.night226;
  function tunnelCommand(action:"FORAGE_NIGHT"|"SABOTAGE_LEADER"){
    const key=JSON.stringify([hut.id,watch?.day,action]),storage="shron:tunnel226:"+me.id;
    if(watch){
      if(!tunnelOp.current)try{const saved=JSON.parse(sessionStorage.getItem(storage)||"null");if(saved&&typeof saved.key==="string"&&typeof saved.id==="string")tunnelOp.current=saved;}catch{}
      if(tunnelOp.current?.key!==key)tunnelOp.current={key,id:operation201()};
      try{sessionStorage.setItem(storage,JSON.stringify(tunnelOp.current));}catch{}
    }
    void perform(()=>gameApi.tunnel(token!,action,watch?.day,tunnelOp.current?.id),result=>{
      tunnelOp.current=undefined;
      try{sessionStorage.removeItem(storage);}catch{}
      return result.narrative;
    });
  }
  const myMorning=watch?.morning?.participants.find(p=>p.id===me.id);
  const preparation=watch&&<>
    <GameHeading title={hut.phase==="DAY"?"До темноты":"Ночная стража"} eyebrow={`Ночь ${watch.day}`} art={<img alt="" src="/assets/058/watch.png"/>}/>
    <div className="night226-copy">
      <p>{hut.phase==="DAY"?"Пока светло, укрепи засовы, оставь дрова или выбери работу к ночи.":"За стеной слышны шаги. Заранее назначенный дозор не требует ночного онлайна."}</p>
      <p>Твой вклад · древесина в ларь: {watch.given} · действия у печи: {watch.fuel} · ремонт: +{watch.repair}</p>
      {!watch.canPrepare&&<small>Выбрать дежурство можно у очага после обучения и лечения.</small>}
      {watch.waves.map(w=><p key={w.hour}>{String(w.hour).padStart(2,"0")}:00 · {w.active?(w.held?`${w.enemy}: заслон выстоял.`:`${w.enemy}: натиск не отбит · дверь −${w.damage}.`):"У стен тихо; припасы целы."}</p>)}
    </div>
    {watch.morning&&<article className="night226-morning" aria-label="Утренняя сводка">
      <img src="/assets/042/door.webp" alt=""/>
      <h3>На рассвете · ночь {watch.morning.day}</h3>
      <p>{watch.morning.result==="held"?"Удержали огонь: дозор встретил рассвет.":watch.morning.result==="strained"?"Не все волны удалось отбить. Огонь и припасы целы.":watch.morning.result==="raids"?"Отряд выходил в ночной рейд. Изба и припасы уцелели.":"Дозор не собрался. Изба и припасы уцелели."}</p>
      <p>Отражено волн: {watch.morning.protected} из {watch.morning.waves.filter(w=>w.active>0).length} · повреждения двери: {watch.morning.damage} · ущерб запасам: 0.</p>
      {watch.morning.missingHours.length>0&&<small>Нерассчитанные волны: {watch.morning.missingHours.join(", ")} ч. Потеря не начислена.</small>}
      {watch.morning.waves.map(w=><p key={w.hour}>{w.hour}:00 · {w.active?w.enemy:"Стража не собрана"} · {participants226(w.active)} · {w.held?"отбита":w.active?"натиск не отбит":"без потерь"}{!!w.sabotagePercent&&` · диверсия ${w.sabotagePercent}%`}</p>)}
      <p>Твой вклад: {myMorning?`защита ${myMorning.score}, ремонт +${myMorning.repair}, древесина в ларь ${myMorning.given}${myMorning.sabotage?`, диверсия ${myMorning.sabotage}%`:""}`:"нет назначенного участия"}.</p>
      <p>Израсходовано на подготовку: {Object.entries(watch.morning.spent).map(([k,n])=>itemName(k)+" ×"+n).join(", ")||"ничего"}.</p>
      {!!watch.morning.participants.length&&<details><summary>Кто помогал</summary>{watch.morning.participants.map(p=><p key={p.id}>{p.name} · {duties[p.role]} · вклад: {p.score}</p>)}</details>}
      {!!watch.morning.raids.length&&<details><summary>Ночные рейды</summary>{watch.morning.raids.map((r,i)=><p key={i}>{r.boss} · {r.victory?"победа":"отступление"} · {participants226(r.members.length)}</p>)}</details>}
      {watch.community&&<p>Долина · {watch.community.heldHuts} из {huts226(watch.community.watchHuts)} с дозором удержали заслон · {participants226(watch.community.activePeople)} · рейдов с победой {watch.community.raidVictories}.</p>}
      <p>Дальше: {hut.door_hp<hut.door_max_hp?"почини дверь в разделе «Изба» и подготовь дозор.":"пополни запас топлива к следующей ночи."}</p>
    </article>}
  </>;
  return <section className="council097-duty">
    {preparation}
    {hut.phase === "DAY"&&!watch ? <Peddler168 busy={busy} feedback={feedback} purchase={(code,stock)=>perform(()=>gameApi.trade(token,code,hut.day_number,stock),result=>result.message)}/> : <>
      {!watch&&<GameHeading title="Ночная стража" art={<img alt="" src="/assets/058/watch.png"/>}/>}
      <div className="duty-board" role="group" aria-label="Дежурство" aria-busy={busy}>
        {dutyCards.map(({code,image,summary}) => {
          const selected=(watch?.role??me.night_duty)===code;
          return <GameButton className="duty-card" key={code} disabled={busy||!!watch&&!watch.canPrepare&&code!=="SLEEP"} aria-pressed={selected}
            data-duty={code} onClick={()=>{if(!selected)void perform(() => gameApi.nightDuty(token,code,watch?.day,hut.world_flags.community_rev??0), result=>result.duty_label)}}>
            <img src={"/assets/"+image} alt=""/>
            <span className="duty-card-text"><strong>{duties[code]}</strong><small>{watch?({DOOR_TRAPS:"Подготовить засовы и ловушки",WATCH_GUARD:"Назначить дозор",HEARTH_MEDIC:"Подготовить лазарет",SLEEP:"Не участвовать в дозоре"})[code]:summary}</small>
              {selected&&<span className="duty-mark">✓ Назначено</span>}</span>
          </GameButton>
        })}
      </div>
      {hut.phase==="DAY"&&watch&&<HutFold title="Коробейник"><Peddler168 busy={busy} feedback={feedback} purchase={(code,stock)=>perform(()=>gameApi.trade(token,code,hut.day_number,stock),result=>result.message)}/></HutFold>}
      {hut.phase==="NIGHT"&&rooms.some((room) => room.room_code === "cellar_1" && room.is_unlocked) && <HutFold title="Подкоп" badge="2 действия">
        <GameButton disabled={busy}
          onClick={()=>tunnelCommand("FORAGE_NIGHT")}>
          Искать добычу через подкоп
        </GameButton>
        <GameButton disabled={busy}
          onClick={()=>tunnelCommand("SABOTAGE_LEADER")}>
          Ослабить следующую волну
        </GameButton>
      </HutFold>}
      {hut.phase==="NIGHT"&&<HutFold title="Рейд" badge={`Готовы: ${participants.length}`}>
      <GameButton disabled={busy}
        onClick={() => void perform(() => gameApi.raidReady(token, !ready), () => "")}>
        {ready ? "Отозвать готовность" : "Готовность к рейду"} · {participants.length}
      </GameButton>
      {snapshot.me.fate201_enabled&&!ready&&<><GameButton disabled={busy} onClick={async()=>{try{const q=await gameApi.raidMagicQuote(token);setMagicOffer(q.offer);if(!q.offer)setFeedback("Подходящий наговор недоступен.")}catch(e){setFeedback(e instanceof Error?e.message:"Наговор недоступен.")}}}>Подготовить наговор</GameButton>
        {magicOffer&&<GameButton disabled={busy} onClick={()=>void perform(()=>gameApi.raidReady(token,true,magicOffer),()=>{setMagicOffer(null);return "Наговор подготовлен. Цена взимается только при срабатывании."})}>Готовность к рейду · {magicOffer.label}</GameButton>}</>}
      {raidOp.current&&me.fate201_enabled&&<GameButton disabled={busy} onClick={()=>{const previous=raidOp.current;if(previous)void perform(()=>gameApi.raid(token,previous.boss,previous.members,previous.id),result=>{acknowledgedRaid();return result.chronicle_pages.join("\n")})}}>Сверить результат рейда</GameButton>}
      {bosses.filter((boss) => rooms.some((room) => room.room_code === boss.room && room.is_unlocked))
        .map((boss) => <GameButton key={boss.code}
          disabled={busy || !ready || participants.length < boss.minimum}
          onClick={() => void perform(() => gameApi.raid(token, boss.code, participants, snapshot.me.fate201_enabled?raidOperation(boss.code):undefined),
            (result) => {acknowledgedRaid();return result.chronicle_pages.join("\n")})}>
          {boss.title}
        </GameButton>)}
      </HutFold>}
    </>}
    {(watch||hut.phase==="NIGHT") && feedback && <GameNotice>{feedback}</GameNotice>}
  </section>;
}
