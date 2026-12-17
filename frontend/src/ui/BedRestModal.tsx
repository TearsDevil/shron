import { Gauge } from "./Artwork";
import type { CharacterSelf } from "../types/game";

type Props={player:CharacterSelf; warm:boolean; recovery:number; busy:boolean; result:string;
  onClose:()=>void; onRest:()=>void};

export function BedRestModal({player,warm,recovery,busy,result,onClose,onRest}:Props){
  return <div className="modal-backdrop" onClick={onClose}>
    <section className="oak-modal bed-rest" role="dialog" aria-modal="true" aria-label="Лежанка" onClick={e=>e.stopPropagation()} onKeyDown={e=>{if(e.key==="Escape")onClose()}}>
      <button className="wax-close" type="button" aria-label="Закрыть" autoFocus onClick={onClose}>✕</button>
      <div className="birch-card">
        <h2 className="modal-title">Лежанка</h2>
        <div className="bed-rest-scene"><img src="/assets/052/bed.png" alt="Деревянная лежанка с одеялом" /></div>
        <p>Передохни в избе. {warm?"В тепле здоровье и силы возвращаются быстрее.":"Здоровье и силы восстанавливаются со временем."}</p>
        <div className="bed-rest-vitals"><Gauge type="heart" value={player.hp} max={player.max_hp}/>
          <Gauge type="energy" value={player.stamina} max={player.max_stamina}/></div>
        {recovery>0 && <small>Перед следующей вылазкой нужно ещё немного отдохнуть.</small>}
        {result && <p className="bed-rest-result" role="status">{result}</p>}
        <button className="iron-btn" type="button" disabled={busy} onClick={onRest}>Отдохнуть</button>
      </div>
    </section>
  </div>;
}
