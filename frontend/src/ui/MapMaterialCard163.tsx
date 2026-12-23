import {useEffect,useMemo,useRef} from "react";
import {Goods} from "./Artwork";
import {GameButton,GameHeading,GameMedallion} from "./GameUi096";
import {MaterialSource160} from "./RecipeTracking160";
import {useGameStore} from "../store/useGameStore";
import {TravelIcon} from "./TrailIcon095";
import {materialUses163} from "./mapMaterials163";
import {displayRarity,rarityLabel160} from "./rarity160";
import "./world163.css";

const emptyItems:NonNullable<ReturnType<typeof useGameStore.getState>["snapshot"]>["me"]["inventory"]=[];
export function MapMaterialCard163({item,location,bagQty,close,trade=false,context}:{item:{code:string;name:string};location:string;bagQty?:number;close:()=>void;trade?:boolean;context?:"community"}){
 const ref=useRef<HTMLDialogElement>(null);
 const inventory=useGameStore(s=>s.snapshot?.me.inventory??emptyItems);
 const book=useGameStore(s=>s.craftingBook),status=useGameStore(s=>s.craftingBookStatus),load=useGameStore(s=>s.loadCraftingBook);
 const level=useGameStore(s=>s.snapshot?.rooms.find(r=>r.room_code==="cellar_1")?.is_unlocked?s.snapshot?.rooms.find(r=>r.room_code==="cellar_1")?.stations?.workbench??1:0);
 const held=inventory.filter(i=>i.template_code===item.code&&i.quantity>0&&!i.equipped_slot);
 const rarity=Array.from(new Set(held.map(i=>displayRarity(i)).filter(Boolean)));
 const quantity=held.reduce((n,i)=>n+i.quantity,0),uses=useMemo(()=>materialUses163(status==="ready"?book:undefined,item.code,level),[book,status,item.code,level]);
 useEffect(()=>{
  const d=ref.current,origin=document.activeElement;
  if(d&&!d.open)d.showModal();
  // Only an explicit tap opens the signed recipe book; share the existing
  // request/cache and never issue a mutation or a polling loop.
  void load();
  return()=>{if(d?.open)d.close();if(origin instanceof HTMLElement&&origin.isConnected)origin.focus({preventScroll:true});};
 },[load]);
 return <dialog ref={ref} className="world163-material-card" aria-label={"Материал: "+item.name} data-map-resource-card163={item.code}
  onCancel={e=>{e.preventDefault();e.stopPropagation();close();}} onClick={e=>{if(e.target===e.currentTarget)close();}}>
  <article>
   <GameHeading title={item.name} eyebrow={(context==="community"?"Вклад · ":trade?"Для обмена · ":"Находки · ")+location} className="world163-material-heading"
      art={<Goods code={item.code} name={item.name} rarity={held[0]?.display_rarity??held[0]?.rarity}/>} >
      <GameMedallion autoFocus aria-label={context==="community"?"Назад к общине":trade?"Назад к лавке":"Закрыть сведения о материале"} icon={<TravelIcon name="close"/>} onClick={close}/>
   </GameHeading>
   <p className="world163-material-role">{held.some(i=>i.category==="RESOURCE")||uses.recipes.length||uses.repair?"Ремесленный материал":held.some(i=>i.category==="QUEST")?"Находка в рюкзаке":"Возможная находка"} <span className="world163-material-rarity" data-map-resource-rarity163> · {rarity.length?"Редкость в рюкзаке: "+rarity.map(r=>rarityLabel160(r)).join(" · "):"Редкость пока неизвестна"}</span></p>
   <section aria-label="Запас материала" className="world163-stock">
    <strong>В рюкзаке</strong><b data-map-resource-amount163>{quantity}</b>
    {bagQty!==undefined&&<><strong>Добыча этого похода</strong><b>{bagQty}</b></>}
   </section>
   {!trade&&!context&&<p className="world163-caution">Добыча не гарантирована.</p>}
   <section className="world163-material-use" aria-label="Применение в ремесле">
    <h3>Где пригодится</h3>
    {status==="loading"||status==="idle"?<p role="status">Листаем книгу рецептов…</p>:
     status==="error"?<><p>Книга рецептов не загрузилась.</p><GameButton type="button" onClick={()=>void load(true)}>Повторить</GameButton></>:
     <>{uses.recipes.length>0?<ul>{uses.recipes.slice(0,2).map(row=><li key={row.name}><span>{row.name}</span><b>×{row.quantity}</b></li>)}</ul>:
       <p>В известных рецептах пока не отмечен.</p>}
      {uses.recipes.length>2&&<details className="world179ux-recipes"><summary>Ещё рецептов: {uses.recipes.length-2}</summary><ul>{uses.recipes.slice(2).map(row=><li key={row.name}><span>{row.name}</span><b>×{row.quantity}</b></li>)}</ul></details>}
      {uses.repair&&<p>Применяется для починки снаряжения.</p>}</>}
   </section>
   <MaterialSource160 code={item.code} initiallyOpen/>

  </article>
 </dialog>;
}
