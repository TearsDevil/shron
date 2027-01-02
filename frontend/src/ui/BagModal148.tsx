import {displayRarity,raritySort160} from "./rarity160";
import {pendingBagFocus160} from "./gearPrepIntent160";
import {itemFlavor144} from "../narrative129/reading144";
import {wantsEquipment,resetEquipment} from "./modalIntent128";
import {HuntTrophyMark,isHuntTrophy} from "./HuntTrophy088";
import {inventoryTheme, inventoryArt, isStoryTrophy} from "./InventoryArt080";
import "../styles/treasures074.css";
import {ItemInfo} from "./Practice";
import { Goods, AtlasCell, itemName } from "./Artwork";
import {Maintain} from "./Maintain";
import React, { memo, useEffect, useMemo, useState } from "react";
import {createPortal} from "react-dom";
import {GameButton,GameMedallion,GameHeading,GameMeter,GameItemTile,GameHint,GameRarity,GameWindow,GameConfirm} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {Frame681,Action681,Slot681,Plate681,Nav681} from "./gameKit681/GameKit681";
import "./inventory681.css";
import "./workshop702Surfaces.css";
import {ItemPassport702} from "./ItemIdentity689";
import {EquipmentHero097,savedPortrait097} from "./EquipmentHero097";
import {approvedLooks} from "./approvedLooks211a";
import {request} from "../api/client";
import type {HutSnapshot} from "../types/game";
import {wardrobeKit179e,wardrobeModel179e,wardrobePreviewSlot179e} from "./wardrobe179e";
import {ProfessionCard132} from "./ProfessionCard132";
import "./inventory096.css";
import "./bag100.css";
import "./visual668.css";
import "./inventory702R1.css";
import "../fate201/nav201.css";
import {FreePoints230} from "../fate201/Progress230";
import {NavigationArt217} from "./NavigationArt217";
import {Art220} from "./Art220";
import type {InventoryItem} from "../types/game";
import { useGameStore } from "../store/useGameStore";
const itemSlots:Record<string,string>={MAIN_HAND:"Рука",OFF_HAND:"Щит / свет",BODY:"Тело",BACK:"Спина",NECK:"Шея",BELT:"Пояс",TRAP:"Силок",BOOTS:"Обувь",CLOAK:"Накидка"};
const packCategories:Record<string,string>={RESOURCE:"Сырьё",WEAPON:"Оружие",ARMOR:"Броня",TOOL:"Инструменты",CONSUMABLE:"Припасы",RIDDLE:"Береста",QUEST:"Сюжетные",HUNT_TROPHY:"Трофеи"};
const categoryArt:Record<string,string>={HUNT_TROPHY:"wolf_fang",RESOURCE:"dry_branch",WEAPON:"knotted_cudgel",ARMOR:"bast_lapti",TOOL:"bone_hook",CONSUMABLE:"field_wrap"};
const equipmentTypes=new Set(["WEAPON","ARMOR","TOOL"]);
const categoryOf=(item:InventoryItem)=>isHuntTrophy(item)?"HUNT_TROPHY":item.category;
const itemCaption=(item:InventoryItem)=>itemName(item.template_code,item.genetics.custom_name||item.name);
const emptyItems:InventoryItem[]=[];
function ItemArt096({item,defer=false}:{item:InventoryItem;defer?:boolean}) {
 return isHuntTrophy(item)?<HuntTrophyMark code={item.template_code} name={itemCaption(item)}/>:
   <Goods code={item.template_code} name={itemCaption(item)} rarity={displayRarity(item)} relicPhase={item.equipment160?.relic252?.phase} artCode={item.art_code} category={item.category} variant={item.equipment160?.id??item.genetics.equipment160} cudgelAppearance267={item.cudgelAppearance267} defer={defer}/>;
}
const BagTile096=memo(function BagTile096({item,current,onPick}:{item:InventoryItem;current:boolean;onPick:(id:string)=>void}){
 const wearing=equipmentTypes.has(item.category)&&item.max_durability>0;
 return <Slot681 className="pack-tile ui096-item" data-equipped={!!item.equipped_slot}
   data-trophy={isStoryTrophy(item.template_code)||isHuntTrophy(item)} data-broken={wearing&&item.durability===0}
   broken={wearing&&item.durability===0} count={item.quantity} rarity={displayRarity(item)} equipped={!!item.equipped_slot}
   durability={wearing?{value:item.durability,max:item.max_durability}:undefined}
   data-bag-item702={item.id} aria-label={itemCaption(item)+" ×"+item.quantity} aria-pressed={current} onClick={()=>onPick(item.id)}><ItemArt096 item={item} defer/></Slot681>;
});

