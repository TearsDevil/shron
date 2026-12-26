import {lazy,Suspense,useLayoutEffect,useRef,useState} from "react";
import {type Hero179dCue,type Hero179dKit} from "../combat061/hero179d";
import {useLightCombat138} from "../combat061/combatBudget138";
import {type BattleAction098,BattleGlyph} from "../combat061/Battle098";
import {contentAsset147} from "../art/contentAssets147";
import {type Clip} from "./motion";
import {useForeground136} from "../lifecycle/foreground136";
import {TravelIcon} from "../ui/TrailIcon095";
import {FelixPortrait214} from "../felix214/Felix214";
import "./keeper209.css";

const Rig=lazy(()=>import("../combat061/hero179d").then(m=>({default:m.HeroRig179d})));
const Keeper=lazy(()=>import("./Keeper209Stage"));
const Scribe=lazy(()=>import("./Scribe214Stage"));
const privateArt214=import.meta.env.VITE_FATE201_PRIVATE_ART==="1";
type Vitals={hp:number;maxHp:number;stamina:number;maxStamina:number;weaponCondition?:number};
export type Keeper209View={
 revision:number;status:"active"|"victory"|"defeat"|"retreated";
 enemy:{id:string;name:string;hp:number;maxHp:number;phase:{number:number;label:string};intent:{id?:string;label:string;tell?:string}};
 player:Vitals;actions:BattleAction098[];lastEvent?:string;opening?:boolean;felix?:{present:boolean;outcome?:string;lastEvent?:string};hero?:{model?:string;preset?:string};
 appearance?:Hero179dKit;visual?:{action?:string;hit?:number;damage?:number;healed?:number;intent?:string;phaseBefore?:number;phaseAfter?:number;cancelledIntent?:boolean;magicCode?:string;weaponWear?:number};
 deathReceipt?:{lost_spark:boolean;severity:string};
};

