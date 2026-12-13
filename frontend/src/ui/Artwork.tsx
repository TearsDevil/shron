import names from "./items041.json";

const icons: Record<string,string> = names;
const aliases: Record<string,string> = {
  Ключ:"starosta_key", Дрова:"raw_firewood", Хворост:"hazel_rod", Лучина:"wood_chips",
  ...Object.fromEntries(Object.entries(names).map(([key,name])=>[name,key]))
};

export function Goods({code,name,rarity}:{code:string;name?:string;rarity?:string}) {
  const key = aliases[code] || code;
  return <span className="goods">
    {Object.hasOwn(icons,key) && <span className={"socket rarity-"+(rarity || "COMMON")}>
      <img src={"/assets/041/"+key+".webp"} alt="" onError={e=>e.currentTarget.hidden=true}/>
    </span>}
    {name || icons[key] || code}
  </span>;
}

export function Gauge({value,max,type}:{value:number;max:number;type:"heart"|"energy"|"wear"}) {
  const title={heart:"Здоровье",energy:"Силы",wear:"Прочность"}[type];
  return <span className={"gauge "+type} role="meter" aria-label={title} aria-valuenow={value} aria-valuemax={max}>
    <i style={{width:Math.max(0,Math.min(100,100*value/Math.max(1,max)))+"%"}}/>
    <b>{value} / {max}</b>
  </span>;
}
