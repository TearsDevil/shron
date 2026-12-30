import {useEffect,useRef,useState} from "react";
import {request,ApiResponseError} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {useForeground136} from "../lifecycle/foreground136";
import {operation201} from "../fate201/profile201";
import type {HutSnapshot} from "../types/game";
import {Goods,itemName} from "./Artwork";
import {GameButton,GameMeter,GameNotice,GameRarity} from "./GameUi096";
import {traitIcon267,interfaceIcon267} from "./itemArt267";
import {DecoArt267} from "./DecoArt267";
const privateArt267=import.meta.env.VITE_SHRON267_PRIVATE_ART==="1";
import "./cudgel266.css";

type Use266={kind:string;context:string};
type PropertyOption={id:string;name:string;description:string};
type MemoryEvent={kind:string;at:number;category?:string;experience?:number;location?:string;opponent?:string;outcome?:string;owner?:string};
const categoryNames:Record<string,string>={ordinary:"Обычный путь",dangerous:"Опасный путь",adventure:"Сложное приключение",rescue:"Спасение",boss:"Босс",critical:"Выживание",unique:"Особая развязка"};
const experienceRanks=[0,20,60,150,350,700];
type Detail266={id:string;name:string;cudgelAppearance267?:string;durability:number;maxDurability:number;quality?:number;rarity?:string;equipped:boolean;origin:string;author?:string;repairs?:number;breaks?:number;creator?:string;ageHours?:number|null;experience?:number;lifetimeRank?:number;counts?:Record<string,number>;visited?:Record<string,number>;opponents?:Record<string,number>;victories?:Record<string,number>;results?:Record<string,number>;history?:MemoryEvent[];traitOrigin?:{type:string;at:number};uses:Use266[];trait:string|null;traitId?:string;propertyOptions?:PropertyOption[];canDonate:boolean;canUpgrade:boolean;canRepair:boolean;reason?:string;donorOutput?:{id:string;name:string;qty:number}|null};
type Part266={id:string;donorId:string;origin:string;name?:string;donorName?:string;uses?:Use266[]};
type State266={enabled:boolean;version:string;family:{xp:number;rank:number};items:Detail266[];parts:Part266[];upgradeCost:Record<string,number>;repairCost:Record<string,number>;canOperate?:boolean;reason?:string};
type Action266="donate"|"upgrade"|"repair";
type Command266={action:Action266;itemId:string;partIds?:string[];traitId?:string;version:string;requestId:string;confirm:boolean};
type Reply266=State266 & {state?:State266;result?:{message?:string;text?:string;name?:string}|string;snapshot:HutSnapshot};
const traitDescriptions:Record<string,string>={voids:"Отзывается на полости при осмотре дерева. В прямой схватке не заменяет хорошее оружие.",true_swing:"Уверенный замах немного усиливает удар исправным оружием.",long_service:"Бережнее переносит обычный износ исправного оружия."};
const labels:Record<Action266,string>={donate:"Разобрать на обойму",upgrade:"Улучшить этот экземпляр",repair:"Восстановить на обоймах"};
const costNames:Record<string,string>={parts:"Обойма сработанной дубины",amber:"Болотный янтарь",branch:"Сухой сук",wax:"Воск затвора"};
function human(name:string){return /^[a-z0-9_:\-]+$/i.test(name)?(costNames[name]??itemName(name)):name;}

/** Server-only biography. Never reconstruct significance from inventory counts,
 * and never expose the sealed luck, threshold or future outcomes in the UI. */
