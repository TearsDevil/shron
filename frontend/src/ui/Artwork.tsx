import labels from "./labels042.json";
import names from "./items041.json";

const icons: Record<string,string> = names;
const translations:Record<string,string> = {...labels,...{"knotted_cudgel":"Суковатая дубина","bast_lapti":"Крепкие онучи и лапти","bone_fishing_rod":"Костяная удочка","hearth_torch":"Смоляной факел","forest_snare":"Лесной силок","whetstone_strap":"Точильный ремень с костью","rawhide_satchel":"Укреплённая перемётная сума","spiked_club":"Окованная палица","marsh_crusher":"Костолом Топи","bark_buckler":"Окованный щиток","iron_pick_axe":"Кирка-мотыга","amber_ward_talisman":"Янтарный оберег межи","polearm_pike":"Окованный рогатинник","iron_cleaver":"Кузнечный тесак","ember_brand":"Клеймёный головёшковый посох","field_wrap":"Лыковая повязка","antivenom":"Отвар от яда","tonic":"Знахарский настой","trail_ration":"Паёк дозорного","dried_catch":"Вяленый улов","bark_sign":"Берестяной знак","smith_hammer":"Молот мастера","hunter_spear":"Копьё межи","hide_coat":"Куртка ходока","marsh_boots":"Болотные сапоги","iron_strip":"Железная полоса","wild_game":"Мелкая дичь","fresh_fish":"Свежая рыба"}};
const provisions=new Set(["fresh_fish","trail_ration"]);
const supplies = new Set(["raw_firewood","marsh_ore","rawhide_strap"]);
const forestArt = new Set(["knotted_cudgel","wolf_fang","rusty_nails","bog_amber","dry_branch","starosta_key","bast","marsh_bone"]);
const craftArt = new Set(["tonic","field_wrap","antivenom","hide_coat","marsh_boots","bark_buckler","iron_cleaver","knotted_cudgel","spiked_club","smith_hammer"]);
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
  const original = (craftArt.has(key)?"/assets/043/":"/assets/041/")+key+".webp";
  return <span className="goods" title={label}>
    {(provisions.has(key)||craftArt.has(key)||Object.hasOwn(icons,key)) && <span className={"socket rarity-"+(rarity || "COMMON")}>
      <img key={key} src={provisions.has(key)?"/assets/059/"+key+".png":supplies.has(key)?"/assets/057/"+key+".png":forestArt.has(key)?"/assets/055/"+key+".png":original} alt="" onError={e=>{
        const icon = e.currentTarget;
        if(icon.getAttribute("src") !== original) icon.src=original;
        else icon.hidden=true;
      }}/>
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
