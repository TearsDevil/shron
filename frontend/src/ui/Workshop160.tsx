import {RecipeCards220,RecipeDetailBack220,RecipeMaterialRows220,revealRecipe220} from "./RecipeCards220";
import {fmtStat220,plainStatLabel220,requirements220} from "../workshop160/presentation220";
import {Art220} from "./Art220";
import {TraitCard169,RareReveal169} from "./Trait169";
import {createPortal} from "react-dom";
import {useEffect,useMemo,useRef,useState} from "react";
import {request} from "../api/client";
import {contentAsset147} from "../art/contentAssets147";
import {stationArt041} from "./art041";
import "../styles/workshopScene702r1.css";
import {useGameStore} from "../store/useGameStore";
import type {CraftingBook,HutSnapshot,InventoryItem,Trait169} from "../types/game";
import {Goods,itemName} from "./Artwork";
import {GameButton,GameConfirm,GameItemTile,GameNotice,GameRarity} from "./GameUi096";
import {MaterialSource160,RecipeTracking160} from "./RecipeTracking160";
import {finishTracked160} from "../workshop160/tracking";
import {displayRarity} from "./rarity160";


export type WorkshopMode160="craft"|"upgrade"|"repair"|"salvage"|"favorite";
export type WorkshopCategory160="all"|"weapon"|"armor"|"tool"|"ward"|"supply"|"other";
export type WorkshopArea160="native"|"gear"|"supplies";
export type WorkshopFocus160={mode:WorkshopMode160;area?:WorkshopArea160;category?:WorkshopCategory160;job?:string;recipe?:string;repairId?:string;material?:string};
export type EquipmentRecipe160={
 id:string;name:string;rarity:string;art_code:string;category:string;slot?:string|null;trait169?:Trait169;
 stats:Record<string,number>;durability:number;history?:string;source?:string;unique?:boolean;region?:string;
 workbench_level:number|null;profession?:{id:string;name:string;rank:number;required:number;tool_bonus:number};
 quality?:{min:number;max:number};cost:{code:string;name:string;quantity:number;have:number;source?:string}[];
 repair_cost?:{code:string;name:string;quantity:number;have:number;source?:string}[];
 upgrade_item_id?:string;upgrade_item_name?:string;reforge250a?:boolean;upgrade_base_stats250a?:Record<string,number>;upgrade_base_durability250a?:number;
 lock?:string|null;ready:boolean;estimated_hunt_wins?:number|null;
};
export function equipmentBook160(book?:CraftingBook|null){
 return (book as (CraftingBook & {equipment160?:{recipes:EquipmentRecipe160[];loot:EquipmentRecipe160[];upgrades?:EquipmentRecipe160[]}})|null|undefined)?.equipment160;
}
type EquipmentMeta={trait169?:Trait169;id:string;unique?:boolean;protected?:boolean;history?:string;source?:string;rarity?:string;art_code?:string;repair_cost?:Record<string,number>};
export function gearMetadata160(item:InventoryItem){return (item as InventoryItem & {equipment160?:EquipmentMeta}).equipment160;}
export function rarity160(item:InventoryItem){
 return displayRarity(item)??item.rarity;
}
export function artCode160(item:InventoryItem){
 return (item as InventoryItem & {art_code?:string}).art_code??gearMetadata160(item)?.art_code??item.template_code;
}
const oldTools=new Set(["bone_fishing_rod","hearth_torch","forest_snare","iron_pick_axe","smith_hammer"]);
export function workshopCategory160(code:string,slot?:string|null,category?:string):WorkshopCategory160{
 if(slot==="NECK")return "ward";
 if(category==="TOOL"||oldTools.has(code))return "tool";
 if(category==="WEAPON"||slot==="MAIN_HAND")return "weapon";
 if(category==="ARMOR"||slot)return "armor";
 return category&&category!=="CONSUMABLE"?"other":"supply";
}
const categories:readonly [WorkshopCategory160,string][]=[
 ["all","Все"],["weapon","Оружие"],["armor","Броня и щиты"],["tool","Инструменты"],
 ["ward","Обереги"],["supply","Расходники"],["other","Прочее"],
];
export function WorkshopCategories160({category,choose,busy}:{category:WorkshopCategory160;choose:(category:WorkshopCategory160)=>void;busy:boolean}){
 return <details className="workshop161-recipe-filter"><summary>Категория · {categories.find(([id])=>id===category)?.[1]}</summary>
  <div className="workshop160-categories" role="group" aria-label="Категории рецептов">
  {categories.map(([id,label])=><GameButton key={id} disabled={busy} type="button" aria-pressed={id===category} onClick={e=>{choose(id);const panel=e.currentTarget.closest("details");if(panel)panel.open=false;}}>{label}</GameButton>)}
 </div></details>;
}

