import {heroIdentity,heroPose} from "./heroArt063";
import {createRoot} from "react-dom/client";
import {useCallback,useEffect,useRef,useState} from "react";
import {ApiFailure,enabled,pilotSession,readBattle,sendBattle,type Action,type ActionId,type Battle,type CommandOptions,type EnemyProfile,type TurnEvent} from "./api";
import {Prep,ItemMark} from "./Prep";
import {GEAR_ART_062} from "./gearArt062";
import {Stage} from "./Stage";
import "./combat.css";

const ordered=["attack","heavy","guard","dodge","tonic","retreat"] as const;
const fallbackLabels={attack:"Удар",heavy:"Тяжёлый удар",guard:"Защита",dodge:"Уклонение",tonic:"Отвар",retreat:"Отступить"};
const paths:Record<Exclude<ActionId,"start">,string>={
 attack:"M6 17 20 3l1 4L9 19M5 15l6 6M3 21l4-4",
 heavy:"M5 20 17 8M12 5l4-3 6 6-3 4zM3 22l3-3",
 guard:"M12 3 21 7v5c0 4-4 7-9 9-5-2-9-5-9-9V7zM8 12l3 3 5-6",
 dodge:"M2 14h12M9 8l6 6-6 6M15 5h5m-2 0 2 2-2 2",
 use:"M9 3h6m-5 0v7l-4 7a3 3 0 0 0 3 4h6a3 3 0 0 0 3-4l-4-7V3M8 15h8",
 tonic:"M9 3h6m-5 0v7l-4 7a3 3 0 0 0 3 4h6a3 3 0 0 0 3-4l-4-7V3M8 15h8",
 retreat:"M12 3h7v18h-7M14 12H3m0 0 5-5m-5 5 5 5",
};
const artIcons:Partial<Record<Exclude<ActionId,"start">,string>>={attack:"blade",guard:"shield",tonic:"tonic"};
function Icon({name,code,legacy=true}:{name:Exclude<ActionId,"start">;code?:string;legacy?:boolean}){
 const image=code?GEAR_ART_062[code]:legacy&&artIcons[name]?"/src/combat061/art/item-"+artIcons[name]+".webp":undefined;
 const [loaded,setLoaded]=useState<string>();
 const ready=!!image&&image===loaded;
 return <span className="combat-action-icon" aria-hidden="true">
   {!ready&&<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]}/></svg>}
   {image&&<img src={image} alt="" hidden={!ready} onLoad={()=>setLoaded(image)} onError={()=>setLoaded(undefined)}/>}
 </span>
}
function Meter({label,value,max,tone}:{label:string;value:number;max:number;tone:string}){
 const top=Math.max(1,max),n=Math.max(0,Math.min(value,top));
 return <div className="combat-meter" data-tone={tone}><div><span>{label}</span><b>{value}<em> / {max}</em></b></div>
  <progress aria-label={label} max={top} value={n}/></div>
}
function eventLabel(e:TurnEvent){
 const amount=e.amount??0;
 switch(e.type){
  case "damage":return `${e.source==="recoil"?"Отдача · ":e.source==="poison"?"Яд · ":""}−${amount} здоровья`;
  case "heal":return `+${amount} здоровья`;
  case "block":return amount?`Блок · предотвращено ${amount}`:"Блок";
  case "dodge":return "Уклонение";
  case "poison":return "Отравление";
  case "stamina":return `${(e.after??0)>=(e.before??0)?"+":"−"}${amount} сил`;
  case "item_debit":return "Припас использован";
  case "wear":return `${e.slot==="weapon"?"Оружие":"Броня"} · −${amount}%`;
  case "victory":return "Победа";
  case "defeat":return "Поражение";
  case "opening":return "Страж открылся";
 }
}
function BattleApp(){
 const [snapshot,show]=useState<Battle>();
 const [queue,setQueue]=useState<TurnEvent[]>([]);
 const reaction=queue[0];
 const [picked,pick]=useState<string[]>([]);
 const [enemyProfile,chooseProfile]=useState<EnemyProfile["id"]>("pressure");
 const [preparing,openPrep]=useState(false);
 const [suppliesOpen,openSupplies]=useState(false);
 const [heroAction,setHeroAction]=useState<ActionId>();
 const [pending,setPending]=useState<ActionId>();
 const [busy,wait]=useState(false);
 const [notice,report]=useState("");
 const [locked,lock]=useState(false);
 const [needsSync,requireSync]=useState(false);
 const current=useRef<Battle>();
 const token=useRef("");
 const inFlight=useRef<AbortController>();
 const live=useRef(true);
 function apply(next:Battle,action?:ActionId){
   const old=current.current;
   if(old&&next.revision<old.revision)return;
   current.current=next;
   show(next);
   if(action && old?.status==="active" && next.revision===old.revision+1 && next.commandApplied!==false){
     setHeroAction(action);
     const seen=new Set<string>();
     const events=(next.turnEvents??[]).filter(event=>{
       if(event.revision!==next.revision||seen.has(event.id))return false;
       seen.add(event.id);return true;
     });
     setQueue(previous=>[...previous,...events]);
   }else{setQueue([]);setHeroAction(undefined);}
   if(next.status==="active")pick([]);
 }
 const perform=useCallback(async(action?:ActionId,options:CommandOptions={})=>{
   if(inFlight.current||!live.current)return;
   const ctrl=new AbortController();
   inFlight.current=ctrl;
   wait(true);report("");setPending(action);
   const timer=window.setTimeout(()=>ctrl.abort(),10000);
   try{
     if(!token.current)token.current=await pilotSession(ctrl.signal);
     let next:Battle;
     if(action&&current.current)next=await sendBattle(token.current,ctrl.signal,current.current.revision,action,options);
     else{
       try{next=await readBattle(token.current,ctrl.signal)}
       catch(error){
         if(!(error instanceof ApiFailure)||error.status!==401)throw error;
         token.current=await pilotSession(ctrl.signal);
         next=await readBattle(token.current,ctrl.signal);
       }
     }
     if(live.current){apply(next,action);if(next.status==="active")openPrep(false);openSupplies(false);requireSync(false)}
   }catch(error){
     if(!live.current)return;
     if(error instanceof ApiFailure&&error.status===404){
       lock(true);report("Сервер не открыл учебную арену. Проверь локальный флаг ENABLE_COMBAT_061.");
     }else{
       // A command may have committed even if the answer was lost. Read before any new action.
       requireSync(true);
       report(error instanceof ApiFailure?error.message:
         "Связь прервалась. Сверь ход с сервером перед следующим действием.");
     }
   }finally{
     window.clearTimeout(timer);
     if(inFlight.current===ctrl)inFlight.current=undefined;
     if(live.current){wait(false);setPending(undefined)};
   }
 },[]);
 useEffect(()=>{
   live.current=true;
   void perform();
   const reconnect=()=>void perform();
   addEventListener("online",reconnect);
   return()=>{live.current=false;inFlight.current?.abort();inFlight.current=undefined;removeEventListener("online",reconnect)};
 },[perform]);
 useEffect(()=>{
   if(!reaction)return;
   const reduced=matchMedia("(prefers-reduced-motion: reduce)").matches;
   const timer=window.setTimeout(()=>setQueue(previous=>previous[0]?.id===reaction.id?previous.slice(1):previous),["wear","stamina","item_debit"].includes(reaction.type)?135:reduced?365:400);
   return ()=>window.clearTimeout(timer);
 },[reaction]);
 const active=snapshot?.status==="active";
 const terminal=snapshot?.status==="victory"?"Победа":snapshot?.status==="defeat"?"Поражение":snapshot?.status==="retreated"?"Ты отошёл":null;
 const start=snapshot?.actions.find(a=>a.id==="start");
 const blocked=busy||needsSync||!!reaction;
 const ready=snapshot?.status==="ready"||(!active&&!!snapshot&&preparing);
 const supplies=snapshot?.supplies?.filter(item=>item.selected>0)??[];
 const useItems=active&&!!snapshot?.inventoryEnabled;
 const choose=(id:string,n:number)=>pick(list=>{
  if(n<0){const index=list.lastIndexOf(id);return index>=0?list.filter((_,i)=>i!==index):list;}
  const item=snapshot?.supplies?.find(item=>item.id===id);
  return item?.enabled&&list.length<3&&list.filter(entry=>entry===id).length<item.quantity?[...list,id]:list;
 });
 const actions=new Map(snapshot?.actions.map(a=>[a.id,a]));
 const button=(id:typeof ordered[number])=>{
   if(id==="tonic"&&useItems)return <button key={id} type="button" className="combat-action" data-action="use"
    disabled={blocked||!supplies.length} aria-expanded={suppliesOpen} onClick={()=>openSupplies(value=>!value)}>
    <Icon name="use"/><span>Припасы</span><small>{supplies.length?"Осталось: "+supplies.reduce((sum,item)=>sum+item.selected,0):"Нет припасов"}</small></button>;
   const action:Action|undefined=actions.get(id);
   const disabled=blocked||!active||!action?.enabled;
   return <button key={id} type="button" className="combat-action" data-action={id} disabled={disabled}
     onClick={()=>void perform(id)}>
     <Icon name={id} code={id==="attack"?snapshot?.loadout?.weapon?.code:undefined} legacy={!snapshot?.loadout||id==="tonic"}/>
     <span>{action?.label||fallbackLabels[id]}</span>
     {active&&action?.enabled&&action.cost>0&&<small>{action.cost} сил</small>}
     {active&&action?.reason&&<small>{action.reason}</small>}
     {active&&id==="tonic"&&!action?.reason&&<small>Осталось: {snapshot?.player.tonics??0}</small>}
   </button>
 };
 return <main className="combat-shell" data-view={ready?"prep":"battle"} aria-label="Учебная тактическая арена">
   <header className="combat-mast"><span>СХРОН · ПИЛОТ</span><span>{active?`Раунд ${snapshot.round}`:"Учебная арена"}</span></header>
   {ready&&snapshot?<><Prep battle={snapshot} picked={picked} choose={choose} busy={blocked} profile={enemyProfile} chooseProfile={chooseProfile}
    start={()=>void perform("start",{...(snapshot.inventoryEnabled?{itemIds:picked}:{}),...(snapshot.enemyProfiles?.length?{enemyProfile}:{})})}/>
    {(notice||needsSync)&&<div className="prep-sync"><p role="alert">{notice}</p>{needsSync&&<button type="button" className="combat-resync" onClick={()=>void perform()} disabled={busy}>Сверить бой</button>}</div>}</>:
   <><div className="combat-theater">
    <Stage hero={heroIdentity(snapshot)} heroPose={heroPose(snapshot?.status,heroAction,pending,reaction)} enemy={snapshot?.enemy.id??"gatekeeper"} warning={snapshot?.enemy.intent.id==="heavy"||(snapshot?.enemy.id==="bog_wraith"&&snapshot?.enemy.intent.id==="brace")} pose={snapshot?.enemy.pose??"idle"} revision={snapshot?.revision??0} active={active} heroAction={heroAction} heroDamaged={reaction?.type==="damage"&&reaction.target==="player"} heroHealed={reaction?.type==="heal"&&reaction.target==="player"} reactionId={reaction?.id}/>
    <div className="combat-enemy"><h1>{snapshot?.enemy.name??"Страж у ворот"}</h1>
     <svg className="boss-crest" viewBox="0 0 70 38" aria-hidden="true">
      <path d="M33 14C15 18 5 11 7 2l5 7 7 2L18 3l6 7 9 4m4 0C55 18 65 11 63 2l-5 7-7 2 1-8-6 7-9 4" fill="none" stroke="#bba383" strokeWidth="2"/>
      <path d="m24 15 11-5 11 5 2 9-7 5-3 7h-6l-3-7-7-5zm2 6 7 3-2 3-5-2zm18 0-7 3 2 3 5-2zm-9 6-2 4h4z" fill="#e1cba4" fillRule="evenodd" stroke="#39291d"/>
     </svg>
     {snapshot&&<Meter label={snapshot.enemy.id&&snapshot.enemy.id!=="gatekeeper"?"Здоровье противника":"Здоровье стража"} value={snapshot.enemy.hp} max={snapshot.enemy.maxHp} tone="enemy"/>}</div>
    {active&&<aside key={snapshot.enemy.intent.id} className="combat-intent" data-intent={snapshot.enemy.intent.id} data-opening={snapshot.enemy.opening?"yes":undefined}>
     <span className="combat-intent-seal" aria-hidden="true"><Icon name={snapshot.enemy.intent.id==="heavy"?"heavy":snapshot.enemy.intent.id==="brace"?"guard":"attack"} legacy={false}/></span>
     <div><small>{snapshot.enemy.opening?"Брешь в защите":snapshot.enemy.id&&snapshot.enemy.id!=="gatekeeper"?"Намерение противника":"Намерение стража"}</small><strong>{snapshot.enemy.intent.label}</strong>{snapshot.enemy.tacticHint&&<small className="combat-tactic">{snapshot.enemy.tacticHint}</small>}</div>
    </aside>}
    {terminal&&<section className="combat-result">
      <h2>{terminal}</h2>
      {snapshot?.reward&&<p>{snapshot.reward.name} ×{snapshot.reward.quantity}</p>}
    </section>}
   </div>
   <section className="combat-hud" aria-label="Состояние и действия героя">
    {snapshot&&<div className="combat-vitals" data-hurt={reaction?.type==="damage"&&reaction.target==="player"?"yes":"no"}>
      <Meter label="Здоровье" value={snapshot.player.hp} max={snapshot.player.maxHp} tone="hero"/>
      <Meter label="Силы" value={snapshot.player.stamina} max={snapshot.player.maxStamina} tone="energy"/>
    </div>}
    {snapshot&&((snapshot.player.effects?.length??0)>0||snapshot.player.condition)&&
      <div className="combat-condition" aria-label="Эффекты и состояние снаряжения">
        {snapshot.player.effects?.map(effect=><span key={effect.id} data-effect={effect.id}>
          {effect.label} · {effect.turnsRemaining} х.</span>)}
        {snapshot.player.condition?.weapon!=null&&<span>Оружие {snapshot.player.condition.weapon}%</span>}
        {snapshot.player.condition?.armor!=null&&<span>Броня {snapshot.player.condition.armor}%</span>}
      </div>}
    <div className="combat-hit-report" aria-live="polite" aria-atomic="true">{reaction&&eventLabel(reaction)}</div>
    <div className="combat-reaction-rail">    {reaction&&<b key={reaction.id} className="combat-impact combat-reaction" data-event={reaction.type}
      data-side={reaction.target==="enemy"?"enemy":"hero"} aria-hidden="true">{eventLabel(reaction)}</b>}
    <div className="combat-feedback" role={notice?"alert":"status"}>{notice||(reaction?null:snapshot?.lastEvent||(busy?"Связываемся с ареной…":"Выбери действие по намерению противника."))}</div></div>
    {(needsSync||(!snapshot&&!locked&&!busy))&&<button type="button" className="combat-resync" onClick={()=>void perform()} disabled={busy}>Сверить бой</button>}
    {start&&snapshot?.status!=="active"&&!needsSync&&<button type="button" className="combat-start" disabled={blocked||!start.enabled} onClick={()=>openPrep(true)}>Подготовиться снова</button>}
    {active&&suppliesOpen&&<div className="combat-supply-drawer" aria-label="Взятые припасы">
     {supplies.map(item=><button type="button" key={item.id} disabled={blocked||!item.enabled} onClick={()=>void perform("use",{itemId:item.id})}>
      <ItemMark code={item.code} fallback="✚"/><span>{item.name} ×{item.selected}{item.reason&&<small>{item.reason}</small>}</span>
     </button>)}
    </div>}
    {active&&<div className="combat-actions" aria-label="Действия" aria-busy={busy}>{ordered.map(button)}</div>}
   </section></>}
 </main>
}

document.body.classList.add("combat-demo");
createRoot(document.getElementById("combat061")!).render(enabled?<BattleApp/>:<main className="combat-off">
 <h1>Учебная арена выключена</h1><p>Этот экран доступен только на локальном тестовом сервере.</p>
</main>);
