import {lazy,Suspense,useState,useLayoutEffect,useRef} from "react";
import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {wardrobeModel179e} from "./wardrobe179e";
import {useForeground136} from "../lifecycle/foreground136";
import type {Hero179dKit} from "../combat061/hero179d";
import "./wardrobe179e.css";

// Only legacy portraits for these saved looks, from game_data/characters_030.json.
// Origin portraits are not appearance selections. Cabin sprites can have baked tools.
const portraits:Record<string,{asset:string;gender:"FEMALE"|"MALE"}>={
 preset_m_hunter_0:{asset:"portrait_m_hunter",gender:"MALE"},
 preset_m_wanderer_0:{asset:"portrait_m_wanderer",gender:"MALE"},
 preset_m_guardsman_0:{asset:"portrait_m_guardsman",gender:"MALE"},
 preset_m_fisherman_0:{asset:"portrait_m_fisherman",gender:"MALE"},
 preset_f_herbalist_0:{asset:"portrait_f_herbalist",gender:"FEMALE"},
 preset_f_craftsman_0:{asset:"portrait_f_craftsman",gender:"FEMALE"},
 preset_f_fisher_0:{asset:"portrait_f_fisher",gender:"FEMALE"},
 preset_f_scout_0:{asset:"portrait_f_scout",gender:"FEMALE"},
 preset_f_leatherworker_0:{asset:"portrait_f_leatherworker",gender:"FEMALE"},
};
export function savedPortrait097(preset?:string,gender?:"FEMALE"|"MALE"){
 const saved=preset&&Object.hasOwn(portraits,preset)?portraits[preset]:null;
 return saved&&(!gender||saved.gender===gender)?(savedHeroPortrait180(preset)??"/assets/0.3.0/portraits/"+saved.asset+".png"):undefined;
}
const LiveHero=lazy(()=>import("../combat061/hero179d").then(m=>({default:m.HeroRig179d})));
type Props={preset?:string;gender?:"FEMALE"|"MALE";silhouette?:string|null;kit?:Hero179dKit;preview?:boolean;presentation681?:boolean;portraitMode702?:boolean};
function Portrait({preset,gender,silhouette}:Props){
 const [failed,setFailed]=useState(false),[fallbackFailed,failFallback]=useState(false);
 const portrait=savedPortrait097(preset,gender);
 return portrait&&!failed?<figure className="kit-hero097"><div><img src={portrait} alt="Портрет героя" width={256} height={256}
  decoding="async" onError={()=>setFailed(true)}/></div></figure>:<span className="kit-silhouette" role="img" aria-label="Силуэт экипировки">
  {silhouette&&!fallbackFailed&&<img src={silhouette} alt="" decoding="async" onError={()=>failFallback(true)}/>}
 </span>;
}
export function EquipmentHero097(props:Props){
 const model=wardrobeModel179e(props.gender,props.preset);
 const foreground=useForeground136();
 const [expanded,setExpanded]=useState(false),[size,setSize]=useState({width:0,height:0});
 const dialog=useRef<HTMLDialogElement>(null),stage=useRef<HTMLDivElement>(null),enlarge=useRef<HTMLButtonElement>(null),closeButton=useRef<HTMLButtonElement>(null);
 useLayoutEffect(()=>{
  const node=stage.current;if(!node||!model)return;
  function resize(){if(!node)return;const w=Math.floor(node.clientWidth),h=Math.floor(node.clientHeight);setSize(s=>s.width===w&&s.height===h?s:{width:w,height:h});}
  resize();const ro=new ResizeObserver(resize);ro.observe(node);return()=>ro.disconnect();
 },[model,expanded]);
 const fallback=<Portrait key={props.preset} {...props}/>;
 if(!model)return <div className="kit-figure" data-wardrobe-fallback={props.preset??"unknown"}>{fallback}</div>;
 function zoom(){
  const d=dialog.current;if(!d||d.matches(":modal"))return;
  d.close();d.showModal();setExpanded(true);closeButton.current?.focus({preventScroll:true});
 }
 function unzoom(){
  const d=dialog.current;if(!d)return;
  d.close();d.show();setExpanded(false);enlarge.current?.focus({preventScroll:true});
 }
 // Same DOM/atlas lease while foreground, including the top-layer zoom.
 // A real app minimize drops the rig and every equipped overlay lease; the
 // portrait, expansion state and actual inventory stay intact on return.
 const height=Math.max(1,Math.min(size.height*(props.presentation681?.93:.87),size.width*(props.presentation681?1.9:1.44),expanded?470:props.presentation681?350:245));
 return <div className="kit-figure kit-live179e" data-wardrobe179e data-wardrobe-expanded={expanded||undefined} data-portrait702={props.portraitMode702||undefined}>
  <dialog ref={dialog} open role={expanded?"dialog":"group"} aria-label={expanded?"Увеличенный вид героя":"Внешний вид героя"} className="wardrobe-view179e"
    onCancel={e=>{e.preventDefault();e.stopPropagation();unzoom();}}>
   <div className="wardrobe-stage179e" ref={stage} data-wardrobe-view={expanded?"large":"small"}>
    <div className="wardrobe-floor179e" aria-hidden="true"/>
    {foreground&&(!props.portraitMode702||expanded)&&size.width>0&&size.height>0?<Suspense fallback={fallback}><LiveHero model={model} preset={props.preset} name="Герой" kit={props.kit}
      left={size.width*.5} ground={size.height*.94} height={height} wardrobe wardrobeWidth={size.width} fallback={fallback}/></Suspense>:fallback}
    {props.preview&&<span className="wardrobe-label179e">Примерка</span>}
    <button ref={enlarge} type="button" aria-label="Рассмотреть героя" data-wardrobe-zoom onClick={zoom} hidden={expanded}><span aria-hidden="true">⌕</span></button>
    <button ref={closeButton} type="button" aria-label="Закрыть увеличенный вид" data-wardrobe-zoom-close onClick={unzoom} hidden={!expanded}>×</button>
   </div>
  </dialog>
 </div>;
}