const favoritesKey=(hero:string)=>"shron:workshop-favorites160:"+hero;
function readFavorites(hero:string):string[]{
 if(!hero)return [];
 try{const parsed=JSON.parse(localStorage.getItem(favoritesKey(hero))??"[]");
 return Array.isArray(parsed)?parsed.filter(id=>typeof id==="string"&&id.length<180).slice(0,100):[];}catch{return [];}
}
export function useWorkshopFavorites160(hero?:string){
 const [saved,setSaved]=useState<{hero:string;ids:string[]}>(()=>({hero:hero??"",ids:readFavorites(hero??"")}));
 const current=saved.hero===(hero??"")?saved.ids:readFavorites(hero??"");
 const set=useMemo(()=>new Set(current),[current]);
 function toggle(id:string){
  const next=set.has(id)?current.filter(x=>x!==id):[...current,id].slice(-100);
  setSaved({hero:hero??"",ids:next});
  try{if(hero)localStorage.setItem(favoritesKey(hero),JSON.stringify(next));}catch{/* privacy mode */}
 }
 return {favorites:set,toggle};
}
export function FavoriteButton160({id,favorites,toggle,busy=false}:{id:string;favorites:ReadonlySet<string>;toggle:(id:string)=>void;busy?:boolean}){
 const active=favorites.has(id);
 return <GameButton className="workshop160-favorite-button" type="button" disabled={busy} aria-pressed={active} onClick={()=>toggle(id)}>
   <Art220 name="favorite" size={22} fallback={<img src="/assets/041/book.webp" alt="" decoding="async"/>}/>{active?"В избранном":"В избранное"}
 </GameButton>;
}

const stations:readonly {id:string;name:string;label:string;focus:WorkshopFocus160;icon:string;fallback:string}[]=[
 {id:"anvil",icon:"/assets/shron220-private/ui/craft.webp",fallback:"/assets/043/smith_hammer.webp",name:"Наковальня",label:"Ковка",focus:{mode:"craft",area:"native",job:"smith"}},
 {id:"grindstone",icon:"/assets/shron220-private/ui/repair.webp",fallback:"/assets/041/iron_strip.webp",name:"Точильный камень",label:"Починка",focus:{mode:"repair"}},
 {id:"tools",icon:"/assets/041/tools.webp",fallback:"/assets/043/adze.webp",name:"Инструменты",label:"Разбор",focus:{mode:"salvage"}},
 {id:"leather",icon:"/assets/shron220-private/ui/tailor.webp",fallback:"/assets/041/rawhide_strap.webp",name:"Кожевенное место",label:"Кожа",focus:{mode:"craft",area:"native",job:"tanner"}},
 {id:"materials",icon:"/assets/shron220-private/ui/cook.webp",fallback:"/assets/043/herbs.webp",name:"Ящик материалов",label:"Припасы",focus:{mode:"craft",area:"supplies"}},
 {id:"book",icon:"/assets/shron220-private/ui/recipe.webp",fallback:"/assets/041/book.webp",name:"Стол чертежей",label:"Рецепты",focus:{mode:"craft",area:"native"}},
];

// This is the actual contemporary room art and same physical bench fixture as
// LivingWorldStage / StorageRoom648. The close-up is a composition, not the
// old 160-room illustration or a claim that every crafting section occupies
// a physical point in this room. The separate shelf exposes existing modes.
export function WorkshopScene160({choose,busy,variant="full"}:{choose:(focus:WorkshopFocus160)=>void;busy:boolean;variant?:"full"|"hero"}){
 const roomLocation=useGameStore(s=>s.snapshot?.me.room_location);
 const storage=roomLocation==="storage_648";
 const room=storage?"/assets/workshop097/workshop_clean.webp":"/assets/shron217-private/backgrounds/01_cellar.webp";
 const bench=storage?"/assets/workshop097/workbench.webp":"/assets/shron217-private/stations/workbench.webp";
 const [active,setActive]=useState<string|null>(null);
 return <figure className="workshop160-scene workshop702-scene" data-workshop702-scene={variant} data-workshop702-room={storage?"storage_648":"cellar_1"} aria-label="Мастерская выжившего">
  <div className="workshop702-tableau" aria-label="Верстак вблизи">
   <img key={room} className="workshop160-room" src={contentAsset147(room)} alt="" decoding="async" onError={e=>{if(!e.currentTarget.dataset.fallback){e.currentTarget.dataset.fallback="1";e.currentTarget.src=storage?"/assets/workshop097/workshop_clean.webp":"/assets/056/vault.jpg"}else e.currentTarget.hidden=true}}/>
   <span className="workshop702-contact" aria-hidden="true"/>
   <img key={bench} className="workshop702-table" data-workshop702-table src={contentAsset147(bench)} alt="Действующий верстак" decoding="async"
      onError={e=>{if(!e.currentTarget.dataset.fallback){e.currentTarget.dataset.fallback="1";e.currentTarget.src="/assets/056/workbench.png";}else e.currentTarget.hidden=true}}/>
  </div>
  {variant==="full"&&<div className="workshop160-stations" role="group" aria-label="Рабочие места">
    {stations.map(station=><button type="button" key={station.id} className="workshop160-hotspot" disabled={busy} aria-label={station.name+": "+station.label}
      data-station={station.id} data-selected={active===station.id||undefined} onClick={()=>{setActive(station.id);choose(station.focus)}}>
       <img className="workshop702-station-art" src={contentAsset147(stationArt041(station.id)??station.icon)} alt="" decoding="async"
         onError={e=>{const img=e.currentTarget;const stage=Number(img.dataset.fallback??0);if(stage===0&&stationArt041(station.id)){img.dataset.fallback="1";img.src=contentAsset147(station.icon)}else if(stage<2){img.dataset.fallback="2";img.src=contentAsset147(station.fallback)}else img.hidden=true}}/>
       <span>{station.label}</span>
     </button>)}
   </div>}
 </figure>;
}

