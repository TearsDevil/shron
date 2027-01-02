import {BuffyPortrait246,BuffyMotif246,knownBuffyPortrait246,type BuffyPortrait246 as Portrait246,type BuffyMotif246 as Motif246} from "./Buffy246Adornments";
import {FelixRoad214} from "../felix214/Felix214";
import {requestMemory196} from "./memoryIntent196";
import {useGameStore} from "../store/useGameStore";
import type {Trait169} from "../types/game";
import {TraitCard169} from "./Trait169";
import {contentAsset147} from "../art/contentAssets147";
import {DecisionEffectIcon,DecisionResult163,markedReturn163,markReturn163,type DecisionDelta163,type DecisionResult163Data} from "./DecisionResult163";
import {relicArt257,AdventureArt165,validAdventureArt165,roadScene165,tikhovodieArt273,type AdventureArt165Data} from "./AdventureArt165";
import {SparksHud} from "../sparks153/SparksHud";
import {eventFlavor144,readEvent144} from "../narrative129/reading144";
import {Art220} from "./Art220";
import {HearthSigil171} from "./Campaign171";
import {NavigationArt217} from "./NavigationArt217";
import type {Campaign171,Objective141} from "./objective141";
import {markTravel137} from "../lifecycle/departure137";
import {WorldBadge130} from "../world130/WorldBadge130";
import {canShowWeather130,type Conditions130} from "../world130/conditions";
import {useEffect,useLayoutEffect,useRef,useState,type ReactNode} from "react";
import {Goods,Gauge,readable} from "./Artwork";
import {mireOutcomes} from "./MireQuest";
import {MireClueIcon,mireEncounterArt} from "./MireArt";
import {EventPanel081,event081Art} from "./Travel081";
import {JourneyReading153} from "./JourneyReading153";
import {Skirmish098} from "./Skirmish098";
import {BattleReceipt153} from "../sparks153/BattleReceipt153";
import {TerminalBattle714,presentation714} from "./TerminalBattle714";
import type {BattleReceipt153 as FightReceipt,LifeOutcome153} from "../sparks153/battleReceipt";
import {JourneyRemains155,remainsTerrain157a,type JourneyRemains155Data} from "./JourneyRemains155";
import {JourneyMapNotes163} from "./JourneyMapNotes163";
import type {JourneyVisited163} from "./journeyMap163";
import "./journey094.css";
import "./story702.css";
import {Frame681} from "./gameKit681/GameKit681";
import {ExplorationObject225,ExplorationChoices225,privateExplore225} from "./ExplorationObject225";
import {encounterObject225} from "./exploration225";
import "./adventure164.css";

