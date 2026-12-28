import {Peddler168} from "./Peddler168";
import { useRef, useState } from "react";
import {operation201} from "../fate201/profile201";
import { gameApi,request } from "../api/client";
import { useGameStore } from "../store/useGameStore";
import type { HutSnapshot, NightDuty,Night226,NightEventReceipt230,SiegeWave226 } from "../types/game";
import { HutFold } from "./HutPanels";
import { GameButton, GameHeading, GameNotice } from "./GameUi096";
import {Goods,itemName} from "./Artwork";
import "./night226.css";

export const duties: Record<NightDuty, string> = {
  DOOR_TRAPS: "Засовы и ловушки",
  WATCH_GUARD: "Караул",
  HEARTH_MEDIC: "Лазарет",
  SLEEP: "Сон",
};
const dutyCards:readonly {code:NightDuty;image:string;summary:string;detail:string}[] = [
  {code:"DOOR_TRAPS",image:"042/door.webp",summary:"Укрепить вход и приготовить ловушки",detail:"Пригодятся разум, ловкость, ремесло и исправные инструменты. За полезный вклад возможны ремесленный опыт и редкие заготовки."},
  {code:"WATCH_GUARD",image:"058/watch.png",summary:"Встретить натиск у двери",detail:"Помогут сила, ловкость, выносливость, владение оружием и целое снаряжение. За полезный вклад возможны боевой опыт и трофеи."},
  {code:"HEARTH_MEDIC",image:"042/herbs.webp",summary:"Помочь раненым у очага",detail:"Пригодятся разум, воля, обаяние, врачебное ремесло и припасы. За полезный вклад возможны опыт, травы и новые знакомства."},
  {code:"SLEEP",image:"052/bed.png",summary:"Не участвовать в личном дозоре",detail:"Можно отдыхать и не заходить ночью. Никаких личных наград за невыполненную работу. Отсутствие в сети само по себе не отнимает искры."},
];
const participants226=(n:number)=>{const a=n%100,b=n%10;return n+" "+(a>=11&&a<=14?"участников":b===1?"участник":b>=2&&b<=4?"участника":"участников");};
const huts226=(n:number)=>n+" "+(n%10===1&&n%100!==11?"избы":"изб");
const msktime230=(date:Date)=>new Intl.DateTimeFormat("ru-RU",{timeZone:"Europe/Moscow",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).format(date);
function waveStamp230(w:SiegeWave226){
  if(!w.resolvedAt)return "";
  const date=new Date(w.resolvedAt);
  if(!Number.isFinite(date.getTime()))return "";
  const time=msktime230(date);
  const nominal=String(w.hour).padStart(2,"0")+":00";
  return time!==nominal?time+" МСК":"";
}
function nextWave230(watch:Night226|null|undefined){
  if(!watch?.nextWave?.when)return "";
  const date=new Date(watch.nextWave.when);
  if(Number.isFinite(date.getTime()))return new Intl.DateTimeFormat("ru-RU",{timeZone:"Europe/Moscow",day:"numeric",month:"long",hour:"2-digit",minute:"2-digit",hourCycle:"h23"}).format(date)+" МСК";
  // Older servers may supply a preformatted value; never infer a day from client time.
  return watch.nextWave.when;
}
const bosses = [
  { code: "zharovnik", room: "butchery_2", title: "Жаровник", minimum: 2 },
  { code: "leshy_bonebreaker", room: "herbalist_4", title: "Леший-Костолом", minimum: 3 },
];
export function HutPhaseActions() {
  const snapshot = useGameStore((state) => state.snapshot);
  const token = useGameStore((state) => state.token);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState("");
  const [lastEvent,setLastEvent]=useState<NightEventReceipt230|null>(null);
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
  const dutyName=duties[watch?.role??me.night_duty];
  const label=(code:string)=>watch?.rewardNames?.[code]??itemName(code);
  const amounts=(rows:Record<string,number>|undefined,signed=false)=>Object.entries(rows??{})
    .filter(([,n])=>n!==0).map(([k,n])=>`${label(k)} ${signed?(n>0?"+":"−")+Math.abs(n):"×"+n}`).join(" · ");
  const rewardArt=(rows:Record<string,number>|undefined,signed=false)=>Object.entries(rows??{}).filter(([,n])=>n!==0).map(([k,n])=>
    <span className="night234s-reward" key={k}><Goods code={k} name={label(k)}/> <b>{signed?(n>0?"+":"−")+Math.abs(n):"×"+n}</b></span>);
  const resolvedWave=(w:SiegeWave226)=>{
    const time=waveStamp230(w);
    const quiet=!w.active&&!w.threat&&!w.damage;
    const mine=w.personal?.[me.id];
    return <li key={w.hour} className="night230-wave">
      <time>{String(w.hour).padStart(2,"0")}:00</time>
      <span><b>{quiet?"У стен тихо":w.enemy}</b><small>{quiet?"Заслон не выставлен. Потерь нет.":w.held?"Заслон выстоял.":w.damage?`Натиск не отбит. Дверь −${w.damage}.`:"Натиск не отбит. В этом столкновении дверь не пострадала."} {!quiet&&participants226(w.active)+ "."}
      {!!w.sabotagePercent&&" Подкоп ослабил натиск."}{time&&` Волна рассчитана позднее: ${time}.`}</small>
      {mine&&<small className="night230-rewards">Твой пост: {duties[mine.role]}. {rewardArt(mine.rewards)}{!!mine.equipment&&<span className="night234s-reward"><Goods code={mine.equipment} name={label(mine.equipment)}/></span>}{!!mine.xp&&` · опыт +${mine.xp}`}{!!mine.practice&&` · опыт профессии +${mine.practice}`}</small>}</span>
    </li>;
  };
  const next=nextWave230(watch);
  const pendingWaveTime=watch?.nextWave?.when?new Date(watch.nextWave.when).getTime():NaN;
  const sampledAt=(snapshot.serverTime??0);
  const delayed=sampledAt>0&&Number.isFinite(pendingWaveTime)&&pendingWaveTime<sampledAt;
  const selectedDuty=dutyCards.find(d=>d.code===(watch?.role??me.night_duty));
  const describeDuty=(d:typeof dutyCards[number])=>watch?.rewardsEnabled!==true&&d.code!=="SLEEP"?d.detail.split(" За полезный")[0]:d.detail;
  const preparation=watch&&<>
    <GameHeading title={hut.phase==="DAY"?"До темноты":"Ночная стража"} eyebrow={`Ночь ${watch.day}`} art={<img alt="" src="/assets/058/watch.png"/>}/>
    <section className="night226-copy night230-intro">
      <p>{hut.phase==="DAY"?"Укрепи избу и выбери ночной пост.":"За стеной слышны шаги. На рассвете станет ясно, что удалось сберечь."}</p>
      <p>Оставь героя у очага с назначением. Ночью можно быть офлайн. Сон без поста добровольный; отсутствие в сети не отнимает искры.</p>
      <p className="night230-next">{watch.clockPaused?<>Часы общины сверяются. Новые назначения и расчёт волн временно недоступны.</>:next?<>{delayed?"Ожидает расчёта волна":"Ближайшая волна"} <strong>{next}</strong></>:<>Волны наступают в 03:00, 13:00 и 21:00 МСК в ночные сутки.</>}</p>
      <p className="night230-post">Твой пост · <b>{dutyName}</b></p>
      {!!watch.pendingEvents?.length&&<GameButton tone="quiet" onClick={()=>document.querySelector(".night230-events")?.scrollIntoView({block:"start"})}>У очага ждёт твоего решения · {watch.pendingEvents.length}</GameButton>}
      {watch.morning&&<GameButton tone="quiet" onClick={()=>document.querySelector(".night226-morning")?.scrollIntoView({block:"start"})}>Утренняя сводка · ночь {watch.morning.day}</GameButton>}
      {watch.missedNight&&watch.missedNight.day!==watch.morning?.day&&<p className="night230-missing">Ночь {watch.missedNight.day}: не рассчитаны волны {watch.missedNight.missingHours.map(h=>String(h).padStart(2,"0")+":00").join(", ")} МСК. Плата, потери и награды за эти волны не начислены.</p>}
      {!watch.canPrepare&&!watch.clockPaused&&<small>Для назначения на рабочий пост вернись к очагу после обучения и лечения.</small>}
    </section>
  </>;
  const contributions=watch&&<>
    <section className="night230-prep">
      <h3>Что подготовлено</h3>
      <dl><div><dt>Древесина в ларь</dt><dd>{watch.given}</dd></div>
      <div><dt>Действия у печи</dt><dd>{watch.fuel}</dd></div>
      <div><dt>Ремонт двери</dt><dd>+{watch.repair}</dd></div></dl>
      <small>Это уже принятый вклад в запасы. Он не равен личной работе на назначенном посту.</small>
    </section>
    {!!watch.waves.length&&<section className="night230-waves"><h3>Что произошло этой ночью</h3>
      <ol>{[...watch.waves].sort((a,b)=>a.hour-b.hour).map(resolvedWave)}</ol></section>}
  </>;
  const morning=watch?.morning;
  const pendingEvents=watch?.pendingEvents??[];
  const eventReceipts=watch?.eventReceipts??[];
  const eventCards=watch&&(pendingEvents.length>0||eventReceipts.length>0||lastEvent)&&
    <section className="night230-events" aria-label="Ночные истории">
      <h3>Истории у ночного очага</h3>
      {lastEvent&&<article className="night230-receipt" aria-live="polite">
        <h4>{lastEvent.title}</h4><p>{lastEvent.text}</p>
        {!!amounts(lastEvent.changes,true)&&<p className="night230-rewards">{rewardArt(lastEvent.changes,true)}</p>}{!!lastEvent.xp&&<p>Опыт +{lastEvent.xp}</p>}{!!lastEvent.hpDelta&&<p>Здоровье {lastEvent.hpDelta>0?"+":"−"}{Math.abs(lastEvent.hpDelta)}</p>}
      </article>}
      {!!pendingEvents.length&&<p>Твой выбор ещё не сделан. Дозор не решает за тебя.</p>}
      {pendingEvents.map(event=><article key={event.id}>
        <h4>{event.title}</h4><p className="night230-scroll">{event.text}</p>
        {event.choices.map(choice=><GameButton key={choice.id} disabled={busy} tone="quiet"
          onClick={()=>void perform(()=>request<{snapshot:HutSnapshot;result:NightEventReceipt230}>("/night/event",token,{eventId:event.id,choiceId:choice.id}),result=>{setLastEvent(result);return ""})}>{choice.label}</GameButton>)}
      </article>)}
      {!!eventReceipts.filter(r=>r.id!==lastEvent?.id).length&&<HutFold title="Пережитые ночные события" badge={String(eventReceipts.filter(r=>r.id!==lastEvent?.id).length)}>
        {eventReceipts.filter(r=>r.id!==lastEvent?.id).map(r=><article className="night230-receipt" key={r.id}><h4>{r.title}</h4><p>{r.text}</p>
          {!!amounts(r.changes,true)&&<p className="night230-rewards">{rewardArt(r.changes,true)}</p>}{!!r.xp&&<p>Опыт +{r.xp}</p>}{!!r.hpDelta&&<p>Здоровье {r.hpDelta>0?"+":"−"}{Math.abs(r.hpDelta)}</p>}</article>)}
      </HutFold>}
    </section>;
  const morningCard=watch&&morning&&<article className="night226-morning" aria-label="Утренняя сводка">
    <img src="/assets/042/door.webp" alt=""/>
    <h3>На рассвете · ночь {morning.day}</h3>
    <p>{morning.result==="held"?"Дозор отразил натиск у избы.":morning.result==="strained"?"К рассвету стало ясно: не весь натиск удалось отбить.":morning.result==="raids"?"Отряд выходил в ночной рейд.":"Дозор не собрался."}</p>
    <p>Отражено волн: {morning.protected} из {morning.waves.filter(w=>w.threat>0||w.active>0).length} · повреждения двери: {morning.damage}. Припасы избы не разграблены.</p>
    {!!morning.missingHours.length&&<p className="night230-missing">Не рассчитаны волны {morning.missingHours.map(h=>String(h).padStart(2,"0")+":00").join(", ")} МСК. Для них нет начисленных потерь или наград.</p>}
    <ol className="night230-wave-list">{[...morning.waves].sort((a,b)=>a.hour-b.hour).map(resolvedWave)}</ol>
    <div className="night230-personal">
      <h4>Твоя часть ночи</h4>
      {myMorning?<><p>Вклад в оборону: {myMorning.score} · ремонт двери +{myMorning.repair} · древесина {myMorning.given}.
      {!!myMorning.sabotage&&" Подкоп ослабил нападавших."}</p>
      {!!myMorning.roleWaves&&Object.keys(myMorning.roleWaves).length>0&&<p>{Object.entries(myMorning.roleWaves).map(([role,n])=>`${duties[role as NightDuty]} · волн: ${n}`).join("; ")}</p>}
      {!!amounts(myMorning.rewards)&&<p className="night230-rewards">Получено: {rewardArt(myMorning.rewards)}</p>}
      {!!myMorning.xp&&<p className="night230-rewards">Опыт +{myMorning.xp}</p>}
      {!!myMorning.practice&&<p className="night230-rewards">Опыт профессий +{myMorning.practice}</p>}
      {!!myMorning.equipment?.length&&<p className="night230-rewards">Снаряжение: {myMorning.equipment.map(k=><span className="night234s-reward" key={k}><Goods code={k} name={label(k)}/></span>)}</p>}
      {myMorning.buffy245?.map((line,i)=><p key={i}>{line}</p>)}
      {!!myMorning.events?.length&&<p>Ночные встречи: {myMorning.events.length}. Решения и записи можно найти в разделе «Истории у ночного очага».</p>}
      {myMorning.rewards!==undefined&&!Object.keys(myMorning.rewards).length&&!myMorning.xp&&!myMorning.practice&&!myMorning.equipment?.length&&<small>Личная награда не начислена.</small>}</>:<p>Личной работы на посту не отмечено. Награды за участие нет.</p>}
    </div>
    <p>Израсходовано на подготовку: {amounts(morning.spent)||"ничего"}.</p>
    {!!morning.participants.length&&<HutFold title="Кто помогал" badge={String(morning.participants.length)}>{morning.participants.map(p=><div className="night230-member" key={p.id}><b>{p.name}</b><span>{duties[p.role]} · вклад: {p.score}</span>
      {!!p.roleWaves&&Object.keys(p.roleWaves).length>0&&<small>{Object.entries(p.roleWaves).map(([role,n])=>`${duties[role as NightDuty]}: ${n}`).join(" · ")}</small>}</div>)}</HutFold>}
    {!!morning.raids.length&&<HutFold title="Ночные рейды" badge={String(morning.raids.length)}>{morning.raids.map((r,i)=><p key={i}>{r.boss} · {r.victory?"победа":"отступление"} · {participants226(r.members.length)}</p>)}</HutFold>}
    {watch.community&&<p>Долина · {watch.community.heldHuts} из {huts226(watch.community.watchHuts)} с дозором удержали заслон · {participants226(watch.community.activePeople)} · рейдов с победой {watch.community.raidVictories}.</p>}
    <p><b>Дальше:</b> {hut.door_hp<hut.door_max_hp?"почини дверь в разделе «Изба» и подготовь дозор.":"пополни запас топлива к следующей ночи."}</p>
  </article>;
  return <section className="council097-duty">
    {preparation}
    {hut.phase === "DAY"&&!watch ? <Peddler168 busy={busy} feedback={feedback} purchase={(code,stock)=>perform(()=>gameApi.trade(token,code,hut.day_number,stock),result=>result.message)}/> : <>
      {!watch&&<GameHeading title="Ночная стража" art={<img alt="" src="/assets/058/watch.png"/>}/>}
      <div className="duty-board" role="group" aria-label="Дежурство" aria-busy={busy}>
        {dutyCards.map(({code,image,summary}) => {
          const selected=(watch?.role??me.night_duty)===code;
          return <GameButton className="duty-card" key={code} disabled={busy||!!watch?.clockPaused||!!watch&&!watch.canPrepare&&code!=="SLEEP"} aria-pressed={selected}
            data-duty={code} onClick={()=>{if(!selected)void perform(() => gameApi.nightDuty(token,code,watch?.day,hut.world_flags.community_rev??0), result=>result.duty_label)}}>
            <img src={"/assets/"+image} alt=""/>
            <span className="duty-card-text"><strong>{duties[code]}</strong><small>{summary}</small>
              {selected&&<span className="duty-mark">✓ {code==="SLEEP"?"Без поста":"Назначено"}</span>}</span>
          </GameButton>
        })}
      </div>
      {watch&&selectedDuty&&<p className="night230-duty-explanation">{describeDuty(selectedDuty)}</p>}
      {contributions}
      {watch&&<HutFold title="Что даёт каждый пост">{dutyCards.map(d=><div key={d.code} className="night230-duty-details"><b>{duties[d.code]}</b><p>{describeDuty(d)}</p></div>)}<p>Редкие материалы дозора можно также изготовить в мастерской из найденных материалов. Ночное дежурство необязательно.</p></HutFold>}
      {eventCards}
      {morningCard}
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
