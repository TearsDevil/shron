import {contentAsset147,warmAsset147} from "../art/contentAssets147.ts";
import {markTravel137} from "../lifecycle/departure137";
import {useForeground136} from "../lifecycle/foreground136";
import {useEffect,useLayoutEffect,useRef,useState,type ReactNode,type CSSProperties} from "react";
import {ArtTrailIcon as TravelIcon} from "./TrailIcon095";
import {JourneyReading153} from "./JourneyReading153";
import {AdventureArt165,validAdventureArt165,roadScene165,type AdventureArt165Data} from "./AdventureArt165";
import {Gauge} from "./Artwork";
import {useGameStore} from "../store/useGameStore";
import "./travel081.css";
import type {VisualWeather130} from "./weather130";
import "./journeyWeather130.css";
import {sole,travelGround,type TravelLand as Land} from "./travelGround082";
import {WorldHero182} from "../game/WorldHero182";
import {art217,edgeArt217} from "../game/sceneArt217";
import {environment219,environment219Enabled} from "../game/sceneArt219";
import "../game/sceneArt219.css";
import type {Hero179dKit} from "../combat061/hero179d";
import type {InventoryItem} from "../types/game";
import {Atmosphere227} from "../game/Atmosphere227";
import {roadAtmosphere227} from "../game/atmosphere227Model";
import {locationPlate221} from "./locationArt221";

const privateArt=import.meta.env.VITE_TRAVEL081_PRIVATE_ART==="1";
const names:Record<Land,string>={
 forest:"forest_edge","swamp-path":"swamp_path","swamp-depths":"swamp_depths",gatekeeper:"gatekeeper_approach",
 "ridge-foot":"ridge_foot","ridge-wind":"ridge_wind","ridge-tower":"ridge_belltower",
};
const stem=(id:string)=>contentAsset147("/assets/travel081-private/"+id+".webp");
const safe=(value?:string):value is string=>!!value&&/^[a-z0-9_]+$/.test(value);
export function edgeLand(area?:string,mire?:string,road?:boolean,region?:string):Land|undefined{
 if(mire==="approach")return "swamp-path";
 if(mire==="pile"||mire==="return")return "swamp-depths";
 // The ordinary road uses overgrown_edge as an internal storage bucket for every region.
 if(road)return region==="REG_045_BLACKWOODS"?"forest":region==="REG_045_ROTTEN_MIRE"?"swamp-path":undefined;
 return area==="overgrown_edge"?"forest":area==="rotting_marsh"?"swamp-depths":undefined;
}
export const mireLand=(episode?:string):Land|undefined=>episode==="sluice"?"gatekeeper":episode==="backwater"||episode==="order"?"swamp-depths":["alarm","tracks","patrol"].includes(episode??"")?"swamp-path":undefined;
export const ridgeLand=(step?:string):Land|undefined=>step==="ascent"?"ridge-foot":["markers","witness","watch"].includes(step??"")?"ridge-wind":step==="tower"||step==="tower_prep"?"ridge-tower":undefined;
const eventStems:Record<string,string>={
 PROP_042_EVT_OE_04:"event_broken_cart",
 PROP_042_EVT_OE_06:"event_abandoned_camp",
 EVT_045_R1A_BW_01:"travel_forest_edge",
 EVT_123_CHARCOAL_WHISTLE_2:"travel_forest_edge",
 EVT_123_CHARCOAL_WHISTLE_3:"travel_forest_edge",
 PROP_042_EVT_RM_03:"event_broken_crossing",
 EVT_045_RM_01:"event_lost_traveller",
};
export const event081Art=(id?:string)=>privateArt&&id&&eventStems[id]?stem(eventStems[id]):undefined;
export const ridgeWatchArt=privateArt?stem("event_ridge_watchpost"):undefined;
const firstCartArena230="/assets/travel081-private/event_broken_cart.webp";
export const warmFirstTrail230=()=>warmAsset147(edgeArt217??"/assets/041/forest.webp");
const background=(scene?:string)=>safe(scene)?contentAsset147("/assets/042/bg_"+scene+".webp"):"/assets/041/forest.webp";