const labels:Record<string,string>={dmg_min:"Урон от",dmg_max:"Урон до",armor:"Защита",block_chance_pct:"Блок, %",
  chill_resist_pct:"Защита от холода, %",morok_resist_pct:"Заслон ночью, %",wear_reduction_pct:"Стойкость, %",
  stamina_save_pct:"Экономия сил, %",craft:"Качество ремесла",speed_bonus:"Скорость",fire_damage_pct:"Огонь, %",
  fishing_power:"Рыбалка",mining_power:"Добыча",carry_weight:"Поклажа",trap_yield_bonus:"Силки",trap_damage:"Урон силка",
  heal:"Здоровье",energy:"Силы",antidote:"Снимает яд",fever:"Снимает жар"};
export function measures160(stats:Record<string,number>={}){return Object.entries(stats).filter(([k])=>labels[k]).map(([k,v])=>["antidote","fever"].includes(k)?labels[k]:plainStatLabel220(k,labels[k])+" "+fmtStat220(k,v)).join(" · ");}
const fmt=(x:number)=>Number(x.toFixed(2)).toLocaleString("ru-RU");
type Bounds161={minimum:number;maximum:number};
type Preview161=NonNullable<CraftingBook["catalog"][number]["preview161"]>;
const signFmt=(v:number)=>(v>0?"+":"")+fmt(v);
const boundsText=(b:Bounds161,signed=false)=>{const format=signed?signFmt:fmt;return b.minimum===b.maximum?format(b.minimum):format(b.minimum)+"…"+format(b.maximum);};
// Allow a range to break only between whole numbers on compact phone widths.
function RangeCell161({value,signed=false,statKey}:{value:Bounds161;signed?:boolean;statKey:string}){
 const format=(v:number)=>fmtStat220(statKey,v,signed);
 return value.minimum===value.maximum?format(value.minimum):<><span className="workshop161-num">{format(value.minimum)}…</span><wbr/><span className="workshop161-num">{format(value.maximum)}</span></>;
}
export function RecipeComparison160({stats,slot,items,range,preview,product,upgradeId,wornStats,productLabel="По рецепту"}:{stats:Record<string,number>;slot?:string|null;items:InventoryItem[];
 range?:{key:string;minimum:number;maximum:number}|null;preview?:Preview161;
 product?:{name:string;art:string;variant?:string;rarity?:string;durability?:number;special?:string;trait169?:Trait169};upgradeId?:string;wornStats?:CraftingBook["worn_stats161"];productLabel?:string}){
 if(!slot)return null;
 const worn=items.find(i=>i.equipped_slot===slot);
 const upgrading=upgradeId?items.find(i=>i.id===upgradeId):undefined;
 const broken=!!worn&&worn.max_durability>0&&worn.durability<=0;
 const rawCurrent=broken?{}:worn?(wornStats?.[worn.id]??worn.genetics.stats??{}):{};
 const current=Object.fromEntries(Object.entries(rawCurrent).filter(([,v])=>typeof v==="number"&&Number.isFinite(v)));
 const values=preview?.stats??Object.fromEntries(Object.entries(stats).map(([k,v])=>[k,range?.key===k?range:{minimum:v,maximum:v}]));
 const keys=[...new Set([...Object.keys(values),...Object.keys(current)])].filter(k=>labels[k]);
 const oldPerks=!broken?worn?.genetics.perks?.map(p=>p.name):undefined;
 const special=keys.filter(k=>!["dmg_min","dmg_max","armor","stamina_save_pct"].includes(k));
 return <section className="workshop160-comparison" aria-label="Сравнить с надетым" data-comparison161>
  <h4><Art220 name="compare" size={22}/> Сравнение с надетым</h4>
  <p className="workshop230-comparison-context">{preview?"Сейчас: действующие свойства. Прогноз: возможные значения после изготовления.":product?.rarity?"Сравниваем известные свойства двух вещей.":"Показаны только свойства, которые уже известны по чертежу."}</p>
  <div className="workshop161-compare-items">
   <div><small>Сейчас</small>{worn?<><Goods code={artCode160(worn)} variant={worn.equipment160?.id??worn.genetics.equipment160} name={worn.name} rarity={rarity160(worn)}/><GameRarity code={rarity160(worn)}/><small>{broken?"Сломано · бонусов нет":"Прочность "+worn.durability+"/"+worn.max_durability}</small></>:<strong>Пустой слот</strong>}</div>
   <div><small>{productLabel}</small>{product&&<Goods code={product.art} variant={product.variant} name={product.name} rarity={product.rarity}/>}
   {product?.rarity?<GameRarity code={product.rarity}/>:preview?.rarities.length?<div className="workshop161-rarity-range">{preview.rarities.map(code=><GameRarity key={code} code={code}/>)}</div>:<small>Редкость определится при изготовлении</small>}
   {product?.durability!=null?<small>Прочность {product.durability}/{product.durability}</small>:preview&&<small>Прочность {boundsText(preview.durability)}</small>}
   </div>
  </div>
  {upgrading&&upgrading.id!==worn?.id&&<p className="workshop161-compare-note">Улучшается вещь из рюкзака: {upgrading.name}; сравнение с надетым предметом.</p>}
  {!!keys.length&&<table role="table" className="workshop161-stat-table"><thead role="rowgroup"><tr role="row"><th role="columnheader" className="workshop161-stat-title">Свойство</th><th role="columnheader">Сейчас</th><th role="columnheader">{productLabel==="В лавке"?"В лавке":product?.rarity?"По чертежу":"Прогноз"}</th><th role="columnheader">±</th></tr></thead>
  <tbody role="rowgroup">{keys.map(key=>{
   const a=current[key]??0,b=values[key]??{minimum:0,maximum:0};const diff={minimum:b.minimum-a,maximum:b.maximum-a};
   // If the server has not yet supplied the preview, only the legacy known
   // bound is a forecast; do not present other base stats as guaranteed rolls.
   const unknown=!preview&&!product?.rarity&&range?.key!==key&&Object.hasOwn(stats,key);
   return <tr role="row" key={key}><th scope="row" role="rowheader">{plainStatLabel220(key,labels[key])}</th><td role="cell">{fmtStat220(key,a)}</td><td role="cell">{unknown?"—":<RangeCell161 value={b} statKey={key}/>}</td><td role="cell" data-change={unknown?undefined:diff.minimum>0?1:diff.maximum<0?-1:0}>{unknown?"—":<RangeCell161 value={diff} statKey={key} signed/>}</td></tr>;
  })}</tbody></table>}
  {(product?.durability!=null||preview)&&<p className="workshop161-compare-note">Макс. прочность: {worn?.max_durability??0} → {product?.durability??boundsText(preview!.durability)}{worn&&worn.durability<worn.max_durability?" · надетое сейчас изношено":""}.</p>}
  {(oldPerks?.length||preview?.perks.length||preview?.active_skills||special.length>0||product?.special)&&<div className="workshop161-compare-note">
   <strong>Особые свойства</strong>
   <p>Сейчас: {oldPerks?.length?oldPerks.join(", "):worn?.genetics.active_skill&&!broken?"Активное умение: "+(worn.genetics.active_skill.name??worn.genetics.active_skill.code):"Нет дополнительных наследуемых свойств"}</p>
   <p>{preview?.perks.length?"Возможные свойства":productLabel}: {preview?.perks.length?preview.perks.join(", "):special.length?special.map(k=>plainStatLabel220(k,labels[k])).join(", "):product?.special??"Нет дополнительных заявленных свойств"}{preview?.active_skills?" · возможно активное умение":""}</p>
  </div>}
  {(worn?.equipment160?.trait169||product?.trait169)&&<div className="trait169-compare">
   <TraitCard169 item={worn} heading="Сейчас · характер вещи" compact/>
   <TraitCard169 trait={product?.trait169} heading={productLabel+" · характер вещи"}/>
   {!product?.trait169&&<small>{product?.rarity?"У выбранной вещи нет индивидуального свойства.":"Индивидуальное свойство станет известно после изготовления."}</small>}
  </div>}
  <small>{preview?"Без катализатора; итог зависит от качества.":product?.rarity?productLabel==="В лавке"?"Свойства предложенного изделия.":"Свойства изделия по чертежу.":"Диапазон известного свойства; остальное определяется сервером."} Это свойства вещей, не итог боя. Разница процентов дана в процентных пунктах.</small>
 </section>;
}

