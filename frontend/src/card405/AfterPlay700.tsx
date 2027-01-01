import type {CardPreview497} from "./CardFace497";
import type {RoadView431} from "./RoadCard431";

const natural = (n: unknown): n is number => typeof n==="number" && Number.isSafeInteger(n) && n>=0;

// Only condense a complete, unambiguous native quote. Never estimate the
// outcome of a target choice, a shield proc or an enemy response.
export function afterPlay700(v:RoadView431, card:CardPreview497) {
 const rows=card.preview;
 if (!v.native6x3 || v.blocked || !card.enabled || !rows?.length || v.targets?.length) return;
 function cost(label:string, fallback?:number) {
  const values=rows?.filter(r=>r.label===label);
  if (!values?.length) return fallback;
  const [r]=values;
  if (values.length===1 && !r.condition && natural(r.value)) return r.value;
 }
 const stamina=cost("Силы (расход)"), power=cost("Усилие (расход)"), slots=cost("Розыгрыш (расход)");
 const recovery=cost("Возврат усилия",0), wear=cost("Износ оружия");
 if (!natural(stamina) || stamina!==card.staminaCost || !natural(power) || power!==card.cost ||
     slots!==1 || !natural(recovery) || !natural(v.stamina) || !natural(v.power) || !natural(v.slotsRemaining) ||
     v.stamina<stamina || v.power<power || v.slotsRemaining<slots) return;
 const stats:[string,number,number][]=[
  ["Силы",v.stamina,v.stamina-stamina],
  ["Усилие",v.power,v.power-power+recovery],
  ["Розыгрыши",v.slotsRemaining,v.slotsRemaining-slots],
 ];
 if (natural(wear) && wear>0 && natural(v.weaponCondition) && v.weaponCondition>=wear)
  stats.push(["Прочность оружия",v.weaponCondition,v.weaponCondition-wear]);
 const prices=rows.filter(r=>["Силы (расход)","Усилие (расход)","Розыгрыш (расход)"].includes(r.label));
 const effects=rows.filter(r=>!prices.includes(r));
 return {stats,prices,effects};
}

export function AfterPlay700({quote}:{quote:NonNullable<ReturnType<typeof afterPlay700>>}) {
 return <div className="after700" role="group" aria-label="После приёма">
  <div>После приёма</div>
  <dl>{quote.stats.map(([name,before,after])=>
   <div key={name} data-empty={after===0}><dt>{name}</dt>
    <dd>{before} → <b>{after}</b></dd>
   </div>)}</dl>
 </div>;
}
