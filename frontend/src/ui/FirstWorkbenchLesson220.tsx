import {useState} from "react";
import {Goods} from "./Artwork";
import {GameButton,GameItemTile,GameMedallion,GameWindow} from "./GameUi096";
import type {InventoryItem} from "../types/game";
import {needText220,type RecipeMaterial220} from "../workshop160/presentation220";
import "../styles/workshop220.css";

/** The actual canonical starter recipe (dry_branch + bast). The personal
 * prologue's existing grant is separate from the inventory crafting endpoint. */
export type CraftProjection224={recipe:string;name:string;materials:{code:string;name:string;have:number;need:number}[];ready:boolean;craftedItem?:InventoryItem;baseStats?:Record<string,number>;baseDurability?:number};
const starter220:readonly RecipeMaterial220[]=[{code:"dry_branch",quantity:1,have:1},{code:"bast",quantity:1,have:1}];
export function FirstWorkbenchLesson220({mode,busy,initialDetails=false,materials=starter220,onCraft,onExit,recipe}:{
 mode:"prologue"|"legacy"|"repeat";busy:boolean;initialDetails?:boolean;materials?:readonly RecipeMaterial220[];onCraft:()=>void;onExit:()=>void;recipe?:CraftProjection224;
}){
 const [selected,select]=useState(initialDetails);
 const real=mode==="legacy"||mode==="repeat";
 const blocked=mode==="legacy"&&(recipe?.ready===false||materials.some(m=>m.have<m.quantity));
 return <section className="recipe220-lesson" data-first-bench-lesson220={mode} aria-label="Первый верстак">
  {!selected?<><h3>Выбери рецепт</h3><p>На верстаке сначала выбирают, что изготовить. Начнём с самого простого оружия.</p>
    <GameItemTile art={<Goods code="knotted_cudgel"/>} data-lesson220-select className="recipe220-lesson-card" disabled={busy} onClick={()=>select(true)}><small>{recipe?.name??"Сук и лыко"}</small></GameItemTile>
    <div className="recipe220-lesson-nav"><GameButton disabled={busy} onClick={()=>select(true)}>Пропустить объяснение</GameButton>{mode==="repeat"&&<GameButton disabled={busy} onClick={onExit}>Закрыть помощь</GameButton>}</div>
  </>:<><div className="recipe220-lesson-product"><Goods code="knotted_cudgel"/><p>Сухой сук — основа. Лыко плотно связывает рукоять.</p></div>
    {recipe&&<p className="recipe224-base" aria-label="Базовые свойства">
      {typeof recipe.baseStats?.dmg_min==="number"&&typeof recipe.baseStats?.dmg_max==="number"&&<>Урон основы: {recipe.baseStats.dmg_min}–{recipe.baseStats.dmg_max}. </>}
      {typeof recipe.baseDurability==="number"&&<>Прочность основы: {recipe.baseDurability}. </>}
      Свойства готовой вещи зависят от настоящего изготовления.
    </p>}
    <ul className="recipe220-lesson-materials" aria-label="Материалы для дубины">{materials.map(row=><li key={row.code} data-missing={row.have<row.quantity}><Goods code={row.code}/><small>{needText220(row)} {real?"":"на учебном верстаке"}</small></li>)}</ul>
    {mode==="prologue"&&<p>Для первого упражнения материалы уже приготовлены. Твою сумку не опустошат. Дубина останется у тебя после обучения.</p>}
    {mode==="legacy"&&<p>Материалы для этого рецепта будут взяты из твоей сумки только после подтверждения.</p>}
    {mode==="repeat"&&<p>Это повтор урока. Ни один материал и ни одна награда не используются. По переходу откроется настоящий чертёж с актуальными требованиями.</p>}
    <div className="recipe220-lesson-nav"><GameButton tone="primary" disabled={busy||blocked} data-lesson220-craft onClick={onCraft}>{mode==="repeat"?"К настоящему рецепту":"Смастерить суковатую дубину"}</GameButton>
      <GameButton disabled={busy} onClick={()=>select(false)}>‹ К выбору рецепта</GameButton>{mode==="repeat"&&<GameButton disabled={busy} onClick={onExit}>Закрыть помощь</GameButton>}</div>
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