export type WorkshopReceipt160={item?:InventoryItem;text:string;quip?:string;kind?:"forge"|"leather"|"grind"|"herbs";repeat?:boolean};
export function WorkshopReceipt160View({receipt,busy,back,closeBag,equip}:{receipt:WorkshopReceipt160;busy:boolean;back:()=>void;closeBag:()=>void;equip:()=>void}){
 const [playing,setPlaying]=useState(false);
 const item=receipt.item;
 const live=useGameStore(s=>s.snapshot?.me.inventory.find(i=>i.id===item?.id));
 useEffect(()=>{
  if(!receipt.item||window.matchMedia("(prefers-reduced-motion: reduce)").matches)return;
  setPlaying(true);const t=window.setTimeout(()=>setPlaying(false),710);
  return()=>{clearTimeout(t);setPlaying(false)};
 },[receipt]);
 const eligible=!!live&&["WEAPON","ARMOR","TOOL"].includes(live.category)&&live.durability>0&&!live.equipped_slot;
 const kind=receipt.kind??(item?.category==="ARMOR"?"leather":item?.category==="CONSUMABLE"?"herbs":"forge");
 return <div className="bench-receipt workshop160-receipt" data-rarity={item?rarity160(item):undefined}>
  <GameNotice tone={item?"quiet":"danger"}><strong>{receipt.text}</strong>
   {item&&<div className="workshop160-result-art" data-animating={playing||undefined} data-animation={kind}>
    <Goods code={artCode160(item)} variant={item.equipment160?.id??item.genetics.equipment160} name={item.name} rarity={rarity160(item)}/>
    {playing&&<div className="workshop160-craft-motion" aria-hidden="true">
     <img className="workshop160-craft-tool" src={contentAsset147(kind==="leather"?"/assets/043/knife.webp":kind==="herbs"?"/assets/043/herbs.webp":"/assets/160-workshop/hammer.webp")} alt=""
       onError={e=>{if(!e.currentTarget.dataset.fallback){e.currentTarget.dataset.fallback="1";e.currentTarget.src="/assets/043/smith_hammer.webp";}else e.currentTarget.hidden=true;}}/>
     {(kind==="forge"||kind==="grind")&&<img className="workshop160-craft-sparks" src={contentAsset147("/assets/160-workshop/sparks.webp")} alt="" onError={e=>e.currentTarget.hidden=true}/>}
     <span/><span/><span/><span/>
    </div>}
   </div>}
   {item&&<><GameRarity code={rarity160(item)}/><RareReveal169 rarity={rarity160(item)}/><small>Качество {item.quality_score}{item.max_durability>0?" · прочность "+item.durability+"/"+item.max_durability:""}</small>
     {measures160(item.genetics.stats)&&<small>{measures160(item.genetics.stats)}</small>}</>}
  </GameNotice>
  <TraitCard169 item={live??item}/>
  {receipt.quip&&<p className="shron129-aside">«{receipt.quip}»</p>}
  {playing&&<GameButton disabled={busy} onClick={()=>setPlaying(false)}>Пропустить</GameButton>}
  {item&&<div className="workshop160-receipt-actions">
   {eligible&&<GameButton tone="primary" disabled={busy} onClick={equip}>Надеть</GameButton>}
   {live?.equipped_slot&&<span role="status">Надето</span>}
   <GameButton disabled={busy} onClick={closeBag}>В рюкзак</GameButton>
   {receipt.repeat!==false&&<GameButton disabled={busy} onClick={back}>Создать ещё</GameButton>}
  </div>}
 </div>;
}

