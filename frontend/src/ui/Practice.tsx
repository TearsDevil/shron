import {pendingWorkbenchFocus160} from "./gearPrepIntent160";
import {createPortal} from "react-dom";
import { ArtMark } from "./InventoryArt080";
import {GameButton, GameHint, GameItemTile, GameMedallion} from "./GameUi096";
import {useMemo,useState} from "react";
import {Goods,itemName} from "./Artwork";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {CraftingBook,HutSnapshot,InventoryItem} from "../types/game";
import "../styles/practice.css";

type Pattern=CraftingBook["catalog"][number];
const labels:Record<string,string>={heal:"Здоровье",energy:"Силы",armor:"Защита",craft:"Качество",
  dmg_min:"Урон от",speed_bonus:"Скорость",trap_damage:"Урон силка",block_chance_pct:"Блок, %",chill_resist_pct:"Защита от холода, %",fire_damage_pct:"Огонь, %",dmg_max:"Урон до",morok_resist_pct:"Заслон ночью, %",stamina_save_pct:"Экономия сил, %",
  trap_yield_bonus:"Силки",fishing_power:"Ловля",mining_power:"Добыча",carry_weight:"Поклажа",
  wear_reduction_pct:"Стойкость, %",antidote:"Снимает яд",fever:"Снимает жар"};
export function measures(stats:Record<string,number>={}){
  return Object.entries(stats).filter(([k])=>labels[k]).map(([k,v])=>
    ["antidote","fever"].includes(k)?labels[k]:labels[k]+" "+Math.round(v)).join(" · ");
}
export function forecast(r:Pattern,amber=false){
  const f=amber?r.enhanced:r.forecast;
  if(!f)return measures(r.stats);
  const key=f.key==="dmg_max"?"Макс. урон":labels[f.key];
  return key+" "+Math.round(f.minimum)+"–"+Math.round(f.maximum);
}
const recipeKey=(r:Pattern)=>r.code+":"+r.slots.join(",");
export function Practice({book,resources,bench,busy,craft,actionDock}:{book:CraftingBook;resources:InventoryItem[];bench:number;busy:boolean;craft:(ids:string[])=>void;actionDock?:HTMLElement|null}){
  const [focus]=useState(pendingWorkbenchFocus160);
  const preferred=focus?.action==="craft"?book.catalog.find(r=>r.code===focus.recipeCode):undefined;
  const [id,choose]=useState(preferred?.job??"carpenter");
  const [pattern,select]=useState(preferred?recipeKey(preferred):"");
  const activeJob=book.jobs.find(j=>j.id===id)||book.jobs[0];
  const recipes=useMemo(()=>book.catalog.filter(r=>r.job===activeJob?.id),[book.catalog,activeJob?.id]);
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
      const blockers=[
        ...((activeJob?.rank??0)<recipe.need?["Ранг "+recipe.need]:[]),
        ...(bench<recipe.level?["Верстак "+recipe.level]:[]),
        ...(recipe.slots.some((code,i)=>code&&!ids[i])?["Не хватает сырья"]:[]),
      ];
      return {recipe,key:recipeKey(recipe),ids,blockers,variant:(variants.get(recipe.code)??0)>1};
    });
  },[activeJob?.rank,bench,recipes,stock]);
  if(!activeJob)return <p>Рецептов пока нет.</p>;
  const card=cards.find(r=>r.key===pattern)||cards[0];
  const selected=card?.recipe;
  const blockers=card?.blockers??[];
  const needs=selected?[...new Set(selected.slots.filter((code):code is string=>!!code))].map(code=>({code,have:stock.totals.get(code)??0,need:selected.slots.filter(i=>i===code).length})):[];
  const make=card&&<GameButton type="button" className="iron-btn bench-submit" tone="primary" icon={<img src="/assets/059/anvil.png" alt="" decoding="async"/>} disabled={busy||blockers.length>0}
    onClick={()=>craft(card.ids)}>{busy?"Собираем…":"Смастерить предмет"}</GameButton>;
  return <div className="practice bench-practice">
    <div className="guild" role="group" aria-label="Ремёсла">{book.jobs.map(j=><GameMedallion key={j.id} type="button" aria-label={j.name} title={j.name}
      disabled={busy} aria-pressed={j.id===activeJob.id} onClick={()=>{choose(j.id);select("")}}>
      <img alt="" src={"/assets/043/"+j.id+".webp"} decoding="async"/></GameMedallion>)}</div>
    <div className="bench-trade"><strong>{activeJob.name} · {activeJob.rank}</strong>
      {!!activeJob.target&&<small>Опыт {activeJob.xp}/{activeJob.target}</small>}</div>
    <div className="patterns inv080-recipes" role="group" aria-label="Рецепты">
      {cards.map(({recipe:r,key,blockers:[reason],variant})=>
        <GameItemTile key={key} type="button" art={<Goods code={r.code} name={r.name}/>} disabled={busy} aria-pressed={selected===r} onClick={()=>select(key)}>
          {variant&&<small className="recipe-base">Основа · {r.parts[0]}</small>}
          <small className="recipe-availability" data-ready={!reason}>{reason||"Можно собрать"}</small>
        </GameItemTile>
      )}
    </div>
    {selected?<section className="pattern bench-plan" aria-label="Выбранный рецепт">
      <div className="inv080-craft-layout"><header className="bench-product">
        <Goods code={selected.code} name={selected.name}/>
        <small className="bench-forecast">Прогноз качества {selected.low}–{selected.high}{forecast(selected)?" · "+forecast(selected):""}</small>
      </header>
      <ul className="ingredients" aria-label="Материалы">{needs.map(({code,have,need})=>
        <li key={code} data-missing={have<need}>
          <Goods code={code}/>
          <small>{have<need?<><ArtMark asset="craft_material_missing"/>Не хватает · </>:null}{have} / {need}</small>
        </li>)}</ul></div>
      {blockers.length>0&&<p className="bench-missing">{blockers.join(" · ")}</p>}
      {actionDock?createPortal(make,actionDock):make}
    </section>:<p>Рецептов для этого ремесла пока нет.</p>}
    <details className="bench-extra"><summary><img src="/assets/041/book.webp" alt="" decoding="async"/>О ремесле</summary>
      <small>{activeJob.next}</small>
      <small>За изготовление дают опыт ремесла. Надетый молот повышает качество и изнашивается при работе.</small>
    </details>
  </div>;
}

