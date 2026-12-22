import {useState,useMemo} from "react";
import {useGameStore} from "../store/useGameStore";
import {TravelIcon} from "./TrailIcon095";
import {itemName} from "./Artwork";
import {GameButton} from "./GameUi096";
import {accessibleSources160,trackRecipe160,useTrackedRecipe160,useSourceIndex160,useAdmission160,needProgress160,type Need160,type TrackedRecipe160} from "../workshop160/tracking";
import "./recipeTracking160.css";

export {useTrackedRecipe160} from "../workshop160/tracking";
export function RecipeTracking160({recipeId,name,needs}:{recipeId:string;name:string;needs:Need160[]}){
 const viewer=useGameStore(s=>s.snapshot?.me.id);
 const tracked=useTrackedRecipe160();
 if(!viewer||!needs.length)return null;
 const active=tracked?.recipeId===recipeId;
 const trade=recipeId.startsWith("trade168:")||recipeId.startsWith("needs170:");
 return <GameButton className="recipe160-track-button" type="button" aria-pressed={active}
  data-recipe-track160={recipeId} icon={<TravelIcon name="map"/>}
  onClick={()=>trackRecipe160(viewer,active?null:{recipeId,name,needs})}>
  {active?"Не отслеживать":trade?"Отслеживать материалы":"Отслеживать рецепт"}
 </GameButton>;
}
const materialTimes:Record<string,string>={day:"день",dusk:"сумерки",night:"ночь",dawn:"рассвет"};
const huntTitle=(isTrophy:boolean)=>isTrophy?"Редкий трофей за победу":"Добыча за победу на охоте";
export function MaterialSource160({code,initiallyOpen=false}:{code:string;initiallyOpen?:boolean}){
 const [open,setOpen]=useState(initiallyOpen);
 const {index,failed,retry}=useSourceIndex160(open);
 const admission=useAdmission160();
 const stock=useGameStore(s=>s.snapshot?.hut.peddler_stock?.[code]);
 const workshop=useGameStore(s=>s.craftingBook?.workshop125);
 const recipeBook=useGameStore(s=>s.craftingBook);
 const sourceRows=useMemo(()=>accessibleSources160(index,admission,code),[index,admission,code]);
 const material=(c:string)=>index?.labels[c]??itemName(c);
 // Collapse equivalent rows; choose representative actions with the fewest
 // requirements. No need to list forty event variants.
 const groups=new Map<string,typeof sourceRows>();
 for(const row of sourceRows){
   const key=row.location+":"+(row.foe??(row.kind==="road"||row.kind==="trail"?"events":row.kind));
   groups.set(key,[...(groups.get(key)??[]),row]);
 }
 const examples=[...groups.values()].map(rows=>rows.sort((a,b)=>Object.keys(a.cost??{}).length-Object.keys(b.cost??{}).length||(a.stamina??0)-(b.stamina??0))[0]);
 const salvage=Object.values(workshop?.salvage??{}).some(p=>p.code===code);
 // These outputs are already present in the signed book, not a fictional conversion.
 const fromRecipe=(recipeBook?.workshop125?.recipes??[]).filter(r=>r.output===code&&!r.lock);
 return <details className="material160-source" data-material-source160={code} open={open} onToggle={e=>setOpen(e.currentTarget.open)}>
  <summary>Где добыть?</summary>
  {open&&<div className="material160-info">
   {failed?<><p>Сведения не загрузились.</p><GameButton onClick={retry}>Повторить</GameButton></>:!index?<p role="status">Ищем в записях…</p>:
   <>
    {examples.length>0&&<ul className="material160-source-list">{examples.map((row,i)=>{
      const foe=row.foe?admission?.foes.find(f=>f.id===row.foe):undefined;
      // Authenticated enemy labels and progress are present only for admitted hunts.
      const cost=Object.entries(row.cost??{}).map(([k,n])=>material(k)+" ×"+n).join(", ");
      return <li key={row.location+":"+i}>
       <strong>{index.locations[row.location]}{foe?" · "+foe.name:""}</strong>
       <small>{row.kind==="road"||row.kind==="trail"?"Например: "+row.title+" · результат зависит от решения."
        :row.kind==="rareSearch"?"Редкая находка при удачном поиске."
        :row.kind==="success"?"Иногда встречается при удачном поиске."
        :row.kind==="forage"?"С удачной находкой, если надет исправный инструмент: "+row.tool+"."
        :row.kind==="huntTrack"?"Возможная находка вместо боя при поиске следа."
        :huntTitle(row.kind==="trophy")}</small>
       {row.kind==="trophy"&&foe?.trophyProgress&&<small>Шанс {foe.trophyProgress.chancePercent}% · гарантия на {foe.trophyProgress.guaranteedAt}-й победе без трофея.</small>}
       {cost&&<small>Для этого варианта: {cost}.</small>}
       {!!row.stamina&&<small>Силы: от {row.stamina}.</small>}
       {!!row.time?.length&&row.time.length<3&&<small>Время: {row.time.map(t=>materialTimes[t]??t).join(", ")}.</small>}
      </li>;
    })}</ul>}
    {stock&&stock.stock>0&&<p><b>Коробейник.</b> {stock.locked_reason?stock.locked_reason:"В наличии; цена "+material(stock.price_code)+" ×"+stock.price_qty+", торговля днём."}</p>}
    {fromRecipe.map(r=><p key={r.id}><b>Верстак:</b> {r.name}.</p>)}
    {salvage&&<p><b>Разбор:</b> есть подходящая вещь для частичного возврата компонента. Проверь вкладку «Разобрать».</p>}
    {Object.hasOwn(index.salvage,code)&&<p>{index.salvage[code]?"Может остаться как утиль при разборе подходящего снаряжения.":"Иногда возвращается из вещи с таким исходным компонентом при разборе; без гарантии."}</p>}
    {!examples.length&&!salvage&&!Object.hasOwn(index.salvage,code)&&!fromRecipe.length&&!(stock&&stock.stock>0)&&
      <p>На открытых тропах источник пока не отмечен. Продолжай исследование или выбери другой рецепт.</p>}
    {index.trophyFoes[code]&&!examples.length&&<p>Трофей получают на охоте после завершения соответствующей главы.</p>}
   </>}
  </div>}
 </details>;
}
export function RecipeGoal160({tracked,collected,quantity,complete,disabled,onFollow}:{tracked:TrackedRecipe160;collected:number;quantity:number;complete:boolean;disabled:boolean;onFollow:()=>void}){
 const trade=tracked.recipeId.startsWith("trade168:"),community=tracked.recipeId.startsWith("needs170:");
 return <button type="button" className="recipe160-goal" data-recipe-goal160={tracked.recipeId} disabled={disabled}
   aria-label={complete?(community?"Материалы собраны. К общине: ":trade?"Материалы собраны. К коробейнику: ":"Материалы собраны. К верстаку: ")+tracked.name:(community?"Сбор для общины ":trade?"Сбор для обмена ":"Сбор для рецепта ")+tracked.name+" "+collected+" из "+quantity}
   onClick={onFollow}>
   <TravelIcon name="map"/>
   <span><small>{complete?(community?"Материалы собраны · К общине":trade?"Материалы собраны · К коробейнику":"Материалы собраны · К верстаку"):(community?"Сбор для общины · ":trade?"Сбор для обмена · ":"Сбор для рецепта · ")+collected+"/"+quantity}</small><strong>{tracked.name}</strong></span>
   <span aria-hidden="true">›</span>
 </button>;
}