export function EquipmentRecipes160({book,items,category,busy,favorites,toggle,favoriteOnly=false,upgradeOnly=false,actionDock,lock,receipt,focusRecipe,focusMaterial,bench,onChooseRecipe,onBackRecipe}:{
 book:CraftingBook;items:InventoryItem[];category:WorkshopCategory160;busy:boolean;favorites:ReadonlySet<string>;toggle:(id:string)=>void;
 favoriteOnly?:boolean;upgradeOnly?:boolean;actionDock?:HTMLElement|null;lock:(busy:boolean)=>void;receipt:(value:WorkshopReceipt160)=>void;focusRecipe?:string;focusMaterial?:string;bench?:number;onChooseRecipe?:(key:string)=>void;onBackRecipe?:()=>void;
}){
 const recipes=equipmentBook160(book);
 const [id,select]=useState(focusRecipe??"");
 const [confirm,setConfirm]=useState(false);
 useEffect(()=>{if(focusRecipe)select(focusRecipe)},[focusRecipe]);
 const pending=useRef(false);
 const keyFor=(r:EquipmentRecipe160)=>r.id+(r.upgrade_item_id?":"+r.upgrade_item_id:"");
 const rows=useMemo(()=>[...(upgradeOnly?recipes?.upgrades??[]:[...(recipes?.recipes??[]),...(recipes?.loot??[])])].filter(r=>(category==="all"||workshopCategory160(r.art_code,r.slot,r.category)===category)&&(!favoriteOnly||favorites.has("gear:"+r.id)))
  .sort((a,b)=>Number(b.ready)-Number(a.ready)||(a.workbench_level??99)-(b.workbench_level??99)),[recipes,category,favoriteOnly,favorites,upgradeOnly]);
 const selectedId=onChooseRecipe?focusRecipe??"":id;
 const chosen=rows.find(r=>keyFor(r)===selectedId||r.id===selectedId);
 const locked=busy||!chosen?.ready;
 const deficits=chosen?.cost.filter(m=>m.have<m.quantity)??[];
 const dockReason=deficits.length===1?"Не хватает: "+itemName(deficits[0].code,deficits[0].name)+" ×"+(deficits[0].quantity-deficits[0].have):deficits.length>1?"Не хватает сырья ("+deficits.length+")":chosen?.lock??(chosen?.workbench_level===null?"Редкая добыча, не изготовление":undefined);
 async function make(){
  const state=useGameStore.getState();
  if(pending.current||!chosen?.ready||busy||!state.token)return;
  pending.current=true;lock(true);setConfirm(false);
  try{
   const data=await request<{result:{items:InventoryItem[]};snapshot:HutSnapshot}>("/crafting/gear160",state.token,{recipe_id:chosen.id,version:book.inventory_version,...(chosen.upgrade_item_id?{upgrade_item_id:chosen.upgrade_item_id,...(chosen.reforge250a?{confirm_reforge250a:true}:{})}:{})});
   useGameStore.getState().publishSnapshot223(data.snapshot);
   const item=data.result.items[0];
   if(item){
    finishTracked160(data.snapshot.me.id,chosen.upgrade_item_id?"upgrade:"+keyFor(chosen):"gear:"+chosen.id);
    receipt({item,text:chosen.reforge250a?"Перековано · в рюкзаке":chosen.upgrade_item_id?"Улучшено · в рюкзаке":"Готово · в рюкзаке",repeat:!chosen.unique&&!chosen.upgrade_item_id,kind:chosen.category==="ARMOR"?"leather":"forge"});
   }
  }catch(e){state.showToast((e as Error).message);receipt({text:(e as Error).message||"Изделие не изготовлено"});}
  finally{await state.loadCraftingBook(true);pending.current=false;lock(false);}
 }
 if(!recipes)return <p>Пока нет доступных трофейных чертежей.</p>;
 const button=chosen&&chosen.workbench_level!==null&&<GameButton type="button" tone="primary" className="iron-btn bench-submit art220-craft-button" disabled={locked}
   icon={<Art220 name="craft" fallback={<img src="/assets/059/anvil.png" alt="" decoding="async"/>}/>}
   aria-label={chosen.reforge250a?"Перековать изделие":chosen.upgrade_item_id?"Улучшить изделие":"Смастерить изделие"} onClick={()=>chosen.upgrade_item_id||chosen.cost.some(m=>m.code.startsWith("hunt_trophy_"))?setConfirm(true):void make()}>{busy?"Собираем…":<span>{chosen.reforge250a?"Перековать":chosen.upgrade_item_id?"Улучшить":onChooseRecipe?"Создать":"Смастерить"}{!onChooseRecipe&&" · "+chosen.name}</span>}</GameButton>;
 return <div className="practice workshop160-gear">
  {!chosen&&!(onBackRecipe&&focusRecipe)&&<RecipeCards220 label={upgradeOnly?"Улучшения":"Трофейные чертежи"} cards={rows.map(r=>({id:keyFor(r),name:r.name,art:r.art_code,variant:r.id,rarity:r.rarity,ready:r.ready,reason:r.lock,materials:r.cost,variantLabel:r.upgrade_item_name?"Из: "+r.upgrade_item_name:undefined}))}
    busy={busy} compact={!!onChooseRecipe} onChoose={key=>{select(key);setConfirm(false);if(onChooseRecipe)onChooseRecipe(key);else revealRecipe220();}} empty={favoriteOnly?"Здесь будут избранные трофейные чертежи.":upgradeOnly?"Нет подходящих ненадетых обычных изделий для улучшения.":"Нет рецептов этой категории."}/>}
  {!chosen&&onBackRecipe&&focusRecipe&&<p role="status">Этот чертёж больше не доступен. Вернись к рецептам.</p>}
  {chosen&&<section className="bench-plan workshop160-recipe-detail recipe220-detail" aria-label="Выбранное изделие">
   {!onBackRecipe&&<RecipeDetailBack220 busy={busy} back={()=>{select("");setConfirm(false);revealRecipe220();}}/>}
   <header className="bench-product">
    <Goods code={chosen.art_code} variant={chosen.id} name={chosen.name} rarity={chosen.rarity}/>
    <GameRarity code={chosen.rarity}/><small>{workshopCategory160(chosen.art_code,chosen.slot,chosen.category)==="armor"?"Защитное снаряжение":"Снаряжение для походов"}</small>
    {chosen.upgrade_item_name&&<p>{chosen.reforge250a?"Перековываем":"Улучшаем"}: {chosen.upgrade_item_name}</p>}
    {chosen.history&&<p className="workshop160-lore">{chosen.history}</p>}
   </header>
   <div className="workshop160-requirements">
    <strong>Прогноз качества {chosen.quality?chosen.quality.min+"–"+chosen.quality.max:"после изготовления"}</strong>
    <small>Прочность по чертежу: {chosen.durability}</small>
    {chosen.workbench_level!==null?<strong>{bench!==undefined?requirements220(bench,chosen.workbench_level,"Верстак"):"Нужен верстак уровня "+chosen.workbench_level}</strong>:<small>Редкая добыча, не изготовление</small>}
    {chosen.profession&&<small>{chosen.profession.name}: ранг {chosen.profession.rank}, нужен {chosen.profession.required} · инструмент +{chosen.profession.tool_bonus}</small>}
    {chosen.estimated_hunt_wins!=null&&<small>Ориентир · {fmt(chosen.estimated_hunt_wins)} побед на охоте</small>}
   </div>
   <RecipeComparison160 slot={chosen.slot} stats={chosen.stats} items={items} product={{name:chosen.name,art:chosen.art_code,variant:chosen.id,rarity:chosen.rarity,durability:chosen.durability,trait169:chosen.trait169}} upgradeId={chosen.upgrade_item_id} wornStats={book.worn_stats161}/>
   {chosen.reforge250a&&<div className="workshop161-compare-note"><strong>Свойства именно заготовки</strong><p>Сейчас: {measures160(chosen.upgrade_base_stats250a)||"Нет известных дополнительных свойств"} · макс. прочность {chosen.upgrade_base_durability250a}</p><p>После перековки: {measures160(chosen.stats)} · макс. прочность {chosen.durability}</p><small>Некоторые свойства могут уменьшиться или исчезнуть; качество и наследуемые свойства сохраняются.</small></div>}
   {chosen.stats.stamina_save_pct>0&&<small>Обычные свойства снаряжения в дорожных событиях дают вместе не более 25% экономии сил. Фиксированная цена обычного удара не меняется.</small>}
   {chosen.stats.morok_resist_pct>0&&<small>Общая защита от морока свойствами снаряжения ограничена 35%.</small>}
   <RecipeMaterialRows220 rows={chosen.cost} renderSource={row=><MaterialSource160 code={row.code} initiallyOpen={focusMaterial===row.code}/>}/>
   {chosen.lock&&<p className="bench-missing">{chosen.lock}{chosen.workbench_level===null&&chosen.source?" · "+chosen.source:""}</p>}
   <div className="workshop160-recipe-tools"><FavoriteButton160 id={"gear:"+chosen.id} favorites={favorites} toggle={toggle} busy={busy}/>
    {chosen.cost.length>0&&<RecipeTracking160 recipeId={chosen.upgrade_item_id?"upgrade:"+keyFor(chosen):"gear:"+chosen.id} name={chosen.name} needs={chosen.cost.map(m=>({code:m.code,quantity:m.quantity}))}/>}
   </div>
   {actionDock?createPortal(<div className="wb-r1-confirm">{dockReason&&<small className="wb-r1-dock-reason" role="status">{dockReason}</small>}{button}</div>,actionDock):button}
  </section>}
  {confirm&&chosen&&<GameConfirm title={chosen.reforge250a?"Перековать вещь?":chosen.upgrade_item_id?"Улучшить вещь?":"Израсходовать редкий трофей?"} description={(chosen.reforge250a?"Сейчас: "+measures160(chosen.upgrade_base_stats250a)+" · прочность до "+chosen.upgrade_base_durability250a+". После: "+measures160(chosen.stats)+" · прочность до "+chosen.durability+". ":chosen.upgrade_item_name?"Изделие "+chosen.upgrade_item_name+" изменится. ":"")+chosen.cost.filter(m=>m.code.startsWith("hunt_trophy_")).map(m=>m.name+" ×"+m.quantity).join(", ")} ok={chosen.reforge250a?"Перековать":chosen.upgrade_item_id?"Улучшить":"Изготовить"} busy={busy} onConfirm={()=>void make()} onCancel={()=>setConfirm(false)}/>}
 </div>;
}

