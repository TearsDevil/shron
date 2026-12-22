import {GameButton} from "./GameUi096";
import {Goods} from "./Artwork";
import type {GearWarning160 as Warning} from "./gearPrepIntent160";
export function GearWarning160({warnings,onPrepare,disabled}:{warnings?:readonly Warning[];onPrepare?:(warning:Warning)=>void;disabled?:boolean}){
 if(!warnings?.length)return null;
 return <section className="gear160-warning" aria-label="Подготовка к опасности">
  <strong>Подготовка к опасности</strong>
  {warnings.map(w=><div key={w.code+":"+w.recipeCode}><span>{w.label}</span>{onPrepare&&<GameButton disabled={disabled} onClick={()=>onPrepare(w)} icon={<Goods code={w.recipeCode} defer/>}>{w.action==="repair"?"Починка":"Подготовить"}</GameButton>}</div>)}
  <small>{onPrepare?"Можно идти дальше, но риск выше.":"Если риск велик, вернись за снаряжением."}</small>
 </section>;
}
