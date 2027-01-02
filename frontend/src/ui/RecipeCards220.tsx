import {useRef,type ReactNode} from "react";
import {Goods,itemName} from "./Artwork";
import {HuntTrophyMark} from "./HuntTrophy088";
import {GameButton,GameItemTile} from "./GameUi096";
import {missingText220,needText220,type RecipeMaterial220} from "../workshop160/presentation220";
import "../styles/workshop220.css";

export type RecipeCard220={id:string;name:string;art:string;variant?:string;rarity?:string;ready:boolean;reason?:string|null;variantLabel?:string;materials:readonly RecipeMaterial220[]};
export function RecipeCards220({cards,busy,onChoose,label="Рецепты",empty="Подходящих рецептов нет.",compact=false}:{cards:readonly RecipeCard220[];busy:boolean;onChoose:(id:string)=>void;label?:string;empty?:string;compact?:boolean}){
 const host=useRef<HTMLElement>(null);
 return <section ref={host} className="workshop220-catalog" aria-label={label} data-recipe-catalog220>
  <h3>{label} <small>{cards.length}</small></h3>
  {cards.length?<div className="patterns inv080-recipes recipe220-grid" role="group" aria-label={label}>{cards.map(row=><GameItemTile key={row.id} className="recipe220-card"
    data-recipe220={row.id} data-ready={row.ready} art={<Goods code={row.art} variant={row.variant} name={row.name} rarity={row.rarity} cudgelAppearance267={row.art==="knotted_cudgel"&&!row.variant?"base":undefined} defer/>}
    rarity={row.rarity} disabled={busy} onClick={()=>onChoose(row.id)}>
    {row.variantLabel&&<small className="recipe-base">{row.variantLabel}</small>}
    {row.materials.length>0&&(compact?<span className="recipe220-compact-materials">{[...row.materials].sort((a,b)=>Number(b.have<b.quantity)-Number(a.have<a.quantity)).slice(0,3).map(m=><span key={m.code} data-missing={m.have<m.quantity} title={itemName(m.code,m.name)+": "+needText220(m)}>
      <Goods code={m.code} name={m.name} defer/><small aria-label={needText220(m)}>{m.have}/{m.quantity}<b aria-hidden="true">{m.have<m.quantity?" ×":" ✓"}</b></small>
    </span>)}{row.materials.length>3&&<small>+{row.materials.length-3} мат.</small>}</span>:<span className="recipe220-materials">{row.materials.map(m=><span key={m.code} data-missing={m.have<m.quantity}>
      <span>{itemName(m.code,m.name)}</span><small>{needText220(m)}</small>{m.have<m.quantity&&<small className="recipe220-shortage">{missingText220(m)}</small>}
    </span>)}</span>)}
    <small className="recipe-availability" data-ready={row.ready}>{row.ready?"Можно изготовить":row.reason??"Пока недоступно"}</small>
   </GameItemTile>)}</div>:<p>{empty}</p>}
 </section>;
}
export function RecipeDetailBack220({back,busy}:{back:()=>void;busy:boolean}){return <GameButton className="recipe220-back" type="button" disabled={busy} onClick={back}>‹ К рецептам</GameButton>}
export function RecipeMaterialRows220({rows,renderSource,label="Материалы"}:{rows:readonly RecipeMaterial220[];renderSource?:(row:RecipeMaterial220)=>ReactNode;label?:string}){
 if(!rows.length)return null;
 return <><h4 className="recipe220-material-title">{label}</h4><ul className="ingredients recipe220-ingredients" aria-label={label}>{rows.map(row=><li key={row.code} data-missing={row.have<row.quantity}>
  {row.code.startsWith("hunt_trophy_")?<HuntTrophyMark code={row.code} name={itemName(row.code,row.name)}/>:<Goods code={row.code} name={row.name}/>}<span className="recipe220-quantity"><small>{needText220(row)} <b aria-hidden="true">{row.have<row.quantity?"×":"✓"}</b></small>{row.have<row.quantity&&<strong>{missingText220(row)}</strong>}</span>
  {row.have<row.quantity&&renderSource?.(row)}
 </li>)}</ul></>;
}
/** Scrolls only the active sheet, after its previous content was replaced. */
export function revealRecipe220(){requestAnimationFrame(()=>document.querySelector<HTMLElement>('.workbench-modal .recipe220-detail,.workbench-modal [data-recipe-catalog220]')?.scrollIntoView({block:'start'}));}
