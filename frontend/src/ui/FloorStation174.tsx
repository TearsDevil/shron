import {useEffect,useMemo,useRef,useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {GameHeading,GameMedallion,GameMeter,GameNotice,GameWindow} from "./GameUi096";
import {Provision125} from "./Provision125";
import {Practice} from "./Practice";
import {Maintain} from "./Maintain";
import {Goods} from "./Artwork";
import {inventoryTheme} from "./InventoryArt080";
import {useWorkshopFavorites160} from "./Workshop160";
import {cue} from "../audio/mixer";
import type {FloorStationId174} from "./Smeltery174";
import type {CraftingBook} from "../types/game";
import "../styles/workbench.css";
import "../styles/workshop160.css";

const anvilCodes=["smith_hammer","spiked_club","iron_pick_axe","polearm_pike","iron_cleaver"];
const grindCodes=new Set([...anvilCodes,"bark_buckler","ember_brand"]);
const forgeIds=["floor174_smelt_iron","floor174_forge_spike"];
const stations={
 forge174:{name:"Горн",text:"Топливо и болотная руда идут на выплавку. Металлические части куются из заготовок.",art:"/assets/174-smeltery/forge-hot.webp"},
 anvil174:{name:"Наковальня",text:"Привычные кузнечные рецепты. Прежние условия и чертежи действуют и здесь.",art:"/assets/059/anvil.png"},
 grind174:{name:"Точильный круг",text:"Обслуживание металлического вооружения по той же цене, что и на обычном верстаке.",art:"/assets/174-smeltery/grindstone.webp"}
} as const;
export function FloorStation174({station,onClose,onWorked}:{station:FloorStationId174;onClose:()=>void;onWorked:()=>void}){
 const book=useGameStore(s=>s.craftingBook),status=useGameStore(s=>s.craftingBookStatus),reload=useGameStore(s=>s.loadCraftingBook);
 const me=useGameStore(s=>s.snapshot?.me),inventory=me?.inventory??[],wb=useGameStore(s=>s.snapshot?.rooms.find(r=>r.room_code==="cellar_1")?.stations?.workbench??1);
 const craftItem=useGameStore(s=>s.craftItem);
 const {favorites,toggle}=useWorkshopFavorites160(me?.id);
 const [busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false),[receipt,setReceipt]=useState(""),[picked,setPicked]=useState("");
 const pending=useRef(false);
 useEffect(()=>{let active=true;setLoaded(false);setReceipt("");void reload(true).finally(()=>{if(active)setLoaded(true)});return()=>{active=false}},[station,reload]);
 const filtered=useMemo(()=>book?{...book,catalog:book.catalog.filter(r=>anvilCodes.includes(r.code)),jobs:book.jobs.filter(j=>book.catalog.some(r=>r.job===j.id&&anvilCodes.includes(r.code)))}:null,[book]);
 const resources=inventory.filter(i=>i.category==="RESOURCE"&&i.quantity>0&&!i.equipped_slot);
 const ordinaryResources=resources.filter(i=>Object.keys(i.genetics??{}).every(k=>k==="custom_name"));
 const repairable=inventory.filter(i=>i.max_durability>0&&i.durability<i.max_durability&&i.repair_cost&&grindCodes.has(i.template_code));
 const repair=repairable.find(x=>x.id===picked)??repairable[0];
 const info=stations[station];
 const worked=()=>{cue("item-repair");onWorked();};
 async function craft(ids:string[],recipe?:CraftingBook["catalog"][number]){
  if(pending.current||busy||!recipe||!anvilCodes.includes(recipe.code)||!ids[0])return;
  pending.current=true;setBusy(true);setReceipt("");
  try{
   const result=await craftItem({base_item_id:ids[0],binding_item_id:ids[1]||null,working_part_item_id:ids[2]||null,catalyst_item_id:null});
   if(result?.outcome==="SUCCESS"){setReceipt("В рюкзаке: "+(result.item?.name??recipe.name));worked();}
   else if(result?.outcome==="FAILED")setReceipt(result.message??"Работа не удалась.");
  }finally{pending.current=false;setBusy(false);}
 }
 return <GameWindow label={info.name} className="workbench-modal treasures074 inv080" data-inventory-art={inventoryTheme}
   data-floor-station174={station} canClose={!busy} onClose={onClose}>{close=><>
  <GameMedallion aria-label="Закрыть" className="wax-close" disabled={busy} onClick={close}>✕</GameMedallion>
  <div className="inv081-bench-scroll"><GameHeading title={info.name} eyebrow="Старая плавильня" art={<img src={info.art} alt="" decoding="async"/>}/><p className="bench-tutorial">{info.text}</p>
  {loaded&&book?station==="forge174"?
   ((book.workshop125?.recipes??[]).some(r=>forgeIds.includes(r.id))?<Provision125 book={book} expanded disabled={busy||status!=="ready"} lock={setBusy} recipeIds={forgeIds}
    favorites={favorites} toggleFavorite={toggle} onResult={worked}/>:<GameNotice tone="quiet">Горн ещё не готов к работе. Осмотри его и проверь розжиг.</GameNotice>):
   station==="anvil174"&&filtered?<Practice book={filtered} items={inventory} resources={ordinaryResources} bench={wb} busy={busy||status!=="ready"} craft={(ids,recipe)=>void craft(ids,recipe)}
    favorites={favorites} toggleFavorite={toggle} focusJob={filtered.jobs[0]?.id} respectKnownRecipes/>:
   <section className="inv080-repair"><div className="inv080-repair-pick" aria-label="Повреждённые металлические предметы">{repairable.map(i=><button type="button" disabled={busy} className="pack-tile" aria-label={i.name} key={i.id} aria-pressed={repair?.id===i.id} onClick={()=>setPicked(i.id)}><Goods code={i.template_code} name={i.name} variant={i.equipment160?.id??i.genetics.equipment160} rarity={i.display_rarity??i.rarity}/></button>)}</div>
   {repair?<div className="inv080-repair-body"><Goods code={repair.template_code} name={repair.name} variant={repair.equipment160?.id??repair.genetics.equipment160} rarity={repair.display_rarity??repair.rarity}/><GameMeter label="Прочность" value={repair.durability} max={repair.max_durability}/><p>{repair.durability} → {repair.max_durability}</p>
     <ul className="ingredients">{Object.entries(repair.repair_cost??{}).map(([code,n])=><li key={code}><Goods code={code}/><small>{resources.filter(i=>i.template_code===code&&!i.equipped_slot).reduce((a,i)=>a+i.quantity,0)}/{n}</small></li>)}</ul>
     <Maintain item_id={repair.id} disabled={busy||status!=="ready"} onBusy={setBusy} showCost onSuccess={()=>{setReceipt("Прочность восстановлена.");worked();}}/>
     </div>:<GameNotice tone="quiet">Нет повреждённого металлического снаряжения.</GameNotice>}</section>
   :<GameNotice tone="quiet">{status==="error"?"Не удалось открыть книгу рецептов. Закрой и попробуй снова.":"Открываем книгу рецептов…"}</GameNotice>}
  {receipt&&<div role="status"><GameNotice tone="quiet">{receipt}</GameNotice></div>}
  </div></>}</GameWindow>
}
