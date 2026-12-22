import {useEffect,useState} from "react";
import {useGameStore} from "../store/useGameStore";
import {GameHeading,GameMedallion,GameNotice,GameWindow} from "./GameUi096";
import {Provision125} from "./Provision125";
import {inventoryTheme} from "./InventoryArt080";
import "../styles/workbench.css";
import "../styles/workshop160.css";

const stations={
 table172:{name:"Разделочный стол",text:"Здесь кроят перевязи и пускают охотничьи трофеи в дело.",art:"/assets/041/bench.webp",recipes:["sinew_wrap","wolf_field_kit","hunter_smoke"]},
 vat172:{name:"Кожевенный стол",text:"Зола и терпение превращают шкуру в ремни. Запах, увы, останется.",art:"/assets/059/tanner.png",recipes:["floor172_tan_pelt","washed_rag_wrap"]},
 drying172:{name:"Сушильная полка",text:"Дичь и рыбу можно сохранить для дороги. Сухари по-прежнему каменные.",art:"/assets/042/shelf.webp",recipes:["hearth_game","fish_on_chips","raven_drying"]},
} as const;
export type FloorStationId172=keyof typeof stations;
export function FloorStation172({station,onClose}:{station:FloorStationId172;onClose:()=>void}){
 const book=useGameStore(s=>s.craftingBook),status=useGameStore(s=>s.craftingBookStatus),reload=useGameStore(s=>s.loadCraftingBook);
 const [busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false);
 useEffect(()=>{let alive=true;setLoaded(false);void reload(true).finally(()=>{if(alive)setLoaded(true)});return()=>{alive=false}},[station,reload]);
 const info=stations[station];
 return <GameWindow label={info.name} className="workbench-modal treasures074 inv080" data-inventory-art={inventoryTheme} data-floor-station172={station} canClose={!busy} onClose={onClose}>{close=><>
 <GameMedallion aria-label="Закрыть" className="wax-close" disabled={busy} onClick={close}>✕</GameMedallion>
 <div className="inv081-bench-scroll"><GameHeading title={info.name} eyebrow="Мясницкий погреб" art={<img src={info.art} alt="" decoding="async"/>}/><p className="bench-tutorial">{info.text}</p>
 {loaded&&book?<Provision125 key={station} book={book} expanded disabled={busy||status!=="ready"} lock={setBusy} recipeIds={info.recipes}/>:<GameNotice tone="quiet">{status==="error"?"Не удалось открыть книгу припасов. Закрой и попробуй снова.":"Открываем книгу припасов…"}</GameNotice>}
 </div></>}</GameWindow>
}
