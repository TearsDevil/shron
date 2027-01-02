import {TraitCard169} from "./Trait169";
import {createPortal} from "react-dom";
import {RecipeCards220,RecipeDetailBack220,RecipeMaterialRows220,revealRecipe220} from "./RecipeCards220";
import {fmtStat220,plainStatLabel220,materialRows220,requirements220} from "../workshop160/presentation220";
import {Art220} from "./Art220";
import {GameButton, GameHint, GameMedallion} from "./GameUi096";
import {useEffect,useMemo,useState} from "react";
import {Goods,itemName} from "./Artwork";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {CraftingBook,HutSnapshot,InventoryItem} from "../types/game";
import "../styles/practice.css";
import {MaterialSource160,RecipeTracking160} from "./RecipeTracking160";
import {FavoriteButton160,RecipeComparison160,workshopCategory160,type WorkshopCategory160} from "./Workshop160";

type Pattern=CraftingBook["catalog"][number];
const labels:Record<string,string>={heal:"Здоровье",energy:"Силы",armor:"Защита",craft:"Качество",
  dmg_min:"Урон от",speed_bonus:"Скорость",trap_damage:"Урон силка",block_chance_pct:"Блок, %",chill_resist_pct:"Защита от холода, %",fire_damage_pct:"Огонь, %",dmg_max:"Урон до",morok_resist_pct:"Заслон ночью, %",stamina_save_pct:"Экономия сил, %",
  trap_yield_bonus:"Силки",fishing_power:"Ловля",mining_power:"Добыча",carry_weight:"Поклажа",
  wear_reduction_pct:"Стойкость, %",antidote:"Снимает яд",fever:"Снимает жар"};