function Hero({preset,move,fallback}:{preset?:string;move:boolean;fallback?:string}){
 const key=safe(preset)?preset:fallback||"preset_m_wanderer_0";
 const [idleFailed,failIdle]=useState(false);
 const [stepFailed,failStep]=useState(false);
 const [stepsReady,setStepsReady]=useState(0);
 const [hasWalked,setWalked]=useState(move);
 useEffect(()=>{if(move)setWalked(true);},[move]);
 const url="/assets/0.3.0/characters/"+key;
 const pivot=(frame:number):CSSProperties=>{
  const [x,y]=sole(key,frame);
  return {"--sole-x":x*100/96+"%","--sole-y":y*100/148+"%"} as CSSProperties;
 };
 if(idleFailed)return null;
 return <span className="travel081-hero" data-walk={move&&stepsReady===2&&!stepFailed||undefined}>
   <i className="travel082-contact" />
   <img className="travel081-idle" style={pivot(0)} src={contentAsset147(url+".png")} alt="" onError={()=>failIdle(true)} decoding="async" />
   {hasWalked&&!stepFailed&&<><img className="travel081-step-one" style={pivot(1)} src={contentAsset147(url.replace(/_0$/,"")+"_walk_0.png")} alt="" onLoad={()=>setStepsReady(n=>n+1)} onError={()=>failStep(true)} decoding="async"/>
    <img className="travel081-step-two" style={pivot(2)} src={contentAsset147(url.replace(/_0$/,"")+"_walk_1.png")} alt="" onLoad={()=>setStepsReady(n=>n+1)} onError={()=>failStep(true)} decoding="async"/></>}
 </span>;
}
/** Size follows the reviewed, center-cropped plane, not the viewport/HUD.
 * A missing current kit deliberately falls back to the old saved sprite;
 * a valid empty kit depicts the authenticated hero without extra gear. */
function TravelActor182({preset,fallback,move,active,light,kit,inventory,hurt}:{
 preset?:string;fallback?:string;move:boolean;active:boolean;light:boolean;kit?:Hero179dKit;
 inventory?:readonly InventoryItem[];hurt?:number;
}){
 const identity=useGameStore(s=>s.snapshot?.me);
 const exact=identity?.appearance?.preset===preset?preset:undefined;
 const node=useRef<HTMLSpanElement>(null);
 const [height,setHeight]=useState(0);
 useLayoutEffect(()=>{
  const element=node.current;if(!element)return;
  const measure=()=>setHeight(Math.round(element.getBoundingClientRect().height));
  measure();
  if(typeof ResizeObserver==="undefined"){window.addEventListener("resize",measure);return()=>window.removeEventListener("resize",measure);}
  const observer=new ResizeObserver(measure);observer.observe(element);return()=>observer.disconnect();
 },[]);
 return <span className="travel182-origin" ref={node} data-travel182-hero={exact} aria-hidden="true">
  <WorldHero182 gender={identity?.gender} preset={exact} name={identity?.name} kit={kit} inventory={inventory}
   height={height} moving={move} active={active} light={light} hurt={hurt}
   fallback={<Hero key={preset??fallback} preset={preset} fallback={fallback} move={move}/>}/>
 </span>;
}
type JourneyBackdrop148={conditions?:VisualWeather130;land?:Land;scene?:string;phase?:string;preset?:string;move?:boolean;fallback?:string;
 kit?:Hero179dKit; inventory?:readonly InventoryItem[];hp?:number;revision?:number;walkKey?:string;covered?:boolean;intro217?:boolean;introCart217?:boolean;region221?:string;};

