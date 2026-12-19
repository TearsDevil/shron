import {createPortal} from "react-dom";
import { ArtMark } from "./InventoryArt080";
import {useState} from "react";
import {Goods} from "./Artwork";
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
export function Practice({book,resources,bench,busy,craft,actionDock}:{book:CraftingBook;resources:InventoryItem[];bench:number;busy:boolean;craft:(ids:string[])=>void;actionDock?:HTMLElement|null}){
  const [id,choose]=useState("carpenter");
  const [pattern,select]=useState("");
  const activeJob=book.jobs.find(j=>j.id===id)||book.jobs[0];
  if(!activeJob)return <p>Рецептов пока нет.</p>;
  const recipes=book.catalog.filter(r=>r.job===activeJob.id);
  const key=(r:Pattern)=>r.code+":"+r.slots.join(",");
  const selected=recipes.find(r=>key(r)===pattern)||recipes[0];
  const resolve=(r:Pattern)=>{
    const left=new Map(resources.map(i=>[i.id,i.quantity]));
    return r.slots.map(code=>{
      const item=resources.find(i=>i.template_code===code && (left.get(i.id)??0)>0);
      if(item)left.set(item.id,(left.get(item.id)??0)-1);
      return item?.id??"";
    });
  };
  const status=(r:Pattern,ids:string[])=>[
    ...(activeJob.rank<r.need?["Ранг "+r.need]:[]),
    ...(bench<r.level?["Верстак "+r.level]:[]),
    ...(r.slots.some((code,i)=>code&&!ids[i])?["Не хватает сырья"]:[]),
  ];
  const ids=selected?resolve(selected):[];
  const blockers=selected?status(selected,ids):[];
  const needs=selected?[...new Set(selected.slots.filter((code):code is string=>!!code))].map(code=>({code,have:resources.filter(i=>i.template_code===code).reduce((n,i)=>n+i.quantity,0),need:selected.slots.filter(i=>i===code).length})):[];
  const make=selected&&<button type="button" className="iron-btn bench-submit" disabled={busy||blockers.length>0}
    onClick={()=>craft(ids)}>{busy?"Собираем…":"Смастерить предмет"}</button>;
  return <div className="practice bench-practice">
    <div className="guild" role="group" aria-label="Ремёсла">{book.jobs.map(j=><button key={j.id} type="button" aria-label={j.name}
      disabled={busy} aria-pressed={j.id===activeJob.id} onClick={()=>{choose(j.id);select("")}}>
      <img alt="" src={"/assets/043/"+j.id+".webp"}/></button>)}</div>
    <div className="bench-trade"><strong>{activeJob.name} · {activeJob.rank}</strong>
      {!!activeJob.target&&<small>Опыт {activeJob.xp}/{activeJob.target}</small>}</div>
    <div className="patterns inv080-recipes" role="group" aria-label="Рецепты">
      {recipes.map(r=>{
        const [reason]=status(r,resolve(r));
        return <button key={key(r)} type="button" disabled={busy} aria-pressed={selected===r} onClick={()=>select(key(r))}>
          <Goods code={r.code} name={r.name}/>
          {recipes.some(other=>other!==r&&other.code===r.code)&&<small className="recipe-base">Основа · {r.parts[0]}</small>}
          <small className="recipe-availability" data-ready={!reason}>{reason||"Можно собрать"}</small>
        </button>
      })}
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
    <details className="bench-extra"><summary>О ремесле</summary>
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
    <strong>Сейчас · {worn.name}</strong>
    <small>Прочность надетого · {worn.durability} / {worn.max_durability}</small>
    {(!worn.durability||!next.durability)&&<small>Сломанные вещи не дают бонусов</small>}
    <table><thead><tr><th>Параметр</th><th>Сейчас</th><th>Выбор</th><th>±</th></tr></thead>
      <tbody>{rows.map(([key,old,value])=>{
        const delta=fmt(value-old);
        return <tr key={key}><th>{key}</th><td>{fmt(old)}</td><td>{fmt(value)}</td>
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
    return uses.length?<details className="item-use-fold"><summary>Для чего</summary><ul>{uses.map(use=><li key={use}>{use}</li>)}</ul></details>:null;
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
    {item.category==="CONSUMABLE" && <button disabled={busy} className="iron-btn" onClick={consume}>Использовать</button>}
  </div>
}
