import {JourneyReading153} from "../ui/JourneyReading153";
import {lazy,Suspense,useEffect,useRef,useState} from "react";
import {request,gameApi} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {isForeground136,subscribeForeground136,useForeground136} from "../lifecycle/foreground136";
import {GameButton,GameHeading,GameMedallion,GameWindow,GameNotice} from "../ui/GameUi096";
import {TravelIcon} from "../ui/TrailIcon095";
import {AdventureArt165} from "../ui/AdventureArt165";
import {DecisionResult163,type DecisionResult163Data} from "../ui/DecisionResult163";
import {DecisionMemory196} from "../ui/DecisionMemory196";
import {operation201,type Curse201} from "./profile201";
import {takeFerryOath211} from "../ui/modalIntent128";
import "./character201.css";
import "./tale201.css";
import {Miron218,isMiron218} from "../miron218/Miron218";
import {FelixTalePortrait214,isFelixBrown214} from "../felix214/Felix214";
import type {Keeper209View} from "../keeper209/Keeper209Battle";
const KeeperBattle=lazy(()=>import("../keeper209/Keeper209Battle").then(m=>({default:m.Keeper209Battle})));
type TaleId="ADV_200_WOLFSKINS"|"ADV_209_FERRY"|"ADV_212_FUNERAL"|"ADV_212_MAP";

