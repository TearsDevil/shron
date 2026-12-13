import labels from "./labels042.json";
import names from "./items041.json";

const icons: Record<string,string> = names;
const translations:Record<string,string> = labels;
export function readable(text:string){
  return text.replace(/\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b/gi,code=>translations[code]||"находка")
    .replace(/\brags\b/g,"Ветошь").replace(/\b(DARING|FOLKSY|CAUTIOUS|SEER)\b/g,key=>
       ({DARING:"Смелость",FOLKSY:"Общительность",CAUTIOUS:"Осторожность",SEER:"Чутьё"} as Record<string,string>)[key]);
}
const aliases: Record<string,string> = {
  riddle_cudgel:"riddle_knotted_cudgel",Ключ:"starosta_key", Дрова:"raw_firewood", Хворост:"hazel_rod", Лучина:"wood_chips",
  ...Object.fromEntries(Object.entries(names).map(([key,name])=>[name,key]))
};

export function Goods({code,name,rarity}:{code:string;name?:string;rarity?:string}) {
  const key = aliases[code] || code;
  const label=name && !/^[a-z0-9_]+$/i.test(name)?readable(name):translations[code]||icons[key]||(/[а-яё]/i.test(code)?code:"Находка");
  return <span className="goods" title={label}>
    {Object.hasOwn(icons,key) && <span className={"socket rarity-"+(rarity || "COMMON")}>
      <img src={"/assets/041/"+key+".webp"} alt="" onError={e=>e.currentTarget.hidden=true}/>
    </span>}
    <span>{label}</span>
  </span>;
}

export function Gauge({value,max,type}:{value:number;max:number;type:"heart"|"energy"|"wear"}) {
  const title={heart:"Здоровье",energy:"Силы",wear:"Прочность"}[type];
  return <span className={"gauge "+type} role="meter" aria-label={title} aria-valuenow={value} aria-valuemax={max}>
    <i style={{width:Math.max(0,Math.min(100,100*value/Math.max(1,max)))+"%"}}/>
    <b>{value} / {max}</b>
  </span>;
}
