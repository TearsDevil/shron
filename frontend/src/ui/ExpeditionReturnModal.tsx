import type {Trait169} from "../types/game";
import {TraitCard169,RareReveal169} from "./Trait169";
import {DecisionResult163,type DecisionResult163Data} from "./DecisionResult163";
import {displayRarity,rarityLabel160} from "./rarity160";
import {useEffect,useRef,useState,type ReactNode} from "react";
import {Goods} from "./Artwork";
import {EnergyIcon220} from "./Art220";
import {ArtTrailIcon} from "./TrailIcon095";
import {TerminalBattle714,presentation714} from "./TerminalBattle714";
import {BattleConsequences153} from "../sparks153/BattleReceipt153";
import {opponent153,positiveAmount153,type BattleReceipt153,type LifeOutcome153} from "../sparks153/battleReceipt";
import {isStoryTrophy} from "./InventoryArt080";
import "../styles/expedition-return.css";

type ReturnLoot={code:string;name:string;quantity:number;rarity?:string;display_rarity?:string;art_code?:string;variant?:string;trait169?:Trait169};

export type ReturnSummary={
  custody286?:boolean;
  decisionResult163?:DecisionResult163Data;
  consequences179?:string[];
  revision:number;
  location:string;
  loot:ReturnLoot[];
  defeated:boolean;
  lostOnReturn:number;
  credited:boolean;
  injured?:boolean;
  lifeOutcome153?:LifeOutcome153;
  battleOutcome153?:BattleReceipt153;
  mireOutcome?:string;
  transactionId?:string;
  community?:{code:string;quantity:number};
  journey?:{visited:number;solved?:number;limit?:number;hpLost?:number;staminaSpent?:number;spent?:Record<string,number>};
};

const art={
  return_home:"/assets/01_izba_day.jpg",
  defeat:"/assets/042/bg_night_thicket.webp",
  retreat:"/assets/042/bg_rotting_marsh.webp",
};
const outcomes:Readonly<Record<string,string>>={
  A_FULL:"Добыта весть и сырьё", B_PARTIAL:"Ранение и часть добычи",
  C_RETREAT:"Отступление с гати", D_DEFEAT:"Поражение в трясине",
};

function ReturnBackdrop({kind}:{kind:keyof typeof art}){
  const [fallback,setFallback]=useState(false);
  const optional=import.meta.env.VITE_SHRON_BESTIARY084_ART==="1"||import.meta.env.VITE_OUTCOME084_PRIVATE_ART==="1";
  const image=optional&&!fallback?"/assets/outcome084-private/outcome_"+kind+".webp":art[kind];
  return <img key={image} className="return-landscape" src={image} decoding="async" alt=""
    onError={e=>{if(optional&&!fallback)setFallback(true);else e.currentTarget.hidden=true}}/>;
}