import type {RoadView431} from "../card405/RoadCard431";
export type JourneyEdge={trait169_notice?:string;card431?:RoadView431;
 buffyHut245?:boolean;
 memoryStory196?:string;
 decisionResult163?:DecisionResult163Data;
 adventure164?:{city268?:boolean;battle268?:{enemy:string;hp:number;maxHp:number};title:string;stage:string;stageNumber?:number;art?:string;art165?:AdventureArt165Data;storyId?:string;memory196?:boolean;portrait245?:Portrait246;motif245?:Motif246};
 adventureOffer164?:{id:string;name:string};
 mire?:"approach"|"pile"|"return";mireOutcome?:string;road?:boolean;regionId?:string;enemyName?:string;strikeCost?:number;
 ambushChoices?:{id:"ambush_bait"|"ambush_bell"|"ambush_armor";label:string;staminaCost:number;requirements:string[];mark:"bag"|"back"}[];
 woodGather226?:{id:string;name:string;cost:number};
 marsh146?:{id?:string;name?:string;survey?:{id:string;name:string};memory?:{id:string;name:string};points:{id:string;title:string}[]};
 remains155?:JourneyRemains155Data;
 secret131?:{id:string;name:string};
 sideStory?:{id:string;name:string};
 aside129?:{id:string;name:string};
 weatherScene130?:{id:string;name:string;part:Conditions130["part"];weather:Conditions130["weather"];slot:number};
 mapVisited163?:JourneyVisited163[];
 paths?:{id:string;name:string;regionId?:string}[];gear?:{name:string;now:number;maximum:number}[];
 pack261?:{capacity:number;used:number;remaining:number;load:number;maxLoad:number;overloaded:boolean};
 injuries261?:{code:string;name:string;detail:string;severe:boolean}[];
 supplies?:{id:string;name:string;code?:string}[];limit?:number;solved?:number;step?:number;camp?:boolean;steam277?:number;
 battleOutcome153?:FightReceipt;lifeOutcome153?:LifeOutcome153;
 bleed?:boolean;curse?:number;wounds?:number;complete?:boolean;phase?:string;scene?:string;chapter?:string;area?:string;
 title?:string;sick?:boolean;stock?:Record<string,number>;exhausted?:boolean;visited:string[];notice:string;
 shishigaOutcome143?:"victory"|"retreat"|"escape";shishigaWear143?:{code:string;condition:number};
 enemy:number;energy:number;hp:number;key:boolean;bag:Record<string,{name:string;qty:number;rarity?:string;trait169?:Trait169}>;
 event?:{id?:string;portrait?:string;art?:string;art165?:AdventureArt165Data;background?:string;clueId?:string;description:string;title?:string;sign?:string;
 choices:{id:string;label:string;stamina_cost:number;risk?:string;warning?:string;requirements?:string[];unavailable?:string;supplies?:Record<string,number>}[]};
};
import {ArtTrailIcon as TravelIcon,travelVerb,type TrailIconName as Icon} from "./TrailIcon095";
const places=["starosta_cart","fallen_birch","abandoned_well","boundary_stone","return_trail"];
const labels=["Телега старосты","Упавшая берёза","Колодец","Межевой камень","Обратная тропа"];
type Mode="road"|"event"|"enemy"|"return";
// Art is an already published local path; never load arbitrary URLs from a story.
const adventureArt164=(art?:string)=>art&&/^\/assets\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_-]+\.(?:webp|png|jpe?g)$/.test(art)?contentAsset147(art):undefined;
export function Journey094({edge:e,send,busy,revision,maxHP,maxEnergy,quip,conditions,goal,campaign,onCampaign,onGoal,onRecords,viewerId,onValleyMap,onJourneyMap}:{
 edge:JourneyEdge;goal?:Objective141;campaign?:Campaign171;onCampaign?:()=>void;onGoal?:()=>void;onRecords?:()=>void;onValleyMap?:()=>void;onJourneyMap?:()=>void;quip?:string;viewerId?:string;conditions?:Conditions130;send:(id:string)=>void;busy:boolean;revision:number;maxHP:number;maxEnergy:number;
}){
 useLayoutEffect(()=>{markTravel137("controls");},[]);
 const hutStory=!!e.buffyHut245;
 const cabinArt=contentAsset147("/assets/052/"+(e.phase?.toLowerCase()==="night"?"night":"day")+".jpg");
 const loreId=!hutStory&&!e.mire&&!e.chapter&&!e.event?.clueId&&!e.enemy&&viewerId&&eventFlavor144(e.event?.id)?e.event?.id:undefined;
 const [drawer,setDrawer]=useState<"kit"|"map"|null>(null);
 const kitFocus=useRef<HTMLButtonElement>(null);
 const mapFocus=useRef<HTMLButtonElement>(null);
 const origin=useRef<HTMLButtonElement|null>(null);
 const adventureDeck=useRef<HTMLDivElement>(null);
 const sheet=useRef<HTMLDialogElement>(null);
 function showDrawer(kind:"kit"|"map"){
   origin.current=(kind==="kit"?kitFocus:mapFocus).current;
   setDrawer(kind);
 }
 const mode:Mode=e.enemy>0?"enemy":e.event?"event":e.complete||e.exhausted||e.mire==="return"?"return":"road";
 const noPath=mode==="road"&&e.road&&!e.mire&&!e.paths?.length;
 const readyHome=mode==="return"||noPath;
 const remains155=mode==="enemy"?undefined:e.remains155;
 const [foldedRemains,foldRemains]=useState<number>();
 const showRemains=!!remains155&&foldedRemains!==revision;
 const terminalFight=mode!=="enemy"?e.battleOutcome153:undefined;
 const result714=presentation714(terminalFight);
 const [dismissed714,setDismissed714]=useState<number>();
 const show714=!!result714&&result714.revision===revision&&dismissed714!==revision&&!(viewerId&&markedReturn163(viewerId,"battle714:"+revision));
 function close714(){setDismissed714(revision);if(viewerId)markReturn163(viewerId,"battle714:"+revision);}
 const adventure=e.event&&mode==="event"?e.adventure164:undefined;
 const eventArt165=adventure?.art165??(mode==="event"?e.event?.art165:undefined);
 const activeArt165=validAdventureArt165(eventArt165)?eventArt165:undefined;
 const resultArt165=validAdventureArt165(e.decisionResult163?.art165)?e.decisionResult163.art165:undefined;
 const outcomeArt165=!adventure&&mode!=="event"&&mode!=="enemy"&&!showRemains?resultArt165:undefined;
 const artFallback165=hutStory?cabinArt:adventureArt164(adventure?.art)??(/^[a-z0-9_]+$/.test(e.scene??"")?contentAsset147("/assets/042/bg_"+e.scene+".webp"):"/assets/041/forest.webp");
 const showReceiptArt165=!!resultArt165&&!outcomeArt165&&resultArt165.src!==activeArt165?.src;
 // A 250B branch's returned result is literally the next scene prose.
 // Keep the committed receipt (including its measured deltas), not two
 // identical reading cards that compete with the player's next choice.
 const sameRelicReceipt=mode==="event"&&/^250_(?:axe|shield|boots|ward)$/.test(e.event?.id??"")&&
   e.decisionResult163?.eventId===e.event?.id&&e.decisionResult163?.text===e.event?.description;
 const sceneKey=JSON.stringify([mode,e.regionId,e.area,e.mire,e.visited.length,e.event?.id,e.event?.title,e.chapter,e.event?.description]);
 const object225=privateExplore225&&mode==="event"&&!adventure&&!e.chapter&&!showRemains&&!!e.event?.choices.length&&encounterObject225(e.event.id)?e.event.id:undefined;
 const [openObject225,setOpenObject225]=useState<string>();
 const objectOpen225=!!object225&&openObject225===sceneKey;
 const closeObject225=()=>setOpenObject225(undefined);
 useEffect(()=>{closeObject225()},[revision]);

 useLayoutEffect(()=>{if(adventureDeck.current)adventureDeck.current.scrollTop=0;},[adventure?.stage,sceneKey]);
 // DecisionResult163 contains the server's exact accepted-command deltas.
 // Adjacent snapshots can differ due to other reads/recovery and are never
 // a substitute for a receipt. Older saves retain their factual bag/HUD only.
 useEffect(()=>{
   const node=sheet.current;
   if(drawer&&node&&!node.open)node.showModal();
   if(!drawer&&node?.open){node.close();origin.current?.focus();}
 },[drawer]);
 const progress=e.limit&&e.solved!==undefined&& !e.mire?{value:e.solved,max:e.limit}:undefined;
 const step=e.mire==="return"?2:e.mire==="pile"?1:e.mire==="approach"?0:undefined;
 // Do not repeat a newly reported status immediately below its receipt.
 // Persisting hazards remain visible on subsequent steps.
 const receiptHazards=new Set(e.decisionResult163?.changes.filter(row=>row.kind==="status"||row.kind==="wounds").map(row=>row.name)??[]);
 const hazards:{kind:DecisionDelta163["kind"];name:string;value?:number}[]=[
   ...(e.sick?[{kind:"status" as const,name:"Отравление"}]:[]),
   ...(e.bleed?[{kind:"status" as const,name:"Кровотечение"}]:[]),
   ...(e.wounds?[{kind:"wounds" as const,name:"Раны",value:e.wounds}]:[]),
   ...(e.curse?[{kind:"status" as const,name:"Проклятие",value:e.curse}]:[]),
   ...(e.injuries261??[]).map(i=>({kind:"status" as const,name:i.name})),
 ].filter(h=>!receiptHazards.has(h.name));
 const loot=Object.entries(e.bag);
 const packSupplies=Object.values((e.supplies??[]).reduce<Record<string,{id:string;name:string;code?:string;count:number}>>((out,i)=>{const k=i.code??i.name;out[k]??={...i,count:0};out[k].count++;return out;},{}));
 const home=e.mire?"mire:return":"home";
 const homeLabel=hutStory?(mode==="event"?"Отложить":"К очагу"):"Вернуться в избу";
 function action(id:string,label:string,icon:Icon,cost=0,supplies:Record<string,number>={},reason?:string,requirements?:string[],primary=false,lite=false,scenario=false){
   const entries=Object.entries(supplies);
   const fixedShortFee=scenario&&!e.road&&e.event?.id?.startsWith("PROP_042_EVT_")&&cost>0;
   const missing=entries.some(([code,qty])=>(e.stock?.[code]??0)<qty);
   const disabled=reason||(cost>e.energy?"Не хватает сил":missing?"Не хватает припасов":"");
   const tag=id.startsWith("path:")||id==="mire:approach"?"path":id===home?"home":id==="retreat"?"retreat":id==="strike"?"strike":undefined;
   return <button type="button" className={"journey-choice travel094-action"+(!scenario&&primary?" art220-travel-button":"")} data-lite={lite||undefined} data-primary={(!scenario&&primary)||undefined} key={id}
     data-journey-action={tag} data-travel094-action={id} disabled={busy||!!disabled} onClick={()=>send(id)}>
     <span className="travel094-medallion" aria-hidden="true">{icon==="road"?<Art220 name="walk" size={26} fallback={<TravelIcon name={icon}/>}/>:icon==="home"?<Art220 name="home" size={26} fallback={<TravelIcon name={icon}/>}/>:!scenario&&icon==="eye"?<Art220 name="inspect" size={26} fallback={<TravelIcon name={icon}/>}/>:!scenario&&icon==="hand"?<Art220 name="hand" size={26} fallback={<TravelIcon name={icon}/>}/>:<TravelIcon name={icon}/>}</span>
     <span className="travel095-action-copy"><strong>{label}</strong>
       {(!scenario||id==="strike")&&(cost>0||entries.length>0||!!requirements?.length||disabled)&&<small>
         {cost>0&&<b className="travel094-energy-cost" aria-label={cost+" сил"}><DecisionEffectIcon kind="stamina" name="Силы"/>{cost} {cost%100>=11&&cost%100<=14?"сил":cost%10===1?"сила":cost%10>=2&&cost%10<=4?"силы":"сил"}</b>}
         {entries.map(([code,qty])=><b key={code} className="travel095-cost-item"><Goods code={code}/> ×{qty}</b>)}
         {requirements?.map(tool=><b key={tool}>{tool}</b>)}
         {disabled&&<span>{readable(disabled)}</span>}
       </small>}
       {scenario&&(fixedShortFee||disabled)&&<small>
         {fixedShortFee&&<b className="travel094-energy-cost" aria-label={cost+" сил"}><DecisionEffectIcon kind="stamina" name="Силы"/>{cost} {cost%100>=11&&cost%100<=14?"сил":cost%10===1?"сила":cost%10>=2&&cost%10<=4?"силы":"сил"}</b>}
         {disabled&&<span>Недоступно</span>}
       </small>}
     </span>
   </button>
 }
 const transitions:ReactNode=mode==="enemy"?<>
   {action("strike","Ударить","blade",e.strikeCost??2,{},undefined,undefined,false,false,true)}
   {e.ambushChoices?.map(c=>action(c.id,c.label,c.mark,c.staminaCost,{},undefined,undefined,false,false,true))}
 </>:
   mode==="event"?e.event?.choices.map(c=>action(c.id,c.label,travelVerb(c.id,c.label),c.stamina_cost,c.supplies,c.unavailable,undefined,false,false,true)):
   mode==="road"?e.road?(e.paths??[]).map(p=>action(p.id,p.name,"road",e.step,{},undefined,undefined,true)):
   e.area?!e.exhausted&&action("explore","Идти по следу","road",e.step??3,{},undefined,undefined,true):
   places.map((id,i)=>action(id,labels[i],"road",3,{},e.visited.includes(id)?"Уже осмотрено":undefined,undefined,true)):null;
 const mapTitle="Карта текущего пути";
 const kitTitle="Снаряжение и припасы";
 const meter=progress?<><progress className="trip-progress" aria-label="Пройдено решений" value={progress.value} max={progress.max}/><b>{progress.value}/{progress.max}</b></>:
   step!==undefined?<span><TravelIcon name="road"/> Этап {step+1}/3</span>:
   <span><TravelIcon name="road"/> Осмотрено мест: {e.visited.length}</span>;
 return <section className="forest expedition-panel journey-scene travel094" data-travel081-mode="turns" data-route-scene={e.scene}
    data-city273={tikhovodieArt273(activeArt165?.src)||tikhovodieArt273(outcomeArt165?.src)||undefined} data-buffy245-hut-story={hutStory||undefined} data-travel094-mode={mode} data-road233={roadScene165(activeArt165)||roadScene165(outcomeArt165)||undefined} data-art165={activeArt165?"scene":outcomeArt165?"outcome":undefined} data-relic-story257={relicArt257(activeArt165?.src)||relicArt257(outcomeArt165?.src)||undefined} data-adventure164={adventure?true:undefined} data-adventure164-stage={adventure?.stage} data-journey155={showRemains||undefined} aria-label={hutStory?"История у очага":"Путешествие"}>
   <div className="travel094-hud">
     <div>{hutStory?<small>У ОЧАГА</small>:conditions?<WorldBadge130 conditions={conditions} location="route"/>:e.phase?.toLowerCase()==="night"&&<small>НОЧНАЯ ТРОПА</small>}<h2>{hutStory?adventure?.title??e.title??"Баффи":e.title||"Заросшая опушка"}</h2></div>
     <nav className="travel095-tools" aria-label={hutStory?"Записи":"Путевые инструменты"}>
       {campaign&&onCampaign&&<button type="button" className="travel094-bag travel217-quest" data-campaign171-open aria-label="Открыть книгу «Последний очаг»" onClick={onCampaign}><NavigationArt217 name="quest" fallback={<HearthSigil171/>}/></button>}
       {!hutStory&&onValleyMap&&<button type="button" className="travel094-bag" data-coop156-world-map onClick={onValleyMap} aria-label="Живая карта долины"><TravelIcon name="eye"/></button>}
       {e.memoryStory196&&viewerId?<button type="button" className="travel094-bag memory196-revisit" aria-label="Открыть память этой истории" onClick={()=>{requestMemory196(viewerId,e.memoryStory196!);useGameStore.getState().setActiveModal("CHRONICLE");}}><img src="/assets/041/book.webp" alt="" width={24} height={24}/></button>:onRecords&&<button type="button" className="travel094-bag" onClick={onRecords} aria-label="Найденные записи"><TravelIcon name="note"/></button>}
       {!hutStory&&<button type="button" ref={mapFocus} className="travel094-bag" onClick={()=>onJourneyMap?onJourneyMap():showDrawer("map")} aria-label={mapTitle}><NavigationArt217 name="map" fallback={<TravelIcon name="map"/>}/></button>}
       {!hutStory&&<button type="button" ref={kitFocus} className="travel094-bag" onClick={()=>showDrawer("kit")} aria-label={kitTitle}>
         <NavigationArt217 name="backpack" fallback={<TravelIcon name="bag"/>}/>{e.pack261?<b aria-label="Расходники в комплекте">{e.pack261.used}/{e.pack261.capacity}</b>:loot.length>0&&<b>{loot.length}</b>}</button>}
     </nav>
     <div className="travel095-pulse">
       <div className="travel094-vitals"><Gauge type="heart" value={e.hp} max={maxHP}/><Gauge type="energy" value={e.energy} max={maxEnergy}/></div>
       <SparksHud/>
       {!hutStory&&<div className="travel094-progress">{meter}</div>}
     </div>
     {adventure&&adventure.title!==e.event?.title&&<div className="travel164-chapter" aria-label="Текущее приключение"><span>{readable(adventure.title)}</span>{adventure.stageNumber!==undefined&&<b aria-label={"Сцена "+adventure.stageNumber}>{adventure.stageNumber}</b>}</div>}
     {!hutStory&&!adventure&&goal&&onGoal&&(mode==="road"||mode==="return")&&
       <p className="travel217-local" aria-label="Текущая цель маршрута">{goal.action}</p>}
     {!hutStory&&!adventure&&goal&&mode!=="road"&&mode!=="return"&&<p className="travel217-local" aria-label="Текущая цель маршрута">{goal.action}</p>}
   </div>
   <div className="travel094-view" key={roadScene165(activeArt165)?adventure?.storyId:sceneKey}>
     {mode==="event"&&e.event&&<EventPanel081 id={e.event.id}
       portrait={<FelixRoad214 portrait={e.event.portrait} eventId={e.event.id}/>} storyInDeck art165={activeArt165} title={e.event.title!==e.title?e.event.title:undefined} description={e.event.description} sign={e.event.sign} scene={hutStory?undefined:e.event.background??e.scene} fallbackArt={hutStory?cabinArt:undefined} priority={hutStory?adventureArt164(adventure?.art)??cabinArt:adventureArt164(adventure?.art)??mireEncounterArt(e.event.id)??event081Art(e.event.art)}>
       {e.event.clueId&&<div className="mire-clue mire-clue-preview"><MireClueIcon id={e.event.clueId}/>Ремень на свае</div>}
     </EventPanel081>}
     {object225&&!objectOpen225&&<ExplorationObject225 eventId={object225} busy={busy} key={sceneKey} onOpen={()=>setOpenObject225(sceneKey)}/>}
     {objectOpen225&&<ExplorationChoices225 close={closeObject225}>{transitions}</ExplorationChoices225>}
     {outcomeArt165&&<div className="art165-outcome"><AdventureArt165 key={outcomeArt165.src} art={outcomeArt165} fallback={artFallback165} title={e.decisionResult163?.title??"Итог событий"}/></div>}
     {mode==="enemy"&&<Skirmish098 className="travel094-encounter" name={e.enemyName} hp={e.enemy}/>}
     {remains155&&showRemains&&<JourneyRemains155 data={remains155} terrain={e.mire?"swamp":remainsTerrain157a(e.regionId)} onHide={()=>foldRemains(revision)} actions={<>
       {action("expedition.remains.search","Обыскать останки","hand",0,{},undefined,undefined,false,false,true)}
       {action("expedition.remains.pass","Пройти мимо","back",0,{},undefined,undefined,false,false,true)}
     </>}/>}
   </div>
   <div className="travel094-deck" data-story702-deck={mode==="event"||undefined} ref={adventureDeck} tabIndex={mode==="event"?0:undefined} role={mode==="event"?"region":undefined} aria-label={mode==="event"?"Решения и последствия":undefined}>
     {/* Authored narrative transitions are shown in the order they happened:
         the committed result, then the newly reached scene and its choices.
         The same receipt component is used once; no independent UI reward. */}
     {adventure&&e.decisionResult163&&<div className="travel217-receipt" aria-label="Последнее завершённое действие"><DecisionResult163 compact702 result={e.decisionResult163} hideArt={!showReceiptArt165} artFallback={artFallback165}/></div>}
     {mode==="event"&&e.event&&!sameRelicReceipt&&<Frame681 as="section" tone="leather" className="travel207-story" data-story220-inline data-buffy246-portrait={knownBuffyPortrait246(adventure?.portrait245)||undefined} aria-label="Текущая сцена"><BuffyPortrait246 key={adventure?.portrait245?.src} portrait={adventure?.portrait245}/><JourneyReading153 compact702 key={sceneKey} title={e.event.title||"Событие в пути"} text={e.event.description} sign={e.event.sign} onReadFlavor={loreId&&viewerId?()=>readEvent144(viewerId,loreId,revision):undefined}/><BuffyMotif246 key={adventure?.motif245?.src} motif={adventure?.motif245}/></Frame681>}
     {!adventure&&e.decisionResult163&&<div className="travel217-receipt" aria-label="Последнее завершённое действие"><DecisionResult163 compact702 result={e.decisionResult163} hideArt={!showReceiptArt165} artFallback={artFallback165}/></div>}
     {e.trait169_notice&&!e.decisionResult163?.text.includes(e.trait169_notice)&&(e.decisionResult163||!e.notice?.includes(e.trait169_notice))&&<p className="trait169-proc" role="status">{e.trait169_notice}</p>}
     {remains155&&!showRemains&&<button type="button" className="journey155-fold journey155-reopen" onClick={()=>foldRemains(undefined)}>Последний след</button>}
     {terminalFight&&<BattleReceipt153 key={revision+"-battle"} receipt={terminalFight} life={e.lifeOutcome153}
       region={e.mire?"mire":"edge"} note={!e.decisionResult163&&e.notice?readable(e.notice):undefined} objective={goal?.action} compact adviceKey={"road:"+revision} adviceVitals={{hp:e.hp,maxHp:maxHP}}/>}
     {(hazards.length>0||(!e.decisionResult163&&!terminalFight&&e.notice)||quip||mode==="return"||(!e.paths?.length&&mode==="road"&&(e.road||e.exhausted)))&&<div className="travel094-notice" role="status">
       {mode==="return"&&<h3 data-journey220-complete>{hutStory?"История завершена":e.mire==="return"?mireOutcomes[e.mireOutcome||""]||"Путь домой":e.exhausted?"Мест больше нет":"Маршрут пройден"}</h3>}
       {!hutStory&&e.exhausted&&mode==="return"&&<p>{e.visited.length>=5?"Все доступные места осмотрены.":"Новых следов сейчас не найти."} Пора отнести находки в избу.</p>}
       {!hutStory&&mode==="return"&&e.complete&&e.road&&!e.mire&&<p>Вернись в избу, чтобы завершить разведку.</p>}
       {!e.decisionResult163&&e.notice&&!terminalFight&&<JourneyReading153 key={revision+"-"+sceneKey} result title="Итог события" text={readable(e.notice)}/>}
       {!hutStory&&noPath&&<p>Дальше нет доступного пути. Можно вернуться в избу с находками.</p>}
       {!!hazards.length&&<ul className="travel094-hazards" aria-label="Действующие состояния">{hazards.map(h=><li key={h.name}><DecisionEffectIcon kind={h.kind} name={h.name}/><span>{h.name}{h.value!==undefined&&" "+h.value}</span></li>)}</ul>}
       {!hutStory&&quip&&<small className="shron129-aside">«{quip}»</small>}
     </div>}
     <div className="travel095-dock">
     <div className="trail-choices travel094-actions">{!objectOpen225&&transitions}{objectOpen225&&<button type="button" className="exploration225-back" onClick={closeObject225}>Вернуться к тексту и действиям</button>}
       {(mode==="road"||mode==="return")&&e.woodGather226&&action(e.woodGather226.id,e.woodGather226.name,"hand",e.woodGather226.cost)}
       {(mode==="road"||mode==="return")&&e.adventureOffer164&&action(e.adventureOffer164.id,e.adventureOffer164.name,"note")}
       {(mode==="road"||mode==="return")&&e.marsh146?.id&&action(e.marsh146.id,e.marsh146.name??"Болотная история","note")}
       {(mode==="road"||mode==="return")&&e.marsh146?.survey&&action(e.marsh146.survey.id,e.marsh146.survey.name,"eye")}
       {(mode==="road"||mode==="return")&&e.marsh146?.memory&&action(e.marsh146.memory.id,e.marsh146.memory.name,"note")}
       {(mode==="road"||mode==="return")&&e.secret131&&action(e.secret131.id,e.secret131.name,"eye")}
       {(mode==="road"||mode==="return")&&e.sideStory&&action(e.sideStory.id,e.sideStory.name,"note")}
       {(mode==="road"||mode==="return")&&e.aside129&&action(e.aside129.id,e.aside129.name,"note")}
       {(mode==="road"||mode==="return")&&e.weatherScene130&&canShowWeather130(e.weatherScene130,conditions)&&
         action(e.weatherScene130.id,e.weatherScene130.name,"eye")}
       {mode==="road"&&e.camp&&!!e.steam277&&action("camp_steam","Привал с припаркой ×1 · +"+e.steam277+" здоровья","fire",0,{dry_branch:1})}
       {mode==="road"&&e.camp&&action("camp","Привал","fire",0,{dry_branch:1})}
     </div>
     {(mode==="road"||mode==="return")&&!!e.marsh146?.points?.length&&<details className="travel163-known-points">
       <summary>Отмеченные места в Топи · {e.marsh146.points.length}</summary>
       <div className="trail-choices travel094-actions">
        {e.marsh146.points.filter(point=>![e.marsh146?.id,e.marsh146?.survey?.id,e.marsh146?.memory?.id].includes(point.id)).map(point=>action(point.id,point.title,"map"))}
       </div>
     </details>}
     {e.pack261&&!hutStory&&mode!=="enemy"&&<button type="button" className="travel261-kit-quick" onClick={()=>showDrawer("kit")} disabled={busy}><NavigationArt217 name="backpack" fallback={<TravelIcon name="bag"/>}/>Припасы · {e.pack261.used}/{e.pack261.capacity}</button>}
     <div className="travel094-exits">
       {!hutStory&&!e.mire&&!adventure?.battle268&&(mode==="event"||e.road&&mode==="enemy")&&action("retreat",(adventure||e.event?.id?.startsWith("EVT_131_")||e.event?.id?.startsWith("EVT_146_"))?"Отложить":"Отступить","back",0,{},undefined,undefined,false,true)}
       {!adventure?.battle268&&action(home,homeLabel,"home",0,{},undefined,undefined,readyHome,!readyHome&&!hutStory)}
     </div>
   </div></div>
   {show714&&terminalFight&&result714&&<TerminalBattle714 key={result714.revision} receipt={terminalFight} p={result714}
      close={close714} primary={close714} primaryLabel="Продолжить вылазку"
      secondary={adventure?.battle268?undefined:()=>send(home)} secondaryLabel="В Схрон" busy={busy}/>}
   {!hutStory&&<dialog className="travel094-kit" ref={sheet} onCancel={event=>{event.preventDefault();setDrawer(null)}} aria-label={drawer==="map"?mapTitle:kitTitle}>
     <div className="travel094-kit-head"><h3>{drawer==="map"?mapTitle:kitTitle}</h3><button type="button" className="travel094-bag" autoFocus onClick={()=>setDrawer(null)} aria-label={drawer==="map"?"Закрыть карту пути":"Закрыть снаряжение"}><TravelIcon name="close"/></button></div>
     {drawer==="map"?<div className="travel094-kit-scroll travel095-map">
       <JourneyMapNotes163 journey={{currentId:e.regionId??e.area??"overgrown_edge",region:e.title??"Заросшая опушка",
        visited:e.visited,mapVisited163:e.mapVisited163,paths:e.paths,landmarks:e.marsh146?.points,event:e.event,goal,progress,bag:e.bag}}/>
     </div>:<div className="travel094-kit-scroll">
       {!!e.gear?.length&&<ul>{e.gear.map((g,i)=><li key={i}>{g.name}<Gauge type="wear" value={g.now} max={g.maximum}/></li>)}</ul>}
       {e.pack261&&<section className="travel261-pack"><strong>Походный комплект: {e.pack261.used}/{e.pack261.capacity}</strong><p>Нагрузка: {e.pack261.load}/{e.pack261.maxLoad}{e.pack261.overloaded?" · Перегруз":""}</p></section>}
       {!!e.injuries261?.length&&<section className="travel261-pack"><h4>Состояние героя</h4>{e.injuries261.map(i=><div key={i.code}><strong>{i.name}</strong><p>{i.detail}</p></div>)}</section>}
       {!e.gear?.length&&!e.supplies?.length&&<p>Снаряжения и расходников нет.</p>}
       {!adventure?.city268&&!!e.gear?.some(i=>i.now<i.maximum)&&action("mend","Подлатать","blade",0,{iron_strip:1})}
       {adventure?.battle268?<p>В схватке лечение доступно среди боевых действий.</p>:e.pack261?packSupplies.map(i=><div key={i.code??i.name} className="travel261-supply">{i.code&&<Goods code={i.code}/>}<div>{action("use:"+i.id,i.name+" · ×"+i.count,"bag")}</div></div>):e.supplies?.map(i=>action("use:"+i.id,i.name,"bag"))}
       {Object.entries(e.stock??{}).some(([,qty])=>qty>0)&&<ul className="travel094-loot" aria-label="Припасы">{Object.entries(e.stock??{}).filter(([,qty])=>qty>0).map(([id,qty])=><li key={id}><Goods code={id}/> ×{qty}</li>)}</ul>}
       {(loot.length>0||e.key)&&<><h4>Походная добыча</h4><ul className="travel094-loot">
       {e.key&&<li><Goods code="starosta_key"/> ×1</li>}
       {loot.map(([id,item])=><li key={id}><Goods code={id} name={item.name} rarity={item.rarity}/> ×{item.qty}<TraitCard169 trait={item.trait169}/></li>)}</ul></>}
     </div>}
   </dialog>}
 </section>;
}
