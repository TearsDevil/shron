import {GameButton} from "./GameUi096";
import {Goods} from "./Artwork";
import type {GearWarning160 as Warning} from "./gearPrepIntent160";
export function GearWarning160({warnings,onPrepare,disabled,compact=false}:{warnings?:readonly Warning[];onPrepare?:(warning:Warning)=>void;disabled?:boolean;compact?:boolean}){
 if(!warnings?.length)return null;
 const row=(w:Warning)=><div key={w.code+":"+w.recipeCode}><span>{w.label}</span>{onPrepare&&<GameButton disabled={disabled} onClick={()=>onPrepare(w)} icon={<Goods code={w.recipeCode} defer/>}>{w.action==="repair"?"Починка":"Подготовить"}</GameButton>}</div>;
 return <section className="gear160-warning" aria-label="Подготовка к опасности">
  <strong>Подготовка к опасности{compact&&warnings.length>1&&" · "+warnings.length}</strong>
  {compact&&warnings.length>1?<>{row(warnings[0])}<details className="gear179ux-other"><summary>Ещё: {warnings.slice(1).map(w=>w.label).join(" · ")}</summary>{warnings.slice(1).map(row)}</details></>:warnings.map(row)}
  <small>{onPrepare?"Можно идти дальше, но риск выше.":"Если риск велик, вернись за снаряжением."}</small>
 </section>;
}