export function ExpeditionReturnModal({summary,onClose,onOpenBackpack,quip,postBattleAdvice}:{
  summary:ReturnSummary; quip?:string; onClose:()=>void; onOpenBackpack:()=>Promise<void>; postBattleAdvice?:ReactNode;
}){
  const dialog=useRef<HTMLDialogElement>(null);
  const close=useRef<HTMLButtonElement>(null);
  const busy=useRef(false);
  const [loading,setLoading]=useState(false);
  const [failed,setFailed]=useState(false);
  useEffect(()=>{
    const node=dialog.current;
    if(!node)return;
    const previous=document.activeElement;
    if(!node.open)node.showModal();
    close.current?.focus({preventScroll:true});
    return ()=>{if(node.open)node.close(); if(previous instanceof HTMLElement&&previous.isConnected)previous.focus()};
  },[]);
  const injury=summary.defeated||summary.injured;
  const battle=summary.battleOutcome153;
  const kind=summary.defeated||summary.mireOutcome==="D_DEFEAT"?"defeat":summary.mireOutcome==="C_RETREAT"||battle?.kind==="retreat"?"retreat":"return_home";
  const loot=summary.loot.filter(item=>item.quantity>0);
  const life=summary.lifeOutcome153;
  const badge=life?.severity==="death"?"Гибель":life?.severity==="heavy_wound"?"Тяжёлая рана":(summary.mireOutcome&&outcomes[summary.mireOutcome])||(injury?"Ранение":loot.length?"Добыча доставлена":"Возврат без добычи");
  // For old receipts, show only the canonical return facts. No synthetic cost, combat damage,
  // travelled stages or rarity are inferred from the current character or item price.
  const journey=summary.journey;
  const spent=Object.entries(journey?.spent??{}).filter(([,quantity])=>quantity>0);
  const hasCosts=(journey?.hpLost??0)>0||(journey?.staminaSpent??0)>0||spent.length>0;
  const delayed=(summary.consequences179??[]).filter((line,i,all)=>!!line.trim()&&all.indexOf(line)===i&&!summary.decisionResult163?.text.includes(line));
  const foundClue=summary.mireOutcome==="A_FULL"||summary.mireOutcome==="B_PARTIAL";

  async function openBag(){
    if(busy.current)return;
    busy.current=true;setLoading(true);setFailed(false);
    try{await onOpenBackpack()}catch{setFailed(true)}finally{busy.current=false;setLoading(false)}
  }
  const result714=presentation714(battle);
  if(result714&&battle)return <TerminalBattle714 receipt={battle} p={result714} life={life} summary={summary}
   close={onClose} primary={onClose} primaryLabel={summary.defeated?"Очнуться в Схроне":"Закрыть итог"}
   secondary={()=>void openBag()} secondaryLabel="Открыть рюкзак" busy={loading}
   extra={<>{postBattleAdvice}{quip&&<p>«{quip}»</p>}{failed&&<p role="status">Не удалось обновить рюкзак. Попробуй ещё раз.</p>}</>}/>;
  return <dialog ref={dialog} className="return-dialog return094" data-return-outcome={kind} aria-labelledby="return-title"
    onCancel={event=>{event.preventDefault();if(!busy.current)onClose()}}>
    <div className="return-card">
      <header className="return-heading">
        <ReturnBackdrop key={kind} kind={kind}/>
        <div className="return-caption"><h2 id="return-title">Возвращение в схрон</h2><p>{badge}</p></div>
      </header>
      <div className="return-scroll" tabIndex={0} role="region" aria-label="Итоги путешествия">
        {summary.decisionResult163&&<DecisionResult163 result={summary.decisionResult163}/>}
        {!!delayed.length&&<section className="return-delayed"><h3>Отголоски пути</h3>{delayed.map((line,i)=><p key={i}>{line}</p>)}</section>}
        <div className="return-trail" aria-label="Пройденный путь">
          <span><ArtTrailIcon name="road"/><b>{summary.location}</b></span>
          <span className="return-trail-line" aria-hidden="true"/>
          <span><ArtTrailIcon name="home"/><b>Схрон</b></span>
          {(summary.credited||journey)&&<small>
            {summary.credited&&!journey&&<span>Путь завершён</span>}
            {journey&&<span>{journey.solved!==undefined&&journey.limit!==undefined?`Этапы маршрута: ${journey.solved} / ${journey.limit}`:`Событий в пути: ${journey.visited}`}</span>}
            {summary.credited&&journey&&<span>Разведка зачтена.</span>}
            {!summary.credited&&journey?.limit!==undefined&&<span>Разведка не зачтена: маршрут не завершён.</span>}
            {!summary.credited&&journey&&journey.limit===undefined&&summary.location==="Заросшая опушка"&&<span>Это отдельная вылазка на Опушку, не маршрут основной разведки.</span>}
          </small>}
        </div>
        <section>
          <h3>В рюкзаке</h3>
          {loot.length?<ul className="return-loot">{loot.map(item=>{
            const story=isStoryTrophy(item.code);
            const rarity=displayRarity(item);
            const grade=rarityLabel160(rarity);
            return <li data-trophy={story||undefined} key={item.variant??item.code}>
              <Goods code={item.code} name={item.name} rarity={rarity} artCode={item.art_code} variant={item.variant}/>
              <b className="return-units">×{item.quantity}</b>
              {(story||grade)&&<small>{story?"Сюжетный трофей":grade}</small>}
              <RareReveal169 rarity={rarity}/>{item.trait169&&<details className="return-trait"><summary>Свойство</summary><TraitCard169 trait={item.trait169}/></details>}
            </li>;
          })}</ul>:<p>Ничего не принесено.</p>}
        </section>
        {summary.community&&summary.community.quantity>0&&<section>
          <h3>В общий ларь</h3>
          <div className="return-share"><Goods code={summary.community.code}/><b>×{summary.community.quantity}</b></div>
        </section>}
        {hasCosts&&<section className="return-loss">
          <h3>Расход в пути</h3>
          <div className="return-costs">
            {(journey?.hpLost??0)>0&&<p><b>−{journey?.hpLost}</b> здоровья</p>}
            {(journey?.staminaSpent??0)>0&&<p><EnergyIcon220 size={17}/> <b>−{journey?.staminaSpent}</b> сил</p>}
            {spent.map(([code,quantity])=><div className="return-share" key={code}><Goods code={code}/><b>−{quantity}</b></div>)}
          </div>
        </section>}
        {(life||battle)&&<section className="return-loss">
          <h3>{opponent153(battle?.enemyId??life?.enemyId,battle?.enemyName)??"Последствия вылазки"}</h3>
          {battle?.kind==="retreat"&&<p>Отступление</p>}
          {life?.cause&&<p>{life.cause}</p>}
          <BattleConsequences153 life={life}/>
          {positiveAmount153(battle?.experience)&&<p>Опыт: +{battle?.experience}</p>}
        </section>}
        {(summary.lostOnReturn>0||(injury&&!life))&&<section className="return-loss">
          <h3>Потери при возвращении</h3>
          {summary.lostOnReturn>0&&<p>Утеряно сырья: {summary.lostOnReturn} ед.</p>}
          {injury&&!life&&<p>{summary.defeated?"У тебя рана. Отдохни перед новым выходом.":"У тебя рана."}</p>}
        </section>}
        {foundClue&&<section className="return-discovery"><h3>Сюжетная находка</h3><p>Весть с межевой сваи. Расскажи о ней Бориславу.</p></section>}
        {postBattleAdvice}
        {quip&&<p className="shron129-aside">«{quip}»</p>}
        {failed&&<p role="status">Не удалось обновить рюкзак. Попробуй ещё раз.</p>}
      </div>
      <nav className="return-actions" aria-label="После похода">
        <button type="button" disabled={loading} onClick={()=>void openBag()}>{loading?"Открываем…":"Открыть рюкзак"}</button>
        <button type="button" disabled={loading} ref={close} onClick={onClose}>Закрыть</button>
      </nav>
    </div>
  </dialog>
}
