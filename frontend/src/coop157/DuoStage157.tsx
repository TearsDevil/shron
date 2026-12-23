import {lazy,Suspense,useEffect,useLayoutEffect,useRef,useState} from "react";
import {DuoCanvas157} from "./DuoCanvas157";
import {enemyFrame} from "../combat061/enemyArt063";
import {contentAsset147} from "../art/contentAssets147";
import {Goods} from "../ui/Artwork";
import {leshyArt179,leshyProfile179} from "../combat061/leshy179";
import {HeroBody179,canonicalHero179,useHeroBodies179} from "../combat061/HeroBody179";
import {leshyComposition179} from "../combat061/leshyComposition179";
import {useLightCombat138} from "../combat061/combatBudget138";
import "../combat061/leshy179.css";
import type {CoopSession} from "./session";
const LeshyActor=lazy(()=>import("../combat061/LeshyActor179"));
export default function DuoStage157({session}:{session:CoopSession}){
 const [ready,setReady]=useState(0);
 const leshy=session.foe===leshyProfile179,light=useLightCombat138();
 const field=useRef<HTMLDivElement>(null);
 const [bounds,setBounds]=useState({width:0,height:0});
 useLayoutEffect(()=>{
  if(!leshy||!field.current)return;
  const node=field.current,measure=()=>setBounds(old=>old.width===node.clientWidth&&old.height===node.clientHeight?old:{width:node.clientWidth,height:node.clientHeight});
  measure();const ro=new ResizeObserver(measure);ro.observe(node);return()=>ro.disconnect();
 },[leshy]);
 const heroBodies=useHeroBodies179(leshy);
 const composition=leshyComposition179(bounds.width,bounds.height,undefined,true);
 const [postcard,setPostcard]=useState<"loading"|"ready"|"failed">("loading");
 const visibleBits=Math.max(0,ready),usePostcard=leshy&&leshyArt179&&(light||ready<0);
 useEffect(()=>setPostcard("loading"),[usePostcard,session.id]);
 const foe=leshy?null:enemyFrame(session.foe==="story_gatekeeper"?"gatekeeper":"bog_wraith",session.status==="victory"?"defeated":session.intent==="heavy"?"warning":"idle",session.phase);
 return <div ref={field} className="duo157-field" data-coop157-art={visibleBits} style={{backgroundImage:`url(${contentAsset147(leshy?"/assets/042/bg_ancient_sanctum.webp":session.foe==="story_gatekeeper"?"/assets/travel081-private/travel_gatekeeper_approach.webp":"/assets/042/bg_rotting_marsh.webp")})`}} aria-label="Поле боя">
 <DuoCanvas157 session={session} onReady={setReady}/>
 {leshy?!!bounds.width&&!!bounds.height&&session.heroes.map((h,i)=>{
  if(h.retreated||visibleBits&(2<<i))return null;
  const preset=canonicalHero179(h.art?.model,h.art?.preset);
  return <HeroBody179 key={h.id} model={h.art?.model} preset={h.art?.preset} name={h.name}
    spec={preset?heroBodies?.[preset]:undefined} left={composition.heroXs[i]} ground={composition.floor} height={composition.heroHeight}
    down={h.down||h.defeated} rooted={h.rooted}/>;
 }):<div className="duo157-figures">{session.heroes.map((h,i)=><figure hidden={h.retreated||!!(visibleBits&(2<<i))} key={h.id} data-down={h.down||h.defeated}>
 {h.art?.preset&&/^preset_[mf]_[a-z_]+_[0-9]+$/.test(h.art.preset)?<img src={contentAsset147("/assets/0.3.0/portraits/portrait_"+h.art.preset.slice(7,-2)+".png")} alt="" onError={e=>e.currentTarget.hidden=true}/>:null}
 <figcaption>{h.name}</figcaption>
 <div>{[h.art?.weapon?.code,h.art?.shield?.code,...(h.art?.armor??[]).map(a=>a.code)].filter((v):v is string=>typeof v==="string").map((code,i)=><Goods key={i} code={code}/>)}</div>
 </figure>)}</div>}{foe&&<img hidden={!!(visibleBits&1)} className="duo157-foe" src={contentAsset147(foe.url)} alt={session.name}/>}
 {usePostcard&&<Suspense fallback={null}><LeshyActor intent={session.intent} fallen={session.status==="victory"} onReady={ok=>setPostcard(ok?"ready":"failed")} postcard/></Suspense>}
 {leshy&&!(visibleBits&1)&&!(usePostcard&&postcard==="ready")&&<div className="leshy179-duo-notice" role="status">{leshyArt179?(usePostcard&&postcard==="failed"?"Художественная сцена недоступна. Ход сохранён.":ready<0?"Загрузка облегчённой сцены…":"Леший выходит из тумана…"):"Кандидат: суставная графика Лешего ожидает приёмки."}</div>}
 </div>;
}
