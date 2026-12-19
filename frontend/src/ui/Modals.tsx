import {HuntTrophyMark,isHuntTrophy} from "./HuntTrophy088";
import {inventoryTheme, inventoryArt, isStoryTrophy} from "./InventoryArt080";
import "../styles/treasures074.css";
import {ItemInfo} from "./Practice";
import { Goods, Gauge, AtlasCell } from "./Artwork";
import {Community,Stock} from "./Community";
import {Maintain} from "./Maintain";
import React, { useEffect, useState } from "react";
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
  useEffect(() => {
    const id = window.setInterval(() => setNowMs(Date.now()), 500);
    return () => window.clearInterval(id);
  }, []);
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
// Consumed after the existing bag mounts, so StrictMode can render twice
// without losing the requested initial section.
let equipment093=false;
export function openEquipment093(){
  equipment093=true;
  useGameStore.getState().setActiveModal("BAG");
}
/* 3. Сумка персонажа (Инвентарь, экипировка, разбор на утиль) */
export const BagModal: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const toggleEquip = useGameStore((s) => s.toggleEquip);
  const salvageItem = useGameStore((s) => s.salvageItem);
  const [selected,select]=useState<string|null>(null);
  const inspection=React.useRef<HTMLDivElement>(null);
  useEffect(()=>{if(selected)inspection.current?.scrollIntoView({block:"nearest"})},[selected]);
  const [gear,wear]=useState(()=>equipment093);
  useEffect(()=>{equipment093=false},[]);
  const [busy,lock]=useState(false);
  const pending=React.useRef(false);
  const [category,setCategory]=useState("");
  const [sort,setSort]=useState("original");
  const [slot,filter]=useState("");
  const catalog=useGameStore(s=>s.craftingBook?.catalog);
  async function perform(action:()=>Promise<void>){
    if(pending.current)return;
    pending.current=true;
    lock(true);
    try{await action()}finally{pending.current=false;lock(false)}
  }
  if (!snapshot) return null;
  const items = snapshot.me.inventory.filter(item=>item.quantity>0);
  const slots:Record<string,string>={MAIN_HAND:"Рука",OFF_HAND:"Щит / свет",BODY:"Тело",BACK:"Спина",NECK:"Шея",BELT:"Пояс",TRAP:"Силок",BOOTS:"Обувь"};
  // Same fallback as CraftingService.toggle_equip_item for legacy equipment.
  const slotOf=(i:typeof items[number])=>i.equipped_slot||(["TOOL","ARMOR","WEAPON"].includes(i.category)?
    catalog?.find(r=>r.code===i.template_code)?.slot||"MAIN_HAND":null);
  const categories:Record<string,string>={RESOURCE:"Сырьё",WEAPON:"Оружие",ARMOR:"Броня",TOOL:"Инструменты",CONSUMABLE:"Припасы",RIDDLE:"Береста",QUEST:"Сюжетные",HUNT_TROPHY:"Трофеи"};
  const categoryOf=(item:typeof items[number])=>isHuntTrophy(item)?"HUNT_TROPHY":item.category;
  const visible=(gear?items.filter(i=>slot?slotOf(i)===slot:["TOOL","ARMOR","WEAPON"].includes(i.category)):
    items.filter(i=>!category||categoryOf(i)===category)).sort((a,b)=>
    sort==="original"?0:(sort==="quantity"?b.quantity-a.quantity:0)||a.name.localeCompare(b.name,"ru")||a.id.localeCompare(b.id));
  const current=visible.find(i=>i.id===selected);
  const gridTitle=gear?(slot?slots[slot]:"Всё снаряжение"):"В сумке";
  const tile=(item:typeof items[number])=><button key={item.id} type="button" className="pack-tile" data-equipped={!!item.equipped_slot} data-trophy={isStoryTrophy(item.template_code)||isHuntTrophy(item)} data-broken={item.max_durability>0&&item.durability===0&&["WEAPON","ARMOR","TOOL"].includes(item.category)} aria-label={item.name+" ×"+item.quantity} aria-pressed={current?.id===item.id}
    onClick={()=>select(selected===item.id?null:item.id)}>
    {isHuntTrophy(item)?<HuntTrophyMark code={item.template_code} name={item.genetics.custom_name||item.name}/>:<Goods code={item.template_code} name={item.name} rarity={item.rarity}/>}
    <b>×{item.quantity}</b>{item.equipped_slot&&<em>✓</em>}
    {["WEAPON","ARMOR","TOOL"].includes(item.category)&&item.max_durability>0&&<meter aria-label="Прочность" max={item.max_durability} value={item.durability}/>}
  </button>;
  return (
    <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
      <div role="dialog" aria-label="Сумка и снаряжение" className="oak-modal carry treasures074 inv080 inv080-carry" data-inventory-art={inventoryTheme} onClick={(e) => e.stopPropagation()}>
        <button type="button" aria-label="Закрыть" className="wax-close" onClick={() => setActiveModal("NONE")}>
          ✕
        </button>
        <div className="birch-card">
          <h2 className="inv080-title"><img src="/assets/057/pack.png" alt=""/><span>Инвентарь<small>{items.reduce((n,i)=>n+i.quantity,0)} предметов</small></span></h2>
          <nav className="carry-tabs" aria-label="Разделы рюкзака">{[
            ["Сумка","/assets/057/pack.png"], ["Снаряжение","/assets/041/bark_buckler.webp"],
          ].map(([label,icon],index)=><button key={label} type="button" aria-pressed={gear===!!index} onClick={()=>{wear(!!index);filter("");select(null)}}>
            <img src={icon} width="26" height="26" alt=""/><span>{label}</span>
          </button>)}</nav>
          {gear ? <div className="kit">
            <div className="kit-figure"><span className="kit-silhouette" aria-label="Силуэт экипировки">{inventoryArt("equipment_body_silhouette")&&<img src={inventoryArt("equipment_body_silhouette")} alt=""/>}</span></div>
            {Object.entries(slots).map(([id,name],index)=>{
              const item=items.find(i=>i.equipped_slot===id);
              return <button key={id} type="button" data-slot={id} aria-label={name+" · "+(item?.name||"пусто")} aria-pressed={slot===id} onClick={()=>{filter(slot===id?"":id);select(slot===id?null:item?.id||null)}}>
                {item?<Goods code={item.template_code} name={item.name}/>:<AtlasCell cell={index}/>}<span>{name}</span>
              </button>
            })}
          </div>:<div className="pack-art"><img src="/assets/057/pack.png" alt=""/><strong>{gridTitle}</strong><small>{items.reduce((n,i)=>n+i.quantity,0)} шт.</small></div>}
          {gear&&<div className="slot-caption">{gridTitle}{slot&&<button onClick={()=>{filter("");select(null)}}>Все вещи</button>}</div>}
          {!gear&&<><nav className="inv080-categories" aria-label="Категория предметов">
            {["",...Array.from(new Set(items.map(categoryOf)))].map(c=><button type="button" key={c} aria-pressed={category===c} onClick={()=>{setCategory(c);select(null)}}>
              <Goods code={({HUNT_TROPHY:"wolf_fang",RESOURCE:"dry_branch",WEAPON:"knotted_cudgel",ARMOR:"bast_lapti",TOOL:"bone_hook",CONSUMABLE:"field_wrap"} as Record<string,string>)[c]||"chest"}/><small>{categories[c]??(c||"Все вещи")}</small>
            </button>)}
          </nav>
          <label className="inv080-sort">Сортировка <select value={sort} onChange={e=>setSort(e.target.value)}>
            <option value="original">Как в сумке</option><option value="name">По названию</option><option value="quantity">По количеству</option>
          </select></label></>}
          {!!visible.length&&<div className="pack-grid">{visible.map(tile)}</div>}
          {!visible.length && <p>{gear?"Нет подходящих вещей":"В мешке пусто"}</p>}
          {current && [current].map((item) => {
              const title = isHuntTrophy(item)?<HuntTrophyMark code={item.template_code} name={item.genetics.custom_name||item.name}/>:<Goods code={item.template_code} name={item.genetics.custom_name||item.name} rarity={item.rarity}/>;
              const equippable = Boolean(slotOf(item));
              const salvageable =
                (item.category === "WEAPON" || item.category === "ARMOR" || item.category === "TOOL") &&
                !item.equipped_slot;
              return (
                <div
                  key={item.id} ref={inspection} className="inspect-item" role="region" aria-label="Карточка предмета"
                >
                  <div className="item-note-heading inv081-item-heading">
                    <div className="item-note-title">
                      <strong className={`rarity-${item.rarity}`}>{title} {item.quantity > 1 ? `×${item.quantity}` : ""}</strong>
                      {item.equipped_slot && <small className="worn-mark">Надето</small>}
                    </div>
                    <button className="fold-item" type="button" aria-label="Свернуть описание" title="Свернуть описание" onClick={()=>select(null)}>
                      <svg aria-hidden="true" viewBox="0 0 24 24"><path d="m6 15 6-6 6 6"/></svg>
                    </button>
                  </div>
                  {item.template_code==="ash_dust"?<p className="item-note-summary">Сырьё для починки некоторых вещей.</p>:
                    item.category==="RESOURCE"&&<p className="item-note-summary">Ремесленный материал</p>}
                  <ItemInfo item={item} items={items}/>
                  {equippable && item.max_durability > 0 && (
                    <div style={{ fontSize: 14, opacity: 1, marginTop: 2 }}>
                      Качество {item.quality_score} · Прочность <Gauge type="wear" value={item.durability} max={item.max_durability}/>
                    </div>
                  )}
                  {item.genetics.perks && item.genetics.perks.length > 0 && (
                    <div style={{ fontSize: 11.5, color: "#7bc47f", marginTop: 2 }}>
                      Ген: {item.genetics.perks.map((p) => p.name).join(", ")}
                    </div>
                  )}
                  {(equippable || salvageable) && (
                    <div className="inv081-item-actions">
                      {equippable && item.durability<item.max_durability && <Maintain item_id={item.id}/>}
                      {equippable && (
                        <button
                          type="button"
                          className="iron-btn"
                          disabled={busy||(!item.equipped_slot&&item.durability<=0)} onClick={() => void perform(()=>toggleEquip(item.id, !item.equipped_slot))}
                        >
                          {item.equipped_slot ? "Снять" : "Надеть"}
                        </button>
                      )}
                      {salvageable && (
                        <button
                          type="button"
                          className="iron-btn"
                          disabled={busy} onClick={() => void perform(()=>salvageItem(item.id))}
                        >
                          На утиль
                        </button>
                      )}
                    </div>
                  )}
                </div>
              );
            })}

        </div>
      </div>
    </div>
  );
};
/* 4. Общий ларь и коллективный вклад в Схрон (Шаг 4 -> 5 обучения) */
export const ChestModal: React.FC = () => {
  const snapshot = useGameStore((s) => s.snapshot);
  const setActiveModal = useGameStore((s) => s.setActiveModal);
  const contributeCommunity = useGameStore((s) => s.contributeCommunity);
  if (!snapshot) return null;
  const { hut, me } = snapshot;
  return (
    <div className="modal-backdrop" onClick={() => setActiveModal("NONE")}>
      <div className="oak-modal inv080 inv080-chest" data-inventory-art={inventoryTheme} role="dialog" aria-modal="true" aria-label="Общий ларь" onClick={(e) => e.stopPropagation()}>
        <button type="button" aria-label="Закрыть" className="wax-close" onClick={() => setActiveModal("NONE")}>
          ✕
        </button>
        <div className="birch-card">
          <header className="chest-head"><img className="coffer-art" alt="" src="/assets/071/e2-chest-open.webp"/>
            <h2 className="modal-title">Общий ларь</h2></header>
          {me.onboarding_step>=5?<Community chest/>:<Stock/>}
          {me.onboarding_step === 4 ? (
            <>
              <p style={{ fontSize: 12.5, lineHeight: 1.4 }}>
                Выбери, куда вложить <strong>1 Ржавый гвоздь</strong> на благо всей артели из 10
                жильцов:
              </p>
              <button
                type="button"
                className="iron-btn"
                onClick={() => void contributeCommunity("DOOR")}
              >
                🛡️ Укрепить Дубовую дверь (+прочность к ночи)
              </button>
              <button
                type="button"
                className="iron-btn"
                onClick={() => void contributeCommunity("BUTCHERY")}
              >
                ⛏️ Вложить в расчистку Мясницкого погреба (Ярус −2)
              </button>
            </>
          ) : (
            <p style={{ margin: 0, fontSize: 12.5 }}>
              Журнал и развитие избы — в общине.
            </p>
          )}
        </div>
      </div>
    </div>
  );
};
/* 5. Береста: книга загадок, характер и летопись выжившего */
export {ChronicleBookModal} from "./Chronicle";
