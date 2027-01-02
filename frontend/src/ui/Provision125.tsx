import {createPortal} from "react-dom";
import {useEffect,useRef,useState} from "react";
import {gameApi} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {CraftingBook} from "../types/game";
import {Goods,itemName} from "./Artwork";
import {RecipeCards220,RecipeDetailBack220,RecipeMaterialRows220,revealRecipe220} from "./RecipeCards220";
import {Art220} from "./Art220";
import {GameButton,GameConfirm,GameNotice} from "./GameUi096";

import {MaterialSource160,RecipeTracking160} from "./RecipeTracking160";
import {finishTracked160} from "../workshop160/tracking";
import {FavoriteButton160,type WorkshopReceipt160} from "./Workshop160";

export function Provision125({book,disabled,lock,expanded=false,onResult,favorites=new Set<string>(),toggleFavorite=()=>{},favoriteOnly=false,focusRecipe,recipeIds,onChooseRecipe,onBackRecipe,actionDock}:{
 book:CraftingBook;disabled:boolean;lock:(v:boolean)=>void;expanded?:boolean;onResult?:(r:WorkshopReceipt160)=>void;
 favorites?:ReadonlySet<string>;toggleFavorite?:(key:string)=>void;favoriteOnly?:boolean;focusRecipe?:string;recipeIds?:readonly string[];onChooseRecipe?:(id:string)=>void;onBackRecipe?:()=>void;actionDock?:HTMLElement|null;
}){
  const [picked,select]=useState(focusRecipe??"");
  const [confirm,setConfirm]=useState(false);
  const [receipt,setReceipt]=useState("");
  const pending=useRef(false);
  const all=(book.workshop125?.recipes??[]).filter(r=>(recipeIds?recipeIds.includes(r.id):!r.floor172&&!r.floor174)&&(!favoriteOnly||favorites.has("supply:"+r.id)));
  const row=all.find(r=>r.id===picked);
  useEffect(()=>{select(focusRecipe??"");setConfirm(false)},[focusRecipe]);
  const trophies=row?.cost.filter(i=>i.code.startsWith("hunt_trophy_"))??[];
  const shortfalls=row?.cost.filter(m=>m.have<m.quantity)??[];
  const dockReason=shortfalls.length===1?"Не хватает: "+itemName(shortfalls[0].code,shortfalls[0].name)+" ×"+(shortfalls[0].quantity-shortfalls[0].have):shortfalls.length>1?"Не хватает сырья ("+shortfalls.length+")":row?.lock;
  async function prepare(){
    const s=useGameStore.getState();
    if(disabled||pending.current||!row?.ready||!s.token)return;
    pending.current=true;
    lock(true);
    setConfirm(false);
    setReceipt("");
    try{
      const data=await gameApi.prepareProvisions(s.token,row.id,book.inventory_version);
      useGameStore.getState().publishSnapshot223(data.snapshot);
      const item=data.result.items[0];
      if(item){
        finishTracked160(data.snapshot.me.id,"supply:"+row.id);
        setReceipt("В рюкзаке: "+item.name+" ×"+data.result.items.reduce((sum,it)=>sum+it.quantity,0));
        onResult?.({item,text:"Готово · в рюкзаке",kind:"herbs"});
      }
    }catch(e){s.showToast((e as Error).message)}
    finally{
      await s.loadCraftingBook(true);
      pending.current=false;
      lock(false);
    }
  }
  return <section className="provisions125" aria-label="Рецепты припасов">
    {!row&&!(onBackRecipe&&focusRecipe)&&<RecipeCards220 compact={!!onChooseRecipe} label={all.some(r=>r.floor174)?"Выплавка и ковка":"Припасы и трофеи"} cards={all.map(r=>({id:r.id,name:r.name,art:r.output,materials:r.cost,ready:r.ready,reason:r.lock}))}
      busy={disabled} onChoose={id=>{select(id);setConfirm(false);setReceipt("");if(onChooseRecipe)onChooseRecipe(id);else revealRecipe220();}} empty={favoriteOnly?"Здесь будут избранные припасы.":"Нет доступных рецептов этой станции."}/>}
    {!row&&onBackRecipe&&focusRecipe&&<p role="status">Этот чертёж больше не доступен. Вернись к рецептам.</p>}
    {row&&<div className="bench-tutorial recipe220-detail" aria-label="Выбранный рецепт припасов">
      {!onBackRecipe&&<RecipeDetailBack220 busy={disabled} back={()=>{select("");setConfirm(false);setReceipt("");revealRecipe220();}}/>}
      <header className="bench-product"><Goods code={row.output} name={row.outputName}/> ×{row.quantity}<h3>{row.name}</h3>
        <p>{row.output==="bell277"?"По образцу с гусиного моста. В дорожной засаде отвлечёт погоню за 3 силы. Бубенец останется на тропе.":row.output==="steam277"?"По совету из бани. На привале с веткой вернёт до 12 здоровья. Кровотечение не остановит.":row.stats.heal?"Восстанавливает здоровье: +"+row.stats.heal:row.stats.energy?"Восстанавливает силы: +"+row.stats.energy:row.floor172||row.floor174||row.materialOutput?"Материал для ремесла":row.stats.antidote?"Снимает отравление":"Расходный предмет"}</p>
      </header>
      <RecipeMaterialRows220 rows={row.cost} label="Материалы для припасов" renderSource={m=><MaterialSource160 code={m.code}/>}/>
      {row.lock?<p>{row.lock}</p>:row.resident?<p>По рецепту: {row.resident}</p>:null}
      {row.practice132&&<p data-recipe-practice-132>{row.practice132.name}
        {row.practice132.xp>0?" · опыт за изготовление +"+row.practice132.xp:" · высший ранг"}</p>}
      <div className="workshop160-recipe-tools"><FavoriteButton160 id={"supply:"+row.id} favorites={favorites} toggle={toggleFavorite} busy={disabled}/>
       <RecipeTracking160 recipeId={"supply:"+row.id} name={row.name} needs={row.cost.map(({code,quantity})=>({code,quantity}))}/></div>
      {actionDock?createPortal(<div className="wb-r1-confirm">{dockReason&&<small className="wb-r1-dock-reason" role="status">{dockReason}</small>}<GameButton tone="primary" icon={<Art220 name={row.floor174?"craft":"cook"}/>} className="iron-btn bench-submit art220-craft-button" disabled={disabled||!row.ready}
        onClick={()=>trophies.length?setConfirm(true):void prepare()}>{row.floor174?"Обработать металл":"Приготовить"}</GameButton></div>,actionDock):<GameButton tone="primary" icon={<Art220 name={row.floor174?"craft":"cook"}/>} className="iron-btn bench-submit art220-craft-button" disabled={disabled||!row.ready}
        onClick={()=>trophies.length?setConfirm(true):void prepare()}>{row.floor174?"Обработать металл":"Приготовить"}</GameButton>}
      {confirm&&<GameConfirm title="Пустить трофей в дело?" description={trophies.map(m=>m.name+" ×"+m.quantity).join(", ")+". Трофей будет израсходован."}
        ok="Приготовить" busy={disabled} onCancel={()=>setConfirm(false)} onConfirm={()=>void prepare()}/>}
      {receipt&&<div role="status"><GameNotice tone="quiet">{receipt}</GameNotice></div>}
    </div>}
  </section>;
}
