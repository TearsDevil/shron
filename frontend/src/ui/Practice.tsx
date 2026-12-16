import {useState} from "react";
import {Goods} from "./Artwork";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {CraftingBook,HutSnapshot,InventoryItem} from "../types/game";
import "../styles/practice.css";

type Pattern=CraftingBook["catalog"][number];
const labels:Record<string,string>={heal:"Здоровье",energy:"Силы",armor:"Защита",craft:"Качество",
  dmg_max:"Урон до",morok_resist_pct:"Заслон ночью, %",stamina_save_pct:"Экономия сил, %",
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
export function Practice({book,resources,bench,pick}:{book:CraftingBook;resources:InventoryItem[];bench:number;pick:(ids:string[])=>void}){
  const [id,choose]=useState("carpenter");
  const [pattern,select]=useState("");
  const recipes=book.catalog.filter(r=>r.job===id);
  const selected=recipes.find(r=>r.code+":"+r.slots.join(",")===pattern)||recipes[0];
  const job=book.jobs.find(j=>j.id===id)!;
  const herbs=["herbalist","seer","fisher"].includes(id);
  const guide=herbs?(id==="seer"?"seer":"herbalist"):"smith";
  function find(r:Pattern){
    const left=new Map(resources.map(i=>[i.id,i.quantity]));
    return r.slots.map(k=>{
      const i=resources.find(i=>i.template_code===k && left.get(i.id)!>0);
      if(i)left.set(i.id,left.get(i.id)!-1);
      return i?.id||"";
    });
  }
  return <div className="practice">
    <div className="guild">{book.jobs.map(j=><button key={j.id} type="button" aria-label={j.name}
      aria-pressed={j.id===id} onClick={()=>{choose(j.id);select("")}}>
      <img alt="" src={"/assets/043/"+j.id+".webp"}/></button>)}</div>
    <div className="mentor" style={{backgroundImage:"linear-gradient(90deg,#130f0ae6,#130f0a88),url(/assets/043/"+(herbs?"herbs":"forge")+".webp)"}}>
      <img src={"/assets/043/master_"+guide+".webp"} alt=""/>
      <div><strong>{job.name} · {job.rank}</strong> {job.target && <small>{job.xp}/{job.target}</small>}
      <small>{job.next}</small></div>
      {["smith","tanner"].includes(id)&&<img className="craft-station" alt="" src={"/assets/059/"+(id==="smith"?"forge":"tanner")+".png"}/>}
      {id==="carpenter"&&<img style={{width:34,height:34,marginLeft:"auto"}} alt="" src="/assets/043/adze.webp"/>}
    </div>
    <details><summary>Как стать мастером</summary>
      <small>Изделие даёт 4 опыта. Если найдёшь добычу, получишь 2 опыта за каждое ремесло надетых вещей, кроме молота. За действие в пути вещи теряют прочность. Сломанные не помогают.</small>
      <small>Молот на поясе повышает качество и изнашивается при работе. Ниже трети прочности бонус уменьшается вдвое.</small>
    </details>
    <div className="patterns">
      {recipes.map(r=>{
        const key=r.code+":"+r.slots.join(",");
        const available=find(r).every((item,i)=>!r.slots[i]||item);
        return <button key={key} type="button" aria-pressed={selected===r} onClick={()=>select(key)}>
          <Goods code={r.code} name={r.name}/>
          {recipes.some(other=>other!==r && other.code===r.code) && <small>Основа · {r.parts[0]}</small>}
          <small>{r.need>job.rank?"Ранг "+r.need:r.level>bench?"Верстак "+r.level:available?"Всё есть":"Нужны материалы"}</small>
        </button>
      })}
    </div>
    {selected && [selected].map(r=>{
      const ids=find(r);
      const lock=job.rank<r.need?job.name+" "+r.need:bench<r.level?"Верстак "+r.level:"";
      return <details className="pattern" key={r.code+r.slots.join(",")} open><summary><Goods code={r.code} name={r.name}/> {lock}</summary>
        <div className="ingredients">{r.slots.map((code,n)=>code&&<span key={n} data-missing={!ids[n]}>
          <Goods code={code} name={r.parts[r.slots.slice(0,n).filter(Boolean).length]}/>{ids[n]?" ✓":" · нет"}
        </span>)}</div>
        {r.slots.includes("rawhide_strap") && <small>Сыромятный ремень · опушка</small>}
        {r.slots.some(k=>k==="iron_strip"||k==="forged_spike") && <small>За металлом · на погост</small>}
        {r.slots.includes("marsh_bone") && <small>Кость Болотника · Древнее капище</small>}
        {r.code==="dried_catch" && <small>За рыбой · в Гнилую топь с удочкой</small>}
        {r.code==="trail_ration" && <small>За дичью · на опушку с силком</small>}
        <small>Качество {r.low}–{r.high} · {forecast(r)}</small>
        <button className="iron-btn" disabled={!!lock||r.slots.some((code,n)=>code&&!ids[n])}
          onClick={()=>pick(ids)}>Разложить материалы</button></details>
    })}
  </div>
}

export function ItemInfo({item,items}:{item:InventoryItem;items:InventoryItem[]}){
  const book=useGameStore(s=>s.craftingBook);
  const [busy,set]=useState(false);
  const r=book?.catalog.find(r=>r.code===item.template_code);
  if(!r){
    const uses=Array.from(new Set(book?.catalog.filter(p=>p.slots.includes(item.template_code)).map(p=>p.name)));
    return uses.length?<details><summary>Для чего</summary>{uses.join(" · ")}</details>:null;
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
  return <div className="comparison"><small>{measures(item.genetics.stats||r.stats)}</small>
    {worn && <small>Надето · {worn.name} · {measures(worn.genetics.stats||book?.catalog.find(p=>p.code===worn.template_code)?.stats)}</small>}
    {r.slot && item.durability<item.max_durability && <small>Починка · {r.cost.join(" + ")}</small>}
    {item.category==="CONSUMABLE" && <button disabled={busy} className="iron-btn" onClick={consume}>Использовать</button>}
  </div>
}
