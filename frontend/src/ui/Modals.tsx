import {itemFlavor144} from "../narrative129/reading144";
import {useForeground136} from "../lifecycle/foreground136";
import {wantsEquipment,resetEquipment} from "./modalIntent128";
import {HuntTrophyMark,isHuntTrophy} from "./HuntTrophy088";
import {inventoryTheme, inventoryArt, isStoryTrophy} from "./InventoryArt080";
import "../styles/treasures074.css";
import {ItemInfo} from "./Practice";
import { Goods, AtlasCell, itemName } from "./Artwork";
import {Community,Stock} from "./Community";
import {Maintain} from "./Maintain";
import React, { memo, useEffect, useMemo, useState } from "react";
import {GameButton,GameMedallion,GameHeading,GameMeter,GameItemTile,GameHint,GameRarity,GameWindow,GameConfirm} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {EquipmentHero097} from "./EquipmentHero097";
import {ProfessionCard132} from "./ProfessionCard132";
import "./inventory096.css";
import "./bag100.css";
import type {InventoryItem} from "../types/game";
import { HutPhaseActions } from "./HutPhaseActions";
import { useGameStore } from "../store/useGameStore";
import type { TraitCode } from "../types/game";
/* 1. Русская печь (Шаг 0 -> 1 обучения и снятие Озноба) */
export const StoveModal: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const stokeStove = useGameStore((s) => s.stokeStove);
  if (!snapshot) return null;
  const step = snapshot.me.onboarding_step;
  const choices: Array<{ code: TraitCode; label: string }> = [
    { code: "DARING", label: "«Пусть суются, кочергой встречу»" },
    { code: "FOLKSY", label: "«Подсаживайся ближе, вместе теплее»" },
    { code: "CAUTIOUS", label: "«Прикрою вьюшку поплотнее, чтобы искры не летели»" },
    { code: "SEER", label: "«Дым стелется по земле — к худой ночи»" },
  ];
  return (
    <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
      <div className="oak-modal" onClick={(e) => e.stopPropagation()}>
        <button type="button" aria-label="Закрыть" className="wax-close" onClick={() => setActiveModal("NONE")}>
          ✕
        </button>
        <div className="birch-card">
          <h2 className="modal-title glyph stove"> Русская печь</h2>
          {step === 0 ? (
            <>
              <p style={{ fontSize: 13, lineHeight: 1.45 }}>
                В устье печи тлеет последний уголёк. Сосед у окна бурчит:{" "}
                <em>
                  «Смотри, весь дым наружу повалил — как бы лесная тварь на запах не сбежалась»
                </em>
                . Подбросить 3 полена и ответить:
              </p>
              {choices.map((c) => (
                <button
                  key={c.code}
                  type="button"
                  className="birch-choice"
                  onClick={() => void stokeStove(c.code)}
                >
                  {c.label}
                </button>
              ))}
            </>
          ) : (
            <Community stove/>
          )}
        </div>
      </div>
    </div>
  );
};
/* 2. Карта троп долины (Шаг 1 -> 2 вылазка на Заросшую Опушку + 5 локаций) */
export const MapModal: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const startScout = useGameStore((s) => s.startScout);
  const claimScout = useGameStore((s) => s.claimScout);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const foreground=useForeground136();
  const until=Date.parse(snapshot?.me.expedition_ends_at??"");
  useEffect(() => {
    const now=Date.now();setNowMs(now);
    if(!foreground||!Number.isFinite(until)||now>=until)return;
    const id = window.setInterval(() => {
      const time=Date.now();setNowMs(time);
      if(time>=until)window.clearInterval(id);
    }, 500);
    return () => window.clearInterval(id);
  }, [foreground,until]);
  if (!snapshot) return null;
  const { me, hut } = snapshot;
  const endsAtMs = me.expedition_ends_at ? Date.parse(me.expedition_ends_at) : 0;
  const remainingSec = Math.max(0, Math.ceil((endsAtMs - nowMs) / 1000));
  const isExpedition = me.status === "EXPEDITION";
  const locations = [
    { code: "meadow_1", name: "1. Заросшая Опушка", unlocked: true, desc: "Бурелом, лыко, шишиги" },
    { code: "swamp_2", name: "2. Гнилая Топь", unlocked: hut.season_chapter >= 2, desc: "Болотная руда и янтарь" },
    { code: "cemetery_3", name: "3. Горелый Погост", unlocked: hut.season_chapter >= 3, desc: "Угли Жаровника и кости" },
    { code: "sanctum_4", name: "4. Древнее Капище", unlocked: hut.season_chapter >= 4, desc: "Капище Лешего-Костолома" },
  ];
  return (
    <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
      <div
        className="oak-modal"
        onClick={(e) => e.stopPropagation()}
      >
        <button type="button" aria-label="Закрыть" className="wax-close" onClick={() => setActiveModal("NONE")}>
          ✕
        </button>
        <div className="birch-card">
          <h2 className="modal-title glyph map"> Берестяная карта долины</h2>
          <p style={{ margin: "0 0 8px", fontSize: 12.5 }}>
            Фаза: <strong>{hut.phase === "DAY" ? "День МСК (разведка)" : "Ночь МСК (осада)"}</strong>
          </p>
          {locations.map((loc) => (
            <div
              key={loc.code}
              style={{
                padding: "8px 10px",
                marginBottom: 6,
                borderRadius: 6,
                border: "1px solid #8a663e",
                background: loc.unlocked ? "rgba(255,247,232,0.85)" : "rgba(40,30,22,0.2)",
                opacity: loc.unlocked ? 1 : 0.65,
              }}
            >
              <div style={{ fontWeight: 700, fontSize: 13 }}>
                {loc.unlocked ? "📍" : "🔒"} {loc.name}
              </div>
              <div style={{ fontSize: 11.5 }}>{loc.desc}</div>
            </div>
          ))}
          {isExpedition ? (
            remainingSec > 0 ? (
              <button type="button" className="iron-btn" disabled>
                ⏳ Выживший на Опушке... ({remainingSec} сек.)
              </button>
            ) : (
              <button type="button" className="iron-btn" onClick={() => void claimScout()}>
                🎒 Вернуться в избу и забрать трофеи
              </button>
            )
          ) : me.onboarding_step === 1 ? (
            <button type="button" className="iron-btn" onClick={() => void startScout()}>
              🌲 Выйти на Заросшую Опушку (30 сек.)
            </button>
          ) : (
            <div style={{ marginTop: 8, fontSize: 12 }}>
              Для дальних рейдов сними печати с глубинных ярусов схрона.
            </div>
          )}
        </div>

      </div>
    </div>
  );
};
const itemSlots:Record<string,string>={MAIN_HAND:"Рука",OFF_HAND:"Щит / свет",BODY:"Тело",BACK:"Спина",NECK:"Шея",BELT:"Пояс",TRAP:"Силок",BOOTS:"Обувь"};
const packCategories:Record<string,string>={RESOURCE:"Сырьё",WEAPON:"Оружие",ARMOR:"Броня",TOOL:"Инструменты",CONSUMABLE:"Припасы",RIDDLE:"Береста",QUEST:"Сюжетные",HUNT_TROPHY:"Трофеи"};
const categoryArt:Record<string,string>={HUNT_TROPHY:"wolf_fang",RESOURCE:"dry_branch",WEAPON:"knotted_cudgel",ARMOR:"bast_lapti",TOOL:"bone_hook",CONSUMABLE:"field_wrap"};
const equipmentTypes=new Set(["WEAPON","ARMOR","TOOL"]);
const categoryOf=(item:InventoryItem)=>isHuntTrophy(item)?"HUNT_TROPHY":item.category;
const itemCaption=(item:InventoryItem)=>itemName(item.template_code,item.genetics.custom_name||item.name);
const emptyItems:InventoryItem[]=[];
function ItemArt096({item,defer=false}:{item:InventoryItem;defer?:boolean}) {
 return isHuntTrophy(item)?<HuntTrophyMark code={item.template_code} name={itemCaption(item)}/>:
   <Goods code={item.template_code} name={itemCaption(item)} rarity={item.rarity} defer={defer}/>;
}
const BagTile096=memo(function BagTile096({item,current,onPick}:{item:InventoryItem;current:boolean;onPick:(id:string)=>void}){
 const wearing=equipmentTypes.has(item.category)&&item.max_durability>0;
 return <GameItemTile className="pack-tile" data-equipped={!!item.equipped_slot}
   data-trophy={isStoryTrophy(item.template_code)||isHuntTrophy(item)} data-broken={wearing&&item.durability===0}
   art={<ItemArt096 item={item} defer/>} count={item.quantity} rarity={item.rarity} equipped={!!item.equipped_slot}
   durability={wearing?{value:item.durability,max:item.max_durability}:undefined}
   aria-label={itemCaption(item)+" ×"+item.quantity} aria-pressed={current} onClick={()=>onPick(item.id)}/>;
});