export function measures(stats:Record<string,number>={}){
  return Object.entries(stats).filter(([k])=>labels[k]).map(([k,v])=>
    ["antidote","fever"].includes(k)?labels[k]:plainStatLabel220(k,labels[k])+" "+fmtStat220(k,v)).join(" · ");
}
export function forecast(r:Pattern,amber=false){
  const f=amber?r.enhanced:r.forecast;
  if(!f)return measures(r.stats);
  const key=f.key==="dmg_max"?"Макс. урон":labels[f.key];
  return plainStatLabel220(f.key,key)+" "+fmtStat220(f.key,f.minimum)+"–"+fmtStat220(f.key,f.maximum);
}
const recipeKey=(r:Pattern)=>r.code+":"+r.slots.join(",");
export function Practice({book,resources,bench,busy,craft,actionDock,items=resources,category="all",favorites=new Set<string>(),toggleFavorite=()=>{},favoriteOnly=false,focusJob,focusRecipe,focusMaterial,respectKnownRecipes=false,previewLimit,openCatalog,onChooseRecipe,onBackRecipe,showJobFilter=true}:{
 book:CraftingBook;resources:InventoryItem[];bench:number;busy:boolean;craft:(ids:string[],recipe?:Pattern)=>void;actionDock?:HTMLElement|null;
 items?:InventoryItem[];category?:WorkshopCategory160;favorites?:ReadonlySet<string>;toggleFavorite?:(key:string)=>void;
 favoriteOnly?:boolean;focusJob?:string;focusRecipe?:string;focusMaterial?:string;respectKnownRecipes?:boolean;previewLimit?:number;openCatalog?:()=>void;onChooseRecipe?:(id:string)=>void;onBackRecipe?:()=>void;showJobFilter?:boolean;
}){
 const initial=book.catalog.find(r=>r.code===focusRecipe||recipeKey(r)===focusRecipe);
 const [id,choose]=useState(initial?.job??focusJob??"");
 const [pattern,select]=useState(initial?recipeKey(initial):"");
 useEffect(()=>{
  if(focusRecipe){
   const match=book.catalog.find(r=>r.code===focusRecipe||recipeKey(r)===focusRecipe);
   if(match){choose(match.job);select(recipeKey(match));return;}
  }
  if(focusJob){choose(focusJob);select("");}
 },[focusJob,focusRecipe]); // An actual hotspot / warning selects once; do not reset on inventory refresh.
 const activeJob=book.jobs.find(j=>j.id===id);
 const recipes=useMemo(()=>book.catalog.filter(r=>(favoriteOnly?favorites.has("native:"+recipeKey(r)):!activeJob||r.job===activeJob.id)
   &&(category==="all"||workshopCategory160(r.code,r.slot)===category)),[book.catalog,activeJob?.id,category,favoriteOnly,favorites]);
 const stock=useMemo(()=>{
  const byCode=new Map<string,InventoryItem[]>(), totals=new Map<string,number>();
  for(const item of resources){
   const stack=byCode.get(item.template_code)??[];
   stack.push(item);
   byCode.set(item.template_code,stack);
   totals.set(item.template_code,(totals.get(item.template_code)??0)+item.quantity);
  }
  return {byCode,totals};
 },[resources]);
 const cards=useMemo(()=>{
  const variants=new Map<string,number>();
  for(const recipe of recipes)variants.set(recipe.code,(variants.get(recipe.code)??0)+1);
  return recipes.map(recipe=>{
   const used=new Map<string,number>();
   const ids=recipe.slots.map(code=>{
    if(!code)return "";
    const item=stock.byCode.get(code)?.find(i=>i.quantity>(used.get(i.id)??0));
    if(item)used.set(item.id,(used.get(item.id)??0)+1);
    return item?.id??"";
   });
   const job=book.jobs.find(j=>j.id===recipe.job);
   const blockers=[
    ...((job?.rank??0)<recipe.need&&!(respectKnownRecipes&&book.unlocked_recipes.some(x=>x.recipe_code===recipe.code))?[`${job?.name??"Ремесло"}: ранг ${job?.rank??0}, нужен ${recipe.need}`]:[]),
    ...(bench<recipe.level?[requirements220(bench,recipe.level,"Верстак")]:[]),
    ...(recipe.slots.some((code,i)=>code&&!ids[i])?["Не хватает сырья"]:[]),
   ];
   return {recipe,key:recipeKey(recipe),ids,blockers,needs:materialRows220(recipe.slots,stock.totals),variant:(variants.get(recipe.code)??0)>1};
  }).sort((a,b)=>a.blockers.length-b.blockers.length);
 },[bench,recipes,stock,book.jobs,book.unlocked_recipes,respectKnownRecipes]);
 // On the physical catalogue show one of each distinct result before
 // alternatives; variants stay selectable with their original exact slot key.
 const catalogRows=useMemo(()=>{
  if(!onChooseRecipe)return cards;
  const first:typeof cards=[],alternatives:typeof cards=[],seen=new Set<string>();
  for(const row of cards){
   if(seen.has(row.recipe.code))alternatives.push(row);else{seen.add(row.recipe.code);first.push(row);}
  }
  return [...first,...alternatives];
 },[cards,onChooseRecipe]);
 const card=cards.find(r=>r.key===pattern);
 const selected=card?.recipe;
 const selectedJob=book.jobs.find(j=>j.id===selected?.job)??activeJob;
 const blockers=card?.blockers??[];
 const needs=card?.needs??[];
 const hammer=items.find(i=>i.template_code==="smith_hammer"&&i.equipped_slot==="BELT"&&i.durability>0);
 const bonus=hammer?(hammer.durability*3<hammer.max_durability?Math.floor(Math.round(hammer.genetics.stats?.craft??0)/2):Math.round(hammer.genetics.stats?.craft??0)):0;
 const missingNeeds=needs.filter(m=>m.have<m.quantity);
 const quoteReason=missingNeeds.length===1?"Не хватает: "+itemName(missingNeeds[0].code,missingNeeds[0].name)+" ×"+(missingNeeds[0].quantity-missingNeeds[0].have):missingNeeds.length>1?"Не хватает сырья ("+missingNeeds.length+")":blockers[0];
 const make=card&&<GameButton type="button" className="iron-btn bench-submit art220-craft-button" aria-label="Смастерить предмет" tone="primary" icon={<Art220 name="craft" fallback={<img src="/assets/059/anvil.png" alt="" decoding="async"/>}/>} disabled={busy||blockers.length>0}
   onClick={()=>craft(card.ids,card.recipe)}>{busy?"Собираем…":<span>{onChooseRecipe?<><span className="wb-r1-wide">Изготовить</span><span className="wb-r1-compact">Создать</span></>:"Смастерить · "+card.recipe.name}</span>}</GameButton>;
 return <div className="practice bench-practice">
  {showJobFilter&&!previewLimit&&!favoriteOnly&&!focusJob&&!selected&&<details className="workshop161-recipe-filter"><summary>Ремесло · {activeJob?.name??"Все"}</summary><div className="guild" role="group" aria-label="Ремёсла"><GameButton disabled={busy} aria-pressed={!activeJob} onClick={e=>{choose("");const panel=e.currentTarget.closest("details");if(panel)panel.open=false;}}>Все</GameButton>{book.jobs.map(j=><GameMedallion key={j.id} type="button" aria-label={j.name} title={j.name}
    disabled={busy} aria-pressed={j.id===activeJob?.id} onClick={e=>{choose(j.id);select("");const panel=e.currentTarget.closest("details");if(panel)panel.open=false;}}>
    <img alt="" src={"/assets/043/"+j.id+".webp"} decoding="async"/></GameMedallion>)}</div></details>}
  {!favoriteOnly&&activeJob&&(!onChooseRecipe||!selected)&&<div className="bench-trade"><strong>{activeJob.name} · ранг {activeJob.rank}</strong>
    {!!activeJob.target&&<small>Опыт {activeJob.xp}/{activeJob.target}</small>}</div>}
  {!selected&&!(onBackRecipe&&focusRecipe)&&<RecipeCards220 compact={!!onChooseRecipe} label={activeJob?.name?"Рецепты · "+activeJob.name:"Рецепты"} cards={(previewLimit?catalogRows.slice(0,previewLimit):catalogRows).map(({recipe:r,key,blockers,needs,variant})=>({id:key,name:r.name,art:r.code,ready:!blockers.length,reason:blockers.join(" · "),materials:needs,variantLabel:variant?"Основа · "+r.parts[0]:undefined}))}
    busy={busy} onChoose={key=>{select(key);if(onChooseRecipe)onChooseRecipe(key);else revealRecipe220();}} empty={favoriteOnly?"Здесь будут избранные обычные рецепты.":"Нет рецептов для этого ремесла и категории."}/>}
  {!selected&&previewLimit!==undefined&&cards.length>previewLimit&&<GameButton className="workbench702-catalog-all" disabled={busy} onClick={openCatalog}>Все рецепты · {cards.length}</GameButton>}
  {!selected&&onBackRecipe&&focusRecipe&&<p role="status">Этот чертёж больше не доступен. Вернись к рецептам.</p>}
  {selected&&<section className="pattern bench-plan workshop160-recipe-detail recipe220-detail" aria-label="Выбранный рецепт">
    {!onBackRecipe&&<RecipeDetailBack220 back={()=>{select("");revealRecipe220();}} busy={busy}/>}
    <header className="bench-product">
      <Goods code={selected.code} name={selected.name} cudgelAppearance267={selected.code==="knotted_cudgel"?"base":undefined}/>
      <small className="bench-forecast">Прогноз качества {selected.low}–{selected.high}</small>
      <small>Редкость — после изготовления.</small>
    </header>
    <RecipeMaterialRows220 rows={needs} renderSource={row=><MaterialSource160 code={row.code} initiallyOpen={focusMaterial===row.code}/>}/>
    <div className="workshop160-requirements">

      <div className="recipe220-requirement"><strong>{requirements220(bench,selected.level,"Верстак")}</strong><strong>{selectedJob?.name??"Ремесло"}: ранг {selectedJob?.rank??0}, нужен {selected.need}</strong></div>
      {hammer&&<small>Молот мастера +{bonus} к качеству</small>}
      {!selected.slot&&<small>Базовые свойства по чертежу: {measures(selected.stats)}{selected.forecast?" · Возможное итоговое значение: "+forecast(selected):""}</small>}
    </div>
    {blockers.length>0&&<p className="bench-missing">{blockers.join(" · ")}</p>}
    {actionDock?createPortal(<div className="wb-r1-confirm">{quoteReason&&<small role="status" className="wb-r1-dock-reason">{quoteReason}</small>}{make}</div>,actionDock):make}
      <div className="workshop160-recipe-tools"><FavoriteButton160 id={"native:"+recipeKey(selected)} favorites={favorites} toggle={toggleFavorite} busy={busy}/>
      <RecipeTracking160 recipeId={"native:"+recipeKey(selected)} name={selected.name} needs={needs.map(({code,quantity})=>({code,quantity}))}/>
    </div>
    {selected.slot&&<details className="bench-extra workbench702-compare"><summary>Свойства и сравнение</summary>
    <RecipeComparison160 slot={selected.slot} stats={selected.stats} items={items} range={selected.forecast} preview={selected.preview161} product={{name:selected.name,art:selected.code}} wornStats={book.worn_stats161}/>
    </details>}
  </section>}
  {!favoriteOnly&&activeJob&&<details className="bench-extra"><summary><img src="/assets/041/book.webp" alt="" decoding="async"/>О ремесле</summary>
   <small>{activeJob.next}</small><small>За изготовление дают опыт ремесла. Надетый молот повышает качество и изнашивается при работе.</small>
  </details>}
 </div>;
}

