import {createRoot} from "react-dom/client";
import {useCallback,useEffect,useRef,useState} from "react";
import {ApiFailure,enabled,pilotSession,readBattle,sendBattle,type Action,type ActionId,type Battle} from "./api";
import {Stage} from "./Stage";
import "./combat.css";

const ordered=["attack","heavy","guard","dodge","tonic","retreat"] as const;
const fallbackLabels={attack:"Удар",heavy:"Тяжёлый удар",guard:"Защита",dodge:"Уклонение",tonic:"Отвар",retreat:"Отступить"};
const paths:Record<Exclude<ActionId,"start">,string>={
 attack:"M6 17 20 3l1 4L9 19M5 15l6 6M3 21l4-4",
 heavy:"M5 20 17 8M12 5l4-3 6 6-3 4zM3 22l3-3",
 guard:"M12 3 21 7v5c0 4-4 7-9 9-5-2-9-5-9-9V7zM8 12l3 3 5-6",
 dodge:"M2 14h12M9 8l6 6-6 6M15 5h5m-2 0 2 2-2 2",
 tonic:"M9 3h6m-5 0v7l-4 7a3 3 0 0 0 3 4h6a3 3 0 0 0 3-4l-4-7V3M8 15h8",
 retreat:"M12 3h7v18h-7M14 12H3m0 0 5-5m-5 5 5 5",
};
const artIcons:Partial<Record<Exclude<ActionId,"start">,string>>={attack:"blade",guard:"shield",tonic:"tonic"};
function Icon({name}:{name:Exclude<ActionId,"start">}){
 const image=artIcons[name];
 const [ready,setReady]=useState(false);
 return <span className="combat-action-icon" aria-hidden="true">
   {!ready&&<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]}/></svg>}
   {image&&<img src={"/src/combat061/art/item-"+image+".webp"} alt="" hidden={!ready} onLoad={()=>setReady(true)} onError={()=>setReady(false)}/>}
 </span>
}
function Meter({label,value,max,tone}:{label:string;value:number;max:number;tone:string}){
 const top=Math.max(1,max),n=Math.max(0,Math.min(value,top));
 return <div className="combat-meter" data-tone={tone}><div><span>{label}</span><b>{value}<em> / {max}</em></b></div>
  <progress aria-label={label} max={top} value={n}/></div>
}
type Drift={stamp:number;enemy:number;hero:number};
function BattleApp(){
 const [snapshot,show]=useState<Battle>();
 const [damage,showDamage]=useState<Drift>();
 const [busy,wait]=useState(false);
 const [notice,report]=useState("");
 const [locked,lock]=useState(false);
 const [needsSync,requireSync]=useState(false);
 const current=useRef<Battle>();
 const token=useRef("");
 const inFlight=useRef<AbortController>();
 const live=useRef(true);
 function apply(next:Battle,animate:boolean){
   const old=current.current;
   if(old&&next.revision<old.revision)return;
   current.current=next;
   show(next);
   if(old && next.revision>old.revision && animate){
     const enemy=old.enemy.hp-next.enemy.hp,hero=old.player.hp-next.player.hp;
     showDamage(enemy||hero?{stamp:next.revision,enemy,hero}:undefined);
   }else if(!animate)showDamage(undefined);
 }
 const perform=useCallback(async(action?:ActionId)=>{
   if(inFlight.current||!live.current)return;
   const ctrl=new AbortController();
   inFlight.current=ctrl;
   wait(true);report("");
   const timer=window.setTimeout(()=>ctrl.abort(),10000);
   try{
     if(!token.current)token.current=await pilotSession(ctrl.signal);
     let next:Battle;
     if(action&&current.current)next=await sendBattle(token.current,ctrl.signal,current.current.revision,action);
     else{
       try{next=await readBattle(token.current,ctrl.signal)}
       catch(error){
         if(!(error instanceof ApiFailure)||error.status!==401)throw error;
         token.current=await pilotSession(ctrl.signal);
         next=await readBattle(token.current,ctrl.signal);
       }
     }
     if(live.current){apply(next,!!action);requireSync(false)}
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
     if(live.current)wait(false);
   }
 },[]);
 useEffect(()=>{
   live.current=true;
   void perform();
   const reconnect=()=>void perform();
   addEventListener("online",reconnect);
   return()=>{live.current=false;inFlight.current?.abort();inFlight.current=undefined;removeEventListener("online",reconnect)};
 },[perform]);
 const active=snapshot?.status==="active";
 const terminal=snapshot?.status==="victory"?"Победа":snapshot?.status==="defeat"?"Поражение":snapshot?.status==="retreated"?"Ты отошёл":null;
 const start=snapshot?.actions.find(a=>a.id==="start");
 const actions=new Map(snapshot?.actions.map(a=>[a.id,a]));
 const button=(id:typeof ordered[number])=>{
   const action:Action|undefined=actions.get(id);
   const disabled=busy||needsSync||!active||!action?.enabled;
   return <button key={id} type="button" className="combat-action" data-action={id} disabled={disabled}
     onClick={()=>void perform(id)}>
     <Icon name={id}/>
     <span>{action?.label||fallbackLabels[id]}</span>
     {active&&action?.enabled&&action.cost>0&&<small>{action.cost} сил</small>}
     {active&&action?.reason&&<small>{action.reason}</small>}
     {active&&id==="tonic"&&!action?.reason&&<small>Осталось: {snapshot?.player.tonics??0}</small>}
   </button>
 };
 return <main className="combat-shell" aria-label="Учебная тактическая арена">
   <header className="combat-mast"><span>СХРОН · ПИЛОТ</span><span>{active?`Раунд ${snapshot.round}`:"Учебная арена"}</span></header>
   <div className="combat-theater">
    <Stage pose={snapshot?.enemy.pose??"idle"} revision={snapshot?.revision??0} active={active}/>
    <div className="combat-enemy"><h1>{snapshot?.enemy.name??"Страж у ворот"}</h1>
     {snapshot&&<Meter label="Здоровье стража" value={snapshot.enemy.hp} max={snapshot.enemy.maxHp} tone="enemy"/>}</div>
    {active&&<aside key={snapshot.enemy.intent.id} className="combat-intent" data-intent={snapshot.enemy.intent.id}>
     <span aria-hidden="true">{snapshot.enemy.intent.id==="heavy"?"✦":snapshot.enemy.intent.id==="brace"?"◇":"◆"}</span>
     <div><small>Намерение стража</small><strong>{snapshot.enemy.intent.label}</strong></div>
    </aside>}
    {damage?.enemy!==0&&damage&&<b key={"e"+damage.stamp} className="combat-impact" data-side="enemy" aria-hidden="true">{damage.enemy>0?"−":"+"}{Math.abs(damage.enemy)}</b>}
    {damage?.hero!==0&&damage&&<b key={"h"+damage.stamp} className="combat-impact" data-side="hero" aria-hidden="true">{damage.hero>0?"−":"+"}{Math.abs(damage.hero)}</b>}
    {terminal&&<section className="combat-result">
      <h2>{terminal}</h2>
      {snapshot?.reward&&<p>{snapshot.reward.name} ×{snapshot.reward.quantity}</p>}
    </section>}
   </div>
   <section className="combat-hud" aria-label="Состояние и действия героя">
    {snapshot&&<div className="combat-vitals" data-hurt={damage&&damage.hero>0?"yes":"no"}>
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
    <div className="combat-feedback" role={notice?"alert":"status"}>{notice||snapshot?.lastEvent||(busy?"Связываемся с ареной…":"Выбери действие, когда страж объявит намерение.")}</div>
    {(needsSync||(!snapshot&&!locked&&!busy))&&<button type="button" className="combat-resync" onClick={()=>void perform()} disabled={busy}>Сверить бой</button>}
    {start&&snapshot?.status!=="active"&&!needsSync&&<button type="button" className="combat-start" disabled={busy||!start.enabled} onClick={()=>void perform("start")}>{start.label}</button>}
    {snapshot&&<div className="combat-actions" aria-label="Действия" aria-busy={busy}>{ordered.map(button)}</div>}
   </section>
 </main>
}

createRoot(document.getElementById("combat061")!).render(enabled?<BattleApp/>:<main className="combat-off">
 <h1>Учебная арена выключена</h1><p>Этот экран доступен только на локальном тестовом сервере.</p>
</main>);
