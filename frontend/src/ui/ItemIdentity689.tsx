import type {InventoryItem} from "../types/game";
import {Art220} from "./Art220";
import {Goods,itemName} from "./Artwork";
import {Meter681,Plate681} from "./gameKit681/GameKit681";
import "./itemIdentity689.css";

/** Read-only presentation of the selected native inventory row. No guessed
 * scars, owner, repair count, variant, properties or material genealogy. */
export function ItemIdentity689({item}:{item:InventoryItem}){
 const valid=Number.isFinite(item.durability)&&Number.isFinite(item.max_durability)
  &&item.max_durability>0&&item.durability>=0&&item.durability<=item.max_durability;
 if(!valid)return null;
 const state=item.durability===0?"broken":item.durability===item.max_durability?"whole":"worn";
 const condition=state==="broken"?"Сломано":state==="whole"?"Без текущего износа":"Есть износ";
 const materialCodes=Array.isArray(item.genetics?.materials)?item.genetics.materials.filter((code):code is string=>typeof code==="string"&&code.length>0):[];
 const materialRows=new Map<string,{code:string;name:string;count:number}>();
 for(const code of materialCodes){
  // itemName resolves established public labels; never print internal code.
  const translated=/^[a-z0-9_]+$/i.test(code)?itemName(code):"Находка";
  const key=translated==="Находка"?"unknown":code;
  const previous=materialRows.get(key);
  if(previous)previous.count+=1;
  else materialRows.set(key,{code:key,name:translated==="Находка"?"Неопознанный материал":translated,count:1});
 }
 const quality=Number.isFinite(item.quality_score)?item.quality_score:null;
 return <section className="item689-identity" aria-label="Состояние экземпляра" data-condition689={state}>
  <div className="item689-heading"><Plate681>Состояние вещи</Plate681><strong>{condition}</strong></div>
  <div className="item689-measures">
   <Meter681 label="Прочность" current={item.durability} max={item.max_durability} kind="wear"/>
   {quality!==null&&<div className="item689-quality"><Art220 name="craft" size={23}/><span><small>Качество изготовления</small><b>{quality}</b></span></div>}
  </div>
  {!!materialRows.size&&<details className="item689-materials"><summary>Материалы этого экземпляра</summary>
   <ul>{[...materialRows.values()].map(({code,name,count})=><li key={code}>{code!=="unknown"&&<Goods code={code} name={name} defer/>}<span>{name}</span><b>×{count}</b></li>)}</ul>
   <small>Записано при изготовлении этой вещи.</small>
  </details>}
 </section>;
}
