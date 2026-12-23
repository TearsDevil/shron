import {useEffect,useMemo,useRef,useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {GameHeading,GameMedallion,GameNotice,GameWindow} from "./GameUi096";
import {Provision125} from "./Provision125";
import {Practice} from "./Practice";
import {inventoryTheme} from "./InventoryArt080";
import {useWorkshopFavorites160} from "./Workshop160";
import {cue} from "../audio/mixer";
import {contentAsset147} from "../art/contentAssets147";
import type {FloorStationId176} from "./Herbalist176";
import type {CraftingBook} from "../types/game";
import "../styles/workbench.css";
import "../styles/workshop160.css";

const stations:Record<FloorStationId176,{name:string;text:string;art:string;native:string[];provisions:string[]}>={
 healer:{name:"Лекарский стол",text:"Здесь готовят перевязи. Прежние условия и рецепты мастерской не изменились.",art:"/assets/176-herbalist/healer.webp",native:["field_wrap"],provisions:["washed_rag_wrap","sinew_wrap","wolf_field_kit","guard_press"]},
 cauldron:{name:"Знахарский котёл",text:"Отвары и фильтры. Известные рецепты Вельты доступны лишь при выполнении их настоящих условий.",art:"/assets/176-herbalist/cauldron-hot.webp",native:["antivenom","tonic"],provisions:["charcoal_filter","bone_filter","leech_filter","wreath_poultice","marsh_light_infusion","cold_filter"]},
 shelf:{name:"Лекарская полка",text:"Обереги из имеющихся материалов; требования ремесла и чертежей сохраняются.",art:"/assets/176-herbalist/shelf.webp",native:["amber_ward_talisman"],provisions:[]}
};
export function FloorStation176({station,onClose,onWorked}:{station:FloorStationId176;onClose:()=>void;onWorked:()=>void}){
 const book=useGameStore(s=>s.craftingBook),status=useGameStore(s=>s.craftingBookStatus),reload=useGameStore(s=>s.loadCraftingBook);
 const me=useGameStore(s=>s.snapshot?.me),inventory=me?.inventory??[],wb=useGameStore(s=>s.snapshot?.rooms.find(r=>r.room_code==="cellar_1")?.stations?.workbench??1);
 const craftItem=useGameStore(s=>s.craftItem);
 const {favorites,toggle}=useWorkshopFavorites160(me?.id);
 const [busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false),[receipt,setReceipt]=useState(""),[tab,setTab]=useState<"native"|"provision">("native");
 const pending=useRef(false);
 useEffect(()=>{let active=true;setLoaded(false);setReceipt("");void reload(true).finally(()=>{if(active)setLoaded(true)});return()=>{active=false}},[station,reload]);
 const info=stations[station];
 const filtered=useMemo(()=>book?{...book,catalog:book.catalog.filter(r=>info.native.includes(r.code)),jobs:book.jobs.filter(j=>book.catalog.some(r=>r.job===j.id&&info.native.includes(r.code)))}:null,[book,info]);
 const resources=inventory.filter(i=>i.category==="RESOURCE"&&i.quantity>0&&!i.equipped_slot&&Object.keys(i.genetics??{}).every(k=>k==="custom_name"));
 const worked=()=>{cue("item-drink");onWorked();};
 async function craft(ids:string[],recipe?:CraftingBook["catalog"][number]){
  if(pending.current||busy||!recipe||!info.native.includes(recipe.code)||!ids[0])return;
  pending.current=true;setBusy(true);setReceipt("");
  try{
   const result=await craftItem({base_item_id:ids[0],binding_item_id:ids[1]||null,working_part_item_id:ids[2]||null,catalyst_item_id:null});
   if(result?.outcome==="SUCCESS"){setReceipt("В рюкзаке: "+(result.item?.name??recipe.name));worked();}
   else if(result?.outcome==="FAILED")setReceipt(result.message??"Работа не удалась.");
  }finally{pending.current=false;setBusy(false);}
 }
 const hasNative=!!filtered?.catalog.length,hasProvision=!!book?.workshop125?.recipes.some(r=>info.provisions.includes(r.id));
 return <GameWindow label={info.name} className="workbench-modal treasures074 inv080" data-inventory-art={inventoryTheme} data-floor-station176={station} canClose={!busy} onClose={onClose}>{close=><>
  <GameMedallion aria-label="Закрыть" className="wax-close" disabled={busy} onClick={close}>✕</GameMedallion>
  <div className="inv081-bench-scroll"><GameHeading title={info.name} eyebrow="Знахарский чулан" art={<img src={contentAsset147(info.art)} alt="" decoding="async"/>}/><p className="bench-tutorial">{info.text}</p>
  {loaded&&book?<>
   {hasNative&&hasProvision&&<div className="floor176-station-tabs"><GameMedallion aria-label="Основные рецепты" aria-pressed={tab==="native"} disabled={busy} onClick={()=>setTab("native")}>Основные</GameMedallion><GameMedallion aria-label="Особые рецепты" aria-pressed={tab==="provision"} disabled={busy} onClick={()=>setTab("provision")}>Особые</GameMedallion></div>}
   {hasNative&&filtered&&(tab==="native"||!hasProvision)?<Practice book={filtered} items={inventory} resources={resources} bench={wb} busy={busy||status!=="ready"} craft={(ids,recipe)=>void craft(ids,recipe)} favorites={favorites} toggleFavorite={toggle} focusJob={filtered.jobs[0]?.id} respectKnownRecipes/>:
   hasProvision?<Provision125 book={book} expanded disabled={busy||status!=="ready"} lock={setBusy} recipeIds={info.provisions} favorites={favorites} toggleFavorite={toggle} onResult={worked}/>:
   <GameNotice tone="quiet">Доступных рецептов пока нет. Проверь условия ремесла и знания персонажа.</GameNotice>}
  </>:<GameNotice tone="quiet">{status==="error"?"Не удалось открыть книгу рецептов. Закрой и попробуй снова.":"Открываем книгу рецептов…"}</GameNotice>}
  {receipt&&<div role="status"><GameNotice tone="quiet">{receipt}</GameNotice></div>}
  </div></>}</GameWindow>;
}
