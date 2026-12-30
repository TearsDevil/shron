import {useLayoutEffect,useRef,useState} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {useForeground136} from "../lifecycle/foreground136";
import {markTravel137} from "../lifecycle/departure137";
import {useLightCombat138} from "../combat061/combatBudget138";
import {TravelIcon} from "./TrailIcon095";
import "./adventure165.css";

// Only the authoritative, current scene or already-committed receipt provides art.
// This client never knows the future illustration catalogue or choice->asset mapping.
export type AdventureArt165Data={src:string;effects:string[];roadScene?:boolean};
// Exact existing neutral/locale illustrations usable in the authored-road
// layout. A flag alone never authorizes arbitrary URL or future art.
const roadBackdrops=new Set([
 "01_izba_day.jpg",
 "shron217-private/backgrounds/01_cellar.webp",
 "069-adventures/069_01_01_FOREST_HUT.webp",
 "195-adventures/195_10_01_REEDS.webp",
 "195-adventures/195_11_01_WOODCUTTER.webp",
 "fate201-private/205_BG_01_PIER.webp",
 "fate201-private/205_BG_02_RIVER_R2.webp",
 "fate201-private/205_BG_03_FARMSTEAD.webp",
 "fate201-private/205_BG_08_HOUSE.webp",
 "shron217-private/backgrounds/edge.webp",
 "shron221-private/backgrounds/blackwoods.webp",
 "shron221-private/backgrounds/dead_village.webp",
 "shron221-private/backgrounds/rotten_mire.webp",
 "travel081-private/event_broken_cart.webp",
]);
// Exact approved illustration paths, never the source master or the old Felix.
const buffyArt246=(src:string)=>/^\/assets\/buffy246\/(?:night|marineris)-[0-3]\.webp$/.test(src);
const buffyArt247=(src:string)=>/^\/assets\/buffy246\/BUFFY_245_(?:COURT_BRIDGE_DRY|COURT_SUMMONS|FELIX_MARKET_NEUTRAL|ROOT_BEAM)\.webp$/.test(src);
const buffyArt245=(src:string)=>/^\/assets\/buffy245\/(?:buffy|b2r|b3)-[0-3]\.webp$/.test(src)||buffyArt246(src)||buffyArt247(src);
export const roadScene165=(art?:AdventureArt165Data)=>!!art&&(art.roadScene===true||art.src.startsWith("/assets/road233/")||buffyArt245(art.src));
// Only the checked derivative filenames, not arbitrary 253/255 uploads.
export const relicArt257=(src?:string)=>import.meta.env.VITE_SHRON257_PRIVATE_ART==="1"&&!!src&&/^\/assets\/relic-story257-private\/(?:253_(?:amber_home|boots_causeway|cemetery_gate|dead_queue|domovoi_family|last_supper|letter_road|sleeping_postman|widow_yard)|255_(?:empty_hearth|last_guest|postman_return))\.webp$/.test(src);
const postArt276=(src:string)=>import.meta.env.VITE_SHRON276_PRIVATE_ART==="1"&&/^\/assets\/hearth276-private\/post\.webp$/.test(src);
const taleArt275=(src:string)=>import.meta.env.VITE_SHRON275_PRIVATE_ART==="1"&&/^\/assets\/road275-private\/(?:goose|toll|bath|bannik)\.webp$/.test(src);
export const tikhovodieArt273=(src?:string)=>import.meta.env.VITE_SHRON273_PRIVATE_ART==="1"&&!!src&&/^\/assets\/tikhovodie273-private\/(?:scenes\/(?:city_panorama|boat_route|outskirts|city_gate|flooded_street|inn|catacombs|prison|measurement_hall)|npc\/(?:measurer|boatman))\.webp$/.test(src);
const approved346=new Set(["last_street","praskovya_under_deck","felix_notice","ferry_assembly","storehouse"].map(n=>"/assets/art346-private/scenes/"+n+".webp"));
const approved342=new Set(["aglaya_well","aglaya_weight","bread_cart"].map(n=>"/assets/art342-private/scenes/"+n+".webp"));
const approved361=new Set(["avdotya_inspects","carpenter_saw","gardener_cuttings","gate_mechanism","last_carts","paired_clay_shards","pear_courtyard","pear_iron_ring","pot_roots","two_channels","watermeter_hut"].map(n=>"/assets/art361-private/"+n+".webp"));
const approved371=new Set(["birch_guard","bowl_at_threshold","disclosed_mill_weighing","mill_interior","prisoner_under_floor","rift_chains","rift_people_rescued","turned_bench","wood_after_victory"].map(n=>"/assets/art371-private/"+n+".webp"));
export const art346=(src:string)=>import.meta.env.VITE_SHRON346_PRIVATE_ART==="1"&&(approved346.has(src)||approved342.has(src)||approved361.has(src)||approved371.has(src));
const aliases={candle:"candle",flame:"candle",stove:"stove",warmth:"stove",warm:"stove",fire:"stove",fog:"fog",mist:"fog",dust:"dust",water:"water",ripple:"water",apparition:"apparition",ghost:"apparition",snow:"snow"} as const;
type Effect=typeof aliases[keyof typeof aliases];
export function validAdventureArt165(art?:AdventureArt165Data):art is AdventureArt165Data{
 return !!art&&typeof art.src==="string"&&(art346(art.src)||(taleArt275(art.src)||postArt276(art.src))||tikhovodieArt273(art.src)||relicArt257(art.src)||buffyArt245(art.src)||art.roadScene===true&&art.src.startsWith("/assets/")&&roadBackdrops.has(art.src.slice(8))||/^\/assets\/marineris234w\/(?:beach|child|couple|crab|fair|goat|guard|hares|hat|heir|holiday|keeper|mare|mill|portrait|protect|puppy|rain|rooster|seal|shadows|stable|stitch|token|trip)\.webp$/.test(art.src)||/^\/assets\/storyaudit234w-private\/(?:L227_02_01|L227_09_01|L227_12_02|L227_13_03)\.webp$/.test(art.src)||/^\/assets\/road235236\/(?:0[1-9]|1[0-5]|stump|devil|house|hag)\.webp$/.test(art.src)||/^\/assets\/art243-scenes-private\/(?:devils_02_buran_door_r2|devils_05_yerofey_contract_r2|devils_07_kuzma_inspection_r2|devils_09_broken_seal_r2|devils_11_speaking_shard_r2|devils_13_felix_treasure_r2|devils_16_puppy_boot_r2)\.webp$/.test(art.src)||/^\/assets\/art239-private\/(?:devils_01_osip_two_fires|devils_03_third_mitten|devils_04_dunyasha_mitka|devils_06_kuzma_dog_tag|devils_08_avdotya_ambush|devils_10_avdotya_oles_spoons|devils_12_oles_testimony|devils_14_devil_guest|devils_15_wooden_horse|cuckoo_02|cuckoo_04|roof_02|roof_03|milk_02|milk_03|l227_04_01)\.webp$/.test(art.src)||/^\/assets\/road233\/[a-z]+_\d{2}\.webp$/.test(art.src)||/^\/assets\/(069-adventures\/069_\d{2}_\d{2}|070-adventures\/070_0[3-8]_0[123]|195-adventures\/195_(09|10|11|12|13)_(0[12]|END))_[a-z0-9_]+\.webp$/i.test(art.src));
}
function permittedEffects(art:AdventureArt165Data):Effect[]{
 return [...new Set((Array.isArray(art.effects)?art.effects:[]).filter((effect):effect is keyof typeof aliases=>typeof effect==="string"&&Object.hasOwn(aliases,effect)).map(effect=>aliases[effect]))].slice(0,3);
}

