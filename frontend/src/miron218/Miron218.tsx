import {useState} from 'react';
import {useForeground136} from '../lifecycle/foreground136';
const enabled=import.meta.env.VITE_SHRON218_PRIVATE_ART==='1';
const root='/assets/shron218-private/miron/';
const keys=new Set(['neutral','warning','grief','smile']);
export function isMiron218(key?:string):boolean{
 return !!key&&key.startsWith('miron218/')&&key.endsWith('.webp')&&keys.has(key.slice(9,-5));
}
/** One observed expression only; full body is a voluntary identity view, not a
 * claim that the NPC is standing inside the illustrated scene. */
export function Miron218({portrait}:{portrait?:string}){
 const foreground=useForeground136(),[failed,setFailed]=useState(false),[expanded,setExpanded]=useState(false),[masterFailed,setMasterFailed]=useState(false);
 if(!enabled||!foreground||!isMiron218(portrait)||failed)return null;
 return <span data-miron218 className="miron218">
  <button type="button" aria-label="Рассмотреть облик Мирона" aria-expanded={expanded} className="miron218-button" onClick={()=>setExpanded(v=>!v)}>
   <img className="tale201-portrait" src={root+portrait!.slice(9)} alt="Мирон" width={384} height={384} loading="lazy" decoding="async" onError={()=>setFailed(true)}/>
  </button>
  {expanded&&!masterFailed&&<span className="miron218-inspect"><img src={root+'standing.webp'} width={416} height={624} loading="lazy" decoding="async" alt="Полный облик Мирона" onError={()=>setMasterFailed(true)}/><button type="button" className="miron218-close" onClick={()=>setExpanded(false)}>Закрыть облик</button></span>}
 </span>;
}
