import {useEffect,useRef,useState} from "react";
import {actHunt,huntRegions,readHunt,type HuntRegion,type HuntSnapshot} from "./api";
import {JourneyStage} from "../ui/Travel081";
import {HuntTrophyMark,HuntTrophyProgress} from "../ui/HuntTrophy088";
import {GEAR_ART_062} from "../combat061/gearArt062";
import {Outcome084} from "../ui/Outcome084";
import {useGameStore} from "../store/useGameStore";
import {sole} from "../ui/travelGround082";
import {Goods} from "../ui/Artwork";
import type {ActionId,TurnEvent} from "../combat061/api";
import {currentTurnEvents} from "../combat061/heroLayers";
import {Stage} from "../combat061/Stage";
import {heroIdentity,heroPose} from "../combat061/heroArt063";
import {RidgeTerrain} from "../ridge067/RidgeArt";
import "../combat061/combat.css";
import "../ridge067/ridge.css";
import "./hunt.css";
import "./hunt095.css";
import {TravelIcon,type TrailIconName} from "../ui/TrailIcon095";

const poses=new Set(["attack","heavy","guard","dodge","tonic","retreat","use"]);
const mireEnemies=new Set(["bog_wraith","mavka","pilot_leech","pilot_marsh_hunter"]);
const gearSlots=[["MAIN_HAND","Оружие"],["OFF_HAND","Щит / свет"],["BODY","Броня"]] as const;
function RidgeHero({preset,move,fallback}:{preset?:string;move?:ActionId;fallback:string}){
 const [failed,fail]=useState(false),[loaded,show]=useState(false);
 const key=(!failed&&preset&&/^preset_[fm]_[a-z]+_0$/.test(preset)?preset:fallback);
 const [x,y]=sole(key,0);
 return <div className="hunt087-ridge-hero" data-player-087={key} data-move={move} aria-hidden="true">
   {loaded&&<i className="travel082-contact"/>}
   <img key={key} alt="" decoding="async" width="96" height="148"
    src={"/assets/0.3.0/characters/"+key+".png"} style={{transform:`translate(${-x/96*100}%,${-y/148*100}%)`}}
    onLoad={()=>show(true)} onError={e=>{show(false);if(key!==fallback)fail(true);else e.currentTarget.hidden=true;}}/>
 </div>;
}
const trailPlan:Record<string,{title:string;hint:string;icon:TrailIconName}>={
 cautious:{title:"Осмотр",hint:"Без перевеса",icon:"eye"},
 quick:{title:"Погоня",hint:"Риск внезапной атаки",icon:"road"},
 ambush:{title:"Засада",hint:"Перевес при удаче",icon:"blade"},
 abort:{title:"Назад",hint:"Попытка засчитана",icon:"back"},
};
const paths:Record<string,string>={
 attack:"M6 17 20 3l1 4L9 19M5 15l6 6M3 21l4-4",heavy:"M5 20 17 8M12 5l4-3 6 6-3 4zM3 22l3-3",
 guard:"M12 3 21 7v5c0 4-4 7-9 9-5-2-9-5-9-9V7zM8 12l3 3 5-6",dodge:"M2 14h12M9 8l6 6-6 6M15 5h5m-2 0 2 2-2 2",
 use:"M9 3h6m-5 0v7l-4 7a3 3 0 0 0 3 4h6a3 3 0 0 0 3-4l-4-7V3M8 15h8",retreat:"M12 3h7v18h-7M14 12H3m0 0 5-5m-5 5 5 5",
 cover:"M2 20 8 9l4 4 4-8 6 15zM4 20h15",flank:"M3 18h4c7 0 6-12 11-12h3m-4-4 4 4-4 4",
 lure:"M6 5H3v7a7 7 0 0 0 14 0V6m-3 3 3-3 3 3",rest:"M17 3a9 9 0 1 0 4 14 10 10 0 0 1-4-14",
};
const compactLabels:Record<string,string>={attack:"Удар",heavy:"Сильный",guard:"Защита",dodge:"Уклон",cover:"Укрытие",flank:"Обход",lure:"Приманка",rest:"Передышка",retreat:"Отступить",use:"Припасы",tonic:"Настой"};
function ActionMark({id,code}:{id:string;code?:string}){
 const image=code?GEAR_ART_062[code]:undefined;
 const [loaded,setLoaded]=useState<string>();
 return <span className="hunt088-action-mark" aria-hidden="true">
   {(!image||loaded!==image)&&<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.55" strokeLinecap="round" strokeLinejoin="round"><path d={paths[id]??paths.guard}/></svg>}
   {image&&<img src={image} alt="" hidden={loaded!==image} onLoad={()=>setLoaded(image)} onError={()=>setLoaded(undefined)}/>}
 </span>;
}
function Stat({name,value,max,tone}:{name:string;value:number;max:number;tone:string}){
 const top=Math.max(1,max),n=Math.max(0,Math.min(value,top));
 return <div className="hunt-stat" data-tone={tone}><span>{name} <b>{value}<em>/{max}</em></b></span><progress aria-label={name} max={top} value={n}/></div>;
}

export default function Hunt({token,region:selectedRegion,preset,initial,onChange,onClose}:{token:string;region:HuntRegion;preset?:string;initial?:HuntSnapshot;onChange:(state:HuntSnapshot)=>void;onClose:()=>void}){
 const [state,set]=useState(initial);
 const inventory=useGameStore(s=>s.snapshot?.me.inventory);
 const heroGender=useGameStore(s=>s.snapshot?.me.gender);
 const modal=useGameStore(s=>s.activeModal);
 const lastModal=useRef(modal);
 const [enemy,choose]=useState("");
 const [kit,setKit]=useState<string[]>([]);
 const [busy,wait]=useState(false);
 const [error,setError]=useState("");
 const [drawer,open]=useState(false);
 const heading=useRef<HTMLHeadingElement>(null);
 const [lastMove,showMove]=useState<{action:ActionId;event?:TurnEvent;revision:number}>();
 const outstanding=useRef(false),revision=useRef(initial?.revision??-1),work=useRef<AbortController>();
 const latest=useRef(onChange);latest.current=onChange;
 function sync(snapshot:HuntSnapshot){
  if(snapshot.revision<revision.current)return;
  revision.current=snapshot.revision;
  if(snapshot.status==="idle")setKit(old=>{
   const counts=new Map(snapshot.supplies.map(item=>[item.id,item.quantity]));
   return old.filter(id=>{const left=counts.get(id)??0;if(left<1)return false;counts.set(id,left-1);return true;});
  });
  set(snapshot);latest.current(snapshot);
 }
 async function refresh(){
  if(outstanding.current)return;
  work.current?.abort();
  const controller=work.current=new AbortController();
  try{const response=await readHunt(token,controller.signal);if(!controller.signal.aborted&&!outstanding.current){sync(response);setError("");}}
  catch(e){if(!controller.signal.aborted)setError(e instanceof Error?e.message:"Не удалось сверить охоту.");}
 }
 useEffect(()=>{
  void refresh();
  const resume=()=>{if(!document.hidden)void refresh();};
  document.addEventListener("visibilitychange",resume);window.addEventListener("online",resume);
  return()=>{work.current?.abort();document.removeEventListener("visibilitychange",resume);window.removeEventListener("online",resume);};
 },[token]);
 async function send(action:string,options:Parameters<typeof actHunt>[3]={}){
  if(!state||outstanding.current)return;
  outstanding.current=true;wait(true);setError("");
  work.current?.abort();
  const controller=work.current=new AbortController();
  try{
   const next=await actHunt(token,state.revision,action,options,controller.signal);
   if(controller.signal.aborted)return;
   sync(next);open(false);
   if(next.applied&&next.combat&&poses.has(action)&&next.revision>state.revision){
    const events=currentTurnEvents(next.combat);
    showMove({action:action as ActionId,event:events.find(e=>e.target==="player"&&(e.type==="heal"||e.type==="damage")),revision:next.combat.revision});
   }
   if(action==="dismiss"&&next.status==="idle")onClose();
  }catch(e){if(!controller.signal.aborted)setError(e instanceof Error?e.message:"Команда не подтверждена.");}
  finally{outstanding.current=false;if(!controller.signal.aborted)wait(false);}
 }
 const status=state?.status;
 const kitPreset=heroGender==="FEMALE"?"preset_f_scout_0":"preset_m_wanderer_0";
 useEffect(()=>{
  if(lastModal.current==="BAG"&&modal==="NONE"&&status==="idle")void refresh();
  lastModal.current=modal;
 },[modal,status]);
 useEffect(()=>{heading.current?.focus({preventScroll:true});},[status]);
 const region=state?.region??selectedRegion;
 const enemies=(state?.enemies??[]).filter(e=>e.region===region);
 const foe=enemies.find(e=>e.id===state?.enemyId);
 const battle=status==="active"?state?.combat:undefined;
 const enemyArt=battle?.enemy.id;
 const mireStage=region==="mire"&&enemyArt&&mireEnemies.has(enemyArt);
 const move=lastMove?.revision===battle?.revision?lastMove:undefined;
 const trophyProgress=status==="idle"?enemies.find(entry=>entry.id===enemy)?.trophyProgress:state?.trophyProgress;
 const loot=state?.receipt?.loot??[];
 const trophies=loot.filter(item=>item.kind==="trophy"&&item.rarity==="rare"&&item.quantity>0);
 const resources=loot.filter(item=>!trophies.includes(item));
 const worn=inventory?.find(item=>item.equipped_slot==="MAIN_HAND"&&item.quantity>0);
 const weaponCode=battle?.loadout?.weapon?.code??worn?.template_code;
 const weaponCondition=battle?.player.condition?.weapon??(battle?.player as {weaponCondition?:number|null}|undefined)?.weaponCondition;
 const tip=battle?.enemy.tacticHint??(battle?.enemy.intent as {tip?:string}|undefined)?.tip;
 const prepSupplies=(state?.supplies??[]).filter(item=>region==="mire"||["field_wrap","tonic"].includes(item.code));
 const supplies=battle?.supplies?.filter(item=>item.selected>0)??[];
 const locked=busy||!!error||modal==="BAG";
 const closed=state?.acceptingNew===false;
 const landing=()=>status==="idle"||!state?onClose():void send("dismiss");
 const used=(id:string)=>kit.filter(x=>x===id).length;
 return <main className="hunt087" data-hunt087={status??"loading"} aria-label="Охота" aria-busy={busy}>
  {!battle&&<JourneyStage land={region==="mire"?"swamp-path":"ridge-foot"} scene={region==="mire"?"rotting_marsh":"night_thicket"} preset={preset} fallback={kitPreset}/>}
  <header className="hunt087-mast"><div><small>ОХОТА · {huntRegions[region]}</small><h1 ref={heading} tabIndex={-1}>{battle?.enemy.name??(status==="tracks"?"Свежие следы":"Охотничья тропа")}</h1></div>
   {(!status||status==="idle")&&<button type="button" onClick={landing} aria-label="Закрыть охоту">✕</button>}
  </header>
  <div className="hunt087-scroll">
  {error&&<aside className="hunt087-panel" role="alert"><p>{error}</p><button disabled={busy} onClick={()=>void refresh()}>Сверить с сервером</button></aside>}
  {!state&&!error&&<p role="status">Ищем охотничью тропу…</p>}
  {state&&status==="idle"&&<section className="hunt087-panel" aria-label="Подготовка к охоте">
   <h2>Подготовка</h2>
   {state.blocked&&<p role="status">{state.blocked}</p>}
   {state.remaining!==undefined&&state.dailyCap!==undefined&&<p>Охот сегодня осталось: {state.remaining} из {state.dailyCap}</p>}
   {inventory&&<div className="hunt087-gear" aria-label="Надето перед охотой">
    <ul>{gearSlots.map(([slot,label])=>{
      const item=inventory.find(i=>i.equipped_slot===slot&&i.quantity>0);
      return <li key={slot} data-hunt-equipped={slot}><small>{label}</small>
       {item?<><Goods code={item.template_code} name={item.name}/>{item.max_durability>0&&<small>Прочность {item.durability}/{item.max_durability}</small>}</>:<span>Нет</span>}</li>
    })}</ul>
    <button type="button" className="hunt087-gear-link" disabled={locked||!!state.blocked} onClick={()=>useGameStore.getState().setActiveModal("BAG")}>Открыть сумку и снаряжение</button>
   </div>}
   {enemies.length>0?<fieldset><legend>За кем пойдём?</legend><div className="hunt087-enemies">
    {enemies.map(e=><button type="button" key={e.id} data-hunt-enemy={e.id} aria-pressed={enemy===e.id} disabled={locked||!!state.blocked} onClick={()=>choose(e.id)}>{e.name}</button>)}
   </div></fieldset>:<p>В этой области пока нет доступной охоты.</p>}
   {trophyProgress&&<HuntTrophyProgress progress={trophyProgress}/>}
   {prepSupplies.length>0&&<fieldset><legend>Припасы</legend><div className="hunt087-kit">
    {prepSupplies.map(item=><div key={item.id}><Goods code={item.code} name={item.name}/><span>Взято {used(item.id)} из {item.quantity}</span>
     <button type="button" aria-label={"Убрать: "+item.name} disabled={locked||!used(item.id)} onClick={()=>setKit(old=>old.filter((_,i)=>i!==old.indexOf(item.id)))}>−</button>
     <button type="button" aria-label={"Взять: "+item.name} disabled={locked||item.enabled===false||used(item.id)>=item.quantity||kit.length>=3} onClick={()=>setKit(old=>[...old,item.id])}>+</button>
    </div>)}
   </div></fieldset>}
   <button type="button" className="hunt087-primary" data-hunt-action="start" disabled={locked||closed||!!state.blocked||!enemies.some(e=>e.id===enemy)}
     onClick={()=>void send("start",{enemyId:enemy,itemIds:kit})}>Выйти на след</button>
  </section>}
  {state&&status==="tracks"&&<section className="hunt095-tracks" aria-label="Следы добычи">
   <div className="hunt095-track-heading">
    <h2>{state.enemyName??foe?.name??"Как подойти?"}</h2>
    {state.note&&state.note!=="Впереди свежий след. Как подойти?"&&<p role="status">{state.note}</p>}
   </div>
   <div className="hunt087-approaches hunt095-actions">{state.approaches?.map(action=>{
    const plan=trailPlan[action.id];
    const reason=action.enabled===false?"Не хватает сил":"";
    return <button key={action.id} type="button" data-hunt-action={action.id}
     aria-label={[action.label,action.description,action.cost?`${action.cost} сил`:null,reason].filter(Boolean).join(" · ")}
     disabled={locked||action.enabled===false} onClick={()=>void send(action.id)}>
     <span className="hunt088-action-mark" aria-hidden="true"><TravelIcon name={plan?.icon??"eye"}/></span>
     <strong>{plan?.title??action.label}</strong>
     {typeof action.cost==="number"&&action.id!=="abort"&&<span className="hunt095-cost"><b aria-hidden="true">◆</b> {action.cost} сил</span>}
     <small>{reason||plan?.hint||action.description}</small>
    </button>;
   })}</div>
  </section>}
  {state&&battle&&<>
   <div className="hunt087-theater combat-theater">
   {mireStage&&<Stage enemy={enemyArt} pose={battle.enemy.pose??"idle"} warning={battle.enemy.intent.id==="heavy"} revision={battle.revision}
     hero={heroIdentity(battle)} heroPose={heroPose(battle.status,move?.action,undefined,move?.event)} heroAction={move?.action} reactionId={move?.event?.id} heroDamaged={move?.event?.type==="damage"} heroHealed={move?.event?.type==="heal"} active/>}
   {region==="ridge"&&<><RidgeTerrain step="battle" enemy={state.enemyId?{id:state.enemyId}:undefined}/><RidgeHero key={preset??kitPreset} preset={preset} fallback={kitPreset} move={move?.action}/></>}
   {region==="mire"&&!mireStage&&<JourneyStage land="swamp-path" scene="rotting_marsh" preset={preset}/>}
   </div>
   <section className="hunt087-panel hunt087-combat" aria-label="Охотничий бой">
    <div className="hunt087-vitals">
     <Stat tone="hero" name="Здоровье" value={battle.player.hp} max={battle.player.maxHp}/>
     <Stat tone="energy" name="Силы" value={battle.player.stamina} max={battle.player.maxStamina}/>
     <Stat tone="enemy" name="Противник" value={battle.enemy.hp} max={battle.enemy.maxHp}/>
    </div>
    <div className="hunt087-intent"><div><small>Намерение</small><strong>{battle.enemy.intent.label}</strong></div>
     {tip&&<details><summary>Подсказка</summary><p>{tip}</p></details>}</div>
    {!!battle.player.effects?.length&&<ul className="hunt087-effects">{battle.player.effects.map(e=><li key={e.id}>{e.label} · {e.turnsRemaining}</li>)}</ul>}
    {(battle.lastEvent||weaponCondition!=null)&&<div className="hunt088-combat-message">
      {battle.lastEvent&&<small role="status">{battle.lastEvent}</small>}
      {weaponCondition!=null&&<small>{weaponCondition===0?"Оружие сломано":`Прочность оружия: ${weaponCondition}`}</small>}
    </div>}
    {drawer&&<div className="hunt087-enemies" aria-label="Взятые припасы">{supplies.map(item=><button key={item.id} type="button" disabled={locked||!item.enabled}
       onClick={()=>void send("use",{itemId:item.id})}><Goods code={item.code} name={item.name}/> ×{item.selected}</button>)}</div>}
    <div className="hunt087-buttons" aria-label="Действия в бою">{battle.actions.map(a=>{
      const item=a.id==="attack"||a.id==="heavy"?weaponCode:a.id==="guard"?battle.loadout?.shield?.code:a.id==="use"?supplies[0]?.code:undefined;
      const title=[a.label,a.cost?`${a.cost} сил`:"",a.reason??""].filter(Boolean).join(" · ");
      return <button key={a.id} type="button" className="hunt088-combat-action" data-hunt-action={a.id}
       disabled={locked||(a.id==="use"?!supplies.length:!a.enabled)} title={title} aria-label={title} aria-expanded={a.id==="use"?drawer:undefined}
       onClick={()=>a.id==="use"?open(v=>!v):void send(a.id)}>
        <ActionMark id={a.id} code={item}/><span>{compactLabels[a.id]??a.label}</span>{!!a.cost&&<small>{a.cost} сил</small>}
      </button>;
    })}
    {!battle.actions.some(a=>a.id==="use")&&supplies.length>0&&<button type="button" className="hunt088-combat-action" data-hunt-action="use" disabled={locked} aria-expanded={drawer} onClick={()=>open(v=>!v)}><ActionMark id="use" code={supplies[0]?.code}/>Припасы</button>}</div>
   </section>
  </>}
  {state&&(status==="victory"||status==="defeat"||status==="retreated"||status==="found"||status==="lost")&&<section className="hunt087-panel" aria-label="Итог охоты">
   {status==="found"||status==="lost"?<h2>{status==="found"?"Находка на тропе":"След потерян"}</h2>:<Outcome084 kind={status==="retreated"?"retreat":status} region={region} enemyId={state.enemyId} label={state.enemyName??foe?.name}/>}
   {state.note&&<p>{state.note}</p>}
   {trophies.map(item=><div key={item.code} className="hunt088-celebration" data-hunt-rare-trophy={item.code}>
     <Outcome084 kind="trophy" trophy={{name:item.name}} compact/>
     <div><HuntTrophyMark code={item.code} name={item.name}/> <b>×{item.quantity}</b></div>
     {item.guaranteed&&<small>Получен по гарантии</small>}
   </div>)}
   {resources.length>0&&<ul className="hunt087-loot" aria-label="Добыча">{resources.map(item=><li key={item.code}><Goods code={item.code} name={item.name}/> ×{item.quantity}</li>)}</ul>}
   {typeof state.receipt?.lost==="number"&&state.receipt.lost>0&&<p>Потеряно сырья: {state.receipt.lost} ед.</p>}
   <button type="button" className="hunt087-primary" data-hunt-action="dismiss" disabled={locked} onClick={landing}>Вернуться в избу</button>
  </section>}
  </div>
 </main>;
}
