import {useState} from "react";
import "../styles/hero-creation.css";

export type HeroGender = "M" | "F";
export type HeroPreset = {id:string; gender:HeroGender; label:string; portrait:string; avatar:string};
export type HeroOrigin = {id:string; name:string; stat_modifiers?:Record<string,number>};
export type HeroDraft = {name:string; origin:string; motive:string};

const art = "/assets/0.3.0/portraits/";
// Only new-hero UI. Historical IDs, gender and all server validators stay untouched.
const approvedLooks: Record<string,{gender:HeroGender; label:string}> = {
  preset_m_hunter_0:{gender:"M",label:"В меховой шапке"},
  preset_f_herbalist_0:{gender:"F",label:"В полотняном платке"},
  preset_f_craftsman_0:{gender:"F",label:"С косой"},
};

const originsCopy: Record<string,{story:string;feature:string}> = {
  hunter:{story:"На лесной заимке следы на снегу заменяли письма. По ним ты когда-то вывел соседского ребёнка с волчьей тропы.",feature:"Привычка замечать следы."},
  craftsman:{story:"До Мора из твоей мастерской уносили и новую утварь, и вещи, которые никто больше не брался чинить.",feature:"Опыт работы с материалами."},
  wanderer:{story:"Каждую весну тебя встречали у нового очага. Поэтому дорожные приметы запомнились лучше родных ворот.",feature:"Привычка к долгой дороге."},
  herbalist:{story:"Когда началась хворь, к твоему порогу приносили пустые кружки. У каждой травы был свой час сбора и своё назначение.",feature:"Знание трав и домашних снадобий."},
  rogue_guardsman:{story:"В ту ночь дозорная башня замолчала. Ты помнишь имена тех, кто остался по ту сторону запертых ворот.",feature:"Опыт дозора."},
  fisherman:{story:"Семейная лодка ходила по реке даже в густом тумане. Направление подсказывал звук воды у бортов.",feature:"Знание воды и снастей."},
};
const motives = ["Вернуть близких","Раскрыть тайну Мора","Защитить общину"];

export function HeroCreation({presets, origins, initialName, intro, busy, confirm}:{
  presets:HeroPreset[]; origins:HeroOrigin[]; initialName:string; intro?:string; busy:boolean;
  confirm:(id:string, draft:HeroDraft)=>void;
}){
  const visible=presets.filter(p=>approvedLooks[p.id]?.gender===p.gender);
  const [gender,setGender]=useState<HeroGender>(()=>visible[0]?.gender??"M");
  const [lookId,setLook]=useState("");
  const [originId,setOrigin]=useState("hunter");
  const [motive,setMotive]=useState(motives[0]);
  const [name,setName]=useState(initialName.slice(0,32));
  const [failed,setFailed]=useState<string>();
  const options=visible.filter(p=>p.gender===gender);
  const look=options.find(p=>p.id===lookId)??options[0];
  const origin=origins.find(o=>o.id===originId)??origins[0];
  const bio=origin&&originsCopy[origin.id];
  const modifiers=origin?.stat_modifiers;
  const starter=modifiers?.stamina ? `Запас сил на старте: +${modifiers.stamina}.` :
    modifiers?.crafting ? `Начальный навык ремесла: +${modifiers.crafting} ур.` : null;
  function changeGender(next:HeroGender){
    if(next!==gender){setGender(next);setLook("");}
  }

  return <section className="story-panel create hero-creation" aria-labelledby="hero-create-title">
    <h2 id="hero-create-title">Создание героя</h2>
    {intro&&<details><summary>До пробуждения</summary><p>{intro}</p></details>}
    <fieldset disabled={busy}><legend>1. Пол и внешность</legend>
      <div role="group" aria-label="Пол" className="hero-genders">
        <button type="button" aria-pressed={gender==="M"} disabled={!visible.some(p=>p.gender==="M")} onClick={()=>changeGender("M")}>Мужчина</button>
        <button type="button" aria-pressed={gender==="F"} disabled={!visible.some(p=>p.gender==="F")} onClick={()=>changeGender("F")}>Женщина</button>
      </div>
      {look ? <figure className="hero-preview">
        {failed===look.id?<span>Портрет не загрузился</span>:<img className="portrait" src={art+look.portrait+".png"} alt="" onError={()=>setFailed(look.id)}/>}
        <figcaption>{approvedLooks[look.id].label}</figcaption>
      </figure> : <p>Нет доступного облика.</p>}
      {options.length>1&&<div role="group" aria-label="Внешность" className="hero-looks">
        {options.map(p=><button key={p.id} type="button" aria-pressed={look?.id===p.id} onClick={()=>setLook(p.id)}>{approvedLooks[p.id].label}</button>)}
      </div>}
    </fieldset>
    <fieldset disabled={busy}><legend>2. Происхождение</legend>
      <select aria-label="Происхождение" value={origin?.id??""} onChange={e=>setOrigin(e.target.value)}>
        {origins.map(o=><option key={o.id} value={o.id}>{o.name}</option>)}
      </select>
      {bio&&<div className="hero-biography" aria-live="polite"><p>{bio.story}</p><p><b>Особенность:</b> {bio.feature}</p></div>}
      {starter&&<small>{starter}</small>}
      <small>Происхождение не привязывает к классу. Любую профессию можно освоить практикой.</small>
    </fieldset>
    <fieldset disabled={busy}><legend>3. Имя и цель</legend>
      <input maxLength={32} aria-label="Имя" placeholder="Имя" autoComplete="off" value={name} onChange={e=>setName(e.target.value)}/>
      <select aria-label="Цель" value={motive} onChange={e=>setMotive(e.target.value)}>
        {motives.map(m=><option key={m}>{m}</option>)}
      </select>
    </fieldset>
    <button type="button" className="primary" disabled={busy||!name.trim()||!look||!origin}
      onClick={()=>{if(look&&origin)confirm(look.id,{name:name.trim(),origin:origin.id,motive});}}>Начать историю</button>
  </section>;
}