// A legacy save without a proven identity is never guessed from profession
// or avatar_variant. This explicit choice is available only when the server
// confirms repair is needed; it does not rerun creation or training.
function LegacyAppearance211a({gender,onBusy}:{gender:"MALE"|"FEMALE";onBusy:(busy:boolean)=>void}){
 const options=Object.entries(approvedLooks).filter(([,entry])=>entry.gender===(gender==="MALE"?"M":"F"));
 const [chosen,setChosen]=useState<string>(),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 const pending=React.useRef(false);
 async function confirm(){
  const {token,snapshot}=useGameStore.getState();
  if(!chosen||!token||!snapshot||pending.current)return;
  pending.current=true;setBusy(true);onBusy(true);setError("");
  try{
   const next=await request<{snapshot:HutSnapshot}>("/hut/appearance/resolve",token,{preset:chosen});
   useGameStore.getState().publishSnapshot223(next.snapshot);
  }catch(e){setError(e instanceof Error?e.message:"Не удалось сохранить облик.")}
  finally{pending.current=false;setBusy(false);onBusy(false);}
 }
 return <div data-legacy-appearance211a className="legacy-appearance211a">
  <strong>В старом сохранении не найден выбранный облик</strong>
  <p>Выбери внешность. Имя, происхождение, вещи и пройденный путь сохранятся.</p>
  <div role="group" aria-label="Выбор облика">
   {options.map(([id,look])=><button type="button" key={id} disabled={busy} aria-pressed={chosen===id} onClick={()=>setChosen(id)}>
    <img alt="" src={savedPortrait097(id,gender)} width="64" height="64" loading="lazy"/><span>{look.label}</span>
   </button>)}
  </div>
  <GameButton disabled={!chosen||busy} onClick={()=>void confirm()}>Сохранить облик</GameButton>
  {error&&<p role="alert">{error}</p>}
 </div>;
}

