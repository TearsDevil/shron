import {useEffect,useMemo,useRef,useState} from "react";
import type {PeddlerOffer168} from "../types/game";
import {gameApi} from "../api/client";
import {useForeground136} from "../lifecycle/foreground136";
import {useGameStore} from "../store/useGameStore";
import {Goods,itemName} from "./Artwork";
import {Action681 as GameButton} from "./gameKit681/Action681";
import {Frame681,Slot681,Plate681} from "./gameKit681/GameKit681";
import {GameNotice,GameRarity} from "./GameUi096";
import {RecipeComparison160} from "./Workshop160";
import {MapMaterialCard163} from "./MapMaterialCard163";
import {RecipeTracking160,useTrackedRecipe160} from "./RecipeTracking160";
import {finishTracked160} from "../workshop160/tracking";
import "../styles/workshop160.css";
import "../styles/peddler168.css";
import "./community702a.css";

const groups=[
 ["all","Все товары"],["basic","Основные"],["rotating","Сменные"],["regional","Местные"],["rare","Редкости"],["trust","Особый обмен"],
] as const;
type Group=typeof groups[number][0];
const regionNames={home:"Схрон",mire:"Гнилая Топь",ridge:"Сухой Кряж"};
const fallbackKind=(offer:PeddlerOffer168):Exclude<Group,"all">=>offer.kind??(offer.rare?"rare":offer.region&&offer.region!=="home"?"regional":"basic");
function knownRiddle(code:string,me:NonNullable<ReturnType<typeof useGameStore.getState>["snapshot"]>["me"]){
 return code.startsWith("riddle_")&&(me.inventory.some(i=>i.template_code===code&&i.category==="RIDDLE"&&i.quantity>0)||me.unlocked_recipes.includes(code.slice(7)));
}
function remainingMinutes(value?:string){
 const m=value?.match(/^(\d+):(\d+)/);return m?Number(m[1])*60+Number(m[2]):null;
}
function useCountdown(value?:string){
 const [minutes,setMinutes]=useState(()=>remainingMinutes(value));
 const foreground=useForeground136();
 useEffect(()=>{
  const initial=remainingMinutes(value),started=Date.now();
  let timer:number|undefined;
  const tick=()=>{
   if(timer!==undefined)clearTimeout(timer);
   if(initial===null)return;
   const remaining=Math.max(0,initial-Math.floor((Date.now()-started)/60000));
   setMinutes(remaining);
   if(foreground&&remaining>0)timer=window.setTimeout(tick,60000);
  };
  tick();document.addEventListener("visibilitychange",tick);
  return()=>{document.removeEventListener("visibilitychange",tick);if(timer!==undefined)clearTimeout(timer);};
 },[value,foreground]);
 return minutes===null?"С рассветом меняются предложения":minutes===0?"Пора обновить лавку":`До смены: ${Math.floor(minutes/60)} ч ${minutes%60} мин`;
}
export function Peddler168({busy,feedback,purchase}:{busy:boolean;feedback:string;purchase:(code:string,stock:number)=>Promise<void>}){
 const snapshot=useGameStore(s=>s.snapshot!);
 const token=useGameStore(s=>s.token);
 const foreground=useForeground136();
 useEffect(()=>{
  if(!foreground||!token)return;
  const controller=new AbortController();
  void gameApi.getSnapshot(token,controller.signal).then(fresh=>{
   if(!controller.signal.aborted)useGameStore.getState().publishSnapshot223(fresh);
  }).catch(()=>{});
  return()=>controller.abort();
 },[foreground,token]);
 const {hut,me}=snapshot;
 const tracked=useTrackedRecipe160();
 const book=useGameStore(s=>s.craftingBook);
 const loadBook=useGameStore(s=>s.loadCraftingBook);
 const [affordable,filterAffordable]=useState(false);
 const [group,chooseGroup]=useState<Group>("all");
 const [selected,select]=useState<string|null>(null);
 const [source,showSource]=useState<string|null>(null);
 const pane=useRef<HTMLElement>(null);
 useEffect(()=>{pane.current?.scrollIntoView({block:"start",behavior:"instant"});},[selected]);
 const [lastPurchase,setLastPurchase]=useState<string|null>(null);
 const offers=useMemo(()=>Object.entries(hut.peddler_stock),[hut.peddler_stock]);
 const offer=selected?hut.peddler_stock[selected]:undefined;
 const countdown=useCountdown(hut.msk_countdown);
 const already=!!selected&&knownRiddle(selected,me);
 const purse=(row:PeddlerOffer168)=>row.owned??hut.bulk_deposit_materials?.[row.price_code]??0;
 const available=offer?purse(offer):0;
 const required=offer?.price_qty??0,shortage=Math.max(0,required-available);
 const payName=offer?itemName(offer.price_code):"";
 const meta=offer?.item;
 const rarity=meta?.rarity??offer?.rarity??(!offer?.kind?"COMMON":undefined);
 const art=meta?.art_code??selected??"";
 const actualCategory=meta?.category??offer?.reward_category;
 const grouped=offers.filter(([,row])=>group==="all"||fallbackKind(row)===group).sort((a,b)=>Number(!!b[1].rare)-Number(!!a[1].rare));
 const inReach=grouped.filter(([code,row])=>row.stock>0&&!row.locked_reason&&!knownRiddle(code,me)&&purse(row)>=row.price_qty);
 const visible=affordable?inReach:grouped;
 const special=offers.filter(([,row])=>row.rare&&row.stock>0&&!row.locked_reason).length;
 // Suggest only an actual visible, affordable current-day offer and keep
 // a small emergency reserve; this is advice, never an automatic purchase.
 const shortages=["bast","rags"].filter(code=>{
   const row=hut.peddler_stock[code];
   return !!hut.bulk_deposit_materials&&!!row&&row.stock>0&&!row.locked_reason&&row.price_code==="dry_branch"&&
     (row.owned??hut.bulk_deposit_materials?.dry_branch??0)>=row.price_qty+5&&
     (hut.bulk_deposit_materials?.[code]??0)<2;
 });
 const selectedId=selected?"trade168:"+selected:null;
 const pendingTitle=selectedId&&tracked?.recipeId===selectedId;
 useEffect(()=>{if(meta?.slot)void loadBook();},[meta?.slot,loadBook]);
 useEffect(()=>{
   // When a purchase has returned successfully and the server quantity/stock
   // has changed, remove only this trade's collection goal, not a tracked recipe.
   if(lastPurchase&&feedback.startsWith("Получено:")){
    finishTracked160(me.id,"trade168:"+lastPurchase);setLastPurchase(null);
   }
 },[feedback,lastPurchase,me.id]);
 const note=actualCategory==="RIDDLE"?"Береста поможет изучить рецепт на верстаке.":actualCategory==="CONSUMABLE"?"Расходуется в подходящей игровой ситуации.":actualCategory==="RESOURCE"?"Материал для ремесла.":undefined;
 return <section className="peddler168 market698 market702a" aria-label="Лавка коробейника" aria-busy={busy} ref={pane}>
   <header className="market702a-stall" aria-label="Прилавок коробейника">
    <div className="market702a-scene" aria-hidden="true"><img src="/assets/042/basket.webp" alt=""/><img src="/assets/shron217-private/props/firewood.webp" alt=""/></div>
    <Plate681 className="market702a-name">Бродячий коробейник</Plate681>
    <div className="peddler168-time"><span>День {hut.day_number} · {offers.length} предложений</span><span>{countdown}</span>{special>0&&<span className="peddler168-rare-mark">Редкое в продаже · {special}</span>}</div>
   </header>
   {feedback&&!offer&&<GameNotice className="peddler168-reaction">Коробейник: {feedback.startsWith("Получено:")?`«По рукам. ${feedback}»`:feedback}</GameNotice>}
   {!offer&&shortages.length>0&&<GameNotice>«Вижу, хвороста у тебя хватает. Не обязательно идти за каждым клочком снова». {shortages.map(code=><GameButton key={code} tone="quiet" disabled={busy} onClick={()=>{select(code);setLastPurchase(null);}}>Посмотреть обмен: {itemName(code)}</GameButton>)}</GameNotice>}
   {!offer||!selected?<><details className="peddler168-filter"><summary>Раздел · {groups.find(([id])=>id===group)?.[1]}</summary><div role="group" aria-label="Разделы лавки">{groups.map(([id,label])=><GameButton key={id} aria-pressed={id===group} onClick={e=>{chooseGroup(id);const d=e.currentTarget.closest("details");if(d)d.open=false;}}>{label} · {id==="all"?offers.length:offers.filter(([,row])=>fallbackKind(row)===id).length}</GameButton>)}</div></details>
    <GameButton className="market698-filter" aria-pressed={affordable} onClick={()=>filterAffordable(!affordable)}>
     {affordable?"Показать весь раздел":"По карману · "+inReach.length}
    </GameButton>
    {!visible.length&&<p role="status">{affordable&&grouped.length?"Сейчас обменять нечего. Открой весь раздел, чтобы узнать цену.":"В этом разделе сегодня ничего нет."}</p>}
    <h3 className="market702a-shelf-heading">На прилавке <small>{visible.length} предложений</small></h3>
    <div className="peddler168-list market702a-shelf">{visible.map(([code,row])=>{
      const known=knownRiddle(code,me);
      const lack=Math.max(0,row.price_qty-purse(row));
      const level=row.item?.rarity??row.rarity;
      const status=known?"Уже известно":row.locked_reason?"Особое условие":row.stock<1?"Раскупили":lack?"Не хватает "+lack:"В наличии · "+row.stock;
      return <Slot681 key={code} rarity={level} count={row.quantity??1} data-peddler168-offer={code} className="market702a-offer" data-ready={!known&&!row.locked_reason&&row.stock>0&&!lack}
       aria-label={row.name+" · "+row.price_qty+" × "+itemName(row.price_code)+" · "+status} onClick={()=>{select(code);setLastPurchase(null);}}
       caption={<><strong>{row.name}</strong><span className="market702a-shelf-price"><Goods code={row.price_code}/><b>{row.price_qty} × {itemName(row.price_code)}</b></span><small>{status}</small></>}>
       <Goods code={code} artCode={row.item?.art_code} category={row.item?.category??row.reward_category} variant={code} name={row.name} rarity={level} defer/>
      </Slot681>;
    })}</div>
   </>:<article className="peddler168-detail" aria-label={offer.name} data-peddler168-detail={selected}>
    <GameButton className="peddler168-back" onClick={()=>{select(null);showSource(null);}}>‹ Все предложения</GameButton>
    <div className="market702a-quote"><section className="peddler168-detail-head" aria-label="Получишь"><h3>Получишь</h3>{actualCategory==="RESOURCE"?<GameButton className="peddler168-item-info" aria-label={"Применение и источники: "+offer.name} onClick={()=>showSource(selected)}><Goods code={selected} artCode={art} category={actualCategory} variant={selected} name={offer.name} rarity={rarity}/></GameButton>:<Goods code={selected} artCode={art} category={actualCategory} variant={selected} name={offer.name} rarity={rarity}/>}
     <div><GameRarity code={rarity}/><small>{offer.region?regionNames[offer.region]:"Схрон"} · {groups.find(([id])=>id===fallbackKind(offer))?.[1]}</small><b>Осталось: {offer.stock}</b><span>Количество: {offer.quantity??1}</span></div></section><section className="market702a-give" aria-label="Отдашь"><h3>Отдашь</h3><Goods code={offer.price_code}/><strong>×{required} · {payName}</strong><small>В сумке: <b data-peddler168-owned>{available}</b></small>{shortage>0&&<small className="market702a-lack">Не хватает: <b data-peddler168-shortage>{shortage}</b></small>}</section></div>
    {meta?.description||offer.description?<p>{meta?.description??offer.description}</p>:null}
    {(meta?.purpose??offer.purpose??(!meta?.description&&!offer.description?note:undefined))&&<p className="peddler168-purpose">{meta?.purpose??offer.purpose??note}</p>}
    {meta?.slot&&<RecipeComparison160 productLabel="В лавке" stats={meta.stats??{}} slot={meta.slot} items={me.inventory} wornStats={book?.worn_stats161}
      product={{name:offer.name,art,variant:selected,rarity,durability:meta.durability,trait169:meta.trait169}}/>}
    <Frame681 tone="leather" className="peddler168-price" aria-label="Цена обмена">
     <h3>Материал обмена</h3>
     <GameButton className="peddler168-material" data-peddler168-source={offer.price_code} onClick={()=>showSource(offer.price_code)}><Goods code={offer.price_code}/><span>×{required}<small>Где добыть?</small></span></GameButton>

     {!shortage&&!already&&!offer.locked_reason&&offer.stock>0&&<p className="market698-left">После обмена останется {available-required} × {payName}</p>}
     {(shortage>0||pendingTitle)&&selectedId&&<RecipeTracking160 recipeId={selectedId} name={offer.name} needs={[{code:offer.price_code,quantity:required}]}/>}
    </Frame681>
    {offer.locked_reason&&<GameNotice>{offer.locked_reason}</GameNotice>}
    {already&&<GameNotice>Уже известно. Повторный обмен не нужен.</GameNotice>}
    {offer.stock===0&&<GameNotice>Раскупили. Выбери другой товар.</GameNotice>}
    {feedback&&<GameNotice className="peddler168-reaction">Коробейник: {feedback.startsWith("Получено:")?`«По рукам. ${feedback}»`:feedback}</GameNotice>}
    <GameButton tone="primary" data-peddler168-buy={selected} disabled={busy||!token||already||!!offer.locked_reason||shortage>0||offer.stock<1} onClick={()=>{setLastPurchase(selected);void purchase(selected,offer.stock);}}>{busy?"Подожди…":already?"Уже известно":offer.stock<1?"Раскупили":offer.locked_reason?"Обмен недоступен":shortage?"Нужно ещё "+shortage+" × "+payName:"Обменять · "+required+" × "+payName}</GameButton>
   </article>}
   {source&&<MapMaterialCard163 item={{code:source,name:itemName(source)}} location="Коробейник" trade close={()=>showSource(null)}/>}
 </section>;
}