function Layers({effects}:{effects:Effect[]}){
 return <span className="art165-layers" aria-hidden="true">{effects.map(effect=><i key={effect} data-art165-effect={effect}/>)}</span>;
}

// One brief glint travelling upwards along the painted stream. The SVG
// has the same 16:9 coordinates as the illustration, never over the text.
function RisingLiquid234({kind}:{kind:"roof"|"milk"}){
 const roof=kind==="roof";
 const path=roof?"M373 244 C372 230 369 219 375 203 S373 171 364 154 L355 127":
  "M481 322 C482 307 477 292 480 274 S480 247 479 229 L480 217";
 return <svg className="road234-liquid" viewBox="0 0 672 378" aria-hidden="true" focusable="false">
   <path d={path} pathLength="100" fill="none" stroke={roof?"#def5ff":"#fff4dc"} strokeWidth={roof?1.6:2.3} strokeLinecap="round"/>
 </svg>;
}

/** A single cached WebP with separate compositor-only overlays; no prefetch or JS ticker. */
export function AdventureArt165({art,fallback,secondary,title,compact=false,deferred=false}:{art:AdventureArt165Data;fallback?:string;secondary?:string;title:string;compact?:boolean;deferred?:boolean}){
 const opener=useRef<HTMLButtonElement>(null),dialog=useRef<HTMLDialogElement>(null);
 const foreground=useForeground136(),light=useLightCombat138();
 const [failed,fail]=useState<string[]>([]),[loaded,setLoaded]=useState<string>();
 const [expanded,setExpanded]=useState(false);
 const road233=roadScene165(art);
 const primary=contentAsset147(art.src);
 const buffy=buffyArt245(art.src);
 const relic=relicArt257(art.src);
 const newer=!art.src.startsWith("/assets/069-adventures/");
 const panorama=buffy&&/b2r-[23]\.webp$/.test(art.src);
 const court=buffy&&(buffyArt246(art.src)||/b2r-[01]\.webp$/.test(art.src));
 const tale=(taleArt275(art.src)||postArt276(art.src));
 const city=tikhovodieArt273(art.src);
 const cityNpc=city&&art.src.includes("/npc/");
 const width=tale?619:cityNpc?600:city?800:relic?639:buffyArt247(art.src)?756:panorama?1008:court?758:buffy?760:newer?1344:1440;
 const height=tale?619:cityNpc?800:city?1001:relic?800:buffyArt247(art.src)?504:panorama?501:court?502:buffy?504:newer?756:810;
 const src=[primary,fallback,secondary].find((path):path is string=>!!path&&!failed.includes(path));
 const display=!!src;
 const ready=display&&loaded===src;
 const portrait=road233&&!!src&&/\/backgrounds\/[^/]+\.webp$/.test(src);
 // During a new image download, use a current-scene fallback (not the prior
 // painting). Identical scene art stays mounted and is not downloaded again.
 const placeholder=road233&&!ready?[fallback,secondary].find(p=>p&&p!==src&&!failed.includes(p)):undefined;
 const animate=ready&&src===primary&&foreground&&!light;
 const effects=animate?permittedEffects(art):[];
 const liquid=art.effects?.includes("rise234")?(art.src.endsWith("/roof_01.webp")?"roof":art.src.endsWith("/milk_01.webp")?"milk":null):null;
 const [liquidStarted,setLiquidStarted]=useState(false);
 useLayoutEffect(()=>{if(liquid&&animate&&!compact&&!deferred)setLiquidStarted(true)},[liquid,animate,compact,deferred]);
 useLayoutEffect(()=>{if(ready&&foreground&&!compact&&!deferred)markTravel137("background")},[ready,foreground,compact,deferred]);
 const mode=!foreground?"paused":light?"light":"full";
 const caption="Иллюстрация: "+title;
 function error(){if(src)fail(previous=>previous.includes(src)?previous:[...previous,src])}
 function imageLoaded(node:HTMLImageElement){
  if(!city||!node.decode){setLoaded(src);return;}
  // In the short mobile viewport onLoad may precede the first decoded frame.
  // Keep the current-scene fallback/loading status until actual decode, never
  // show an older scene while waiting for a new image.
  const current=()=>node.isConnected&&node.getAttribute("src")===src;
  void node.decode().then(()=>{if(current())setLoaded(src)},()=>{if(current())error()});
 }
 function close(){dialog.current?.close();setExpanded(false);opener.current?.focus({preventScroll:true})}
 useLayoutEffect(()=>{
  const node=dialog.current;if(!expanded||!node)return;
  if(!node.open)node.showModal();
  return()=>{if(node.open)node.close()};
 },[expanded]);
 return <div className="art165" data-art165-src={art.src} data-art165-motion={mode} data-art165-ready={ready||undefined}
  data-city273-art={city||undefined} data-buffy245-art={buffy||undefined} data-tale275-art={tale||undefined} data-relic-story257-art={relic||undefined} data-art165-fallback={failed.includes(primary)||undefined} data-art165-compact={compact||undefined} data-road233={road233||undefined} data-road-portrait={portrait||undefined}>
  <button type="button" className="art165-open" ref={opener} aria-label="Увеличить иллюстрацию" disabled={!display} onClick={()=>setExpanded(true)}>
   <span className="art165-frame"><span className="art165-picture" style={placeholder?{backgroundImage:`url("${placeholder}")`}:undefined}>
    {road233&&!ready&&<span className="road233-loading" role="status">{display?"Иллюстрация загружается…":"Иллюстрация недоступна"}</span>}
    {display&&<img key={src} src={src} alt={caption} width={width} height={height} loading={compact||deferred?"lazy":"eager"} decoding="async" onLoad={e=>imageLoaded(e.currentTarget)} onError={error}/>}
    {!expanded&&!compact&&effects.length>0&&<Layers effects={effects}/>}
    {liquid&&liquidStarted&&ready&&src===primary&&!compact&&!deferred&&<RisingLiquid234 kind={liquid}/>}
   </span></span>
   <span aria-hidden="true" className="art165-enlarge"><TravelIcon name="eye"/>{!compact&&<span>Рассмотреть</span>}</span>
  </button>
  {expanded&&<dialog className="art165-reader" data-buffy245-art={buffy||undefined} data-tale275-art={tale||undefined} data-relic-story257-art={relic||undefined} ref={dialog} aria-label={caption} onCancel={e=>{e.preventDefault();close()}}
    onClick={e=>{if(e.target===e.currentTarget)close()}}>
   <div className="art165-reader-inner">
    <header><h2>{title}</h2><button type="button" autoFocus aria-label="Закрыть иллюстрацию" onClick={close}><TravelIcon name="close"/></button></header>
    <div className="art165-reader-art">
     {display&&<img src={src} alt={caption} width={width} height={height} decoding="async" onError={error}/>}
     {effects.length>0&&<Layers effects={effects}/>}
    </div>
   </div>
  </dialog>}
 </div>;
}