function Compare({worn,next}:{worn:InventoryItem;next:InventoryItem}){
  const values=(i:InventoryItem)=>i.max_durability>0 && !i.durability?{}:i.genetics.stats||{};
  const a:Record<string,number>=values(worn),b:Record<string,number>=values(next);
  const rows:[string,number,number][]=[["Качество",worn.quality_score,next.quality_score]];
  if(worn.max_durability&&next.max_durability)rows.push(["Прочность",worn.durability,next.durability]);
  for(const k of new Set([...Object.keys(a),...Object.keys(b)])){
    if(labels[k])rows.push([labels[k],a[k]??0,b[k]??0]);
  }
  const fmt=(x:number)=>Number(x.toFixed(2));
  return <section className="compare-gear">
    <strong>Сейчас · {itemName(worn.template_code,worn.genetics.custom_name||worn.name)}</strong>
    <small>Прочность надетого · {worn.durability} / {worn.max_durability}</small>
    {(!worn.durability||!next.durability)&&<small>Сломанные вещи не дают бонусов</small>}
    <table aria-label="Сравнить с надетым"><thead><tr><th scope="col">Параметр</th><th scope="col">Сейчас</th><th scope="col">Выбор</th><th scope="col">±</th></tr></thead>
      <tbody>{rows.map(([key,old,value])=>{
        const delta=fmt(value-old);
        return <tr key={key}><th scope="row">{key}</th><td>{fmt(old)}</td><td>{fmt(value)}</td>
        <td data-change={Math.sign(delta)}>{delta>0?"+":""}{delta}</td></tr>
      })}</tbody>
    </table>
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
      useGameStore.setState({snapshot});
      s.showToast("Припас использован");
    }catch(e){s.showToast((e as Error).message)}
    finally{window.dispatchEvent(new Event("workshop-sync"));set(false)}
  }
  return <div className="comparison"><small>{!item.genetics.stats&&r.slot?"По рецепту · ":""}{measures(item.genetics.stats||r.stats)}</small>
    {worn && <Compare worn={worn} next={item}/>} 
    {r.slot && item.durability<item.max_durability && <small>Починка · {r.cost.join(" + ")}</small>}
    {item.category==="CONSUMABLE" && <GameButton disabled={busy} tone="primary" className="iron-btn" onClick={consume}>Использовать</GameButton>}
  </div>
}
