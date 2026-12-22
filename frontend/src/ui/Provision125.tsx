import {useRef,useState} from "react";
import {gameApi} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import type {CraftingBook} from "../types/game";
import {Goods} from "./Artwork";
import {GameButton,GameConfirm,GameNotice} from "./GameUi096";
import {HuntTrophyMark} from "./HuntTrophy088";
import {MaterialSource160,RecipeTracking160} from "./RecipeTracking160";
import {finishTracked160} from "../workshop160/tracking";
import {FavoriteButton160,type WorkshopReceipt160} from "./Workshop160";

export function Provision125({book,disabled,lock,expanded=false,onResult,favorites=new Set<string>(),toggleFavorite=()=>{},favoriteOnly=false,focusRecipe,recipeIds}:{
 book:CraftingBook;disabled:boolean;lock:(v:boolean)=>void;expanded?:boolean;onResult?:(r:WorkshopReceipt160)=>void;
 favorites?:ReadonlySet<string>;toggleFavorite?:(key:string)=>void;favoriteOnly?:boolean;focusRecipe?:string;recipeIds?:readonly string[];
}){
  const [picked,select]=useState(focusRecipe??"");
  const [confirm,setConfirm]=useState(false);
  const [receipt,setReceipt]=useState("");
  const pending=useRef(false);
  const all=(book.workshop125?.recipes??[]).filter(r=>(recipeIds?recipeIds.includes(r.id):!r.floor172&&!r.floor174)&&(!favoriteOnly||favorites.has("supply:"+r.id)));
  const row=all.find(r=>r.id===picked)??all.find(r=>r.ready)??all[0];
  if(!row)return null;
  const trophies=row.cost.filter(i=>i.code.startsWith("hunt_trophy_"));
  async function prepare(){
    const s=useGameStore.getState();
    if(disabled||pending.current||!row?.ready||!s.token)return;
    pending.current=true;
    lock(true);
    setConfirm(false);
    setReceipt("");
    try{
      const data=await gameApi.prepareProvisions(s.token,row.id,book.inventory_version);
      useGameStore.setState({snapshot:data.snapshot});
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
  return <details className="bench-extra provisions125" open={expanded||undefined}>
    <summary><img src="/assets/041/knot.webp" alt="" decoding="async"/>{row.floor174?"Выплавка и ковка":"Припасы и трофеи"}</summary>
    <div className="bench-tutorial">
      <label>{row.floor174?"Способ обработки":"Способ приготовления"}
        <select aria-label="Способ приготовления" value={row.id} disabled={disabled} onChange={e=>{select(e.target.value);setConfirm(false)}}>
          {all.map(r=><option key={r.id} value={r.id}>{r.name}{r.lock?" · закрыто":r.ready?" · готово":""}</option>)}
        </select>
      </label>
      <p><Goods code={row.output} name={row.outputName}/> ×{row.quantity}
        {row.stats.heal?" · здоровье +"+row.stats.heal:row.stats.energy?" · силы +"+row.stats.energy:row.floor172||row.floor174?" · материал для ремесла":" · снимает яд"}
      </p>
      <ul className="ingredients" aria-label="Материалы для припасов">
        {row.cost.map(i=><li key={i.code} data-missing={i.have<i.quantity}>
          {i.code.startsWith("hunt_trophy_")?<HuntTrophyMark code={i.code} name={i.name}/>:<Goods code={i.code} name={i.name}/>}
          <small>{i.have<i.quantity?"Не хватает · ":""}{i.have} / {i.quantity}</small>
          {i.have<i.quantity&&<MaterialSource160 code={i.code}/>}
        </li>)}
      </ul>
      {row.lock?<p>{row.lock}</p>:row.resident?<p>По рецепту: {row.resident}</p>:null}
      {row.practice132&&<p data-recipe-practice-132>{row.practice132.name}
        {row.practice132.xp>0?" · опыт за изготовление +"+row.practice132.xp:" · высший ранг"}</p>}
      <div className="workshop160-recipe-tools"><FavoriteButton160 id={"supply:"+row.id} favorites={favorites} toggle={toggleFavorite} busy={disabled}/>
       <RecipeTracking160 recipeId={"supply:"+row.id} name={row.name} needs={row.cost.map(({code,quantity})=>({code,quantity}))}/></div>
      <GameButton tone="primary" className="iron-btn" disabled={disabled||!row.ready}
        onClick={()=>trophies.length?setConfirm(true):void prepare()}>{row.floor174?"Обработать металл":"Приготовить"}</GameButton>
      {confirm&&<GameConfirm title="Пустить трофей в дело?" description={trophies.map(m=>m.name+" ×"+m.quantity).join(", ")+". Трофей будет израсходован."}
        ok="Приготовить" busy={disabled} onCancel={()=>setConfirm(false)} onConfirm={()=>void prepare()}/>}
      {receipt&&<div role="status"><GameNotice tone="quiet">{receipt}</GameNotice></div>}
    </div>
  </details>;
}