type Stage201={id:string;title:string;description:string;choices:{id:string;label:string}[];art?:string;artFallback?:string;portrait?:string;felixCompanion?:string;speaker?:string;location?:string};
type TaleState201={
 revision:number;story?:TaleId;title?:string;tales?:{id:TaleId;title:string;saved:boolean;active:boolean;available:boolean}[];battle?:Keeper209View|null;started:boolean;canStart:boolean;active:boolean;stage?:Stage201|null;result?:DecisionResult163Data|null;
 observed?:{label:string;text:string}[];ending?:{id:string;title:string;description:string;category?:string;art?:string}|null;
 hp:number;stamina:number;sparks:number;location?:string;
 resumeContext?:string[];
 discovery215?:boolean;region215?:string;summary215?:string;startHint215?:string|null;
 wounds?:number;poison?:boolean;curses?:Curse201[];
 custody?:{code:string;name:string;state:string;quantity:number}[];
};
type Command201={path:"start"|"choice"|"battle";body:{revision:number;operation:string;action?:string;story?:TaleId}};
const base="/v201/tale";
const privateArt=import.meta.env.VITE_FATE201_PRIVATE_ART==="1";
const defaultTitle="Люди в волчьих шкурах";
const privateArtFallback208:Record<string,string>={
 "ART200_01_RIVER_CROSSING.jpg":"ART204_01_SMOKE_ROAD.jpg",
 "ART200_02_STOCKADE_FIRE.jpg":"ART204_04_STOCKADE.jpg",
 "ART200_04_STOCKADE_COURTYARD.jpg":"ART204_04_STOCKADE.jpg",
};
// Accepted closed scene derivatives only. Baseline backgrounds remain the fallback.
const privateScene205H:Readonly<Record<string,string>>={
 "205_SCENE_01_FIFTH_OAR.webp":"205_BG_01_PIER.webp",
 "205_SCENE_02_UNDER_TARP.webp":"205_BG_01_PIER.webp",
 "205_SCENE_03_NAME_COLLECTOR.webp":"205_BG_06_ISLAND.webp",
};
const privateScene212=new Set(["FUNERAL_CART","FUNERAL_LEDGER","FUNERAL_CRYPT","FUNERAL_BURIED","MAP_TRAP","MAP_THREE_BANDS","MAP_ABANDONED_VILLAGE"].map(key=>"felix214/scenes/ART212_"+key+".webp"));
const categories:Record<string,string>={victory:"Победа",full_victory:"Победа",partial:"Частичный успех",partial_success:"Частичный успех",survival:"Выживание",refusal:"Отказ",voluntary_refusal:"Отказ",escape:"Побег",defeat:"Поражение",death:"Гибель",special:"Особый исход"};
function source201(key?:string,portrait=false){
 if(typeof key!=="string")return undefined;
 if(!portrait&&["bg_abandoned_well.webp","bg_ancient_sanctum.webp","bg_night_thicket.webp","bg_burnt_graveyard.webp","bg_forest_camp.webp"].includes(key))return "/assets/042/"+key;
 if(!privateArt)return undefined;
 if(portrait&&key==="scribe214/portrait.webp")return "/assets/fate201-private/"+key;
 if(!portrait&&(Object.hasOwn(privateScene205H,key)||privateScene212.has(key)))return "/assets/fate201-private/"+key;
 if(portrait&&/^205_npc_0[1-6]_(foma|lukyan|erofey|agafya|ulyana|marena_mire)_portrait\.webp$/.test(key))return "/assets/fate201-private/"+key;
 if(!portrait&&(/^205_BG_0[1-8]_(PIER|RIVER_R2|FARMSTEAD|MIDWIFE|CHAPEL|ISLAND|GRAVEYARD|HOUSE)\.webp$/.test(key)||key==="relic209/discovery.webp"))return "/assets/fate201-private/"+key;
 if(portrait&&/^0[1-8]_[a-z]+_portrait\.webp$/.test(key))return "/assets/fate201-private/"+key;
 if(!portrait&&Object.prototype.hasOwnProperty.call(privateArtFallback208,key))return "/assets/fate201-private/"+key.replace(/\.jpg$/,".webp");
 if(!portrait&&/^ART204_0[1-8]_[A-Z_]+\.(jpg|webp)$/.test(key))return "/assets/fate201-private/"+key.replace(/\.jpg$/,".webp");
 return undefined;
}
function StageArt201({keyName,portrait,alt,artFallback}:{keyName?:string;portrait?:boolean;alt:string;artFallback?:string}){
 const primary=source201(keyName,portrait)??source201(artFallback,portrait),foreground=useForeground136(),[failed,fail]=useState(0);
 const fallback=!portrait&&keyName&&Object.prototype.hasOwnProperty.call(privateArtFallback208,keyName)?source201(privateArtFallback208[keyName]):undefined;
 const src=failed===0?primary:failed===1?fallback:undefined;
 if(!src||!foreground)return null;
 // Reuse the native full-screen reader with no added effects or travel timings;
 // mount only the currently committed scene's image and keep its location fallback.
 if(!portrait&&keyName&&(Object.hasOwn(privateScene205H,keyName)||privateScene212.has(keyName)))
  return <div className="tale201-art205h" data-felix214-scene={privateScene212.has(keyName)||undefined}><AdventureArt165 art={{src,effects:[]}} fallback={source201(artFallback??privateScene205H[keyName])} title={alt} deferred/></div>;
 const fire=failed===0&&keyName==="ART200_02_STOCKADE_FIRE.jpg";
 return <img className={portrait?"tale201-portrait":"tale201-art"} data-tale201-fire={fire||undefined} alt={alt} src={src} width={portrait?320:1344} height={portrait?320:756}
  loading="lazy" decoding="async" onError={()=>fail(n=>n+1)}/>;
}
export default function Tale201(){
 const token=useGameStore(s=>s.token),enabled=useGameStore(s=>s.snapshot?.me.fate201_enabled===true||s.snapshot?.me.fate201_tale_saved===true),setModal=useGameStore(s=>s.setActiveModal);
 const linkedCustody=useGameStore(s=>s.snapshot?.me.fate201_custody286===true);
 const [state,setState]=useState<TaleState201>(),[busy,setBusy]=useState(true),[error,setError]=useState(""),[receiptRead,setReceiptRead]=useState(false);
 const [memory,setMemory]=useState(false),[retry,setRetry]=useState<Command201>(),[battleDismissed,dismissBattle]=useState(false),[taleMenu,setTaleMenu]=useState(false);
 const requestRef=useRef<AbortController>(),pending=useRef(false),live=useRef(true),openingOath=useRef<boolean>();
 useEffect(()=>{live.current=true;return()=>{live.current=false;requestRef.current?.abort();requestRef.current=undefined;pending.current=false;};},[]);
 function sync(){
  if(!token)return;
  const expected=useGameStore.getState().snapshot?.me.id;
  void gameApi.getSnapshot(token).then(s=>{
   const current=useGameStore.getState();
   if(current.token===token&&current.snapshot?.me.id===expected&&s.me.id===expected)current.publishSnapshot223(s);
  }).catch(()=>{/* The story receipt, not the optional cabin sync, is authoritative. */});
 }
 async function read(story?:TaleId,quiet=false){
  if(!token||pending.current)return;
  requestRef.current?.abort();const c=new AbortController();requestRef.current=c;pending.current=true;
  setBusy(true);setError("");
  try{const next=await request<TaleState201>(base+"?"+new URLSearchParams({resume:"true",...(story?{story}:{})}),token,undefined,c.signal);if(!c.signal.aborted&&live.current){if(quiet&&state?.story===next.story&&state?.revision===next.revision){setState(next);}else{setState(next);setRetry(undefined);setReceiptRead(false);dismissBattle(false);setTaleMenu(false);}sync();}}
  catch(e){if(!c.signal.aborted&&live.current)setError(e instanceof Error?e.message:"Не удалось открыть предание.");}
  finally{if(requestRef.current===c){pending.current=false;if(live.current)setBusy(false);}}
 }
 useEffect(()=>{if(token&&enabled){openingOath.current??=takeFerryOath211();void read(openingOath.current?"ADV_209_FERRY":undefined);}return()=>{requestRef.current?.abort();requestRef.current=undefined;pending.current=false}},[token,enabled]);
 const wakeTale=useRef<()=>void>(()=>{});
 wakeTale.current=()=>{if(isForeground136()&&navigator.onLine&&!pending.current&&!retry)void read(state?.story,true);};
 useEffect(()=>{
  const wake=()=>wakeTale.current();
  const dispose=subscribeForeground136(wake);window.addEventListener("online",wake);
  return()=>{dispose();window.removeEventListener("online",wake);};
 },[token,enabled]);
 async function perform(c:Command201){
  if(!token||pending.current)return;
  pending.current=true;setBusy(true);setError("");setRetry(c);
  try{
   const next=await request<TaleState201>(base+"/"+c.path,token,c.body);
   if(!live.current)return;
   setState(next);setReceiptRead(false);setRetry(undefined);dismissBattle(false);setTaleMenu(false);sync();
  }catch(e){if(live.current)setError((e instanceof Error?e.message:"Ответ потерян.")+" Можно повторить ту же команду или обновить запись.");}
  finally{pending.current=false;if(live.current)setBusy(false);}
 }
 const start=()=>{if(state?.canStart&&!busy&&!retry)void perform({path:"start",body:{revision:state.revision,operation:operation201(),story:state.story}})};
 const choice=(action:string)=>{if(state?.stage?.choices.some(c=>c.id===action)&&!busy&&!retry)void perform({path:"choice",body:{revision:state.revision,operation:operation201(),action,story:state.story}})};
 const battleCommand=(action:string)=>{if(state?.battle?.status==="active"&&!busy&&!retry)void perform({path:"battle",body:{revision:state.revision,operation:operation201(),action,story:state.story}})};
 const discovery=useGameStore(s=>s.snapshot?.me.fate215_discovery===true);
 if(!token||!enabled)return null;
 const title=state?.title??(discovery?"Большие предания":defaultTitle);
 // The last committed receipt is readable even after a reload; "Продолжить"
 // advances only the display, never consumes another decision or reward.
 const result=state?.result;
 const showResult=!!result&&!receiptRead;
 const stage=state?.stage;
 const showingBattle=!!state?.battle&&!battleDismissed&&!memory;
 const terminal=!!state?.ending&&!stage&&!state.active;
 const custodyLocked=linkedCustody&&!terminal;
 const normalizeProse=(v:string)=>v.trim().replace(/\s+/g," ").toLocaleLowerCase("ru");
 const endingAlreadyShown=!!(showResult&&result&&state?.ending?.description&&normalizeProse(result.text).includes(normalizeProse(state.ending.description)));
 return <GameWindow label={title} data-fate201-tale className="tale201 character201" data-battle-view={showingBattle||undefined} onClose={()=>setModal("NONE")} canClose={!custodyLocked&&(!busy||!retry)}>
  {close=><section className="tale201-body">
   <GameHeading title={showingBattle?state?.battle?.enemy.name??title:title} eyebrow={showingBattle?"СХВАТКА":"ПРЕДАНИЕ"}><GameMedallion className="wax-close" aria-label="Закрыть" icon={<TravelIcon name="close"/>}
    onClick={close} disabled={custodyLocked||busy&&!!retry}/></GameHeading>
   {state&&!showingBattle&&<div className="tale201-vitals"><span>Здоровье <b>{state.hp}</b></span><span>Силы <b>{state.stamina}</b></span><span>Искры <b>{state.sparks}</b></span>
    {(!state.discovery215||state.story)&&<GameButton icon={<TravelIcon name="note"/>} onClick={()=>setMemory(true)} disabled={busy||!!retry}>Память</GameButton>}</div>}
   {state&&!state.active&&!memory&&!showingBattle&&!terminal&&!!state.tales&&state.tales.length>1&&<nav className="tale209-select" aria-label="Предания">{state.tales.map(t=><GameButton key={t.id} data-tale209={t.id} disabled={busy||!!retry||t.id===state.story||!t.available} onClick={()=>void read(t.id)}>{t.title}</GameButton>)}</nav>}
   {memory?<DecisionMemory196 token={token} story={state?.story??"ADV_200_WOLFSKINS"} back={()=>setMemory(false)}/>:
    showingBattle&&state?.battle?<><Suspense fallback={<p role="status">Начинается схватка…</p>}><KeeperBattle battle={state.battle} sparks={state.sparks} onCommand={battleCommand} busy={busy||!!retry}/></Suspense>{state.battle.status!=="active"&&<GameButton tone="primary" data-keeper209-continue onClick={()=>dismissBattle(true)}>Продолжить</GameButton>}</>:
    !state&&!error?<p role="status">Открываем сохранённую запись…</p>:state&&<>
      {!showResult&&stage&&<>
       {!!state.resumeContext?.length&&<p className="tale215-resume" data-tale215-resume aria-label="На чём остановился"><strong>На чём остановился</strong>{state.resumeContext.join(" ")}</p>}
       <StageArt201 key={stage.art} keyName={stage.art} artFallback={stage.artFallback} alt={stage.title}/>
       <article className="tale201-scene">
        <small>{stage.location??state.location??"Чернолесье"}</small><h3>{stage.title}</h3>
        {stage.speaker&&<div className="tale201-speaker">{isFelixBrown214(stage.portrait)?<FelixTalePortrait214 portrait={stage.portrait}/>:isMiron218(stage.portrait)?<Miron218 key={stage.portrait} portrait={stage.portrait}/>:<StageArt201 key={stage.portrait} keyName={stage.portrait} portrait alt={stage.speaker}/>}<strong>{stage.speaker}</strong></div>}
        {isFelixBrown214(stage.felixCompanion)&&<div className="tale201-speaker" data-felix214-companion><FelixTalePortrait214 portrait={stage.felixCompanion}/><strong>Феликс</strong></div>}
        <JourneyReading153 title={stage.title} text={stage.description}/>
        {!result&&!!state.observed?.length&&<div className="tale201-observed" aria-label="Случившееся"><p>За время затишья силы немного вернулись.</p>{state.observed.map(o=>o.label+" "+o.text).join(" · ")}</div>}
       </article>
       <div className="tale201-choices" aria-label="Ответы">
        {stage.choices.map(c=><GameButton key={c.id} data-fate201-choice={c.id} disabled={busy||!!retry} onClick={()=>choice(c.id)}>{c.label}</GameButton>)}
       </div>
      </>}
      {!stage&&state.ending&&<article className="tale201-ending" data-fate201-ending>
       <small>{categories[state.ending.category??""]??"Развязка"}</small>{state.ending.art&&<StageArt201 key={state.ending.art} keyName={state.ending.art} alt={state.ending.title}/>}<h3>{state.ending.title}</h3>{!endingAlreadyShown&&<p>{state.ending.description}</p>}
      </article>}
      {showResult&&result&&<>
       {!stage&&state.active&&!!state.resumeContext?.length&&state.resumeContext.some(text=>!result.text.includes(text))&&<p className="tale215-resume" data-tale215-resume aria-label="На чём остановился"><strong>На чём остановился</strong>{state.resumeContext.filter(text=>!result.text.includes(text)).join(" ")}</p>}
       <DecisionResult163 result={result} hideArt fullText/>
       {!!state.observed?.length&&<ul className="tale201-observed" aria-label="Случившееся">{state.observed.map((o,i)=><li key={i}><b>{o.label}</b> {o.text}</li>)}</ul>}
       {stage&&<GameButton tone="primary" data-fate201-continue onClick={()=>setReceiptRead(true)} disabled={busy||!!retry}>Продолжить</GameButton>}
      </>}
      {!stage&&!state.active&&state.discovery215&&!state.story&&<article className="tale201-scene" data-tale230-intro>
       <h3>Истории за порогом</h3><p>Предание — долгое приключение, о котором можно услышать во время вылазки. Расспрашивай встречных путников: знакомые истории появятся здесь. У очага можно подготовиться и отправиться по запомнившейся дороге.</p>
       <p>Начатые предания сохраняются после каждого решения. Вернувшись в игру, открой «Предания» у очага или в профиле героя, чтобы продолжить с того же места.</p>
      </article>}
      {!stage&&!state.active&&state.discovery215&&state.summary215&&!state.ending&&<article className="tale201-scene" data-fate215-summary>
       {state.region215&&<small>{state.region215}</small>}<p>{state.summary215}</p><p className="tale230-where">Встреча записана. У очага можно вернуться к этой истории; начатый путь сохраняется после каждого решения.</p>
      </article>}
      {!state.active&&state.curses?.some(c=>c.recoveryPath==="ferry_oath211")&&<aside className="character201-oath211" data-ferry-oath211>
       <strong>Обет у переправы</strong><p>{state.curses.find(c=>c.recoveryPath==="ferry_oath211")?.description}</p>
      </aside>}
      {terminal&&!taleMenu&&!!state.tales&&state.tales.length>1&&<GameButton data-tale201-menu onClick={()=>setTaleMenu(true)} tone="primary" disabled={busy||!!retry}>К преданиям</GameButton>}
      {terminal&&taleMenu&&!!state.tales&&state.tales.length>1&&<nav className="tale209-select" aria-label="Предания">{state.tales.map(t=><GameButton key={t.id} data-tale209={t.id} disabled={busy||!!retry||t.id===state.story||!t.available} onClick={()=>void read(t.id)}>{t.title}</GameButton>)}</nav>}
      {terminal&&<GameButton tone="primary" onClick={close}>Закончить рассказ</GameButton>}
      {!stage&&state.canStart&&<GameButton tone="primary" data-fate201-start onClick={start} disabled={busy||!!retry}>{state.started?(terminal?"Откликнуться на зов":"Продолжить путь"):"Начать предание"}</GameButton>}
      {!stage&&!state.canStart&&state.discovery215&&state.story&&state.startHint215&&<p data-fate215-hint>{state.startHint215}</p>}
      {!stage&&!state.canStart&&!state.ending&&!state.discovery215&&<p>Предание пока недоступно. Вернись в избу и подготовься к пути.</p>}
    </>}
   {error&&<div className="tale201-feedback"><GameNotice tone="danger">{error}</GameNotice>{retry&&<GameButton tone="primary" disabled={busy} onClick={()=>void perform(retry)}>Повторить команду</GameButton>}<GameButton disabled={busy} onClick={()=>void read(state?.story)}>Обновить запись</GameButton></div>}
   {!memory&&state&&!showingBattle&&<>{(!!state.wounds||state.poison||!!state.curses?.length)&&<p className="tale201-condition">{!!state.wounds&&<>Раны: {state.wounds} · </>}{state.poison&&<>Отравление · </>}{state.curses?.map(c=>c.name).join(" · ")}</p>}
      {!!state.custody?.length&&<details className="tale201-custody"><summary>Изъятое имущество</summary><ul>{state.custody.map((i,n)=><li key={n}>{i.name} ×{i.quantity} <small>{({held:"изъято",left:"оставлено",lost:"утрачено",returned:"возвращено"} as Record<string,string>)[i.state]??"недоступно"}</small></li>)}</ul></details>}</>}
   {!memory&&state?.active&&!showingBattle&&<small className="tale201-saved">{custodyLocked?"Последнее решение сохранено. До освобождения оставайся в предании; можно выйти из игры и вернуться позже.":"Последнее решение сохранено. Можно закрыть предание и продолжить позже."}</small>}
  </section>}
 </GameWindow>;
}
