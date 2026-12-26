import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {BattleAdvice161} from "../ui/BattleAdvice161";
import type {ProjectedGear161,ProjectedPiece161} from "../ui/battleAdviceModel161";
import {lazy,Suspense,useCallback,useEffect,useState,type ReactNode} from "react";
import {Art157a} from "../art/Art157a";
import {useGameStore} from "../store/useGameStore";
import {leshyArt179,leshyProfile179} from "../combat061/leshy179";
import {canonicalHero179} from "../combat061/HeroBody179";
import {Goods,itemName} from "../ui/Artwork";
import {contentAsset147} from "../art/contentAssets147";
import {GameButton,GameMedallion,GameMeter} from "../ui/GameUi096";
import {TrailContour095,type TrailIconName} from "../ui/TrailIcon095";
import {commandCoop157,hideCoop157,inviteCoop157,isCoopOpen157,refreshCoop157,reopenCoop157,useCoop157,type CoopAction,type CoopSession,type Hero} from "./session";
import "./duo.css";
import "../combat061/leshy179.css";

const Stage=lazy(()=>import("./DuoStage157"));
const labels:Record<CoopAction,string>={accept:"Принять бой",decline:"Отказаться",cancel:"Отозвать зов",attack:"Удар",defend:"Защита",cover:"Прикрыть",distract:"Отвлечь",aid:"Помочь",free:"Освободить",retreat:"Отойти",incantation:"Наговор"};
const intents:Record<string,string>={heavy:"Тяжёлый замах",strike:"Быстрый выпад",brace:"Защитная стойка"};
const endings:Record<CoopSession["status"],string>={active:"",invited:"",victory:"Победа",defeat:"Поражение",retreated:"Отступление",expired:"Бой завершён по таймауту",declined:"Приглашение отклонено",cancelled:"Приглашение отменено"};
const actionArt:Record<CoopAction,[asset:string,fallback:TrailIconName]>={
 accept:["15_accept","hand"],decline:["16_decline","close"],cancel:["07_back","back"],
 attack:["03_blade","blade"],defend:["16_defence_active","hand"],cover:["01_cover","hand"],
 distract:["07_distract","ear"],aid:["04_bandage","flask"],free:["03_rescue","hand"],retreat:["10_retreat_together","back"], incantation:["03_blade","blade"],
};
const emblem=(name:string,fallback?:TrailIconName)=> <Art157a name={name} fallback={fallback?<TrailContour095 name={fallback}/>:null}/>;

function DuoStats({hero:h,mine,leshy=false}:{hero:Hero;mine:boolean;leshy?:boolean}){
 const preset=leshy?canonicalHero179(h.art?.model,h.art?.preset):undefined;
 // A current public kit projects actual native wear (no client inference).
 // Legacy entry art remains a labelled fallback, not reported as current.
 const kit=h.renderKit??h.art;
 const pieces=[kit?.weapon,kit?.shield,...(kit?.armor??[]),...(h.renderKit?.visualAccessories??[])].filter((p):p is NonNullable<typeof p>=>!!p).filter((p,i,all)=>all.findIndex(q=>q.code===p.code&&(q.slot===p.slot||!q.slot||!p.slot))===i);
 const status=h.defeated?"Поражение":h.retreated?"Отступление":h.down?"Нужна помощь":undefined;
 const mark=h.defeated||h.down?"13_partner_down":!h.retreated&&h.hp*2<h.maxHp?"12_partner_wounded":undefined;
 return <div className="duo157-vitals" aria-label={h.name}>
  <div className="duo157-hero-name">
   {mark&&<span className="duo157-emblem" title={status??"Мало здоровья"}>{emblem(mark)}</span>}
   {preset&&<img className="duo179-identity" src={contentAsset147(savedHeroPortrait180(preset)??("/assets/0.3.0/portraits/portrait_"+preset.slice(7,-2)+".png"))} alt="" onError={e=>e.currentTarget.hidden=true}/>}<b title={h.name}>{h.name}</b>{mine&&<span>Ты</span>}
  </div>
  {status?<div className="duo157-hero-status">{status}</div>:<>
   <GameMeter label="Здоровье" kind="health" value={h.hp} max={h.maxHp}/>
   <GameMeter label="Силы" kind="energy" value={h.stamina} max={h.maxStamina}/>
   {h.rooted&&<small className="leshy179-root">Связан корнями</small>}{h.opening&&<small>Открытие для удара</small>}
  </>}
  {leshy&&<div className="duo179-kit" aria-label={h.renderKit?"Текущая экипировка, отдельно от облика":"Экипировка при входе в бой, отдельно от облика"}>
    {pieces.length?<><small className="duo179-kit-label">{h.renderKit?"Комплект":"При входе"}</small>{pieces.map((p,i)=><span className="duo179-kit-piece" data-entry-kit-code={p.code} key={p.code+":"+i} role="img" aria-label={itemName(p.code)} title={itemName(p.code)+(h.renderKit?` · прочность ${p.condition}`:"")}><Goods code={p.code} variant={p.visualVariant189} name={p.name}/></span>)}</>:<small>Без снаряжения</small>}
  </div>}
 </div>;
}
function DuoIntent({session:s,live}:{session:CoopSession;live:boolean}){
 const boss=s.foe==="story_gatekeeper"||s.foe==="leshy_bonebreaker";
 const danger=["heavy","leshy_stomp","leshy_root_crush","leshy_shatter","leshy_ravage","leshy_root_grab"].includes(s.intent);
 const mark=s.status==="victory"?"19_battle_victory":s.status==="defeat"?"20_battle_defeat":
  s.status==="retreated"?"10_retreat_together":!live?undefined:
  danger?"17_enemy_rage":s.intent==="brace"?"16_defence_active":"11_enemy_target";
 return <div className="duo157-intent" data-danger={live&&danger||undefined}>
  {mark&&<span className="duo157-emblem">{emblem(mark)}</span>}
  <b>{live?(s.intentLabel??intents[s.intent]??s.intent):endings[s.status]}</b>
  {live&&<>
   <span className="duo157-enemy-life" aria-label={`Здоровье противника: ${s.enemyHp} из ${s.enemyMaxHp}`}>{s.enemyHp}/{s.enemyMaxHp}</span>
   <span className="duo157-round" aria-label={`Раунд ${s.round}`}>Р. {s.round}</span>
   {boss&&<span className="duo157-phase" aria-label={s.phaseLabel??`Фаза босса ${s.phase}`} title={s.phaseLabel}>{emblem("18_boss_phase")}<span>{["I","II","III"][s.phase-1]??s.phase}</span></span>}
  </>}
 </div>;
}

