import {AfterPlay700,type afterPlay700} from "./AfterPlay700";
import {Indicator452} from "./CombatIndicators452";
import {cardArt405} from "./art";
import {frame681} from "./frame681";
import type {MireCardArt714} from "./mireArt714";
import {categorySymbol711} from "./art711";
import {useState,type CSSProperties} from "react";
export type Preview497={label:string;value?:number|string;condition?:string;detail?:string};
export type CardPreview497={id:string;code:string;name:string;cost:number;staminaCost?:number;description:string;enabled:boolean;sourceRole?:string;sourceTemplate?:string;sourceName?:string;sourceUUID?:string;magicCode?:string;castAction?:string;preview?:Preview497[];previewReasons?:string[]};
const roles:Record<string,string>={weapon:"оружие",shield:"щит",armor:"броня",boots:"обувь",body:"тело",skill:"умение",supply:"припас",magic:"наговор",memory:"память вещи"};
const categories:Record<string,keyof typeof cardArt405.frameCategories>={c454_001:"attack",c454_002:"attack",c454_003:"attack",c454_021:"attack",c454_022:"attack",c454_026:"attack",c454_031:"attack",c454_038:"attack",c454_053:"defense",c454_081:"dodge",c454_101:"tactical",c454_103:"tactical",memory457_stone:"defense",memory515_shield:"defense",memory489_service:"attack",memory489_grip:"defense",memory489_survivor:"armor",memory489_mud:"dodge",memory489_far:"dodge",jab:"attack",finish:"attack",rush:"attack",cut:"attack",chop:"attack",nick:"attack",club:"weapon",knock:"weapon",oak:"weapon",stab:"attack",thrust:"attack",aim:"tactical",guard:"defense",ward:"defense",rip:"counter",counter:"counter",parry:"defense",sidestep:"dodge",duck:"dodge",band:"consumable",tonic440:"consumable",breath439:"tactical",blood:"spell",hex:"spell",frost:"spell",spark:"spell",spell_force:"spell",spell_guard:"spell"};
const category=(c:CardPreview497)=>c.sourceRole==="magic"&&c.magicCode?"spell":Object.prototype.hasOwnProperty.call(categories,c.code)?categories[c.code]:c.sourceRole==="magic"?"spell":c.sourceRole==="supply"?"consumable":"tactical";
const marks667:Record<keyof typeof cardArt405.frameCategories,string>={attack:"⚔",defense:"⬡",dodge:"↶",counter:"↻",tactical:"◈",weapon:"⚔",armor:"⬡",spell:"✧",curse:"✧",consumable:"✚"};
const labels523:Record<keyof typeof cardArt405.frameCategories,string>={attack:"Атака",defense:"Защита",dodge:"Манёвр",counter:"Ответ",tactical:"Тактика",weapon:"Атака",armor:"Защита",spell:"Наговор",curse:"Проклятие",consumable:"Припас"};
const costAlreadyShown523=(effect:Preview497,card:CardPreview497,six:boolean)=>
 effect.label==="Усилие (расход)"&&six&&effect.value===card.cost||
 effect.label==="Силы (расход)"&&six&&card.staminaCost!=null&&effect.value===card.staminaCost||
 effect.label==="Розыгрыш (расход)"&&six&&effect.value===1;
