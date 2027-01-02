import {BuffyMotif246} from "../ui/Buffy246Adornments";
import {BattleAdvice161} from "../ui/BattleAdvice161";
import type {ProjectedGear161} from "../ui/battleAdviceModel161";
import type {Battle} from "../combat061/api";
import {Goods} from "../ui/Artwork";
import {Outcome084,OutcomeLoot084,OutcomeTurn084} from "../ui/Outcome084";
import {TravelIcon} from "../ui/TrailIcon095";
import {Meter681,Readout702} from "../ui/gameKit681/GameKit681";
import {opponent153,positiveAmount153,receiptLife153,wounds153,type BattleReceipt153 as Receipt,type LifeOutcome153} from "./battleReceipt";
import "./battleReceipt153.css";

export function BattleConsequences153({life}:{life?:LifeOutcome153}){
 if(!life)return null;
 const losses=life.loot?.filter(it=>positiveAmount153(it.quantity))??[];
 const worn=life.worn?.filter(it=>positiveAmount153(it.conditionLost))??[];
 return <section className="battle153-consequences" aria-label="Последствия боя" data-life-outcome153={life.id}>
  <p><TravelIcon name="fire"/><strong>{wounds153[life.severity]}</strong>{life.lost_spark&&<span className="battle153-spark">−1 искра</span>}</p>
  {life.buffyEcho245&&<><p>{life.buffyEcho245.message}</p><BuffyMotif246 motif={{src:"/assets/buffy246/ninth-life.webp",label:"Девятая жизнь"}}/></>}
  {life.lastFerry210&&<p><b>{life.lastFerry210.name}:</b> {life.lastFerry210.message} Цена: болотный янтарь ×{life.lastFerry210.cost.bog_amber}, зола ×{life.lastFerry210.cost.ash_dust}.</p>}
  {life.epigraph&&<p className="battle153-epigraph">«{life.epigraph}»</p>}
  {losses.length>0&&<div className="battle153-items" aria-label="Потерянная добыча">{losses.map(it=>
    <div key={it.code}><Goods code={it.code} name={it.name}/><b>−{it.quantity}</b></div>)}</div>}
  {worn.length>0&&<div className="battle153-items" aria-label="Повреждённое снаряжение">{worn.map((it,i)=>
    <div key={it.code+":"+i}><Goods code={it.code}/><b>−{it.conditionLost} прочности</b></div>)}</div>}
 </section>;
}

export function BattleReceipt153({receipt,life,battle,region,objective,note,compact=false,adviceKey,adviceVitals,adviceGear}:{
 receipt:Receipt;life?:LifeOutcome153;battle?:Battle;region?:"mire"|"ridge"|"edge";
 objective?:string;note?:string;compact?:boolean;
 adviceKey?:string;adviceVitals?:{hp?:number;maxHp?:number;stamina?:number;maxStamina?:number};adviceGear?:ProjectedGear161|null;
}){
 const consequence=receiptLife153(receipt,life);
 const foeId=receipt.enemyId??consequence?.enemyId;
 const opponent=opponent153(foeId,receipt.enemyName??battle?.enemy.name);
 const resultNote=note?.trim();
 const cause=consequence?.cause?.trim();
 const terminalBattle=battle&&battle.status!=="active"&&battle.status!=="ready"?battle:undefined;
 const vitals=terminalBattle?.player??adviceVitals;
 const finalKind=consequence?.severity==="death"?"death":receipt.kind;
 const loot=receipt.loot??(receipt.kind==="victory"&&battle?.status==="victory"&&battle.reward?[battle.reward]:[]);
 return <Outcome084 kind={finalKind} label={opponent} enemyId={foeId} region={region??"edge"}
    note={resultNote||cause} compact={compact}>
   <div className="battle153-ledger" data-battle-receipt153={receipt.kind}>
    {cause&&resultNote&&cause!==resultNote&&<p><b>Причина:</b> {cause}</p>}
    {vitals&&<div className="outcome702-vitals" aria-label={terminalBattle?"Состояние в конце боя":"Состояние героя"}>
     {typeof vitals.hp==="number"&&typeof vitals.maxHp==="number"&&vitals.maxHp>0&&<Meter681 label="Здоровье" current={vitals.hp} max={vitals.maxHp}/>}
     {typeof vitals.stamina==="number"&&typeof vitals.maxStamina==="number"&&vitals.maxStamina>0&&<Meter681 kind="stamina" label="Силы" current={vitals.stamina} max={vitals.maxStamina}/>}
    </div>}
    <BattleConsequences153 life={consequence}/>
    {receipt.kind==="victory"&&loot.length>0&&<OutcomeLoot084 items={loot}/>}
    {positiveAmount153(receipt.experience)&&<Readout702 label="Опыт" value={`+${receipt.experience}`}/>}
    <OutcomeTurn084 battle={battle}/>
    {adviceKey&&<BattleAdvice161 resultKey={adviceKey} result={receipt.kind} vitals={adviceVitals??battle?.player} gear={adviceGear??battle?.loadout} damaged={!!consequence?.worn?.some(i=>i.conditionLost>0)}/>}
    {objective&&<p className="battle153-next"><TravelIcon name="road"/><span><b>Дальше:</b> {objective}</span></p>}
   </div>
 </Outcome084>;
}
