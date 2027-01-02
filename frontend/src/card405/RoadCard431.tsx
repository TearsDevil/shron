import {mireNative714,mireP4714,mireCardArt714} from "./mireArt714";
import {afterPlay700} from "./AfterPlay700";
import {useEffect,useLayoutEffect,useRef,useState} from "react";
import type {CardFeedback708} from "./feedback708";
import {cardArtwork708} from "./art";
import {CardFace497,CardPreviewDetails497,type CardPreview497} from "./CardFace497";
import type {Hero179dKit} from "../combat061/hero179d";
import {CardArena523,type Intent523} from "./CardArena523";
import "../combat061/combat.css";
import "./card405.css";
import "./card681.css";
import "./card682.css";
import "./card702.css";
import "./art711.css";
import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {heroFrame} from "../combat061/heroArt063";
import {Frame681,Action681,Meter681,Plate681,Sparks681} from "../ui/gameKit681/GameKit681";
type Target={id:"front"|"rear";name:string;hp:number;maxHp:number};
type Card=CardPreview497&{availableTargets?:Target["id"][]};
type Before560={id:string;label:string;staminaCost:number;requirements:string[];enabled:boolean};
export type RoadView431={preBattleActions?:Before560[];blocked?:boolean;version:string;native6x3?:boolean;trainingRules?:string;rulesVersion?:string;handLimit?:number;playLimit?:number;drawCount?:number;discardCount?:number;spentCount?:number;slotsRemaining?:number;canRedraw?:boolean;redrawStamina?:number;hero?:{model?:"male"|"female"|"neutral";preset?:string};heroKit186?:Hero179dKit;enemyName:string;enemyKind?:string;enemyHealth:number;enemyMaxHealth:number;health:number;maxHealth:number;power:number;stamina:number;maxStamina?:number;block:number;sparks?:number;turn:number;intent:string;intentCode?:Intent523;phase:string;phaseNumber?:number;conditions:string[];targets?:Target[];hand:Card[];canEnd:boolean;canRetreat:boolean;weaponCondition?:number;shieldCondition?:number;armorCondition?:number;bootsCondition?:number;sources?:{weapon?:{template:string;name?:string;durability?:number};shield?:{uuid:string;template:string;name?:string;durability?:number};armor?:{name?:string;template?:string;durability?:number};boots?:{name?:string;template?:string;durability?:number};wrap?:{name?:string;template?:string};magic?:{name?:string;code?:string;card?:string}}};
export default function RoadCard431({v,revision,busy,notice,send,sync,feedback}:{v:RoadView431;revision:number;busy:boolean;notice?:string;send:(id:string)=>void;sync:()=>void;feedback?:CardFeedback708}){
 const [chosen,setChosen]=useState<string>(),[target,setTarget]=useState<Target["id"]>();
 const currentFeedback=feedback?.revision===revision?feedback:undefined;
 const drawn=currentFeedback?.drawn??[];
 const liveTargets=v.targets?.filter(t=>t.hp>0)??[];
 useEffect(()=>{if(!liveTargets.some(t=>t.id===target))setTarget(liveTargets[0]?.id)},[v.targets,target]);
 useEffect(()=>setChosen(undefined),[revision]);
 useEffect(()=>{if(chosen)document.querySelector(".card497-road-detail")?.scrollIntoView({block:"nearest"})},[chosen]);
 const card=v.hand?.find(c=>c.id===chosen),shield=v.sources?.shield;
 const quote=card&&afterPlay700(v,card);
 const retained=v.trainingRules==="5x3"&&v.handLimit===5;
 const mire714=mireNative714(v.version),mireP4=mireP4714(v.version);
 const ritual=mireP4&&card?.sourceRole==="magic"&&!!card.magicCode;
 const id=card&&Number(card.id);
 const cast=ritual&&Number.isInteger(id)&&id!==undefined&&id>=0&&id<24&&card?.castAction==="card_mire_cast_"+"abcdefghijklmnopqrstuvwx"[id]?card.castAction:undefined;
 const shell714=useRef<HTMLElement>(null);
 useLayoutEffect(()=>{
  const root=shell714.current;if(!mire714||!root)return;
  const pane=root.querySelector<HTMLElement>("main"),hand=root.querySelector<HTMLElement>(".card405-hand"),arena=root.querySelector<HTMLElement>(".card523-arena");
  if(!pane||!hand||!arena)return;
  let request=0;
  const size=()=>{
   cancelAnimationFrame(request);
   request=requestAnimationFrame(()=>{
    if(innerHeight<701){root.style.removeProperty("--mire714-arena-height");return;}
    // Use scroll-independent positions. Fit all complete faces before the
    // footer, reducing only the arena; larger fonts retain emergency scroll.
    const occupied=hand.getBoundingClientRect().bottom-pane.getBoundingClientRect().top+pane.scrollTop-arena.clientHeight;
    const target=Math.max(104,Math.min(265,Math.floor(pane.clientHeight-occupied-4)));
    if(root.style.getPropertyValue("--mire714-arena-height")!==target+"px")root.style.setProperty("--mire714-arena-height",target+"px");
   });
  };
  const ro=new ResizeObserver(size);ro.observe(pane);ro.observe(hand);ro.observe(arena);
  window.addEventListener("resize",size);size();
  return()=>{ro.disconnect();window.removeEventListener("resize",size);cancelAnimationFrame(request);root.style.removeProperty("--mire714-arena-height");}
 },[mire714,v.blocked]);
 const handLimit=v.handLimit??(v.native6x3?6:undefined),playLimit=v.playLimit??(v.native6x3?3:undefined);
 const piles=retained&&v.drawCount!=null&&v.discardCount!=null;
 return <section ref={shell714} className="card405-shell card497-shell card523-shell" data-native523="true" data-card681="true" data-card682="true" data-card702={retained?"retained":"legacy"} data-mire714={mire714||undefined} data-mire-p4={mireP4||undefined} role="dialog" aria-label="Схватка в пути" aria-busy={busy}>
 <Frame681 as="header" tone="iron" className="card681-hero-hud"><h2 className="card702-title">Схватка в пути</h2>{!v.blocked&&<>
  <div className="card682-hudline">
   <span className="card682-portrait"><img alt={savedHeroPortrait180(v.hero?.preset)?"Облик героя":"Облик героя не задан"} src={savedHeroPortrait180(v.hero?.preset)??heroFrame({model:"neutral",weapon:null,shield:null},"right","idle").url}/></span>
   <div className="card681-vitals"><Meter681 label="Здоровье" current={v.health} max={v.maxHealth} kind="health"/>{v.maxStamina!=null?<Meter681 label="Силы" current={v.stamina} max={v.maxStamina} kind="stamina"/>:<strong>Силы {v.stamina}</strong>}</div>
   <div className="card682-turn"><span aria-label={(v.native6x3?"Усилие":"Ход")+" "+v.power}>{v.native6x3?<><span className="card682-effort-full" aria-hidden="true">Усилие</span><span className="card682-effort-short" aria-hidden="true">Ус.</span></>:<span>Ход</span>} <b>{v.power}</b></span><Sparks681 count={v.sparks} className="card681-sparks"/></div>
  </div>
 </>}</Frame681>
 <main tabIndex={0} aria-label="Прокручиваемая панель боя">{v.blocked?<p>Не удалось прочитать закреплённые правила боя. Сверь состояние.</p>:<>
 <CardArena523 view={v} revision={revision} active={!v.blocked} native retained={retained} feedback={currentFeedback}/>
 {!!v.preBattleActions?.length&&<Frame681 tone="wood" className="card405-detail" aria-label="Обход до начала боя"><p>До первого действия можно обойти схватку.</p>{v.preBattleActions.map(a=><button key={a.id} type="button" disabled={busy||!a.enabled} onClick={()=>send(a.id)}>{a.label} · {a.staminaCost} сил{a.requirements?.length?" · "+a.requirements.join(", "):""}</button>)}</Frame681>}
 <div className="card523-status">{!retained&&<Plate681>Защита {v.block}</Plate681>}{v.conditions?.length>0&&<details className="card702-conditions"><summary>Состояния · {v.conditions.length}</summary><ul>{v.conditions.map((condition,index)=><li key={index}>{condition}</li>)}</ul></details>}</div>{liveTargets.length>0&&<div className="card405-targets" role="group" aria-label="Выбрать цель">{liveTargets.map(t=><button type="button" disabled={busy} key={t.id} aria-pressed={t.id===target} onClick={()=>setTarget(t.id)}>{t.name} · {t.hp}/{t.maxHp}</button>)}</div>}
 <div className="card682-tray">
 {v.native6x3&&<button type="button" className="card667-handjump card682-actionrail" aria-label="Прокрутить к картам" onClick={()=>document.querySelector(".card405-hand")?.scrollIntoView({block:"start"})}><span className="card682-counters" aria-hidden="true">{Array.from({length:playLimit??3},(_,i)=><i key={i} data-lit682={i<(v.slotsRemaining??0)}>◆</i>)}</span><span>Розыгрыши {v.slotsRemaining}/{playLimit??3}{mire714&&<small className="mire714-hand-count">Рука {v.hand.length}/{handLimit??5} ↓</small>}</span>{retained?<small aria-label={"Защита "+v.block}>⬡ {v.block}</small>:<small>Рука {v.hand.length}/{handLimit??6} ↓</small>}</button>}
 <div className="card405-hand" aria-label={handLimit?"Рука "+v.hand.length+" из "+handLimit:"Рука"}>{v.hand?.map(c=>{const art=cardArtwork708(c.code,{weapon:v.sources?.weapon?.template,weaponUsable:(v.weaponCondition??0)>0,shieldUsable:(v.shieldCondition??0)>0,sourceRole:c.sourceRole,sourceTemplate:c.sourceTemplate,armorUsable:(v.armorCondition??0)>0&&!!v.sources?.armor?.template&&v.sources.armor.template===c.sourceTemplate});const exact=mireP4?mireCardArt714(c,{weapon:v.sources?.weapon?.template,weaponUsable:(v.sources?.weapon?.durability??0)>0,shield:v.sources?.shield?.template,shieldUsable:(v.sources?.shield?.durability??0)>0,armor:v.sources?.armor?.template,armorUsable:(v.sources?.armor?.durability??0)>0,boots:v.sources?.boots?.template,bootsUsable:(v.sources?.boots?.durability??0)>0}):undefined;return <CardFace497 key={c.id} card={c} art={art} mireP4={mireP4} exactArt={exact} six={!!v.native6x3} retained={retained} drawn={drawn.includes(c.id)} selected={chosen===c.id} disabled={busy} onChoose={()=>setChosen(chosen===c.id?undefined:c.id)}/>})}</div></div>
 {card&&<Frame681 tone="leather" className="card405-detail card497-road-detail"><strong>{card.name}</strong><CardPreviewDetails497 card={card} quote={quote} sourceName={card.sourceRole==="weapon"?v.sources?.weapon?.name:card.sourceRole==="shield"?shield?.name:card.sourceRole==="armor"?v.sources?.armor?.name:card.sourceRole==="boots"?v.sources?.boots?.name:card.sourceRole==="magic"?v.sources?.magic?.name :undefined}/>{card.preview?.length?<details key={card.id}><summary>Описание приёма</summary><p>{card.description}</p></details>:<p>{card.description}</p>}<Action681 tone="primary" className="card497-play" disabled={busy||v.blocked||!card.enabled||!!ritual&&!cast||(liveTargets.length>0&&(!target||!card.availableTargets?.includes(target)))} onClick={()=>send(cast??"card431:play:"+card.id+(liveTargets.length?":"+target:""))}>{ritual?"Разыграть наговор":"Сыграть карту"}</Action681>{v.native6x3&&!retained&&<Action681 disabled={busy||v.blocked||!v.canRedraw} onClick={()=>send("card431:redraw:"+card.id)}>Сменить хват · 1 розыгрыш, {v.redrawStamina??1} сил</Action681>}</Frame681>}
 </>}</main>
 <Frame681 as="footer" tone="wood" className="card681-footer"><p role="status">{notice}</p><div className="card702-turnrow">{piles&&<span className="card702-pile" aria-label={"Колода "+v.drawCount}><i aria-hidden="true">▤</i>Колода <b>{v.drawCount}</b></span>}<Action681 tone="primary" className="card497-end" aria-label="Конец хода" disabled={busy||v.blocked||!v.canEnd} onClick={()=>send("card431:end")}>Завершить ход</Action681>{piles&&<span className="card702-pile" aria-label={"Сброс "+v.discardCount}><i aria-hidden="true">▧</i>Сброс <b>{v.discardCount}</b></span>}</div><div><Action681 tone="danger" disabled={busy||v.blocked||!v.canRetreat} onClick={()=>send("card431:retreat")}>Отступить</Action681><Action681 onClick={sync}>Сверить бой</Action681></div></Frame681>
 </section>
}