export function Cudgel266({itemId,readOnly=false,disabled=false,onBusy}:{itemId?:string;readOnly?:boolean;disabled?:boolean;onBusy?:(busy:boolean)=>void}){
 const token=useGameStore(s=>s.token),foreground=useForeground136();
 const inventory=useGameStore(s=>s.snapshot?.me.inventory);
 const [open,setOpen]=useState(false),[state,setState]=useState<State266>(),[selection,setSelection]=useState<string>(),[partIds,setParts]=useState<string[]>([]),[busy,setBusy]=useState(false),[confirm,setConfirm]=useState<Action266>(),[traitId,setTraitId]=useState("voids"),[note,setNote]=useState(""),[retry,setRetry]=useState<Command266>(),[reload,setReload]=useState(0);
 const live=useRef(false),working=useRef(false),read=useRef<AbortController>();
 useEffect(()=>{live.current=true;return()=>{live.current=false;read.current?.abort();}},[]);
 useEffect(()=>{
  if(!open||!token||!foreground||working.current||retry)return;
  const ctrl=new AbortController();read.current=ctrl;
  request<State266>("/crafting/legacy266",token,undefined,ctrl.signal).then(result=>{if(live.current&&!ctrl.signal.aborted){setState(result);setParts(old=>old.filter(id=>result.parts?.some(p=>p.id===id)));}}).catch((e:Error)=>{if(live.current&&!ctrl.signal.aborted)setNote(e.message);});
  return()=>ctrl.abort();
 },[open,token,foreground,reload]);
 const current=state?.items?.find(i=>i.id===(itemId??selection))??(!itemId?state?.items?.[0]:undefined);
 const matchingPartIds=partIds.filter(id=>state?.parts?.some(p=>p.id===id));
 const isLocked=disabled||busy||!!retry||state?.canOperate===false;
 const needed=confirm==="repair"?state?.repairCost?.parts??0:confirm==="upgrade"?state?.upgradeCost?.parts??0:0;
 function stock(code:string){const mapped=({amber:"bog_amber",branch:"dry_branch",wax:"wax"} as Record<string,string>)[code]??code;return code==="parts"?(state?.parts?.length??0):(inventory??[]).filter(i=>i.template_code===mapped&&i.category==="RESOURCE"&&!i.equipped_slot&&i.quantity>0).reduce((n,i)=>n+i.quantity,0);}
 const affordable=(cost?:Record<string,number>)=>Object.entries(cost??{}).every(([code,n])=>stock(code)>=n);
 const confirmCost=confirm==="repair"?state?.repairCost:confirm==="upgrade"?state?.upgradeCost:undefined;
 function chooseAction(action:Action266){if(readOnly||isLocked||!current)return;setConfirm(action);setTraitId(current.propertyOptions?.[0]?.id??"voids");setParts([]);setNote("");}
 async function mutate(body:Command266){
  if(!token||working.current)return;working.current=true;read.current?.abort();setBusy(true);onBusy?.(true);setNote("");
  try{
   const reply=await request<Reply266>("/crafting/legacy266",token,body);
   const store=useGameStore.getState();if(reply.snapshot&&store.token===token&&store.snapshot?.me.id===reply.snapshot.me.id){store.publishSnapshot223(reply.snapshot);void store.loadCraftingBook(true);}
   if(live.current){const next=reply.state??reply;setState(next);setConfirm(undefined);setRetry(undefined);setParts([]);setNote(typeof reply.result==="string"?reply.result:reply.result?.text??reply.result?.message??(body.action==="donate"?"Обойма получена.":body.action==="upgrade"?"Экземпляр улучшен, его история сохранена.":"Экземпляр восстановлен."));}
  }catch(e){if(live.current){setNote((e as Error).message);if(e instanceof ApiResponseError&&[400,403,409,422].includes(e.status)){setRetry(undefined);setConfirm(undefined);setReload(n=>n+1);}else setRetry(body);}}
  finally{working.current=false;onBusy?.(false);if(live.current)setBusy(false);}
 }
 function submit(){if(!confirm||!state||!current||isLocked||matchingPartIds.length!==needed||!affordable(confirmCost))return;void mutate({action:confirm,itemId:current.id,partIds:matchingPartIds,...(confirm==="upgrade"?{traitId}:{}),version:state.version,requestId:operation201(),confirm:true});}
 const costList=(cost?:Record<string,number>)=>cost&&Object.entries(cost).filter(([,n])=>n>0).map(([code,n])=><span key={code} data-missing={stock(code)<n||undefined}>{human(code)} · есть {stock(code)} / нужно {n}</span>);
 return <section className="cudgel266" data-cudgel266-panel aria-label={readOnly?"История дубины":"Наследие дубины"}>
  <GameButton className="cudgel266-open" aria-expanded={open} disabled={busy||disabled} onClick={()=>setOpen(!open)}><img alt="" src="/assets/041/knotted_cudgel.webp"/><span>{readOnly?"История этой дубины":"Наследие дубины"}</span><b aria-hidden="true">{open?"⌄":"›"}</b></GameButton>
  {open&&<div className="cudgel266-body" aria-busy={busy}>
   {!state?<p role="status">{note||"Вспоминаем путь вещи…"}</p>:!state.enabled?<p>Наследие пока недоступно.</p>:<>
    {!readOnly&&<p>Мастерство семейства: ранг {state.family?.rank??0} · опыт {state.family?.xp??0}</p>}
    {!itemId&&!!state.items?.length&&<div className="inv080-repair-pick cudgel266-picker" aria-label="Экземпляры дубины">{state.items.map(i=><GameButton key={i.id} disabled={busy} aria-pressed={i.id===current?.id} onClick={()=>{setSelection(i.id);setConfirm(undefined);setParts([]);setNote("");}}><Goods code="knotted_cudgel" name={i.name} cudgelAppearance267={i.cudgelAppearance267}/><small>{i.durability}/{i.maxDurability}{i.equipped?" · надето":""}</small></GameButton>)}</div>}
    {current?<article className="cudgel266-detail" data-cudgel266-item={current.id}>
     <div className="cudgel266-heading"><Goods code="knotted_cudgel" name={current.name} cudgelAppearance267={current.cudgelAppearance267}/><GameMeter label="Прочность" value={current.durability} max={current.maxDurability}/></div>
     <p>{current.rarity&&<GameRarity code={current.rarity}/>} {typeof current.quality==="number"&&<>Качество изготовления: {current.quality}/100</>}</p>
     <p>{current.origin}{current.author?" · мастер: "+current.author:""}{current.repairs?" · восстановлений: "+current.repairs:""}</p>
     {current.trait&&<div className="cudgel266-trait"><strong className="cudgel267-icon-title"><DecoArt267 src={traitIcon267(current.traitId,privateArt267)}/>{current.trait}</strong><p>{traitDescriptions[current.traitId??"voids"]??"Особенность этой вещи записана в её истории."}</p>{!current.durability&&<small>Сломана: свойство не действует.</small>}</div>}
     <div className="cudgel266-memory">
      <strong className="cudgel267-icon-title"><DecoArt267 src={interfaceIcon267("memory",privateArt267)}/>Память экземпляра</strong>
      <GameMeter label={"Опыт пути · ступень "+((current.lifetimeRank??0)+1)} value={current.experience??0} max={experienceRanks[Math.min(5,(current.lifetimeRank??0)+1)]}/>
      <p>{current.ageHours==null?"Возраст не записан":current.ageHours<24?"Меньше суток":Math.floor(current.ageHours/24)+" сут. с изготовления"} · поломок: {current.breaks??0} · ремонтов: {current.repairs??0}</p>
      {!!Object.keys(current.counts??{}).length&&<p>{Object.entries(current.counts??{}).map(([k,n])=>(categoryNames[k]??human(k))+" ×"+n).join(" · ")}</p>}
      {!!Object.keys(current.visited??{}).length&&<p>Следы пути: {Object.entries(current.visited??{}).map(([k,n])=>human(k)+" ×"+n).join(" · ")}</p>}
      {!!Object.keys(current.opponents??{}).length&&<p>Противники: {Object.entries(current.opponents??{}).map(([k,n])=>human(k)+" ×"+n).join(" · ")}</p>}
      {!!Object.keys(current.victories??{}).length&&<p>Победы: {Object.entries(current.victories??{}).map(([k,n])=>human(k)+" ×"+n).join(" · ")}</p>}
      {current.traitOrigin&&<p>Исток особенности: {current.traitOrigin.type==="donor"?"часть другой заслуженной вещи":"ремесленное именование"}.</p>}
      {!!current.history?.length&&<details><summary>Памятные события · {current.history.length}</summary><ul>{[...current.history].reverse().map((e,i)=><li key={i}>{human(e.kind)}{e.owner?" · "+e.owner:""}{e.location?" · "+human(e.location):""}{e.opponent?" · "+human(e.opponent):""}{e.experience?" · +"+e.experience+" опыта":""}{e.outcome&&/[А-Яа-яЁё]/.test(e.outcome)?" · "+e.outcome:""}</li>)}</ul></details>}
     </div>
     <h4>Первые значимые применения</h4>
     {current.uses?.length?<ul>{current.uses.map((row,i)=><li key={i}>{human(row.kind)}{row.context&&/[А-Яа-яЁё]/.test(row.context)&&row.context!==row.kind?" · "+row.context:""}</li>)}</ul>:<p>Память этой вещи ещё не записана.</p>}
     {current.reason&&<small>{current.reason}</small>}
     {readOnly?<p>Разбор, починка и работа над тем же экземпляром доступны на верстаке.</p>:<>
      {!!current.donorOutput&&<p>Выход разбора: {current.donorOutput.name} ×{current.donorOutput.qty}. Сам донор исчезнет.</p>}
      {current.canDonate&&<GameButton tone="danger" disabled={isLocked} onClick={()=>chooseAction("donate")}>{labels.donate}</GameButton>}
      {current.canUpgrade&&<><div className="cudgel266-cost">{costList(state.upgradeCost)}</div><GameButton tone="primary" disabled={isLocked||!affordable(state.upgradeCost)} onClick={()=>chooseAction("upgrade")}>{labels.upgrade}</GameButton></>}
      {current.canRepair&&<><div className="cudgel266-cost">{costList(state.repairCost)}</div><GameButton disabled={isLocked||!affordable(state.repairCost)} onClick={()=>chooseAction("repair")}>{labels.repair}</GameButton></>}
      {state.reason&&<small>{state.reason}</small>}
     </>}
    </article>:<p>Подходящей дубины в рюкзаке нет.</p>}
    {!readOnly&&!!state.parts?.length&&<details className="cudgel266-parts" open={confirm&&confirm!=="donate"?true:undefined}><summary>Обоймы · {state.parts.length}</summary>
      <ul>{state.parts.map(p=><li key={p.id}><Goods code="cudgel_binding266" name={p.name??"Обойма сработанной дубины"}/><small>{p.origin}{p.donorName?" · "+p.donorName:""}{p.uses?.length?" · "+p.uses.length+" значимых применений":""}</small>{confirm&&confirm!=="donate"&&<label><input type="checkbox" aria-label={"Выбрать обойму "+p.origin} checked={matchingPartIds.includes(p.id)} disabled={busy||(!matchingPartIds.includes(p.id)&&matchingPartIds.length>=needed)} onChange={e=>setParts(old=>e.target.checked?[...old,p.id]:old.filter(id=>id!==p.id))}/> Взять</label>}</li>)}</ul>
    </details>}
    {confirm&&current&&<div className="cudgel266-confirm"><p>{confirm==="donate"?"Разбор необратим. Уничтожить только выбранного донора?":"Вещь сохранит своё имя и историю. Выбрано обойм: "+matchingPartIds.length+"/"+needed+"."}</p>{confirm==="upgrade"&&(current.propertyOptions?.length??0)>0&&<fieldset className="cudgel266-properties"><legend>Особенность вещи</legend>{current.propertyOptions?.map(p=><label key={p.id}><input type="radio" name={"trait-"+current.id} checked={traitId===p.id} onChange={()=>setTraitId(p.id)} disabled={busy}/><span><strong>{p.name}</strong><small>{p.description}</small></span></label>)}</fieldset>}<GameButton tone={confirm==="donate"?"danger":"primary"} disabled={isLocked||matchingPartIds.length!==needed||!affordable(confirmCost)} onClick={submit}>Подтвердить</GameButton><GameButton disabled={busy} onClick={()=>{setConfirm(undefined);setParts([])}}>Отмена</GameButton></div>}
   </>}
   {note&&<GameNotice>{note}</GameNotice>}{retry&&<GameButton disabled={busy} onClick={()=>void mutate(retry)}>Повторить запрос</GameButton>}
  </div>}
 </section>;
}