function Compare({worn,next}:{worn:InventoryItem;next:InventoryItem}){
  const values=(i:InventoryItem)=>i.max_durability>0 && !i.durability?{}:i.genetics.stats||{};
  const a:Record<string,number>=values(worn),b:Record<string,number>=values(next);
  const rows:[string,string,number,number][]=[["quality","Качество",worn.quality_score,next.quality_score]];
  if(worn.max_durability&&next.max_durability)rows.push(["durability","Прочность",worn.durability,next.durability]);
  for(const k of new Set([...Object.keys(a),...Object.keys(b)])){
    if(labels[k])rows.push([k,plainStatLabel220(k,labels[k]),a[k]??0,b[k]??0]);
  }
  const fmt=(x:number)=>Number(x.toFixed(2));
  return <section className="compare-gear">
    <strong>Сейчас · {itemName(worn.template_code,worn.genetics.custom_name||worn.name)}</strong>
    <small>Прочность надетого · {worn.durability} / {worn.max_durability}</small>
    {(!worn.durability||!next.durability)&&<small>Сломанные вещи не дают бонусов</small>}
    <table aria-label="Сравнить с надетым"><thead><tr><th scope="col">Параметр</th><th scope="col">Сейчас</th><th scope="col">Выбор</th><th scope="col">±</th></tr></thead>
      <tbody>{rows.map(([key,label,old,value])=>{
        const delta=fmt(value-old);
        return <tr key={key}><th scope="row">{label}</th><td>{fmtStat220(key,old)}</td><td>{fmtStat220(key,value)}</td>
        <td data-change={Math.sign(delta)}>{fmtStat220(key,delta,true)}</td></tr>
      })}</tbody>
    </table>
    <TraitCard169 item={worn} heading="Сейчас · характер вещи" compact/>
    <TraitCard169 item={next} heading="Выбор · характер вещи" compact/>
  </section>
}