/* 3. Сумка персонажа: authoritative inventory, visual inspection only. */
export const BagModal: React.FC = () => {
  const hasSnapshot = useGameStore(s=>Boolean(s.snapshot));
  const inventory=useGameStore(s=>s.snapshot?.me.inventory??emptyItems);
  const preset=useGameStore(s=>s.snapshot?.me.appearance?.preset);
  const gender=useGameStore(s=>s.snapshot?.me.gender);
  const professions=useGameStore(s=>s.snapshot?.me.professions132);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const toggleEquip = useGameStore((s) => s.toggleEquip);
  const salvageItem = useGameStore((s) => s.salvageItem);
  const [selected,select]=useState<string|null>(null);
  const [confirm,askConfirm]=useState<"component"|"scrap"|null>(null);
  const inspection=React.useRef<HTMLDivElement>(null);
  const selectionSource=React.useRef<HTMLElement|null>(null);
  useEffect(()=>{if(selected)inspection.current?.scrollIntoView({block:"nearest"})},[selected]);
  const [gear,wear]=useState(wantsEquipment);
  useEffect(resetEquipment,[]);
  const [busy,lock]=useState(false);
  const pending=React.useRef(false);
  const [category,setCategory]=useState("");
  const [sort,setSort]=useState("original");
  const [slot,filter]=useState("");
  const [options,setOptions]=useState(false);
  const catalog=useGameStore(s=>s.craftingBook?.catalog);
  const workshop=useGameStore(s=>s.craftingBook?.workshop125);
  const workshopReady=useGameStore(s=>s.craftingBookStatus==="ready");
  const items=useMemo(()=>inventory.filter(i=>i.quantity>0),[inventory]);
  const totals=useMemo(()=>items.reduce((n,i)=>n+i.quantity,0),[items]);
  const equipmentSlots=useMemo(()=>{const byCode=new Map<string,(NonNullable<typeof catalog>)[number]["slot"]>();
    for(const recipe of catalog??[])if(!byCode.has(recipe.code))byCode.set(recipe.code,recipe.slot);return byCode;},[catalog]);
  const equippedBySlot=useMemo(()=>{const map=new Map<string,InventoryItem>();
    for(const item of items)if(item.equipped_slot&&!map.has(item.equipped_slot))map.set(item.equipped_slot,item);return map;},[items]);
  const categories=useMemo(()=>["",...new Set(items.map(categoryOf))],[items]);
  // Use the same slot lookup and fallback as the previous inventory.
  const slotOf=React.useCallback((i:InventoryItem)=>i.equipped_slot||
    (equipmentTypes.has(i.category)?equipmentSlots.get(i.template_code)||"MAIN_HAND":null),[equipmentSlots]);
  const pick=React.useCallback((id:string)=>{
    selectionSource.current=document.activeElement instanceof HTMLElement?document.activeElement:null;
    select(old=>old===id?null:id);
    askConfirm(null);
  },[]);
  const visible=useMemo(()=>(gear?items.filter(i=>slot?slotOf(i)===slot:equipmentTypes.has(i.category)):
    items.filter(i=>!category||categoryOf(i)===category)).sort((a,b)=>
    sort==="original"?0:(sort==="quantity"?b.quantity-a.quantity:0)||a.name.localeCompare(b.name,"ru")||a.id.localeCompare(b.id)
  ),[items,slotOf,gear,slot,category,sort]);
  const item=visible.find(i=>i.id===selected);
  const material=item && workshop?.materials[item.template_code];
  const part=item && workshopReady && workshop?.salvage[item.id];
  const equippable=item?Boolean(slotOf(item)):false;
  const salvageable=!!item&&equipmentTypes.has(item.category)&&!item.equipped_slot;
  const art=inventoryArt("equipment_body_silhouette");
  function reset(){
    askConfirm(null);select(null);
  }
  function fold(){
    reset();if(selectionSource.current?.isConnected)selectionSource.current.focus({preventScroll:true});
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
    data-inventory101={gear?"equipment":"bag"} data-bag100={!gear||undefined}>
    {close=><div className="birch-card">
      <GameHeading title={gear?"Снаряжение":"Рюкзак"} eyebrow={totals+" предметов"}
        className="pack-art" art={<img src="/assets/057/pack-097.webp" alt="" width="58" height="52" decoding="async"/>}>
        <GameMedallion aria-label="Закрыть" className="wax-close" icon={<TravelIcon name="close"/>} onClick={close}/>
      </GameHeading>
      <nav className="carry-tabs" aria-label="Разделы рюкзака">{[
        ["Сумка","/assets/057/pack-097.webp"], ["Снаряжение","/assets/041/bark_buckler.webp"],
      ].map(([label,icon],index)=><GameButton key={label} aria-pressed={gear===!!index} onClick={()=>{wear(!!index);filter("");reset()}}>
        <img src={icon} width="26" height="26" alt="" decoding="async"/><span>{label}</span>
      </GameButton>)}</nav>
      {gear?<><div className="kit">
        <EquipmentHero097 key={preset} preset={preset} gender={gender} silhouette={art}/>
        {Object.entries(itemSlots).map(([id,name],index)=>{
          const worn=equippedBySlot.get(id);
          return <GameButton key={id} data-slot={id} data-rarity={worn?.rarity}
            aria-label={name+" · "+(worn?itemCaption(worn):"пусто")} aria-pressed={slot===id}
            onClick={()=>{selectionSource.current=document.activeElement instanceof HTMLElement?document.activeElement:null;filter(slot===id?"":id);askConfirm(null);select(slot===id?null:worn?.id||null)}}>
            {worn?<ItemArt096 item={worn}/>:<AtlasCell cell={index}/>}<span>{name}</span>
          </GameButton>;
        })}
      </div>
      <ProfessionCard132 rows={professions}/>
      <div className="slot-caption"><strong>{slot?itemSlots[slot]:"Всё снаряжение"}</strong>{slot&&<GameButton onClick={()=>{filter("");reset()}}>Все вещи</GameButton>}</div></>:
      <div className="ui096-pack-tools">
        <nav className="inv080-categories" aria-label="Категория предметов">
          {categories.map(c=><GameButton key={c} aria-pressed={category===c} aria-label={packCategories[c]??(c||"Все вещи")} onClick={()=>{setCategory(c);reset()}}>
            {categoryArt[c]?<Goods code={categoryArt[c]}/>:<TravelIcon name={c?"note":"bag"}/>}
            <small>{packCategories[c]??(c||"Все вещи")}</small>
          </GameButton>)}
        </nav>
        <GameMedallion aria-label="Порядок предметов" aria-expanded={options} icon={<TravelIcon name="road"/>} onClick={()=>setOptions(!options)}/>
        {options&&<label className="inv080-sort">Сортировка <select value={sort} onChange={e=>setSort(e.target.value)}>
          <option value="original">Как в сумке</option><option value="name">По названию</option><option value="quantity">По количеству</option>
        </select></label>}
      </div>}
      {!!visible.length&&<div className="pack-grid">{visible.map(entry=><BagTile096 key={entry.id} item={entry} onPick={pick} current={item?.id===entry.id}/>)}</div>}
      {!visible.length&&<p className="ui096-inventory-empty">{gear?"Нет подходящих вещей":"В мешке пусто"}</p>}
      {item&&<div key={item.id} ref={inspection} className="inspect-item" role="region" aria-label="Карточка предмета">
        <div className="item-note-heading inv081-item-heading">
          <div className="item-note-title">
            <strong className={`rarity-${item.rarity}`}><ItemArt096 item={item}/>{item.quantity>1&&<b> ×{item.quantity}</b>}</strong>
            <div className="ui096-item-stamps"><GameRarity code={item.rarity}/>{item.equipped_slot&&<small className="worn-mark">Надето</small>}</div>
          </div>
          <GameMedallion className="fold-item" aria-label="Свернуть описание" title="Свернуть описание" icon={<TravelIcon name="close"/>} onClick={fold}/>
        </div>
        {item.template_code==="ash_dust"?<p className="item-note-summary">Сырьё для починки некоторых вещей.</p>:
          item.category==="RESOURCE"&&<p className="item-note-summary">Ремесленный материал</p>}
        {itemFlavor144(item.template_code)&&<details className="bench-extra" data-item-lore144>
          <summary>О предмете</summary><p>{itemFlavor144(item.template_code)}</p>
        </details>}
        {material&&<details className="bench-extra" data-material125><summary>Где найти и куда применить</summary>
          {material.source&&<p>{material.source}</p>}
          {!!material.uses.length&&<p>Рецепты: {material.uses.join(" · ")}</p>}
          {material.repair&&<p>Подходит для починки снаряжения.</p>}
        </details>}
        {equippable&&item.max_durability>0&&<div className="ui096-item-condition">
          <GameMeter label="Прочность" value={item.durability} max={item.max_durability}/><small>Качество <b>{item.quality_score}</b></small>
        </div>}
        <ItemInfo item={item} items={items}/>
        {!!item.genetics.perks?.length&&<div className="ui096-perks">
          <GameHint label="Особенности предмета">{item.genetics.perks.map(p=>p.name).join(" · ")}</GameHint>
        </div>}
        {(equippable||salvageable)&&<div className="inv081-item-actions">
          {equippable&&item.durability<item.max_durability&&<Maintain item_id={item.id}/>}
          {equippable&&<GameButton tone="primary" className="iron-btn" icon={<TravelIcon name="blade"/>}
           disabled={busy||(!item.equipped_slot&&item.durability<=0)} onClick={()=>void perform(()=>toggleEquip(item.id,!item.equipped_slot))}>
            {item.equipped_slot?"Снять":"Надеть"}
          </GameButton>}
          {salvageable&&<GameButton className="iron-btn" tone="danger" disabled={busy} onClick={()=>askConfirm("scrap")}>На утиль</GameButton>}
        </div>}
        {part&&salvageable&&<GameButton tone="quiet" disabled={busy} onClick={()=>askConfirm("component")}>Снять деталь</GameButton>}
        {confirm&&salvageable&&<GameConfirm title="Разобрать вещь?"
          description={itemCaption(item)+(confirm==="component"&&part?". Вернётся: "+part.name+" ×1. Остальное пропадёт.":". Предмет будет разобран.")}
          ok="Разобрать" busy={busy||(confirm==="component"&&!part)} onCancel={()=>askConfirm(null)} onConfirm={()=>void perform(async()=>{await salvageItem(item.id,confirm==="component");askConfirm(null)})}/>}
      </div>}
    </div>}
  </GameWindow>;
};
/* 4. Общий ларь и коллективный вклад в Схрон (Шаг 4 -> 5 обучения) */
export const ChestModal: React.FC = () => {
  const me=useGameStore(s=>s.snapshot?.me);
  const setActiveModal=useGameStore(s=>s.setActiveModal);
  const contributeCommunity=useGameStore(s=>s.contributeCommunity);
  if(!me)return null;
  return <GameWindow label="Общий ларь" className="inv080 inv080-chest ui096-chest" data-inventory-art={inventoryTheme} data-inventory101="chest"
   onClose={()=>setActiveModal("NONE")}>
   {close=><div className="birch-card">
    <GameHeading title="Общий ларь" className="ui096-chest-heading" eyebrow="Запасы артели"
     art={<img className="coffer-art" alt="" src="/assets/071/e2-chest-open.webp" width="72" height="60" decoding="async"/>}>
      <GameMedallion aria-label="Закрыть" className="wax-close" icon={<TravelIcon name="close"/>} onClick={close}/>
    </GameHeading>
    {me.onboarding_step>=5?<Community chest/>:<Stock/>}
    {me.onboarding_step===4&&<>
      <p>Куда вложить <strong>1 ржавый гвоздь</strong> на благо артели?</p>
      <GameButton className="iron-btn" icon={<TravelIcon name="home"/>} onClick={()=>void contributeCommunity("DOOR")}>
        Укрепить Дубовую дверь
      </GameButton>
      <GameButton className="iron-btn" icon={<TravelIcon name="road"/>} onClick={()=>void contributeCommunity("BUTCHERY")}>
        Расчистить Мясницкий погреб
      </GameButton>
    </>}
   </div>}
  </GameWindow>;
};
/* 5. Береста: книга загадок, характер и летопись выжившего */
export {ChronicleBookModal} from "./Chronicle";