export function WorkshopSalvage160({book,items,busy,lock}:{book:CraftingBook;items:InventoryItem[];busy:boolean;lock:(busy:boolean)=>void}){
 const [picked,select]=useState("");
 const [confirm,setConfirm]=useState<"scrap"|"part"|null>(null);
 const [done,setDone]=useState("");
 const pending=useRef(false);
 const cudgel266Enabled=useGameStore(s=>!!s.snapshot?.cudgel266Enabled);
 const candidates=items.filter(i=>!(cudgel266Enabled&&i.template_code==="knotted_cudgel")&&!i.equipped_slot&&!i.expedition_item&&i.salvage_policy!=="protected"&&!gearMetadata160(i)?.unique&&!gearMetadata160(i)?.protected&&["WEAPON","ARMOR","TOOL"].includes(i.category));
 const item=candidates.find(i=>i.id===picked)??candidates.find(i=>i.salvage_policy!=="valuable");
 const valuable=item?.salvage_policy==="valuable";
 const part=item&&book.workshop125?.salvage[item.id];
 async function dismantle(){
  if(!item||!confirm||busy||pending.current)return;
  const store=useGameStore.getState();
  if(!store.token)return;
  const id=item.id,component=confirm==="part",name=item.name;
  pending.current=true;lock(true);setDone("");setConfirm(null);
  try{
   const result=await request<{result:{recovered_component?:{name:string}};snapshot:HutSnapshot}>("/crafting/salvage",store.token,{item_id:id,component,version:book.inventory_version,confirm_valuable:valuable});
   useGameStore.getState().publishSnapshot223(result.snapshot);
   setDone(result.result.recovered_component?"Снята деталь: "+result.result.recovered_component.name:"Разобрано · "+name);
   select("");
  }catch(e){store.showToast((e as Error).message);}
  finally{await store.loadCraftingBook(true);lock(false);pending.current=false;}
 }
 return <section className="bench-plan workshop160-salvage" aria-label="Разбор снаряжения">
  <h3>Разобрать ненужное</h3>
  <p>Надетые и защищённые от разбора вещи не предлагаются. Материалы возвращаются только частично.</p>
  {done&&<GameNotice>{done}</GameNotice>}
  <div className="inv080-repair-pick" aria-label="Вещи в сумке">{candidates.map(i=><GameItemTile key={i.id} art={<Goods code={artCode160(i)} variant={i.equipment160?.id??i.genetics.equipment160} name={i.name} rarity={rarity160(i)} defer/>}
   rarity={rarity160(i)} aria-pressed={i===item} disabled={busy} onClick={()=>{select(i.id);setDone("");setConfirm(null)}}/>)}</div>
  {item?<><div className="bench-product"><Goods code={artCode160(item)} variant={item.equipment160?.id??item.genetics.equipment160} name={item.name} rarity={rarity160(item)}/><GameRarity code={rarity160(item)}/>
    <small>Прочность · {item.durability}/{item.max_durability}</small></div>
    {part&&<p>Проверенная деталь: {part.name} ×{part.quantity}.</p>}
    <div className="workshop160-receipt-actions"><GameButton tone="danger" disabled={busy} onClick={()=>setConfirm("scrap")}>На утиль</GameButton>
    {part&&<GameButton disabled={busy} onClick={()=>setConfirm("part")}>Снять деталь</GameButton>}</div>
  </>:<p>{candidates.length?"Выбери ценную вещь только если действительно хочешь её разобрать.":"Нет ненадетых вещей для разбора."}</p>}
  {confirm&&item&&<GameConfirm title={valuable?"Разобрать ценную вещь?":"Разобрать вещь?"} description={(valuable?"Редкий предмет восстановить нельзя. ":"")+item.name+(confirm==="part"&&part?". Вернётся: "+part.name+" ×"+part.quantity+". Остальное пропадёт.":". Предмет будет разобран. Возврат части материалов зависит от ремесла.")} ok={valuable?"Разобрать редкую":"Разобрать"} busy={busy} onConfirm={()=>void dismantle()} onCancel={()=>setConfirm(null)}/>}
 </section>;
}