/* 3. Сумка персонажа: authoritative inventory, visual inspection only. */
export const BagModal: React.FC = () => {
  const cudgel266Enabled=useGameStore(s=>!!s.snapshot?.cudgel266Enabled);
  const fate201Enabled=useGameStore(s=>s.snapshot?.me.fate201_enabled===true);
  const progress230=useGameStore(s=>s.snapshot?.me.fate230_progress);
  const fate201Saved=useGameStore(s=>s.snapshot?.me.fate201_tale_saved===true);
  const sleeping251=useGameStore(s=>s.snapshot?.me.sleeping251===true);
  const weaponDisabled=useGameStore(s=>s.snapshot?.me.weapon_disabled===true);
  const hasSnapshot = useGameStore(s=>Boolean(s.snapshot));
  const inventory=useGameStore(s=>s.snapshot?.me.inventory??emptyItems);
  const preset=useGameStore(s=>s.snapshot?.me.appearance?.preset);
  const gender=useGameStore(s=>s.snapshot?.me.gender);
  const legacyAppearance=useGameStore(s=>s.snapshot?.me.legacyAppearance211a);
  const professions=useGameStore(s=>s.snapshot?.me.professions132);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const toggleEquip = useGameStore((s) => s.toggleEquip);
  const salvageItem = useGameStore((s) => s.salvageItem);
  const [selected,select]=useState<string|null>(()=>pendingBagFocus160()??null);
  const [previewId,setPreviewId]=useState<string|null>(null);
  const previewFromBag=React.useRef(false);
  const [detailDock,setDetailDock]=useState<HTMLDivElement|null>(null);
  const detailScroll=React.useRef<HTMLDivElement>(null);
  const priorGridScroll=React.useRef(0);
  const kitPanel=React.useRef<HTMLDivElement>(null);
  const [confirm,askConfirm]=useState<"component"|"scrap"|null>(null);
  const inspection=React.useRef<HTMLDivElement>(null);
  const selectionSource=React.useRef<HTMLElement|null>(null);
  const [gear,wear]=useState(wantsEquipment);
  // A selection may reveal the detail, but cancelling or confirming a
  // fitting must keep the newly dressed hero in view.
  useEffect(()=>{if(previewId&&gear){if(window.innerHeight<=530)document.querySelector(".ui096-inventory .wardrobe-preview179e")?.scrollIntoView({block:"nearest"});else kitPanel.current?.scrollIntoView({block:"nearest"});}else if(selected&&gear)inspection.current?.scrollIntoView({block:"nearest"});else if(selected)detailScroll.current?.scrollTo({top:0})},[selected,gear,previewId]);
  useEffect(resetEquipment,[]);
  const [busy,lock]=useState(false);
  const pending=React.useRef(false);
  const [category,setCategory]=useState("");
  const [sort,setSort]=useState("original");
  const [slot,filter]=useState("");
  const [options,setOptions]=useState(false);
  useEffect(()=>{
    // Optional recipes and item notes must not contend with mounting the bag.
    let task=0;
    const frame=requestAnimationFrame(()=>{task=window.setTimeout(()=>void useGameStore.getState().loadCraftingBook(),0);});
    return()=>{cancelAnimationFrame(frame);clearTimeout(task);};
  },[]);
  const catalog=useGameStore(s=>s.craftingBook?.catalog);
  const workshop=useGameStore(s=>s.craftingBook?.workshop125);
  const workshopReady=useGameStore(s=>s.craftingBookStatus==="ready");
  const items=useMemo(()=>inventory.filter(i=>i.quantity>0),[inventory]);
  const totals=useMemo(()=>items.reduce((n,i)=>n+i.quantity,0),[items]);
  const equipmentSlots=useMemo(()=>{const byCode=new Map<string,(NonNullable<typeof catalog>)[number]["slot"]>();
    for(const recipe of catalog??[])if(!byCode.has(recipe.code))byCode.set(recipe.code,recipe.slot);return byCode;},[catalog]);
  const equippedBySlot=useMemo(()=>{const map=new Map<string,InventoryItem>();
    for(const item of items)if(item.equipped_slot&&!map.has(item.equipped_slot)&&!item.expedition_item)map.set(item.equipped_slot,item);
    for(const item of items)if(item.expedition_item&&item.equip_slot&&item.equipped_slot===item.equip_slot&&!map.has(item.equip_slot))map.set(item.equip_slot,item);return map;},[items]);
  const categories=useMemo(()=>["",...new Set(items.map(categoryOf))],[items]);
  // Use the same slot lookup and fallback as the previous inventory.
  const slotOf=React.useCallback((i:InventoryItem)=>i.expedition_item?i.equip_slot??null:i.equipped_slot||i.equip_slot||
    (equipmentTypes.has(i.category)?equipmentSlots.get(i.template_code)||wardrobePreviewSlot179e(i)||"MAIN_HAND":null),[equipmentSlots]);
  const wardrobeModel=wardrobeModel179e(gender,preset);
  const trySlot=React.useCallback((i:InventoryItem)=>wardrobeModel&&!(weaponDisabled&&i.category==="WEAPON")?wardrobePreviewSlot179e(i,equipmentSlots.get(i.template_code),wardrobeModel):undefined,[wardrobeModel,equipmentSlots,weaponDisabled]);
  const pick=React.useCallback((id:string)=>{
    selectionSource.current=document.activeElement instanceof HTMLElement?document.activeElement:null;
    const chosen=items.find(i=>i.id===id);
    const trying=gear&&chosen&&trySlot(chosen);
    previewFromBag.current=false;
    if(!gear)priorGridScroll.current=selectionSource.current?.closest(".ui096-window")?.scrollTop??0;
    if(selected===id){select(null);setPreviewId(null);}
    else{select(id);setPreviewId(trying?id:null);}
    askConfirm(null);
  },[items,trySlot,selected,gear]);
  const visible=useMemo(()=>(gear?items.filter(i=>slot?slotOf(i)===slot:equipmentTypes.has(i.category)):
    items.filter(i=>!category||categoryOf(i)===category)).sort((a,b)=>
    sort==="original"?0:(sort==="quantity"?b.quantity-a.quantity:sort==="rarity"?raritySort160(b)-raritySort160(a):0)||a.name.localeCompare(b.name,"ru")||a.id.localeCompare(b.id)
  ),[items,slotOf,gear,slot,category,sort]);
  const item=visible.find(i=>i.id===selected);
  // Bag inspections are a separate, full view. Choosing an item is not consent
  // to switch sections or fit it. Explicit gear preview keeps its native rig.
  const detail=!!item&&!gear;
  const previewSlot=gear&&item&&item.id===previewId?trySlot(item):undefined;
  const preview=previewSlot&&item?{id:item.id,slot:previewSlot}:null;
  const visualKit=useMemo(()=>wardrobeModel?wardrobeKit179e(weaponDisabled?inventory.filter(i=>i.category!=="WEAPON"):inventory,preview):undefined,[inventory,wardrobeModel,preview?.id,preview?.slot,weaponDisabled]);
  const material=item && workshop?.materials[item.template_code];
  const part=item && workshopReady && workshop?.salvage[item.id];
  const equippable=item?Boolean(slotOf(item)):false;
  const managedCudgel266=!!item&&cudgel266Enabled&&item.template_code==="knotted_cudgel";
  const specialRepair266=managedCudgel266&&!!item?.repair_cost?.cudgel_binding266;
  const salvageable=!managedCudgel266&&!sleeping251&&!!item&&equipmentTypes.has(item.category)&&!item.equipped_slot&&!item.equipment160?.unique&&!item.equipment160?.protected&&!item.expedition_item&&item.salvage_policy!=="protected";
  const valuable=item?.salvage_policy==="valuable";
  const art=inventoryArt("equipment_body_silhouette");
  function reset(){
    askConfirm(null);select(null);setPreviewId(null);previewFromBag.current=false;
  }
  function fold(){
    const wasDetail=detail,id=item?.id;reset();
    if(!wasDetail){if(selectionSource.current?.isConnected)selectionSource.current.focus({preventScroll:false});return;}
    requestAnimationFrame(()=>{const node=document.querySelector<HTMLElement>(".ui096-inventory");if(!node)return;node.scrollTop=priorGridScroll.current;const target=id?Array.from(node.querySelectorAll<HTMLElement>(".pack-grid [data-bag-item702]")).find(x=>x.dataset.bagItem702===id):null;(target??(selectionSource.current?.isConnected?selectionSource.current:null))?.focus({preventScroll:true});});
  }
  async function perform(action:()=>Promise<void>){
    if(pending.current)return;
    pending.current=true;
    lock(true);
    try{await action()}finally{pending.current=false;lock(false)}
  }
  if(!hasSnapshot)return null;
  return <GameWindow label="Сумка и снаряжение" canClose={!busy} onClose={()=>setActiveModal("NONE")}
    className="carry treasures074 inv080 inv080-carry ui096-inventory" data-inventory-art={inventoryTheme}
    data-kit681-inventory={true} data-gear702={true} data-inventory-detail702={detail||undefined} data-fitting702={!!preview||undefined} data-inventory101={gear?"equipment":"bag"} data-bag100={!gear||undefined}>
    {close=><div className="birch-card">
      <GameHeading title={detail?"Предмет":gear?"Снаряжение":"Рюкзак"} eyebrow={detail?undefined:totals+" шт."}
        className="pack-art" art={detail?undefined:<img src="/assets/057/pack-097.webp" alt="" width="58" height="52" decoding="async"/>}>
        {detail&&<GameMedallion className="inventory702-back" aria-label="Свернуть описание" title="Назад к рюкзаку" disabled={busy} icon={<TravelIcon name="back"/>} onClick={fold}/> }
        <GameMedallion aria-label="Закрыть" className="wax-close" icon={<TravelIcon name="close"/>} onClick={close}/>
      </GameHeading>
      <Nav681 className="carry-tabs" data-fate201={fate201Enabled||fate201Saved||undefined} aria-label="Разделы рюкзака">{[
        ["Сумка","/assets/057/pack-097.webp"], ["Надето","/assets/041/bark_buckler.webp"],
      ].map(([label,icon],index)=><Action681 key={label} aria-label={index===1?"Снаряжение":label} aria-pressed={gear===!!index} disabled={busy} onClick={()=>{wear(!!index);filter("");reset();requestAnimationFrame(()=>document.querySelector<HTMLElement>(".ui096-inventory")?.scrollTo({top:0}));}}>
        <NavigationArt217 name={index===1?"equipment":"backpack"} fallback={<img src={icon} width="26" height="26" alt="" decoding="async"/>}/><span>{label}</span>
      </Action681>)}{fate201Enabled&&<Action681 icon={<TravelIcon name="eye"/>} onClick={()=>setActiveModal("CHARACTER201")}>Герой<FreePoints230 progress={progress230}/></Action681>}{!sleeping251&&!fate201Enabled&&fate201Saved&&<Action681 icon={<TravelIcon name="note"/>} onClick={()=>setActiveModal("TALE201")}>Запись предания</Action681>}</Nav681>
      {!detail&&(gear?<><div ref={kitPanel} className="kit681-anchor"><Frame681 as="div" tone="iron" className="kit" aria-label="Надетое снаряжение">
        <EquipmentHero097 key={preset+":"+gender} preset={preset} gender={gender} silhouette={art} kit={visualKit} preview={!!preview} presentation681/>
        {Object.entries(itemSlots).map(([id,name],index)=>{
          const worn=equippedBySlot.get(id);
          return <Slot681 key={id} data-slot={id} rarity={worn?displayRarity(worn):undefined} equipped={!!worn} broken={!!worn&&worn.max_durability>0&&worn.durability===0} caption={name}
            aria-label={name+" · "+(worn?itemCaption(worn):"пусто")} aria-pressed={slot===id}
            onClick={()=>{selectionSource.current=document.activeElement instanceof HTMLElement?document.activeElement:null;filter(slot===id?"":id);askConfirm(null);setPreviewId(null);select(slot===id?null:worn?.id||null)}}>
            {worn?<ItemArt096 item={worn}/>:id==="CLOAK"?<Goods code="ridge_wind_cloak" name="Накидка"/>:<AtlasCell cell={index}/>}
          </Slot681>;
        })}
      </Frame681></div>
      {!sleeping251&&legacyAppearance&&gender&&!wardrobeModel&&<LegacyAppearance211a gender={gender} onBusy={lock}/>}
      {preview&&item&&<div className="wardrobe-preview179e" data-wardrobe-preview={item.template_code} role="region" aria-label="Примерка">
        <strong>Примерка · {itemCaption(item)}</strong>
        <Action681 tone="primary" data-wardrobe-equip disabled={busy} onClick={()=>void perform(async()=>{
          await toggleEquip(item.id,true);setPreviewId(null);select(null);kitPanel.current?.scrollIntoView({block:"nearest"});
        })}>Надеть</Action681>
        <Action681 data-wardrobe-cancel disabled={busy} onClick={()=>{setPreviewId(null);if(previewFromBag.current){previewFromBag.current=false;wear(false);}}}>Отменить примерку</Action681>
      </div>}
      <div className="slot-caption"><Plate681>{slot?itemSlots[slot]:"Всё снаряжение"}</Plate681>{slot&&<GameButton onClick={()=>{filter("");reset()}}>Все вещи</GameButton>}</div></>:
      <div className="ui096-pack-tools">
        <Nav681 className="inv080-categories" aria-label="Категория предметов">
          {categories.map(c=><Action681 data-compact681={true} key={c} aria-pressed={category===c} aria-label={packCategories[c]??(c||"Все вещи")} onClick={()=>{setCategory(c);reset()}}>
            {!c?<img className="kit681-filter-icon" src="/assets/057/pack-097.webp" alt="" decoding="async"/>:
             c==="WEAPON"?<Art220 name="weapon" size={23} fallback={<Goods code={categoryArt[c]}/>}/>:
             c==="ARMOR"?<NavigationArt217 name="equipment" fallback={<Goods code={categoryArt[c]}/>}/>:
             c==="RIDDLE"?<Art220 name="recipe" size={23} fallback={<TravelIcon name="note"/>}/>:
             c==="QUEST"?<NavigationArt217 name="quest" fallback={<TravelIcon name="note"/>}/>:
             categoryArt[c]?<Goods code={categoryArt[c]}/>:<TravelIcon name="note"/>}
            <small>{packCategories[c]??(c||"Все вещи")}</small>
          </Action681>)}
          <Action681 data-compact681={true} aria-label="Порядок предметов" aria-expanded={options} aria-pressed={options} onClick={()=>setOptions(!options)}><Art220 name="compare" size={24} fallback={<TravelIcon name="road"/>}/><small>Сортировка</small></Action681>
        </Nav681>
        <div className="kit681-category-compact">
          <label>Категория <select aria-label="Категория предметов" value={category} onChange={e=>{setCategory(e.currentTarget.value);reset()}}>{categories.map(c=><option value={c} key={c}>{packCategories[c]??(c||"Все вещи")}</option>)}</select></label>
          <Action681 aria-label="Порядок предметов" aria-expanded={options} onClick={()=>setOptions(!options)}>Сортировка</Action681>
          {!!visible.length&&<button type="button" className="kit681-grid-jump" onClick={()=>document.querySelector("[data-kit681-inventory] .pack-grid")?.scrollIntoView({block:"start"})}>Вещи ↓</button>}
        </div>
        {options&&<label className="inv080-sort">Сортировка <select value={sort} onChange={e=>setSort(e.target.value)}>
          <option value="original">Как в сумке</option><option value="name">По названию</option><option value="quantity">По количеству</option><option value="rarity">По редкости</option>
        </select></label>}
      </div>)}
      {!detail&&!!visible.length&&<div className="pack-grid">{visible.map(entry=><BagTile096 key={entry.id} item={entry} onPick={pick} current={item?.id===entry.id}/>)}</div>}
      {!detail&&!visible.length&&<p className="ui096-inventory-empty">{gear?"Нет подходящих вещей":"В мешке пусто"}</p>}
      {item&&<div key={item.id} ref={detail?detailScroll:inspection} className={detail?"inventory702-detail-scroll":undefined}><Frame681 as="div" tone="leather" className="inspect-item" role="region" aria-label="Карточка предмета">
        {!detail&&<div className="item-note-heading inv081-item-heading">
          <GameMedallion className="fold-item" aria-label="Свернуть описание" title="Свернуть описание" icon={<TravelIcon name="close"/>} onClick={fold}/>
        </div>}
        <ItemPassport702 item={item} loadHistory actions={detail?(detailDock?createPortal(<div className="inventory702-primary-actions" aria-label="Действия с вещью">
          {(equippable||!!(item.expedition_item&&item.equipped_slot))&&<Action681 tone="primary" className="iron-btn" icon={<TravelIcon name="blade"/>}
           disabled={busy||(!item.equipped_slot&&((item.durability<=0&&!managedCudgel266)||weaponDisabled&&item.category==="WEAPON"))} onClick={()=>void perform(async()=>{await toggleEquip(item.id,item.expedition_item?!!item.equip_slot&&item.equipped_slot!==item.equip_slot:!item.equipped_slot);})}>
             {item.expedition_item&&item.equip_slot&&item.equipped_slot!==item.equip_slot?"Надеть на плечи":item.equipped_slot?"Снять":"Надеть"}
          </Action681>}
          {trySlot(item)&&<Action681 disabled={busy} aria-label="Примерить" onClick={()=>{previewFromBag.current=true;wear(true);filter("");setPreviewId(item.id);}}><span className="inventory702-wide">Примерить</span><span className="inventory702-short">Примерка</span></Action681>}
        </div>,detailDock):null):<>
        {(equippable||salvageable||!!(item.expedition_item&&item.equipped_slot))&&<div className="inv081-item-actions">
          {!specialRepair266&&!sleeping251&&equippable&&item.durability<item.max_durability&&<Maintain item_id={item.id} showCost/>}
          {!specialRepair266&&!sleeping251&&item.buffyNeedle245&&<Maintain item_id={item.id} buffyNeedle/>}
          {!preview&&(equippable||!!(item.expedition_item&&item.equipped_slot))&&<Action681 tone="primary" className="iron-btn" icon={<TravelIcon name="blade"/>}
           disabled={busy||(!item.equipped_slot&&((item.durability<=0&&!managedCudgel266)||weaponDisabled&&item.category==="WEAPON"))} onClick={()=>void perform(async()=>{await toggleEquip(item.id,item.expedition_item?!!item.equip_slot&&item.equipped_slot!==item.equip_slot:!item.equipped_slot);setPreviewId(null);if(gear){select(null);kitPanel.current?.scrollIntoView({block:"nearest"});}})}>
            {item.expedition_item&&item.equip_slot&&item.equipped_slot!==item.equip_slot?"Надеть на плечи":item.equipped_slot?"Снять":"Надеть"}
          </Action681>}
          {salvageable&&<Action681 className="iron-btn" tone="danger" disabled={busy} onClick={()=>askConfirm("scrap")}>На утиль</Action681>}
        </div>}
        {gear&&!preview&&trySlot(item)&&<GameButton disabled={busy} onClick={()=>{setPreviewId(item.id);kitPanel.current?.scrollIntoView({block:"start"});}}>Примерить</GameButton>}
        {part&&salvageable&&<GameButton tone="quiet" disabled={busy} onClick={()=>askConfirm("component")}>Снять деталь</GameButton>}
        </>}>
        {(!material||item.category!=="RESOURCE")&&<ItemInfo item={item} items={items}/>}
        {item.template_code==="ash_dust"?<p className="item-note-summary">Сырьё для починки некоторых вещей.</p>:
          item.category==="RESOURCE"&&<p className="item-note-summary">Ремесленный материал</p>}
        {item.template_code==="story_buffy_swallow"&&<p className="item-note-summary">Оберег на шею. На обычной переправе один раз за поход помогает сохранить до двух сил.</p>}
        {item.expedition_item&&item.equipped_slot&&item.equipped_slot!==item.equip_slot&&<GameHint label="Прежнее размещение">Освободи место в рюкзаке и перемести вещь в правильный слот.</GameHint>}
        {item.expedition_item&&<p className="item-note-summary">{item.equip_slot?"Защищает от ветра на Кряже, пока не сломана; не занимает руку, место брони или сумы.":"Используется из рюкзака в сюжетном событии."}</p>}
        {item.equipment160?.relic252&&<div className="item-note-summary" data-relic252-detail>
          <strong>{item.equipment160.relic252.phase}</strong>
          {item.equipment160.relic252.price&&<p>{item.equipment160.relic252.price}</p>}
          {item.equipment160.relic252.return&&<p>{item.equipment160.relic252.return}</p>}
          {!item.equipment160.relic252.active&&<small>Сейчас действие реликвии не проявляется.</small>}
        </div>}
        {item.equipment160?.unique&&<small>Именное изделие · не разбирается</small>}
        {itemFlavor144(item.template_code)&&<details className="bench-extra" data-item-lore144>
          <summary>О предмете</summary><p>{itemFlavor144(item.template_code)}</p>
        </details>}
        {material&&<details className="bench-extra" data-material125><summary>Где найти и куда применить</summary>
          {material.source&&<p>{material.source}</p>}
          {!!material.uses.length&&<p>Рецепты: {material.uses.join(" · ")}</p>}
          {material.repair&&<p>Подходит для починки снаряжения.</p>}
        </details>}
        {detail&&((!specialRepair266&&!sleeping251&&((equippable&&item.durability<item.max_durability)||item.buffyNeedle245))||salvageable)&&<div className="inventory702-other-actions">
          {!specialRepair266&&!sleeping251&&equippable&&item.durability<item.max_durability&&<Maintain item_id={item.id} disabled={busy} onBusy={lock} showCost/>}
          {!specialRepair266&&!sleeping251&&item.buffyNeedle245&&<Maintain item_id={item.id} disabled={busy} onBusy={lock} buffyNeedle/>}
          {salvageable&&<details><summary>Разбор вещи</summary><Action681 tone="danger" disabled={busy} onClick={()=>askConfirm("scrap")}>На утиль</Action681>{part&&<GameButton tone="quiet" disabled={busy} onClick={()=>askConfirm("component")}>Снять деталь</GameButton>}</details>}
        </div>}
        {weaponDisabled&&item.category==="WEAPON"&&<small>Мёртвая кисть: оружие недоступно</small>}
        </ItemPassport702>
        {confirm&&salvageable&&<GameConfirm title={valuable?"Разобрать ценную вещь?":"Разобрать вещь?"}
          description={(valuable?"Редкий предмет восстановить нельзя. ":"")+itemCaption(item)+(confirm==="component"&&part?". Вернётся: "+part.name+" ×1. Остальное пропадёт.":". Предмет будет разобран.")}
          ok={valuable?"Разобрать редкую":"Разобрать"} busy={busy||(confirm==="component"&&!part)} onCancel={()=>askConfirm(null)} onConfirm={()=>void perform(async()=>{await salvageItem(item.id,confirm==="component",valuable);askConfirm(null)})}/>}
      </Frame681></div>}
      {detail&&<div className="inventory702-detail-dock" ref={setDetailDock}/>}
      {gear&&<ProfessionCard132 rows={professions}/>}
    </div>}
  </GameWindow>;
};
