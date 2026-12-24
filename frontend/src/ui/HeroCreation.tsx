import {savedHeroPortrait180} from "../combat061/hero179dModel";
import {useEffect,useRef,useState,type CSSProperties} from "react";
import {originPortraitPreview} from "../art/origin-portrait-preview";
import {SoundSettings} from "../audio/Settings";
import "../styles/hero-creation.css";

export type HeroGender = "M" | "F";
export type HeroPreset = {id:string; gender:HeroGender; label:string; portrait:string; avatar:string};
export type HeroOrigin = {id:string; name:string; stat_modifiers?:Record<string,number>};
export type HeroDraft = {name:string; origin:string; motive:string};

const art = "/assets/0.3.0/portraits/";
// Only new-hero UI. Historical IDs, gender and all server validators stay untouched.
const approvedLooks: Record<string,{gender:HeroGender; label:string}> = {
  preset_m_hunter_0:{gender:"M",label:"В меховой шапке"},
  preset_m_wanderer_0:{gender:"M",label:"Странник"},
  preset_m_guardsman_0:{gender:"M",label:"Дружинник"},
  preset_m_fisherman_0:{gender:"M",label:"Рыбак"},
  preset_f_herbalist_0:{gender:"F",label:"В полотняном платке"},
  preset_f_craftsman_0:{gender:"F",label:"Ремесленница"},
  preset_f_fisher_0:{gender:"F",label:"Рыбачка"},
  preset_f_scout_0:{gender:"F",label:"Следопытка"},
  preset_f_leatherworker_0:{gender:"F",label:"Кожевница"},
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

export function HeroCreation({presets, origins, initialName, intro, busy, confirm,error,retry}:{
  presets:HeroPreset[]; origins:HeroOrigin[]; initialName:string; intro?:string; busy:boolean; error?:string;retry?:()=>void;
  confirm:(id:string, draft:HeroDraft)=>void;
}){
  const visible=presets.filter(p=>approvedLooks[p.id]?.gender===p.gender);
  const [gender,setGender]=useState<HeroGender>(()=>visible[0]?.gender??"M");
  const [lookId,setLook]=useState("");
  const [originId,setOrigin]=useState("hunter");
  const [motive,setMotive]=useState(motives[0]);
  const [name,setName]=useState(initialName.slice(0,32));
  const [failed,setFailed]=useState<string>();
  const [failedOrigin,setFailedOrigin]=useState<string>();
  const options=visible.filter(p=>p.gender===gender);
  const look=options.find(p=>p.id===lookId)??options[0];
  const origin=origins.find(o=>o.id===originId)??origins[0];
  const bio=origin&&originsCopy[origin.id];
  const originPortrait=originPortraitPreview(origin?.id,gender);
  const modifiers=origin?.stat_modifiers;
  const starter=modifiers?.stamina ? `Запас сил на старте: +${modifiers.stamina}.` :
    modifiers?.crafting ? `Начальный навык ремесла: +${modifiers.crafting} ур.` : null;
  const [step,setStep]=useState(1);
  const title=useRef<HTMLHeadingElement>(null);
  const panel=useRef<HTMLDivElement>(null);
  const moved=useRef(false);
  const [viewport,setViewport]=useState<{height:number;top:number;compact:boolean}>();
  useEffect(()=>{
    const vv=window.visualViewport;
    if(!vv)return;
    const update=()=>setViewport({height:vv.height,top:vv.offsetTop,compact:vv.height<440});
    update();vv.addEventListener("resize",update);vv.addEventListener("scroll",update);
    return()=>{vv.removeEventListener("resize",update);vv.removeEventListener("scroll",update)};
  },[]);
  const nameOk=!!name.trim()&&[...name.trim()].length<=32;
  function go(next:number){
    if(busy)return;
    if(document.activeElement instanceof HTMLElement)document.activeElement.blur();
    moved.current=true;setStep(next);
  }
  useEffect(()=>{
    panel.current?.scrollTo(0,0);
    if(moved.current)title.current?.focus({preventScroll:true});
  },[step]);
  function changeGender(next:HeroGender){
    if(next!==gender){setGender(next);setLook("");}
  }

  const styles=viewport?{"--hero-view-height":`${viewport.height}px`,"--hero-view-top":`${viewport.top}px`} as CSSProperties:undefined;
  return <main className="hero-creation" aria-labelledby="hero-create-title" aria-busy={busy}
     style={styles} data-step={step} data-compact={viewport?.compact?"yes":undefined}>
    <header className="hero-head">
      <div><small>ПЕРЕД ПРОБУЖДЕНИЕМ</small><h1 id="hero-create-title">Создание героя</h1></div>
      <SoundSettings/>
    </header>
    <div className="hero-steps" aria-label="Шаги создания героя">
      {["Облик","Происхождение","Мотив"].map((label,i)=><span key={label} aria-current={step===i+1?"step":undefined}>{i+1} · {label}</span>)}
    </div>
    <div className="hero-form" ref={panel}>
      <h2 tabIndex={-1} ref={title}>{step===1?"Имя и внешность":step===2?"Откуда ты":"Что ведёт тебя"}</h2>
      {step===1&&<fieldset disabled={busy}>
        <label className="hero-name">Имя
          <input maxLength={32} name="hero-name" aria-label="Имя" placeholder="Например, Ива" autoComplete="off"
            enterKeyHint="next" value={name} onChange={e=>setName(e.target.value)}
            onKeyDown={e=>{if(e.key==="Enter"&&!e.nativeEvent.isComposing&&nameOk&&look){e.preventDefault();go(2);}}}/>
        </label>
        <div role="group" aria-label="Пол" className="hero-genders">
          <button type="button" aria-pressed={gender==="M"} disabled={!visible.some(p=>p.gender==="M")} onClick={()=>changeGender("M")}>Мужчина</button>
          <button type="button" aria-pressed={gender==="F"} disabled={!visible.some(p=>p.gender==="F")} onClick={()=>changeGender("F")}>Женщина</button>
        </div>
        {look ? <figure className="hero-preview">
          {failed===look.id?<span>Портрет не загрузился</span>:<img className="portrait" src={savedHeroPortrait180(look.id)??art+look.portrait+".png"} alt="" onError={()=>setFailed(look.id)}/>}
          <figcaption>{approvedLooks[look.id].label}</figcaption>
        </figure> : <p>Нет доступного облика.</p>}
        {options.length>1&&<div role="group" aria-label="Внешность" className="hero-looks">
          {options.map(p=><button key={p.id} type="button" aria-pressed={look?.id===p.id} onClick={()=>setLook(p.id)}>{approvedLooks[p.id].label}</button>)}
        </div>}
      </fieldset>}
      {step===2&&<fieldset disabled={busy}>
        <div role="group" aria-label="Происхождение" className="hero-origins">
          {origins.map(o=><button key={o.id} type="button" data-origin={o.id}
            aria-pressed={o.id===origin?.id} onClick={()=>setOrigin(o.id)}>{o.name}</button>)}
        </div>
        {bio&&<div className="hero-biography" aria-live="polite">
          {originPortrait&&failedOrigin!==originPortrait&&<figure className="hero-origin-art">
            <img key={originPortrait} src={originPortrait} alt="" width={112} height={112}
              decoding="async" onError={()=>setFailedOrigin(originPortrait)}/>
            <figcaption>Иллюстрация</figcaption>
          </figure>}
          <div><p>{bio.story}</p><p><b>Особенность:</b> {bio.feature}</p></div>
        </div>}
        {starter&&<p className="hero-starter">{starter}</p>}
        <p className="hero-caption">Любую профессию можно освоить практикой.</p>
      </fieldset>}
      {step===3&&<fieldset disabled={busy}>
        <div role="group" aria-label="Мотив" className="hero-motives">
          {motives.map(m=><button key={m} type="button" aria-pressed={motive===m} onClick={()=>setMotive(m)}>{m}</button>)}
        </div>
        <p className="hero-review"><strong>{name.trim()}</strong> · {origin?.name}</p>
        {intro&&<details><summary>До пробуждения</summary><p>{intro}</p></details>}
      </fieldset>}
    </div>
    <footer className="hero-controls">
      {error&&<div className="hero-error" role="alert">{error} <button type="button" onClick={retry} disabled={busy}>Сверить</button></div>}
      <div className="hero-buttons">
        {step>1&&<button type="button" onClick={()=>go(step-1)} disabled={busy}>Назад</button>}
        {step<3?<button type="button" className="hero-primary" disabled={busy||!(step===1?nameOk&&look:origin)}
          onClick={()=>go(step+1)}>Продолжить</button>:
          <button type="button" className="hero-primary" disabled={busy||!nameOk||!look||!origin}
           onClick={()=>{if(look&&origin&&nameOk)confirm(look.id,{name:name.trim(),origin:origin.id,motive});}}>Начать историю</button>}
      </div>
    </footer>
  </main>;
}