export function ItemInfo({item,items}:{item:InventoryItem;items:InventoryItem[]}){
  const book=useGameStore(s=>s.craftingBook);
  const [busy,set]=useState(false);
  const r=book?.catalog.find(r=>r.code===item.template_code);
  if(!r){
    const uses=Array.from(new Set(book?.catalog.filter(p=>p.slots.includes(item.template_code)).map(p=>p.name)));
    return uses.length?<GameHint label="Для каких рецептов подходит"><strong>Рецепты с этим материалом</strong><ul>{uses.map(use=><li key={use}>{use}</li>)}</ul></GameHint>:null;
  }
  const worn=items.find(i=>i.equipped_slot && i.equipped_slot===r.slot && i.id!==item.id);
  async function consume(){
    const s=useGameStore.getState();
    set(true);
    try{
      const {snapshot}=await request<{snapshot:HutSnapshot}>("/crafting/use",s.token!,{item_id:item.id});
      useGameStore.getState().publishSnapshot223(snapshot);
      s.showToast("Припас использован");
    }catch(e){s.showToast((e as Error).message)}
    finally{window.dispatchEvent(new Event("workshop-sync"));set(false)}
  }
  return <div className="comparison"><small>{!item.genetics.stats&&r.slot?"По рецепту · ":""}{measures(item.genetics.stats||r.stats)}</small>
    {worn && <Compare worn={worn} next={item}/>} 
    {item.category==="CONSUMABLE" && <GameButton disabled={busy} tone="primary" className="iron-btn" onClick={consume}>Использовать</GameButton>}
  </div>
}
