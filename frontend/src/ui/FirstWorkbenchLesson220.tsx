import {useState} from "react";
import {Goods} from "./Artwork";
import {GameMedallion,GameWindow} from "./GameUi096";
import {Action681,Frame681,Plate681} from "./gameKit681/GameKit681";
import type {InventoryItem} from "../types/game";
import {needText220,type RecipeMaterial220} from "../workshop160/presentation220";
import "../styles/workshop220.css";
import "../styles/workbenchLesson702r1.css";

/** The actual canonical starter recipe (dry_branch + bast). The personal
 * prologue's existing grant is separate from the inventory crafting endpoint. */
export type CraftProjection224={recipe:string;name:string;materials:{code:string;name:string;have:number;need:number}[];ready:boolean;craftedItem?:InventoryItem;baseStats?:Record<string,number>;baseDurability?:number};
const starter220:readonly RecipeMaterial220[]=[{code:"dry_branch",quantity:1,have:1},{code:"bast",quantity:1,have:1}];
export function FirstWorkbenchLesson220({mode,busy,initialDetails=false,materials=starter220,onCraft,onExit,recipe}:{
 mode:"prologue"|"legacy"|"repeat";busy:boolean;initialDetails?:boolean;materials?:readonly RecipeMaterial220[];onCraft:()=>void;onExit:()=>void;recipe?:CraftProjection224;
}){
 const [selected,select]=useState(initialDetails);
 const blocked=mode==="legacy"&&(recipe?.ready===false||materials.some(m=>m.have<m.quantity));
 const instruction=mode==="prologue"?"Материалы уже на верстаке. Дубина останется после первой ночи.":mode==="legacy"?"Материалы спишутся при изготовлении.":"Это справка. Откроется настоящий рецепт с текущими требованиями.";
 return <section className="recipe220-lesson recipe702-lesson" data-first-bench-lesson220={mode} aria-label="Первый верстак">
  <Frame681 tone="wood" as="header" className="recipe702-lesson-heading"><h3>{selected?"Материалы":"Первый рецепт"}</h3><Plate681>{selected?"2/2":"1/2"}</Plate681></Frame681>
  {!selected?<>
    <p className="recipe702-hint">Выбери дубину, чтобы увидеть материалы.</p>
    <button type="button" data-lesson220-select className="recipe220-lesson-card recipe702-lesson-select" disabled={busy} onClick={()=>select(true)}>
      <Goods code="knotted_cudgel" name={recipe?.name??"Суковатая дубина"}/><span>Открыть рецепт <b aria-hidden="true">›</b></span>
    </button>
    <div className="recipe220-lesson-nav"><Action681 disabled={busy} onClick={()=>select(true)}>Пропустить объяснение</Action681>{mode==="repeat"&&<Action681 disabled={busy} onClick={onExit}>Закрыть помощь</Action681>}</div>
  </>:<>
    <div className="recipe220-lesson-product recipe702-product"><Goods code="knotted_cudgel" name={recipe?.name??"Суковатая дубина"}/><p>{instruction}</p></div>
    {recipe&&(typeof recipe.baseStats?.dmg_min==="number"||typeof recipe.baseDurability==="number")&&<p className="recipe224-base" aria-label="Базовые свойства">
      {typeof recipe.baseStats?.dmg_min==="number"&&typeof recipe.baseStats?.dmg_max==="number"&&<>Урон основы: {recipe.baseStats.dmg_min}–{recipe.baseStats.dmg_max}. </>}
      {typeof recipe.baseDurability==="number"&&<>Прочность основы: {recipe.baseDurability}. </>}
      Итог зависит от изготовления.
    </p>}
    <ul className="recipe220-lesson-materials" aria-label="Материалы для дубины">{materials.map(row=><li key={row.code} data-missing={row.have<row.quantity}><Goods code={row.code} name={row.name}/><small>{needText220(row)}</small></li>)}</ul>
    {blocked&&<p role="status" className="recipe702-missing">Не хватает материалов для изготовления.</p>}
    <div className="recipe220-lesson-nav"><Action681 tone="primary" disabled={busy||blocked} data-lesson220-craft onClick={onCraft}>{mode==="repeat"?"К настоящему рецепту":"Смастерить суковатую дубину"}</Action681>
      <div className="recipe702-minor-actions"><Action681 disabled={busy} onClick={()=>select(false)}>‹ К выбору рецепта</Action681>{mode==="repeat"&&<Action681 disabled={busy} onClick={onExit}>Закрыть помощь</Action681>}</div></div>
  </>}
 </section>;
}
export function FirstWorkbenchWindow220({busy,initialDetails,onCraft,onClose,craft}:{busy:boolean;initialDetails:boolean;onCraft:()=>void;onClose:()=>void;craft?:CraftProjection224}){
 return <GameWindow label="Первый верстак" className="recipe220-prologue-window" canClose={!busy} onClose={onClose}>{close=><>
  <GameMedallion type="button" className="wax-close" aria-label="Закрыть" disabled={busy} onClick={close}>✕</GameMedallion>
  <h2>Первый верстак</h2><FirstWorkbenchLesson220 mode={craft?"legacy":"prologue"} busy={busy} initialDetails={initialDetails}
    recipe={craft} materials={craft?.materials.map(row=>({code:row.code,quantity:row.need,have:row.have,name:row.name}))} onCraft={onCraft} onExit={onClose}/>
  {craft&&!craft.ready&&<p role="status">Сначала собери недостающие материалы на опушке. Их можно добыть снова.</p>}
 </>}</GameWindow>
}
