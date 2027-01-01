import React,{useEffect,useMemo,useRef,useState} from "react";
import {gameApi,request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {isForeground136,subscribeForeground136,useForeground136} from "../lifecycle/foreground136";
import {EquipmentHero097} from "../ui/EquipmentHero097";
import {wardrobeKit179e} from "../ui/wardrobe179e";
import {inventoryArt} from "../ui/InventoryArt080";
import {GameButton,GameHeading,GameMedallion,GameMeter,GameNotice,GameWindow} from "../ui/GameUi096";
import {TravelIcon} from "../ui/TrailIcon095";
import {openEquipment093,openFerryOath211} from "../ui/modalIntent128";
import {cleanse201,lastFerry210,commit201,edit201,freePointForm201,getProfile201,countForm201,hourForm201,operation201,pointForm201,preview201,statDescriptions201,total201,
 type AllocationPreview201,type CharacterProfile201,type Delta201,type Stat201} from "./profile201";
import "./character201.css";
import {guideKnown230,rememberGuide230} from "./progress230Model";

export default function Character201(){
 const token=useGameStore(s=>s.token),player=useGameStore(s=>s.snapshot?.me);
 const setModal=useGameStore(s=>s.setActiveModal),foreground=useForeground136();
 const [profile,setProfile]=useState<CharacterProfile201>();
 const [delta,setDelta]=useState<Delta201>({});
 const [quoted,setQuoted]=useState<AllocationPreview201>();
 const [operation,setOperation]=useState<string>();
 const [status,setStatus]=useState<"idle"|"loading"|"preview"|"posting">("loading");
 const [failure,setFailure]=useState(""),[notice,setNotice]=useState(""),[detail,setDetail]=useState<Stat201>();
 const live=useRef(true),pending=useRef(false),requestRef=useRef<AbortController>();
 const committed=useRef(false);
 const [guideSeen,setGuideSeen]=useState(()=>guideKnown230(player?.id)),[guideSending,setGuideSending]=useState(false),[guideError,setGuideError]=useState(false);
 useEffect(()=>{setGuideSeen(guideKnown230(player?.id));setGuideSending(false);setGuideError(false);},[player?.id]);
 async function acknowledgeGuide(){
  if(!token||guideSending)return;
  const viewer=player?.id;
  const same=()=>live.current&&useGameStore.getState().token===token&&useGameStore.getState().snapshot?.me.id===viewer;
  setGuideSending(true);setGuideError(false);
  try{
   const ack=await request<{guideSeen:boolean}>("/v201/character/guide",token,{});
   if(same()){if(ack.guideSeen===true){rememberGuide230(viewer);setGuideSeen(true);void useGameStore.getState().refreshSnapshot223();}else setGuideError(true);}
  }catch{if(same())setGuideError(true);}
  finally{if(same())setGuideSending(false);}
 }

 const [cure,setCure]=useState<{curse:string;name:string;method:string;label:string;cost?:string;revision:number;operation:string}>();
 const [cureAttempt,setCureAttempt]=useState(false);
 const [ferryConfirm,setFerryConfirm]=useState<{action:"arm"|"cancel"|"pay";label:string;revision:number;operation:string}>();
 const [ferryAttempt,setFerryAttempt]=useState(false);

 useEffect(()=>{live.current=true;return()=>{live.current=false;requestRef.current?.abort();requestRef.current=undefined;pending.current=false};},[]);
 async function refresh(){
  if(!token||pending.current)return;
  requestRef.current?.abort();const c=new AbortController();requestRef.current=c;
  pending.current=true;setStatus("loading");setFailure("");setNotice("");
  try{
   const p=await getProfile201(token,c.signal);
   if(!live.current||c.signal.aborted)return;
   setProfile(p);setDelta({});setQuoted(undefined);setOperation(undefined);committed.current=false;setCure(undefined);setCureAttempt(false);setFerryConfirm(undefined);setFerryAttempt(false);
  }catch(e){if(live.current&&!c.signal.aborted)setFailure(e instanceof Error?e.message:"Сведения недоступны.");}
  finally{if(requestRef.current===c){pending.current=false;if(live.current)setStatus("idle");}}
 }
 useEffect(()=>{
  if(token&&player?.fate201_enabled===true)void refresh();
  return()=>{requestRef.current?.abort();requestRef.current=undefined;pending.current=false};
 },[token,player?.id,player?.fate201_enabled]);
 const wakeProfile=useRef<()=>void>(()=>{});
 wakeProfile.current=()=>{
  if(isForeground136()&&navigator.onLine&&!pending.current&&!Object.keys(delta).length&&!quoted&&!cure&&!ferryConfirm)void refresh();
 };
 useEffect(()=>{
  const wake=()=>wakeProfile.current();
  const dispose=subscribeForeground136(wake);window.addEventListener("online",wake);
  return()=>{dispose();window.removeEventListener("online",wake);};
 },[token,player?.id]);
 // Foreground remount intentionally releases all atlas leases while hidden.
 // The immutable local point selection stays in memory, no request while hidden.
 const apparent=profile?.appearance,preset=apparent?.appearance?.preset??apparent?.preset??player?.appearance?.preset;
 const gender=apparent?.gender??player?.gender;
 const kit=useMemo(()=>wardrobeKit179e((player?.inventory??[]).filter(i=>!(profile?.weaponDisabled&&i.category==="WEAPON"&&i.equipped_slot==="MAIN_HAND"))),[player?.inventory,profile?.weaponDisabled]);
 function edit(id:Stat201,n:number){
  if(!profile||pending.current||quoted||cure||ferryConfirm)return;
  setFailure("");setNotice("");setDelta(d=>edit201(profile,d,id,n));
 }
 const spent=total201(delta);
 const busy=status!=="idle";
 async function inspect(){
  if(!token||!profile||!spent||pending.current||quoted||cure||ferryConfirm)return;
  const c=new AbortController();requestRef.current?.abort();requestRef.current=c;
  pending.current=true;setStatus("preview");setFailure("");
  try{
   const q=await preview201(token,profile,delta,c.signal);
   if(!live.current||c.signal.aborted)return;
   setQuoted(q);setOperation(operation201());committed.current=false;
   setNotice("");
  }catch(e){if(live.current&&!c.signal.aborted)setFailure(e instanceof Error?e.message:"Не удалось проверить очки.");}
  finally{if(requestRef.current===c){pending.current=false;if(live.current)setStatus("idle");}}
 }
 function cancel(){
  if(pending.current||committed.current)return;
  setQuoted(undefined);setOperation(undefined);setDelta({});setFailure("");setNotice("");
 }
 async function commit(){
  if(!token||!quoted||!operation||pending.current)return;
  pending.current=true;committed.current=true;setStatus("posting");setFailure("");
  try{
   // Preserve the SAME operation, revision, delta, and quote on retry.
   // Never silently create a second allocation request after transport loss.
   const p=await commit201(token,quoted,operation);
   if(!live.current)return;
   setProfile(p);setDelta({});setQuoted(undefined);setOperation(undefined);committed.current=false;
   void useGameStore.getState().refreshSnapshot223();
   setNotice("Характеристики сохранены.");
  }catch(e){
   if(live.current)setFailure((e instanceof Error?e.message:"Ответ потерян.")+" Повтори подтверждение той же записи или обнови сведения.");
  }finally{pending.current=false;if(live.current)setStatus("idle");}
 }
 async function performCure(){
  if(!token||!cure||pending.current)return;
  pending.current=true;setCureAttempt(true);setStatus("posting");setFailure("");setNotice("");
  try{
   const p=await cleanse201(token,cure.revision,cure.operation,cure.curse,cure.method);
   // Cure changes native appearance/weapon availability across the hut and wardrobe.
   // Refresh the actual snapshot rather than fabricate or mutate the saved identity.
   const expected=player?.id;
   void gameApi.getSnapshot(token).then(s=>{const current=useGameStore.getState();if(current.token===token&&current.snapshot?.me.id===expected&&s.me.id===expected)useGameStore.getState().publishSnapshot223(s)}).catch(()=>{/* The committed profile remains authoritative. */});
   if(!live.current)return;
   setProfile(p);setDelta({});setCure(undefined);setCureAttempt(false);setNotice("Обряд завершён.");
  }catch(e){if(live.current)setFailure((e instanceof Error?e.message:"Ответ потерян.")+" Повтори подтверждение или обнови сведения.");}
  finally{pending.current=false;if(live.current)setStatus("idle");}
 }
 async function performFerry(){
  if(!token||!ferryConfirm||pending.current)return;
  pending.current=true;setFerryAttempt(true);setStatus("posting");setFailure("");setNotice("");
  try{
   const p=await lastFerry210(token,ferryConfirm.revision,ferryConfirm.operation,ferryConfirm.action);
   const expected=player?.id;
   void gameApi.getSnapshot(token).then(s=>{const current=useGameStore.getState();if(current.token===token&&current.snapshot?.me.id===expected&&s.me.id===expected)useGameStore.getState().publishSnapshot223(s)}).catch(()=>{});
   if(!live.current)return;
   setProfile(p);setFerryConfirm(undefined);setFerryAttempt(false);setNotice("Сделка записана.");
  }catch(e){if(live.current)setFailure((e instanceof Error?e.message:"Ответ потерян.")+" Повтори подтверждение той же сделки или обнови сведения.");}
  finally{pending.current=false;if(live.current)setStatus("idle");}
 }
 if(player?.fate201_enabled!==true||!token)return null;
 const sleeping251=!!player.sleeping251;
 const statusText=profile&&profile.nextXp===null?"Достигнут предел развития":null;
 const xpValue=profile?Math.max(0,profile.xp-profile.levelBaseXp):0;
 const xpMax=profile&&profile.nextXp!==null?profile.nextXp-profile.levelBaseXp:0;
 const remaining=profile?profile.unspent-spent:0;
 return <GameWindow label="Персонаж" onClose={()=>setModal("NONE")} canClose={status!=="posting"} className="character201 inv080" data-fate201-character>
  {close=><section className="character201-body">
    <GameHeading title={player.name||"Герой"} eyebrow="ПЕРСОНАЖ">
      <GameMedallion aria-label="Закрыть" className="wax-close" icon={<TravelIcon name="close"/>} onClick={close} disabled={status==="posting"}/>
    </GameHeading>
    <div className="character201-overview">
      <div className="character201-model kit" aria-label="Текущая экипировка героя">
       {foreground&&profile?<EquipmentHero097 preset={preset} gender={gender} key={preset+":"+gender}
        silhouette={inventoryArt("equipment_body_silhouette")} kit={kit}/>:<div className="character201-paused" aria-hidden="true"/>}
      </div>
      <div className="character201-summary">
       {profile?<>
        <p className="character201-level"><strong>{profile.level}</strong> <span>уровень</span></p>
        <p className="character201-xp"><span>Опыт</span><b>{profile.xp}</b></p>
        {profile.nextXp!==null?<><meter className="character201-xpbar" min={0} value={xpValue} max={Math.max(1,xpMax)} aria-label="Опыт до следующего уровня"/><p className="character201-next">До {profile.level+1}-го: <b>{profile.nextXp-profile.xp}</b></p></>:<p className="character201-next">{statusText}</p>}
        <div className="character201-vitals" aria-label="Состояние героя">
          <GameMeter label="Здоровье" value={player.hp} max={player.max_hp} kind="health"/>
          <GameMeter label="Силы" value={player.stamina} max={player.max_stamina} kind="energy"/>
        </div>
        <GameButton className="character201-equipment" tone="quiet" onClick={openEquipment093} disabled={busy||!!quoted||!!cure||!!ferryConfirm}>Снаряжение</GameButton>
       </>:<p role="status">{status==="loading"?"Вспоминаем путь героя…":"Сведения героя недоступны"}</p>}
      </div>
    </div>
    {profile?.curses.some(c=>c.recoveryPath==="ferry_oath211")&&<div className="character201-oath211" data-ferry-oath211>
      <strong>Обет у переправы</strong><p>{profile.curses.find(c=>c.recoveryPath==="ferry_oath211")?.description}</p>
      {player.fate201_tale_active?<small>Сначала закончи текущее предание.</small>:<GameButton tone="quiet" disabled={sleeping251||busy||!!quoted||!!cure||!!ferryConfirm||!!spent} onClick={openFerryOath211}>Открыть «Обратный перевоз»</GameButton>}
    </div>}
    {profile&&<div className="character201-state" aria-label="Состояния и наговоры">
     {(player.has_chill||player.sparks153?.spirit||profile.weaponDisabled||profile.conditions?.length||profile.curses.length||Boolean(player.sparks153?.heavyWoundUntil&&player.sparks153.heavyWoundUntil>player.sparks153.now))?
      <details><summary>Состояние героя <span>{profile.curses.length?profile.curses.length+" "+countForm201(profile.curses.length,["проклятие","проклятия","проклятий"]):"Подробнее"}</span></summary>
       <div className="character201-state-list">
        {player.has_chill&&<span>Озноб</span>}
        {player.sparks153?.heavyWoundUntil&&player.sparks153.heavyWoundUntil>player.sparks153.now&&<span>Тяжёлая рана</span>}
        {player.sparks153?.spirit&&<span>Дух</span>}
        {profile.weaponDisabled&&<span>Оружие недоступно</span>}
        {profile.conditions?.map(c=><span key={c.code}>{c.name}</span>)}
        {profile.curses.map((c,i)=><div className="character201-curse" key={c.code??i}>
         <strong>{c.name}</strong>
         {c.remainingHours!==undefined&&<small>Осталось {Math.ceil(c.remainingHours)} {hourForm201(Math.ceil(c.remainingHours))}</small>}
         {c.description&&<p>{c.description}</p>}
         {c.cureMethods?.map(m=><div className="character201-method" key={m.id}>
          {m.available&&c.code?<GameButton disabled={sleeping251||busy||!!quoted||!!cure||!!ferryConfirm||!!spent} onClick={()=>setCure({curse:c.code!,name:c.name,method:m.id,label:m.label,cost:m.cost,revision:profile.revision,operation:operation201()})}>{m.label}</GameButton>:<span>{m.label}</span>}
          {m.cost&&<small>{m.cost}</small>}
         </div>)}
        </div>)}
       </div>
      </details>:<p className="character201-clear">Нет известных состояний и проклятий</p>}
     {profile.magic&&<details><summary>Наговор <span>{profile.magic.name}</span></summary>
      <div className="character201-state-list">{profile.magic.weaponName&&<span>{profile.magic.weaponName}</span>}
       {profile.magic.description&&<p>{profile.magic.description}</p>}{profile.magic.mode&&<small>{profile.magic.mode}</small>}{profile.magic.cost&&<small>Цена: {profile.magic.cost}</small>}<small>{profile.magic.available?"Наговор готов":"Сейчас недоступен"}</small>
      </div></details>}
     {profile.lastFerry210&&<details data-last-ferry210><summary>Последний перевоз <span>{profile.lastFerry210.status==="owed"?"Долг":profile.lastFerry210.status==="armed"?"Подготовлен":"Опытная услуга"}</span></summary>
      <div className="character201-state-list">
       <p>Только добровольная обычная охота. При гибельном исходе возможен возврат тяжело раненым, без победы и с долгом. Сюжетная гибель и боссы не защищены.</p>
       <small>Цена при спасении: {profile.lastFerry210.useCost}, силы до нуля, прочность −{profile.lastFerry210.wearPercent}% от максимума сверх обычной потери.</small>
       <small>Расчёт долга: {profile.lastFerry210.debtCost}. Долг остаётся даже без весла.</small>
       {profile.lastFerry210.reason&&<small>{profile.lastFerry210.reason}</small>}
       {([['arm','Подготовить перевоз',profile.lastFerry210.canArm],['cancel','Отменить подготовку',profile.lastFerry210.canCancel],['pay','Уплатить долг',profile.lastFerry210.canPay]] as const).filter(x=>x[2]).map(([action,label])=><GameButton key={action} data-last-ferry-action={action} disabled={sleeping251||busy||!!quoted||!!cure||!!ferryConfirm||!!spent} onClick={()=>setFerryConfirm({action,label,revision:profile.revision,operation:operation201()})}>{label}</GameButton>)}
      </div></details>}
     {!!profile.legacyCredit?.points&&<details className="character201-legacy"><summary>Прежний путь <span>+{profile.legacyCredit.points} {pointForm201(profile.legacyCredit.points)}</span></summary><ul>{profile.legacyCredit.labels.map((x,i)=><li key={i}>{x}</li>)}</ul></details>}
    </div>}
    {ferryConfirm&&<div className="character201-cure" role="region" aria-label="Подтверждение сделки перевозчика"><strong>{ferryConfirm.label}</strong><p>{ferryConfirm.action==="pay"?profile?.lastFerry210?.debtCost:ferryConfirm.action==="arm"?"Оплата только при фактическом спасении на обычной охоте.":"Без оплаты."}</p><div className="character201-actions"><GameButton disabled={busy||ferryAttempt} onClick={()=>setFerryConfirm(undefined)}>Отмена</GameButton><GameButton tone="primary" disabled={sleeping251||busy} onClick={()=>void performFerry()}>{ferryAttempt?"Повторить":"Подтвердить"}</GameButton></div></div>}
    {cure&&<div className="character201-cure" role="region" aria-label="Подтверждение очищения"><strong>{cure.name}: {cure.label}</strong>{cure.cost&&<p>{cure.cost}</p>}<div className="character201-actions"><GameButton disabled={busy||cureAttempt} onClick={()=>setCure(undefined)}>Отмена</GameButton><GameButton tone="primary" disabled={sleeping251||busy} onClick={()=>void performCure()}>{cureAttempt?"Повторить":"Подтвердить"}</GameButton></div></div>}
    {profile&&<>
     {profile.earned>0&&!guideSeen&&!player.fate230_progress?.guideSeen&&player.onboarding_step>=5&&<aside className="character201-guide230" data-guide230-character>
        <strong>Твой путь и развитие</strong>
        <p>За настоящие дела и приключения приходит опыт. С новым уровнем появляются очки развития; отдельные вехи пути тоже могут принести очки.</p>
        <p>Нажми на название характеристики, чтобы узнать её пользу. Знаки + и − меняют только пробный выбор. «Проверить очки», затем «Подтвердить» закрепляют распределение.</p>
        <GameButton onClick={()=>void acknowledgeGuide()} disabled={guideSending} data-guide230-ack>{guideSending?"Записываем…":"Понятно"}</GameButton>
        {guideError&&<small role="status">Памятка пока не отмечена. Можно повторить позже.</small>}
     </aside>}
     <section className="character201-stats" aria-label="Характеристики">
      <header><h3>Характеристики</h3><span className="character201-points"><strong data-character201-free>{remaining}</strong> {freePointForm201(remaining)}</span></header>
      {profile.homeBenefits266&&<div className="character201-home-benefits" data-home-benefits266><strong>У очага сейчас</strong><small>Разум: качество ремесла +{profile.homeBenefits266.craftQuality} · Выносливость: +1 сила за {profile.homeBenefits266.staminaRestSeconds} с пассивного отдыха.</small><small>Это действующий вклад, до пробного распределения и без случайных бонусов изделия.</small></div>}
      {profile.stats.map(s=>{
       const n=delta[s.id]??0,des=statDescriptions201[s.id];
       const benefit=trialBenefit683(s.id,s.allocated,n,s.effective===s.value);
       return <React.Fragment key={s.id}><div className="character201-stat" data-character201-stat={s.id}>
        <button className="character201-info" aria-expanded={detail===s.id} onClick={()=>setDetail(detail===s.id?undefined:s.id)}>{des.title}<span aria-hidden="true"> ·</span></button>
        <output aria-label={des.title+" значение"}>{s.value+n}{n>0&&<small>+{n}</small>}{s.effective!==undefined&&s.effective!==s.value&&<small className="character201-effective" title="Действующее значение без предварительного распределения">сейчас {s.effective}</small>}</output>
        <GameButton aria-label={des.title+": убрать очко"} onClick={()=>edit(s.id,-1)} disabled={!n||busy||!!quoted||!!cure||!!ferryConfirm}>−</GameButton>
        <GameButton aria-label={des.title+": добавить очко"} onClick={()=>edit(s.id,1)} disabled={remaining<=0||s.value+n>=profile.maxStat||busy||!!quoted||!!cure||!!ferryConfirm}>+</GameButton>
       </div>{detail===s.id&&<p className="character201-description">{des.short}</p>}
       {benefit&&<p className="character201-description" role="status">{benefit}</p>}</React.Fragment>;
      })}
     </section>
     <div className="character201-footer">
      {quoted?<><p className="character201-preview" role="status">Распределяем {spent} {pointForm201(spent)}. Свободно после подтверждения: {quoted.unspent}.</p>
       <div className="character201-actions"><GameButton onClick={cancel} disabled={busy||committed.current}>Отмена</GameButton><GameButton tone="primary" data-character201-confirm disabled={busy} onClick={()=>void commit()}>{committed.current?"Повторить подтверждение":"Подтвердить"}</GameButton></div></>:
       <div className="character201-actions"><GameButton disabled={!spent||busy||!!cure||!!ferryConfirm} onClick={cancel}>Сбросить выбор</GameButton><GameButton tone="primary" data-character201-preview disabled={!spent||busy||!!cure||!!ferryConfirm} onClick={()=>void inspect()}>Проверить очки</GameButton></div>}
      {notice&&<GameNotice>{notice}</GameNotice>}
     </div>
    </>}
    <GameButton data-fate201-open-tale icon={<TravelIcon name="note"/>} onClick={()=>setModal("TALE201")} disabled={sleeping251||busy||!!quoted||!!cure||!!ferryConfirm}>{player.fate201_tale_active?"Продолжить предание":player.fate215_discovery?"Предания":(player.fate209_enabled||player.fate212_enabled)?"Большие предания":player.fate201_tale_saved?"Запись предания":"Люди в волчьих шкурах"}</GameButton>
    {failure&&<div className="character201-feedback"><GameNotice tone="danger">{failure}</GameNotice><GameButton disabled={busy} onClick={()=>void refresh()}>Обновить сведения</GameButton></div>}
  </section>}
 </GameWindow>;
}

// Base contribution only. Never present it as final damage or a predicted roll.
export function trialBenefit683(stat:Stat201,allocated:number,extra:number,unmodified:boolean){
 if(!extra||!unmodified)return null;
 const label=stat==="strength"?"Урон карт оружия":stat==="dexterity"?"Блок защитных карт":stat==="intellect"?"Качество при изготовлении":null;
 if(!label)return null;
 const cap=stat==="intellect"?3:2;
 const tier=(n:number)=>Math.min(cap,Math.floor(n/6));
 const old=tier(allocated),next=tier(allocated+extra);
 if(old===next)return null;
 return label+" · базовая прибавка после подтверждения: +"+old+" → +"+next+".";
}