export function faceRows523(card:CardPreview497,six:boolean,allNative=false){
 const rows=(card.preview??[]).filter(row=>!costAlreadyShown523(row,card,six));
 // On P4 reveal every server-provided numeric effect, including magic
 // materials and extra wear; pure conditional notes remain expandable.
 const visible=allNative?rows.filter((row,i)=>i<2||typeof row.value==="number"||typeof row.value==="string"||!!card.magicCode&&row.label==="Наговор"):rows.slice(0,2);
 return {visible,more:Math.max(0,rows.length-visible.length)};
}
const glyph523:Readonly<Record<string,string>>={"Урон":"⚔","Защита":"⬡","Здоровье (восстановление)":"✚","Лечение":"✚","Дополнительная защита":"⬡","Дополнительная защита повязки":"⬡","Уклон":"↶","Возврат усилия":"↻","Передышка":"↻","Смена позиции":"↶","Прикрытие":"⬡","Метка":"◈","Припас (расход)":"◉","Износ оружия":"◇","Память вещи":"◇"};
const value=(v:Preview497["value"])=>v===undefined||v===null||v===""?null:v;
function Effect497({effect,extended=false,primary=false,nativeMagic=false}:{effect:Preview497;extended?:boolean;primary?:boolean;nativeMagic?:boolean}){
 const glyph=Object.prototype.hasOwnProperty.call(glyph523,effect.label)?glyph523[effect.label]:undefined;
 const label=nativeMagic&&effect.label==="Припас (расход)"&&effect.detail?effect.detail:nativeMagic&&effect.label==="Износ оружия"?"Износ всего":nativeMagic&&effect.label==="Наговор: износ"?"В т.ч. наговор":!extended&&effect.label==="Возврат усилия"?"Усилие +":!extended&&effect.label==="Здоровье (восстановление)"?"Лечение":!extended&&effect.label==="Припас (расход)"?"Припас":effect.label;
 return <li className={"card497-effect"+(primary?" card523-primary":"")}><span>{glyph&&<span className="card523-glyph" aria-hidden="true">{glyph} </span>}{label}{value(effect.value)!==null&&<> <b>{effect.value}</b></>}</span>{effect.condition&&<small title={effect.condition}>{!extended&&effect.condition.length>32&&!(nativeMagic&&effect.label==="Наговор")?"Условно · подробнее":effect.condition}</small>}{extended&&effect.detail&&<small>{effect.detail}</small>}</li>;
}
export function CardFace497({card,art,selected,disabled,six,retained=false,drawn=false,onChoose,mireP4=false,exactArt}:{card:CardPreview497;art?:string;exactArt?:MireCardArt714;mireP4?:boolean;selected:boolean;disabled:boolean;six:boolean;retained?:boolean;drawn?:boolean;onChoose:()=>void}){
 const [failedArt,setFailedArt]=useState<string>();
 const [failedSymbol,setFailedSymbol]=useState<string>();
 const originalArt=mireP4?exactArt?.url:art;
 const shownArt=originalArt&&originalArt!==failedArt?originalArt:undefined;
 const kind=category(card),frame=cardArt405.frames[cardArt405.frameCategories[kind]],rows=faceRows523(card,six,mireP4);
 const symbol=categorySymbol711(kind);
 const blockedReason=!card.enabled?card.previewReasons?.[0]:undefined;
 const material=frame681(mireP4&&kind==="spell"?"tactical":kind),area=material?.aperture;
 const frameStyle=material&&area?{"--frame681":`url("${material.url}")`,"--art-x681":100*area.x/416+"%","--art-y681":100*area.y/624+"%","--art-w681":100*area.w/416+"%","--art-h681":100*area.h/624+"%"} as CSSProperties:undefined;
 return <button type="button" className="card405-card card497-face" data-card-category={kind} data-card-available={card.enabled} data-mire-card-art={mireP4?(shownArt?exactArt?.kind:"category"):undefined} data-mire-magic={mireP4?card.magicCode:undefined} data-frame681={material?.role} data-drawn702={drawn||undefined} style={frameStyle} aria-pressed={selected} disabled={disabled} onClick={onChoose}>
  <span className="card497-picture" style={frame?{backgroundImage:`url("${import.meta.env.BASE_URL+frame}")`}:undefined}>{shownArt?<img src={import.meta.env.BASE_URL+shownArt} alt="" loading="lazy" decoding="async" onError={()=>setFailedArt(shownArt)}/>:mireP4&&symbol&&symbol!==failedSymbol?<img className="mire714-category-fallback" src={import.meta.env.BASE_URL+symbol} alt={"Знак категории: "+labels523[kind]} onError={()=>setFailedSymbol(symbol)}/>:<span className="card497-noart" aria-hidden="true">{marks667[kind]}</span>}{mireP4&&shownArt&&exactArt?.kind==="source"&&<span className="mire714-source-badge">Источник</span>}{mireP4&&!shownArt&&<span className="mire714-source-badge" title={"Знак категории: "+labels523[kind]}>Знак</span>}<span className="card523-category">{labels523[kind]}</span>{symbol&&(symbol!==failedSymbol||kind==="dodge"||kind==="curse")&&<span className="card711-category" data-category711={kind} title={labels523[kind]}>{symbol!==failedSymbol?<img src={import.meta.env.BASE_URL+symbol} alt={labels523[kind]} loading="lazy" decoding="async" onError={()=>setFailedSymbol(symbol)}/>:<span className="card712-fallback" role="img" aria-label={labels523[kind]}>{marks667[kind]}</span>}</span>}<span className="card497-cost" aria-label={(retained&&card.staminaCost!=null?"Силы: ":six?"Усилие: ":"Силы: ")+(retained&&card.staminaCost!=null?card.staminaCost:card.cost)}>{retained&&card.staminaCost!=null?card.staminaCost:card.cost}<small>{retained&&card.staminaCost!=null?"сил":six?"усил.":"сил" }</small></span></span>
  <span className="card681-wordplate">
  <span className="card497-title">{retained?card.name.replace("Перехватить","Перехва\u00adтить").replace("Пригнуться","Пригнуть\u00adся"):card.name}</span>

  {six&&card.staminaCost!=null&&<span className="card497-actualcost">{retained?"Усилие: "+card.cost:"Силы: "+card.staminaCost}</span>}
  {blockedReason&&!retained?<span className="card497-unavailable card667-blocked-reason">{blockedReason}</span>:!!card.preview?.length?<><ul className="card497-effects">{rows.visible.map((effect,i)=><Effect497 key={i} effect={effect} primary={i===0} nativeMagic={mireP4&&!!card.magicCode}/>)}</ul>{rows.more>0&&<span className="card523-more">+{rows.more} · подробнее</span>}</>:<span className="card497-legacy">Эффект в описании</span>}
  {!card.enabled&&(!blockedReason||retained)&&<span className="card497-unavailable">Недоступно · подробнее</span>}
  </span>
 </button>
}
export function CardPreviewDetails497({card,sourceName,quote}:{card:CardPreview497;sourceName?:string;quote?:ReturnType<typeof afterPlay700>}){
 const reasons=quote?card.previewReasons?.filter(r=>r!=="Эффект этого розыгрыша при текущем состоянии боя."):card.previewReasons;
 const source=card.sourceRole&&Object.prototype.hasOwnProperty.call(roles,card.sourceRole)?roles[card.sourceRole]:undefined;
 return <>
  {source&&<p className="card497-source">Источник: {source}{(card.sourceName??sourceName)?" · "+(card.sourceName??sourceName):""}</p>}
  {quote&&<AfterPlay700 quote={quote}/>}
  {card.preview?.length?<ul className="card497-effects card497-effects-detail">{(quote?.effects??card.preview).map((effect,i)=><Effect497 key={i} effect={effect} extended nativeMagic={!!card.magicCode}/>)}</ul>:<p className="card497-legacy">Эта версия боя не передаёт числовой прогноз. Действует указанное ниже описание.</p>}
  {quote&&<details key={card.id}><summary>Расход ресурсов</summary><ul className="card497-effects card497-effects-detail">{quote.prices.map((effect,i)=><Effect497 key={i} effect={effect} extended nativeMagic={!!card.magicCode}/>)}</ul></details>}
  {!!reasons?.length&&<div className="card497-reasons"><strong>Условия сейчас</strong><ul>{reasons.map((reason,i)=><li key={i}>{reason}</li>)}</ul></div>}
  {!card.enabled&&!card.previewReasons?.length&&<p>Карта недоступна по текущему состоянию боя. Сведения о точной причине в этой версии не переданы.</p>}
 </>
}
export function Meter497({label,current,max,kind}:{label:string;current:number;max:number;kind:"health"|"stamina"|"enemy"}){
 const ratio=Math.max(0,Math.min(1,Number.isFinite(current)&&max>0?current/max:0));
 return <div className={"card497-meter card497-"+kind}><span><span>{kind!=="enemy"&&<Indicator452 kind={kind==="health"?"health":"effort"}/>}{label}</span> <strong>{current}/{max}</strong></span><div className="card497-meter-track" role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={max} aria-valuenow={current}><i style={{width:`${ratio*100}%`}}/></div></div>
}
