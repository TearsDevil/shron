import {useRef,useState} from "react";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {CraftingBook,HutSnapshot,InventoryItem} from "../types/game";
import {Goods} from "./Artwork";
import {GameButton,GameConfirm,GameNotice,GameRarity} from "./GameUi096";
import {HuntTrophyMark} from "./HuntTrophy088";

type Material={code:string;name:string;quantity:number;have:number;source?:string};
type Row={id:string;name:string;rarity:string;art_code:string;history:string;source:string;lock?:string|null;ready:boolean;
 stats:Record<string,number>;durability:number;quality:{min:number;max:number};cost:Material[];
 profession?:{name:string;rank:number;required:number;tool_bonus:number}|null;workbench_level?:number|null;
 upgrade_item_id?:string;upgrade_item_name?:string;estimated_hunt_wins?:number|null};
type Catalog={recipes:Row[];loot:Row[];upgrades:Row[];locked_count:number};
const label:Record<string,string>={dmg_min:"Урон от",dmg_max:"Урон до",armor:"Защита",stamina_save_pct:"Экономия сил, %",wear_reduction_pct:"Снижение износа, %",block_chance_pct:"Защита щитом, %",morok_resist_pct:"Сопротивление мороку, %",chill_resist_pct:"Сопротивление холоду, %"};
export function EquipmentCatalog160({book,disabled,lock}:{book:CraftingBook;disabled:boolean;lock:(v:boolean)=>void}){
 const catalog=(book as CraftingBook&{equipment160?:Catalog}).equipment160;
 const [picked,select]=useState(""),[confirm,setConfirm]=useState(false),[receipt,setReceipt]=useState<InventoryItem>();
 const pending=useRef(false);
 const key=(r:Row)=>r.id+":"+ (r.upgrade_item_id??"");
 const rows=[...(catalog?.recipes??[]),...(catalog?.upgrades??[]),...(catalog?.loot??[])].sort((a,b)=>Number(b.ready)-Number(a.ready));
 const selected=rows.find(r=>key(r)===picked)??rows[0];
 if(!selected)return null;
 const trophies=selected.cost.filter(m=>m.code.startsWith("hunt_trophy_"));
 async function forge(){
  const store=useGameStore.getState();
  if(pending.current||disabled||!selected.ready||!store.token)return;
  pending.current=true;lock(true);setConfirm(false);setReceipt(undefined);
  try{
   const response=await request<{snapshot:HutSnapshot;result:{items:InventoryItem[]}}>("/crafting/gear160",store.token,
    {recipe_id:selected.id,version:book.inventory_version,upgrade_item_id:selected.upgrade_item_id??null});
   useGameStore.setState({snapshot:response.snapshot});
   setReceipt(response.result.items[0]);select(key(selected));
  }catch(e){store.showToast((e as Error).message)}
  finally{try{await store.loadCraftingBook(true)}finally{pending.current=false;lock(false)}}
 }
 return <details className="bench-extra provisions125 equipment160-catalog">
  <summary><img src="/assets/059/anvil.png" alt="" decoding="async"/>Особые изделия</summary>
  <div className="bench-tutorial">
   <label>Изделие <select aria-label="Особое изделие" value={key(selected)} onChange={e=>{select(e.target.value);setConfirm(false);setReceipt(undefined)}} disabled={disabled}>
    {rows.map(r=><option key={key(r)} value={key(r)}>{r.upgrade_item_id?"Улучшить "+r.upgrade_item_name+" → ":""}{r.name}{r.ready?" · готово":r.lock?" · недоступно":""}</option>)}
   </select></label>
   <div><Goods code={selected.art_code} name={selected.name} rarity={selected.rarity}/><strong>{selected.name}</strong> <GameRarity code={selected.rarity}/></div>
   <p>{selected.history}</p>
   <p>{Object.entries(selected.stats).filter(([k])=>label[k]).map(([k,v])=>label[k]+" "+v).join(" · ")} · Прочность {selected.durability}</p>
   <p>Качество {selected.quality.min}–{selected.quality.max}{selected.profession?" · "+selected.profession.name+" "+selected.profession.rank+"/"+selected.profession.required:""}{selected.workbench_level?" · верстак "+selected.workbench_level:""}</p>
   <ul className="ingredients" aria-label="Материалы для особого изделия">{selected.cost.map(m=><li key={m.code} data-missing={m.have<m.quantity}>
    {m.code.startsWith("hunt_trophy_")?<HuntTrophyMark code={m.code} name={m.name}/>:<Goods code={m.code} name={m.name}/>}
    <small>{m.have} / {m.quantity}</small>{m.have<m.quantity&&m.source&&<small>{m.source}</small>}
   </li>)}</ul>
   {selected.lock?<p>{selected.lock} · {selected.source}</p>:null}
   {!!selected.estimated_hunt_wins&&<p>Среднее по модели: {selected.estimated_hunt_wins} побед на охоте.</p>}
   <GameButton tone="primary" className="iron-btn" disabled={disabled||!selected.ready} onClick={()=>trophies.length?setConfirm(true):void forge()}>{selected.upgrade_item_id?"Улучшить":"Смастерить особое изделие"}</GameButton>
   {confirm&&<GameConfirm title="Использовать трофеи?" description={trophies.map(m=>m.name+" ×"+m.quantity).join(", ")} ok="Изготовить" busy={disabled} onCancel={()=>setConfirm(false)} onConfirm={()=>void forge()}/>}
   {receipt&&<GameNotice tone="quiet"><Goods code={receipt.template_code} name={receipt.name} rarity={receipt.display_rarity??receipt.rarity}/>В рюкзаке: {receipt.name}<GameButton onClick={()=>useGameStore.getState().setActiveModal("BAG")}>Открыть рюкзак</GameButton></GameNotice>}
  </div>
 </details>;
}