export function JourneyStage({land,scene,phase,preset,move=false,fallback,conditions,parked=false,kit,inventory,hp,revision,walkKey,covered=false,intro217=false,introCart217=false,region221}:JourneyBackdrop148&{parked?:boolean}){
 const foreground=useForeground136();
 const visible=foreground&&!parked&&!covered;
 // Animate only a consecutive, server-confirmed loss of health. A reconnect,
 // a parked illustration or a first snapshot never replays an old wound.
 const previous=useRef<{hp:number;revision:number}>();
 const [hurt,setHurt]=useState<number>();
 useEffect(()=>{
  const next=visible&&hp!==undefined&&revision!==undefined?{hp,revision}:undefined;
  const old=previous.current;previous.current=next;
  if(next&&old&&next.revision===old.revision+1&&next.hp<old.hp)setHurt(next.revision);
  else if(!next||next.revision!==old?.revision)setHurt(undefined);
 },[hp,revision,visible]);
 // Give each confirmed trail step a brief gait even if a fast HTTP command
 // finished before the next paint. This never moves the reviewed foot anchor.
 const previousWalk=useRef<{key:string;revision:number}>();
 const [walkPulse,setWalkPulse]=useState(false);
 useEffect(()=>{
  const next=visible&&walkKey!==undefined&&revision!==undefined?{key:walkKey,revision}:undefined;
  const old=previousWalk.current;previousWalk.current=next;
  setWalkPulse(false);
  if(!next||!old||next.key===old.key||next.revision!==old.revision+1)return;
  setWalkPulse(true);
  const timer=window.setTimeout(()=>setWalkPulse(false),560);
  return()=>window.clearTimeout(timer);
 },[walkKey,revision,visible]);
 const [reduce,setReduce]=useState(()=>window.matchMedia("(prefers-reduced-motion: reduce)").matches);
 useEffect(()=>{
  if(parked)return;
  const q=window.matchMedia("(prefers-reduced-motion: reduce)");
  const swap=()=>setReduce(q.matches);swap();q.addEventListener("change",swap);
  return ()=>q.removeEventListener("change",swap);
 },[parked]);
 const connection=(navigator as Navigator&{connection?:{saveData?:boolean;effectiveType?:string}}).connection;
 const lightweight=connection?.saveData||/2g/.test(connection?.effectiveType??"");
 const [effectsSource,allowEffects]=useState<string>();
 const swamp=land?.startsWith("swamp")||scene==="rotting_marsh";
 const [failedSource,failSource]=useState<string>();
 const [failed221,fail221]=useState<string>();
 const [shownSource,showSource]=useState<string>();
 const [failedBackdrop230,failBackdrop230]=useState<string>();
 const edgeSource=land==="forest"&&edgeArt217?contentAsset147(edgeArt217):undefined;
 const privateSource=edgeSource??(privateArt&&land?stem("travel_"+names[land]):undefined);
 const location221=locationPlate221({region:region221,land,intro:intro217});
 const locationSource=location221?contentAsset147("/assets/shron221-private/backgrounds/"+location221.id+".webp"):undefined;
 const legacySource=privateSource&&failedSource!==privateSource?privateSource:background(scene);
 const presented=locationSource&&failed221!==locationSource?locationSource:legacySource;
 const newLocation=!!location221&&presented===locationSource;
 const usingPrivate=newLocation||presented===privateSource;
 const night=((!newLocation||(!conditions&&!phase))&&scene==="night_thicket")||(conditions?conditions.part==="night":phase?.toLowerCase()==="night");
 const paintEffects=visible&&effectsSource===presented;
 const animate=paintEffects&&visible&&!reduce&&!lightweight;
 useEffect(()=>{
  if(!visible||shownSource!==presented||effectsSource===presented)return;
  const timer=window.setTimeout(()=>allowEffects(presented),200);
  return()=>clearTimeout(timer);
 },[visible,presented,shownSource,effectsSource]);
 useLayoutEffect(()=>{if(visible&&shownSource===presented)markTravel137("background");},[visible,presented,shownSource]);
 const newEdge=!!edgeSource&&presented===edgeSource;
 useEffect(()=>{
  if(visible&&intro217&&introCart217&&newEdge&&shownSource===presented&&!lightweight)
   return warmAsset147(firstCartArena230);
 },[visible,intro217,introCart217,newEdge,shownSource,presented,lightweight]);
 const place=newLocation?location221!.ground:newEdge?(intro217?{x:.64,y:.48,height:.135,aspect:810/1439}:{x:.55,y:.51,height:.155,aspect:810/1439}):travelGround(land,scene,usingPrivate);
 const stageRef=useRef<HTMLDivElement>(null),[cameraY230,setCameraY230]=useState(0);
 // Only the initial edge uses this framed composition. Reframe the complete
 // art plane (background, cart, decorations and hero together), never move
 // the figure off its painted road just because the action receipt grew.
 useLayoutEffect(()=>{
  const node=stageRef.current;
  if(!node||!intro217||!visible){setCameraY230(0);return;}
  const root=node.parentElement,deck=root?.querySelector<HTMLElement>(":scope > .forest.expedition-panel"),
   head=root?.querySelector<HTMLElement>(":scope > header");
  if(!deck)return;
  const fit=()=>{
   const box=node.getBoundingClientRect(),bottom=deck.getBoundingClientRect().top-box.top-12;
   const top=(head?.getBoundingClientRect().bottom??box.top)-box.top+4;
   if(box.height<=0||bottom<=0)return;
   const planeHeight=Math.max(box.height,box.width/place.aspect);
   const natural=(box.height-planeHeight)/2+planeHeight*place.y,body=planeHeight*place.height;
   const desired=Math.min(bottom,Math.max(natural,top+body));
   const shift=Math.round(desired-natural);
   setCameraY230(old=>Math.abs(old-shift)<2?old:shift);
  };
  fit();const observer=new ResizeObserver(fit);observer.observe(node);observer.observe(deck);if(head)observer.observe(head);
  return()=>observer.disconnect();
 },[intro217,visible,revision,place.aspect,place.y,place.height]);
 const plane={
  "--plane-w":place.aspect*100+"cqh","--plane-h":100/place.aspect+"cqw",
  "--feet-x":place.x*100+"%","--feet-y":place.y*100+"%",
  "--hero-h":place.height*100+"%","--travel-camera-y230":cameraY230+"px",
 } as CSSProperties;
 // Scenery belongs to the reviewed forest camera, not an event illustration.
 // No prefetch: only draw active details after the current backdrop loaded.
 const details219=environment219Enabled&&newEdge&&paintEffects&&visible&&!reduce&&!lightweight;
 const atmosphere219=environment219Enabled&&paintEffects&&visible&&!reduce&&!lightweight&&usingPrivate&&conditions?
   conditions.weather==="fog"?"fog":conditions.weather==="rain"||conditions.weather==="storm"?"rain":conditions.weather==="wind"&&land==="forest"?"wind_leaves":
   newEdge&&conditions.weather==="clear"&&conditions.part==="dawn"?"sunrays":undefined:undefined;
 const fg=usingPrivate&&!newEdge&&!newLocation?(land==="forest"?"branches":land?.startsWith("ridge")?"ridge":land?"reeds":undefined):undefined;
 return <div className="travel081-stage" ref={stageRef} data-intro230={intro217||undefined} hidden={parked} data-land={land} data-background221={newLocation?location221?.id:undefined} data-edge217={newEdge||undefined} data-animate={animate} data-night={night||undefined} data-swamp={swamp||undefined} data-world-part={conditions?.part} data-world-weather={conditions?.weather} aria-hidden="true">
   <div className="travel082-plane" style={plane}>
   {!parked&&shownSource!==presented&&<div className="travel230-await" data-forest={land==="forest"||undefined}>
    {land==="forest"&&<img src={contentAsset147("/assets/041/forest.webp")} alt="" decoding="async"/>}
    <span>{failedBackdrop230===presented?"Иллюстрация недоступна, но путь открыт":"Тропа проступает из тумана…"}</span>
   </div>}
   <img key={presented} className="travel081-bg" src={presented} alt="" data-ready230={shownSource===presented||undefined} fetchPriority="high" decoding="async"
    onLoad={()=>showSource(presented)} onError={()=>{if(newLocation)fail221(presented);else if(usingPrivate)failSource(presented);else failBackdrop230(presented);}}/>
   {!parked&&<>
   {newEdge&&introCart217&&shownSource===presented&&<>
    <img className="travel217-edge-cart" src={contentAsset147(art217("props","broken_cart"))} alt="" decoding="async" onError={e=>{e.currentTarget.hidden=true}}/>
    <img className="travel217-edge-wheel" src={contentAsset147(art217("props","wheel"))} alt="" decoding="async" onError={e=>{e.currentTarget.hidden=true}}/>
   </>}
   {details219&&<>
    <img className="travel219-detail" data-detail219="fern" style={{left:"7%",top:"47%",width:"15%",height:"10%"}} src={contentAsset147(environment219("fern"))} decoding="async" fetchPriority="low" alt="" onError={e=>{e.currentTarget.hidden=true}}/>
    <img className="travel219-detail" data-detail219="moss_stone" style={{left:"78%",top:"50%",width:"14%",height:"10%"}} src={contentAsset147(environment219("moss_stone"))} decoding="async" fetchPriority="low" alt="" onError={e=>{e.currentTarget.hidden=true}}/>
    <img className="travel219-detail" data-detail219="dry_leaves" style={{left:"11%",top:"70%",width:"19%",height:"7%"}} src={contentAsset147(environment219("dry_leaves"))} decoding="async" fetchPriority="low" alt="" onError={e=>{e.currentTarget.hidden=true}}/>
   </>}
   {atmosphere219&&<img key={atmosphere219} className="travel219-weather" data-weather219={atmosphere219}
    style={atmosphere219==="fog"?{left:"7%",top:"30%",width:"88%",height:"28%",opacity:.32}:atmosphere219==="rain"?{left:"31%",top:"54%",width:"44%",height:"22%",opacity:.28}:atmosphere219==="wind_leaves"?{left:"65%",top:"34%",width:"28%",height:"25%",opacity:.37}:{left:"8%",top:"10%",width:"46%",height:"40%",opacity:.38}}
    src={contentAsset147(environment219(atmosphere219))} decoding="async" fetchPriority="low" alt="" onError={e=>{e.currentTarget.hidden=true}}/>}
   {conditions&&<i className="travel130-weather" />}
   <i className="travel081-haze"/>
   {land?.startsWith("ridge")&&<i className="travel081-cloud"/>}
   {(land==="forest"||land==="gatekeeper"||land==="ridge-tower")&&<i className="travel081-glow"/>}
   {!lightweight&&<i className={swamp?"travel081-fires":"travel081-dust"}/>}
   <Atmosphere227 visible={usingPrivate&&paintEffects&&visible&&!reduce&&!lightweight} plan={roadAtmosphere227(region221,conditions,land,scene)}/>
   {shownSource===presented&&<TravelActor182 key={preset??fallback} preset={preset} fallback={fallback}
    active={visible} light={reduce||!!lightweight} move={(move||walkPulse)&&animate} kit={kit} inventory={inventory} hurt={hurt}/>}
   {paintEffects&&visible&&!lightweight&&privateArt&&fg&&<img fetchPriority="low" className="travel081-near" src={stem("travel_foreground_"+fg)} alt="" decoding="async" onError={e=>e.currentTarget.hidden=true}/>}
   </>}
   </div>
 </div>;
}
// Keep only the last ordinary journey's real backdrop node. No separate bitmap,
// no renderer, and no animation/foreground sprites while home. The node can be
// collected after one minute, on backgrounding from home or when changing hero.
export function RecentJourneyStage148({current}:{current?:JourneyBackdrop148}){
 const foreground=useForeground136();
 const last=useRef<JourneyBackdrop148>();
 const [,redraw]=useState(0);
 const active=!!current;
 const {land,scene,phase,preset,fallback,region221,intro217,introCart217}=current??{};
 useLayoutEffect(()=>{
  if(active)last.current={land,scene,phase,preset,fallback,region221,intro217,introCart217};
 },[active,land,scene,phase,preset,fallback,region221,intro217,introCart217]);
 useEffect(()=>{
  if(active||!last.current)return;
  const release=()=>{last.current=undefined;redraw(n=>n+1);};
  if(!foreground){release();return;}
  const elapsed=window.setTimeout(release,60000);
  return()=>clearTimeout(elapsed);
 },[active,foreground]);
 const art=current??last.current;
 return art?<JourneyStage {...art} parked={!active}/>:null;
}
export function EventPanel081({id,title,description,sign,children,scene,priority,onReadFlavor,art165,storyInDeck=false,portrait,fallbackArt}:{
 id?:string;title?:string;description:string;sign?:string;children:ReactNode;scene?:string;priority?:string;art165?:AdventureArt165Data;
 onReadFlavor?:()=>{label:string;text:string}|undefined;storyInDeck?:boolean;portrait?:ReactNode;fallbackArt?:string;
}){
 const primary=priority??event081Art(id);
 const [failed,setFailed]=useState(false);
 useEffect(()=>setFailed(false),[primary]);
 const fallbackSafe=fallbackArt??background(scene);
 const illustrated=validAdventureArt165(art165);
 const currentImage=!failed&&primary?primary:fallbackSafe;
 const [loadedImage,setLoadedImage]=useState<string>();
 const [missingImage,setMissingImage]=useState<string>();
 const home341=id?.startsWith("ADV_341_")&&!illustrated;
 return <section className="event081-panel event095" data-event-id={id} data-art165={illustrated||undefined} data-road233={illustrated&&roadScene165(art165)||undefined} aria-label={title||"Событие в пути"}>
  <figure>{illustrated?<AdventureArt165 key={art165.src} art={art165} fallback={primary??fallbackSafe} secondary={fallbackSafe} title={title||"Событие в пути"}/>:<><img key={currentImage} src={currentImage} alt="" width={1152} height={864} decoding="async" onLoad={()=>setLoadedImage(currentImage)} onError={e=>{if(primary&&!failed)setFailed(true);else {e.currentTarget.hidden=true;setMissingImage(currentImage)}}}/>{home341&&loadedImage!==currentImage&&<span role="status" style={{position:"absolute",left:"12px",bottom:"12px",padding:"6px 10px",background:"#211a13",color:"#e3cfa3"}}>{missingImage===currentImage?"Иллюстрация недоступна":"У очага… иллюстрация загружается"}</span>}</>}</figure>
  <div className="event095-story" data-story220-in-deck={storyInDeck||undefined}>
   <div>{title&&<h2>{title}</h2>}{portrait}{!storyInDeck&&<JourneyReading153 title={title||"Событие в пути"} text={description} sign={sign} onReadFlavor={onReadFlavor}/>} {children}</div>
  </div>
 </section>;
}
export function ScoutTravel081(){
 const player=useGameStore(s=>s.snapshot!.me);
 const claim=useGameStore(s=>s.claimScout);
 const visible=useForeground136();
 const [now,setNow]=useState(Date.now);
 const [busy,setBusy]=useState(false);
 const lock=useRef(false);
 const ends=player.expedition_ends_at?Date.parse(player.expedition_ends_at):NaN;
 useEffect(()=>{
  const first=Date.now();
  setNow(first);
  if(!visible||!Number.isFinite(ends)||first>=ends)return;
  const timer=window.setInterval(()=>{
    const current=Date.now();setNow(current);
    if(current>=ends)window.clearInterval(timer);
  },500);
  return ()=>window.clearInterval(timer);
 },[visible,ends]);
 const remaining=Number.isFinite(ends)?Math.max(0,Math.ceil((ends-now)/1000)):undefined;
 const waiting=remaining!==undefined&&remaining>0;
 return <main className="travel081-scout" data-travel081-mode="timed-scout" aria-busy={busy}>
  <JourneyStage land="forest" scene="forest_camp" preset={player.appearance?.preset??(player.gender==="FEMALE"?"preset_f_scout_0":"preset_m_wanderer_0")} inventory={player.inventory} move={waiting}/>
  <div className="travel081-scout-head"><small>РАЗВЕДКА</small><h1>Заросшая Опушка</h1>
   <div className="travel094-vitals" aria-label="Состояние персонажа"><Gauge type="heart" value={player.hp} max={player.max_hp}/><Gauge type="energy" value={player.stamina} max={player.max_stamina}/></div></div>
  <div className="travel081-scout-control">
   <strong>{waiting?"В пути":remaining===0?"Разведка завершена":"Пора возвращаться?"}</strong>
   {waiting&&<progress aria-label="Разведка в пути"/>}
   {remaining===0&&<progress aria-label="Разведка завершена" value={1} max={1}/>}
   {remaining!==undefined&&<p aria-live="off">Осталось {Math.floor(remaining/60)}:{String(remaining%60).padStart(2,"0")}</p>}
   <button type="button" disabled={waiting||busy} onClick={async()=>{if(lock.current||waiting)return;lock.current=true;setBusy(true);try{await claim();}finally{lock.current=false;setBusy(false);}}}><TravelIcon name="home"/>Вернуться в избу и забрать трофеи</button>
  </div>
 </main>;
}