// Only committed server observations. No private counter IDs, success odds
// or predicted consequences enter this player-facing summary.
const turnLabels218:Readonly<Record<string,string>>={attack:"Удар",heavy:"Тяжёлый удар",guard:"Защита",cover:"Укрытие",dodge:"Уклонение",lure:"Отвлечение",flank:"Обход",retreat:"Отступление",field_wrap:"Повязка",tonic:"Настой"};
function lastTurn218(b:Keeper209View){
 const v=b.visual;if(!v||!b.lastEvent||!v.action)return undefined;
 const hasNumbers=[v.hit,v.damage,v.healed].some(x=>typeof x==="number"&&Number.isFinite(x));
 if(!hasNumbers)return undefined;
 const label=b.felix?.lastEvent?"Феликс":v.magicCode?"Наговор":turnLabels218[v.action];
 if(!label)return undefined;
 const deltas:string[]=[];
 if((v.hit??0)>0)deltas.push("противнику −"+v.hit);
 else if(v.hit===0&&(v.action==="attack"||v.action==="heavy"))deltas.push("удар не достиг цели");
 if((v.damage??0)>0)deltas.push("герою −"+v.damage);
 else if(v.damage===0)deltas.push("здоровье без потерь");
 if((v.healed??0)>0)deltas.push("здоровье +"+v.healed);
 if(v.phaseBefore!==undefined&&v.phaseAfter!==undefined&&v.phaseAfter>v.phaseBefore)deltas.push("новая фаза");
 return deltas.length?label+" · "+deltas.join(" · "):undefined;
}
function TurnReceipt218({battle:b}:{battle:Keeper209View}){
 if(!b.lastEvent)return null;
 const summary=lastTurn218(b);
 // Full authored event text is always available on demand, with no truncation.
 // Short or unstructured receipts stay open. The key on the parent closes
 // details after a genuinely new revision, not on render/reload.
 return <div className="keeper209-receipt" data-keeper-turn-result role="status" aria-label="Последний ход">
  <small>{b.revision===0?"Начало схватки":"Последний ход"}</small>
  {summary?<details><summary>{summary}</summary><p>{b.lastEvent}</p></details>:<p>{b.lastEvent}</p>}
 </div>;
}
export function Keeper209Battle({battle:b,onCommand,busy=false,sparks}:{battle:Keeper209View;onCommand:(action:string)=>void;busy?:boolean;sparks?:number}){
 const arena=useRef<HTMLDivElement>(null),[size,setSize]=useState({w:320,h:245}),[keeperReady,setKeeperReady]=useState(false),[scribeReady,setScribeReady]=useState(false);
 const keeper=b.enemy.id==="keeper209",scribe=b.enemy.id==="scribe213",scribeArt=scribe&&privateArt214,ready=keeper?keeperReady:scribeArt?scribeReady:true;
 const light=useLightCombat138(); const foreground=useForeground136();
 useLayoutEffect(()=>{const n=arena.current;if(!n)return;const measure=()=>setSize({w:n.clientWidth,h:n.clientHeight});measure();const o=new ResizeObserver(measure);o.observe(n);return()=>o.disconnect()},[]);
 const v=b.visual,hit=(v?.hit??0)>0,damage=(v?.damage??0)>0,active=b.status==="active";
 const clip:Clip=b.status==="victory"?(hit?"hurt":"defeat"):damage?"strike":hit?"hurt":v?.intent==="rest"?"body":v?.action==="guard"?"guard":"idle";
 // Visual choices derive from the committed server receipt; no new game rule.
 // When a committed writing move itself hurts the hero, the pen/book still
 // writes; it must not become an unrelated physical strike solely from HP loss.
 const writing=v?.intent==="scribe_mark"||v?.intent==="scribe_due"||v?.intent==="rest";
 const scribeClip:Clip|"write"|"phase"=b.status==="victory"?(hit?"hurt":"defeat"):v?.cancelledIntent?"body":hit&&!damage?"hurt":writing?"write":damage?"strike":hit?"hurt":v?.intent==="scribe_erase"||v?.intent==="thrust"||v?.intent==="swing"?"strike":v?.intent==="scribe_seal"?"guard":v?.intent==="feint"?"body":"idle";
 const pose:Hero179dCue["pose"]=b.status==="defeat"?(b.deathReceipt?.lost_spark?"death":"defeat"):b.status==="victory"&&!hit?"victory":v?.action==="attack"?"attack":v?.action==="heavy"||v?.action==="incantation"&&hit?"heavy":v?.action==="guard"?"shieldGuard":v?.action==="dodge"||v?.action==="cover"||v?.action==="flank"?"dodge":v?.healed?"consume":damage?"hurt":"breath";
 const cue:Hero179dCue={revision:b.revision,pose,hit, ...(damage&&pose!=="death"&&pose!=="defeat"&&pose!=="hurt"?{reaction:{pose:"hurt",delayMs:670}}:{}), ...(b.status==="victory"&&hit?{followUp:{pose:"victory",delayMs:1100}}:{})};
 // The action grid extends below the arena on compact screens (especially
 // with an incantation price). Keep the native strike visible after a user
 // selects a turn below the fold; this does not replay or time the command.
 function command(action:string){
  const stage=arena.current,panel=stage?.closest<HTMLElement>("[data-fate201-tale]");
  if(stage&&panel){
   const r=stage.getBoundingClientRect(),box=panel.getBoundingClientRect(),heading=panel.querySelector<HTMLElement>(".ui096-heading");
   const top=box.top+(heading?.offsetHeight??48)+8;
   if(r.top<top||r.bottom>box.bottom)panel.scrollTop=Math.max(0,panel.scrollTop+r.top-top);
  }
  onCommand(action);
 }
 const height=Math.min(size.h*.70,size.w*.50),ground=size.h*.89;
 const supply=(id:string)=>id==="field_wrap"||id==="tonic";
 const short:Record<string,string>={attack:"Удар",heavy:"Тяжёлый удар",guard:"Защита",cover:"Укрыться",dodge:"Уклон",lure:"Отвлечь шумом",flank:"Обойти сбоку",retreat:"Отступить"};
 const actionButton=(a:BattleAction098)=><button key={a.id} type="button" disabled={busy||!ready||a.enabled===false} data-keeper-action={a.id} data-full-action-label={!!a.magicLabel||undefined} aria-label={a.label+(a.cost?" · "+a.cost:"")} onClick={()=>command(a.id)}>{(a.id==="felix_call"||a.id==="scribe_quill")?<span className="battle098-glyph" aria-hidden="true"><TravelIcon name={a.id==="scribe_quill"?"note":"hand"}/></span>:<BattleGlyph id={a.id}/>}<span>{(!a.magicLabel&&short[a.id])||a.label}{a.cost?" · "+a.cost:""}</span></button>;
 return <section className="keeper209-battle" aria-label={keeper?"Схватка на переправе":"Схватка с противником: "+b.enemy.name} data-keeper-status={b.status} data-major-enemy={b.enemy.id}>
 <header><span>{b.enemy.phase.label}{scribe&&<b className="keeper209-enemy-hp"> · {b.enemy.hp}/{b.enemy.maxHp}</b>}</span><meter aria-label="Здоровье противника" min={0} max={b.enemy.maxHp} value={b.enemy.hp}/></header>
 <div ref={arena} className="keeper209-arena" data-neutral-arena={!keeper&&!scribeArt||undefined} data-scribe-arena={scribeArt||undefined}>
 {keeper?<div className="keeper209-enemy"><Suspense fallback={<img src="/assets/pilot208/portrait.webp" alt={b.enemy.name}/>}><Keeper clip={clip} revision={b.revision} victory={b.status==="victory"} light={light} onReady={setKeeperReady}/></Suspense></div>:scribeArt?<div className="keeper209-enemy"><Suspense fallback={<img src="/assets/fate201-private/scribe214/portrait.webp" alt={b.enemy.name}/>}><Scribe clip={scribeClip} revision={b.revision} phase={b.enemy.phase.number} victory={b.status==="victory"} light={light} onReady={setScribeReady}/></Suspense></div>:<aside className="keeper209-enemy-identity" data-enemy-art="unavailable" aria-label={`Противник: ${b.enemy.name}`}><strong>{b.enemy.name}</strong></aside>}
 <Suspense fallback={null}><Rig model={b.hero?.model} preset={b.hero?.preset} name="Герой" kit={b.appearance} left={size.w*.25} ground={ground} height={height} cue={cue} light={light} facing={1}
 target={keeper||scribeArt?{x:size.w*.66,y:ground-height*.70,maxAdvance:size.w*.18,bare:{x:size.w*.62,y:ground-height*.70,maxAdvance:size.w*.18}}:undefined}
 fallback={b.hero?.preset?<img className="keeper209-fallbackhero" src={contentAsset147("/assets/0.3.0/characters/"+b.hero.preset+".png")} alt="Герой"/>:null}/></Suspense>
 {v?.magicCode&&foreground&&<i key={b.revision+":"+v.magicCode} className="magic202-flash" data-seal={v.magicCode} aria-hidden="true"/>}
 {!ready&&<span className="keeper209-preparing">{keeper?"Переправа проступает из тумана…":"Писарь выходит из тени…"}</span>}
 </div>
 <p className="keeper209-intent" data-keeper-current-intent>{active&&<small>Сейчас</small>}{active?(b.enemy.intent.tell||b.enemy.intent.label):b.status==="victory"?(keeper?"Держатель лишился опоры.":scribe?"Писарь больше не в силах продолжать схватку.":"Противник повержен."):b.status==="retreated"?(keeper?"Переправа осталась позади.":"Отступление от противника."):(keeper?"Поражение у переправы.":"Поражение в схватке.")}{scribe&&active&&b.opening&&<strong className="keeper209-opening"> · Брешь открыта</strong>}</p>
 <div className="keeper209-vitals"><span>Здоровье {b.player.hp}/{b.player.maxHp}</span><span>Силы {b.player.stamina}/{b.player.maxStamina}</span>{sparks!==undefined&&<span>Искры {sparks}</span>}</div>
 {scribe&&b.felix&&<small className="keeper209-companion" role="status"><FelixPortrait214 present={b.felix.present} outfit="brown" emotion={b.felix.outcome==="help"?"smirk":b.felix.outcome==="recovery"?"serious":damage?"fear":"serious"}/>{b.felix.present?"Феликс рядом":b.felix.outcome==="sacrifice"?"Феликс погиб":b.felix.outcome==="betrayal"?"Феликс предал тебя":b.felix.outcome==="flee"?"Феликс ушёл":"Феликса рядом нет"}</small>}
 <TurnReceipt218 key={b.revision} battle={b}/>
 {active&&<div className="keeper209-actions" aria-label="Действия в бою">{b.actions.filter(a=>!supply(a.id)).map(actionButton)}</div>}
 {active&&b.actions.some(a=>supply(a.id))&&<details className="keeper209-supplies" data-keeper-pantry><summary>Припасы</summary><div className="keeper209-actions">{b.actions.filter(a=>supply(a.id)).map(actionButton)}</div></details>}
 </section>;
}