export function DuoInvite157({disabled}:{disabled:boolean}){
 const token=useGameStore(s=>s.token), {enabled,peers,session,busy,error}=useCoop157();
 const [open,setOpen]=useState(false);
 useEffect(()=>{if(token)void refreshCoop157(token)},[token]);
 if(!token||!enabled)return null;
 return <section className="duo157-invite">
 <GameButton icon={emblem("14_invite","hand")} data-coop157-invite-open disabled={disabled||busy} aria-expanded={open} onClick={()=>{if(isCoopOpen157(session)){reopenCoop157();return;}setOpen(!open);if(!open)void refreshCoop157(token)}}>Позвать напарника</GameButton>
 {open&&!isCoopOpen157(session)&&<><p>Поражение может стоить искры. Напарник сам подтверждает участие.</p>
 {peers?.length?peers.map(p=><GameButton icon={emblem("17_partner","hand")} key={p.id} data-coop157-invite={p.id} disabled={disabled||busy} onClick={()=>void inviteCoop157(token,p.id)}>{p.name}</GameButton>):<p>Пока нет доступных напарников.</p>}
 {error&&<p role="alert">{error}</p>}</>}
 </section>;
}
export function DuoHost157(){
 const token=useGameStore(s=>s.token);
 const {session,visible,busy,error}=useCoop157();
 const [retreat,setRetreat]=useState(false);
 const [readySession,setReadySession]=useState("");
 const [expiredSession,setExpiredSession]=useState("");
 const [artAttempt,setArtAttempt]=useState(0);
 const retryArt=useCallback(()=>{setExpiredSession("");setReadySession("");setArtAttempt(a=>a+1)},[]);
 const onArtReady=useCallback((ready:boolean)=>{if(ready&&session?.id)setReadySession(session.id);},[session?.id]);
 const artLoading=!!session&&visible&&leshyArt179&&session.foe===leshyProfile179&&session.status==="active"&&readySession!==session.id&&expiredSession!==session.id;
 useEffect(()=>{
  if(!visible||session?.status!=="active"){setReadySession("");setExpiredSession("");return;}
  if(!artLoading||!session?.id)return;
  const timer=window.setTimeout(()=>setExpiredSession(session.id),4500);return()=>window.clearTimeout(timer);
 },[visible,session?.id,session?.status,artLoading]);
 useEffect(()=>setRetreat(false),[session?.id,session?.round,visible]);
 if(!token||!session)return null;
 if(!visible)return isCoopOpen157(session)?<GameButton className="duo157-open" icon={emblem("17_partner","hand")} onClick={reopenCoop157}>Совместный бой</GameButton>:null;
 const pending=session.status==="invited", live=session.status==="active";
 const actions:CoopAction[]=pending?(session.role==="recipient"?["accept","decline"]:["cancel"]):live&&!session.ownReady?session.canAct??[]:[];
 const other=session.heroes.find((_,i)=>i!==session.heroIndex);
 const mine=session.heroes[session.heroIndex];
 const personalResult=mine&&!mine.retreated&&(session.status==="victory"||session.status==="defeat")?(mine.defeated?"defeat":session.status):undefined;
 // Partner art is the initial visual kit, not post-turn durability. Never report old percentages as final wear.
 const piece=(p:ProjectedPiece161|null|undefined)=>p==null?p:{...p,condition:undefined};
 const adviceGear:ProjectedGear161|undefined=mine?.art?{weapon:piece(mine.art.weapon),shield:piece(mine.art.shield),
   armor:mine.art.armor?.map(p=>({...p,condition:undefined}))}:undefined;
 const rescue=!!other?.down&&!other.defeated&&actions.includes("aid");
 const waiting=!session.partnerOnline||session.ownReady;
 let prompt:ReactNode=!session.partnerOnline?"Нет связи с напарником.":session.ownReady?"Ход принят. Ждём напарника.":rescue?"Напарника ещё можно спасти.":session.tacticalHint||"Выбери действие.";
 let promptArt=!session.partnerOnline?"23_disconnect":session.ownReady?"21_wait":rescue?"14_rescue_window":undefined;
 if(retreat&&actions.includes("retreat")){prompt=<>Нажми «Отойти» снова. <button type="button" className="duo157-cancel" onClick={()=>setRetreat(false)}>Отмена</button></>;promptArt="10_retreat_together";}
 return <section className="duo157" role="dialog" aria-modal="true" aria-label="Совместный бой" data-coop157-status={session.status} data-leshy179={session.foe==="leshy_bonebreaker"||undefined}>
 <header className="duo157-header"><h2>{session.name}</h2><GameMedallion aria-label="Свернуть" onClick={hideCoop157} icon={emblem("08_close","close")}/></header>
 {pending?<p className="duo157-letter"><span className="duo157-emblem">{emblem("14_invite","hand")}</span>{session.role==="recipient"?"Тебя зовут на помощь.":"Ждём подтверждения напарника."} Поражение может стоить искры.</p>:<>
  <div className="duo157-meters">{session.heroes.map((h,i)=><DuoStats key={h.id} hero={h} mine={i===session.heroIndex} leshy={session.foe==="leshy_bonebreaker"}/>)}</div>
  <div className="duo157-theatre">
   <Suspense fallback={<div className="duo157-field"/>}><Stage key={session.id+":"+artAttempt} session={session} onArtReady={onArtReady} artLoading={artLoading} onRetryArt={retryArt}/></Suspense>
   <DuoIntent session={session} live={live}/>
  </div>
 </>}
 {live&&<div className="duo157-note" data-waiting={waiting||undefined} role="status" data-coop157-own-ready={String(session.ownReady)} data-coop157-partner-online={String(session.partnerOnline)}>
  {promptArt&&<span className="duo157-emblem">{emblem(promptArt)}</span>}<span>{prompt}</span>
 </div>}
 {(session.magicReceipt201||session.magicOffer)&&<p className="duo157-note magic202-price" role="status">{session.magicReceipt201?.text??(session.magicOffer?.label+(session.magicOffer?.passiveAction?" · Также при: "+labels[session.magicOffer.passiveAction]:""))}</p>}
 {error&&<div className="duo157-error" role="alert">{error} <GameButton onClick={()=>void refreshCoop157(token,true)}>Сверить бой</GameButton></div>}
 {!!actions.length&&<footer className={live?"duo157-actions":"duo157-letter-actions"} aria-label="Действия в бою" aria-busy={busy||artLoading}>{actions.map(action=>{
  const [asset,fallback]=action==="aid"&&rescue?["03_rescue","hand"] as const:actionArt[action];
  const label=action==="incantation"?labels[action]:action==="aid"&&rescue?"Спасти":action==="free"&&!other?.rooted?"Вырваться":labels[action];
  const cost=session.costs?.[action];
  return <GameButton data-coop157-action={action} key={action} tone={action==="retreat"||action==="decline"?"danger":"quiet"}
   aria-label={action==="retreat"&&retreat?"Подтвердить отступление":cost!==undefined?label+", силы: "+cost:undefined}
   aria-pressed={action==="retreat"?retreat:undefined} icon={emblem(asset,fallback)} disabled={busy||artLoading}
   onClick={()=>{if(action==="retreat"&&!retreat){setRetreat(true);return;}setRetreat(false);void commandCoop157(token,session,action)}}>{cost!==undefined?<span className="duo159-action-label">{label}{cost>0&&<small>−{cost}</small>}</span>:label}</GameButton>;
 })}</footer>}
 {personalResult&&mine&&<BattleAdvice161 resultKey={"duo:"+session.id} result={personalResult} vitals={mine} gear={adviceGear}/>}
 {!pending&&!live&&<footer className="duo157-letter-actions"><GameButton data-coop157-continue icon={emblem("07_back","back")} onClick={()=>{hideCoop157();window.dispatchEvent(new Event("shron:duo157-finish"))}}>Продолжить</GameButton></footer>}
 </section>;
}
