import {approvedLooks} from "./approvedLooks211a";
import {rigModel179d,savedHeroPortrait180} from "../combat061/hero179dModel";
import {lazy,Suspense,useEffect,useLayoutEffect,useRef,useState,type CSSProperties,type PointerEvent} from "react";
import {contentAsset147,warmAsset147} from "../art/contentAssets147";
import {SoundSettings} from "../audio/Settings";
import {useForeground136} from "../lifecycle/foreground136";
import "../styles/hero-creation.css";

export type HeroGender = "M" | "F";
export type HeroPreset = {id:string; gender:HeroGender; label:string; portrait:string; avatar:string};
export type HeroOrigin = {id:string; name:string; stat_modifiers?:Record<string,number>};
export type HeroDraft = {name:string; origin:string; motive:string};
type SavedCreation224={name:string;gender:HeroGender;lookId:string;originId:string;step:1|2};
const draftKey224=(viewer:string)=>"shron.creation224."+viewer;
function loadDraft224(viewer:string|undefined):Partial<SavedCreation224>{
 if(!viewer)return {};
 try{const d=JSON.parse(localStorage.getItem(draftKey224(viewer))||"{}");
  return {name:typeof d.name==="string"?d.name.slice(0,32):undefined,gender:d.gender==="M"||d.gender==="F"?d.gender:undefined,
   lookId:typeof d.lookId==="string"?d.lookId:undefined,originId:typeof d.originId==="string"?d.originId:undefined,step:d.step===2?2:1};
 }catch{return {};}
}
export function clearHeroDraft224(viewer:string){try{localStorage.removeItem(draftKey224(viewer));}catch{}}

const art = "/assets/0.3.0/portraits/";
const newArt=import.meta.env.VITE_SHRON217_PRIVATE_ART==="1";
const importPreviewRig230=()=>import("../combat061/hero179d");
const LiveHero=lazy(()=>importPreviewRig230().then(m=>({default:m.HeroRig179d})));
/** Warm only the look that the picker will actually open. Encoded HTTP cache
 * rather than a second leased/decoded model; cancellation remains bounded. */
export function warmCreation230(viewer:string|undefined,presets:HeroPreset[]){
 const visible=presets.filter(p=>approvedLooks[p.id]?.gender===p.gender),saved=loadDraft224(viewer);
 const gender=saved.gender&&visible.some(p=>p.gender===saved.gender)?saved.gender:visible[0]?.gender;
 const look=visible.find(p=>p.gender===gender&&p.id===saved.lookId)??visible.find(p=>p.gender===gender);
 const model=look&&rigModel179d(look.gender==="M"?"male":"female",look.id);
 void importPreviewRig230().catch(()=>{});
 return model?warmAsset147("/assets/hero179d/"+model+".webp"):undefined;
}
// Stable, server-supported value. The former third screen wrote appearance.motive
// but neither dialogue nor mechanics consumed it. Do not edit historical saves.
const defaultMotive="Вернуть близких";

const originsCopy: Record<string,{story:string;feature:string}> = {
  hunter:{story:"На лесной заимке следы на снегу заменяли письма. По ним когда-то удалось вывести соседского ребёнка с волчьей тропы.",feature:"Привычка замечать следы."},
  craftsman:{story:"До Мора из твоей мастерской уносили и новую утварь, и вещи, которые никто больше не брался чинить.",feature:"Опыт работы с материалами."},
  wanderer:{story:"Каждую весну тебя встречали у нового очага. Поэтому дорожные приметы запомнились лучше родных ворот.",feature:"Привычка к долгой дороге."},
  herbalist:{story:"Когда началась хворь, к твоему порогу приносили пустые кружки. У каждой травы был свой час сбора и своё назначение.",feature:"Знание трав и домашних снадобий."},
  rogue_guardsman:{story:"В ту ночь дозорная башня замолчала. Ты помнишь имена тех, кто остался по ту сторону запертых ворот.",feature:"Опыт дозора."},
  fisherman:{story:"Семейная лодка ходила по реке даже в густом тумане. Направление подсказывал звук воды у бортов.",feature:"Знание воды и снастей."},
};

// Origins are independent of appearance. Only the displayed role name
// agrees with the current selected gender; stable server IDs are unchanged.
const femaleOriginNames:Record<string,string>={
 hunter:"Охотница",craftsman:"Ремесленница",wanderer:"Странница",
 herbalist:"Травница",rogue_guardsman:"Беглая дружинница",fisherman:"Рыбачка",
};
type BrowseLook={index:number;count:number;move:(direction:-1|1)=>void;disabled:boolean};
function LookPreview({look,name,compact,browse}:{look:HeroPreset;name:string;compact:boolean;browse?:BrowseLook}){
  const stage=useRef<HTMLDivElement>(null);
  const foreground=useForeground136();
  const [size,setSize]=useState({width:0,height:0});
  const [failed,setFailed]=useState<string>();
  const swipe=useRef<{id:number;x:number;y:number}>();
  function startSwipe(e:PointerEvent<HTMLDivElement>){
    if(!browse||browse.disabled||e.pointerType!=="touch"||(e.target instanceof Element&&e.target.closest("button")))return;
    swipe.current={id:e.pointerId,x:e.clientX,y:e.clientY};
  }
  function endSwipe(e:PointerEvent<HTMLDivElement>){
    const from=swipe.current;swipe.current=undefined;
    if(!browse||browse.disabled||!from||from.id!==e.pointerId)return;
    const dx=e.clientX-from.x,dy=e.clientY-from.y;
    if(Math.abs(dx)>=42&&Math.abs(dx)>Math.abs(dy)*1.3)browse.move(dx<0?1:-1);
  }
  const model=rigModel179d(look.gender==="M"?"male":"female",look.id);
  useLayoutEffect(()=>{
    const node=stage.current;if(!node)return;
    function resize(){if(!node)return;const width=Math.floor(node.clientWidth),height=Math.floor(node.clientHeight);setSize(s=>s.width===width&&s.height===height?s:{width,height});}
    resize();const ro=new ResizeObserver(resize);ro.observe(node);return()=>ro.disconnect();
  },[]);
  const portrait=<img key={look.id} className="portrait" src={contentAsset147(savedHeroPortrait180(look.id)??art+look.portrait+".png")} alt={failed===look.id?approvedLooks[look.id].label:""} onError={()=>setFailed(look.id)} fetchPriority="high" decoding="async"/>;
  // One selected body and one leased atlas at a time; the existing renderer
  // must unmount on both Telegram deactivation and pagehide: stopping its RAF
  // alone kept the decoded atlas/canvas alive. Preserve the selected portrait,
  // draft and size; reactivation uses the ordinary HTTP cache. Narrow keyboard
  // view also does not mount a rig obscured by the keyboard.
  const h=Math.min(size.height*.91,size.width*1.28,460);
  return <figure className="hero-preview" data-look={look.id}>
    <div className="hero-preview-stage" ref={stage}
      onPointerDown={startSwipe} onPointerUp={endSwipe} onPointerCancel={()=>{swipe.current=undefined;}} data-look-swipe={browse?"true":undefined}>
      <div className="hero-preview-shadow" aria-hidden="true"/>
      {foreground&&model&&h>30&&!compact?<Suspense fallback={portrait}>
        <LiveHero key={look.id} model={model} preset={look.id} name={name.trim()||"Герой"} left={size.width*.5} ground={size.height*.96} height={h}
          wardrobe wardrobeWidth={size.width} world={{moving:false}} fallback={portrait}/>
      </Suspense>:portrait}
      {browse&&browse.count>1&&<div className="hero-preview-browse" role="group" aria-label="Просмотр облика">
        <button type="button" className="hero-preview-arrow" aria-label="Предыдущий облик" onClick={()=>browse.move(-1)} disabled={browse.disabled}><span aria-hidden="true">‹</span></button>
        <button type="button" className="hero-preview-arrow" aria-label="Следующий облик" onClick={()=>browse.move(1)} disabled={browse.disabled}><span aria-hidden="true">›</span></button>
      </div>}
    </div>
    {browse&&browse.count>1&&<span className="hero-look-count" aria-label={`Облик ${browse.index+1} из ${browse.count}`}>{browse.index+1} / {browse.count}</span>}
    <figcaption aria-live="polite">{approvedLooks[look.id].label}</figcaption>
  </figure>;
}

export function HeroCreation({presets, origins, initialName, intro, busy, confirm,error,retry,viewer}:{
  presets:HeroPreset[]; origins:HeroOrigin[]; initialName:string; intro?:string; busy:boolean; error?:string;retry?:()=>void;viewer?:string;
  confirm:(id:string, draft:HeroDraft)=>void;
}){
  const visible=presets.filter(p=>approvedLooks[p.id]?.gender===p.gender);
  const [saved]=useState(()=>loadDraft224(viewer));
  const [gender,setGender]=useState<HeroGender>(()=>saved.gender&&visible.some(p=>p.gender===saved.gender)?saved.gender:visible[0]?.gender??"M");
  const [lookId,setLook]=useState(saved.lookId??"");
  const [originId,setOrigin]=useState(saved.originId??"hunter");
  const [name,setName]=useState(saved.name??initialName.slice(0,32));
  const options=visible.filter(p=>p.gender===gender);
  const look=options.find(p=>p.id===lookId)??options[0];
  const origin=origins.find(o=>o.id===originId)??origins[0];
  const bio=origin&&originsCopy[origin.id];
  const modifiers=origin?.stat_modifiers;
  const starter=[
    modifiers?.stamina ? `Запас сил: +${modifiers.stamina}` : null,
    modifiers?.crafting ? `Навык ремесла: +${modifiers.crafting} ур.` : null,
    // Old catalogue never implemented health=10. Only the revised public
    // projection emits tested +4/+5 and profession XP.
    modifiers?.health && [4,5].includes(modifiers.health) ? `Здоровье: +${modifiers.health}` : null,
    modifiers?.profession_hunter_xp ? `Опыт охоты: +${modifiers.profession_hunter_xp}` : null,
    modifiers?.profession_herbalist_xp ? `Опыт знахаря: +${modifiers.profession_herbalist_xp}` : null,
  ].filter(Boolean).join(" · ");
  const [step,setStep]=useState<number>(()=>saved.step===2&&!!name.trim()&&!!look?2:1);
  useEffect(()=>{
    if(!viewer||!look||!origin)return;
    try{localStorage.setItem(draftKey224(viewer),JSON.stringify({name,gender,lookId:look.id,originId:origin.id,step}));}catch{}
  },[viewer,name,gender,look?.id,origin?.id,step]);
  const title=useRef<HTMLHeadingElement>(null);
  const panel=useRef<HTMLDivElement>(null);
  const rail=useRef<HTMLDivElement>(null);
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
  const lookIndex=look?options.findIndex(p=>p.id===look.id):-1;
  function moveLook(direction:-1|1){
    if(busy||options.length<2)return;
    setLook(options[(Math.max(0,lookIndex)+direction+options.length)%options.length].id);
  }
  useEffect(()=>{
    const list=rail.current,active=list?.querySelector<HTMLButtonElement>('[aria-pressed="true"]');
    if(!list||!active)return;
    const bounds=list.getBoundingClientRect(),selected=active.getBoundingClientRect();
    // Centre only the horizontal rail when the selected name is outside its
    // visible area. Never scroll the form (which would disturb name/CTA).
    if(selected.left<bounds.left||selected.right>bounds.right)
      list.scrollLeft+=selected.left-bounds.left-(bounds.width-selected.width)/2;
  },[look?.id,step]);

  const styles=viewport?{"--hero-view-height":`${viewport.height}px`,"--hero-view-top":`${viewport.top}px`} as CSSProperties:undefined;
  return <main className="hero-creation" aria-labelledby="hero-create-title" aria-busy={busy}
     style={styles} data-step={step} data-compact={viewport?.compact?"yes":undefined} data-art217={newArt?"yes":undefined}>
    <header className="hero-head">
      <div><small>У ОЧАГА <span aria-label={`Шаг ${step} из 2`}>· {step}/2</span></small><h1 id="hero-create-title" tabIndex={-1} ref={title}>{step===1?"Создание героя":"Откуда ты"}</h1></div>
      <SoundSettings/>
    </header>
    <div className="hero-form" ref={panel}>
      {look?<LookPreview look={look} name={name} compact={!!viewport?.compact} browse={step===1?{index:Math.max(0,lookIndex),count:options.length,move:moveLook,disabled:busy}:undefined}/>:<p>Нет доступного облика.</p>}
      <div className="hero-choices">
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
        {options.length>1&&<div role="group" aria-label="Внешность" className="hero-looks" ref={rail}>
          {options.map(p=><button key={p.id} type="button" aria-pressed={look?.id===p.id} onClick={()=>setLook(p.id)}>{approvedLooks[p.id].label}</button>)}
        </div>}
      </fieldset>}
      {step===2&&<fieldset disabled={busy}>
        <p className="hero-caption hero-origin-intro">Прошлое не зависит от облика.</p>
        <div role="group" aria-label="Происхождение" className="hero-origins">
          {origins.map(o=>{
            const label=gender==="F"?(femaleOriginNames[o.id]??o.name):o.name;
            return <button key={o.id} type="button" data-origin={o.id} aria-label={label}
              aria-pressed={o.id===origin?.id} onClick={()=>setOrigin(o.id)}>{label.replace("Ремесленница","Ремеслен\u00adница")}</button>;
          })}
        </div>
        {bio&&<div className="hero-biography" aria-live="polite"><p className="hero-origin-feature">{starter??bio.feature}</p><p>{bio.story}</p></div>}
        <p className="hero-caption">Любую профессию можно освоить практикой.</p>
        {intro&&<details><summary>До пробуждения</summary><p>{intro}</p></details>}
      </fieldset>}
      </div>
    </div>
    <footer className="hero-controls">
      {error&&<div className="hero-error" role="alert">{error} <button type="button" onClick={retry} disabled={busy}>Сверить</button></div>}
      <div className="hero-buttons">
        {step>1&&<button type="button" onClick={()=>go(1)} disabled={busy}>Назад</button>}
        {step===1?<button type="button" className="hero-primary" disabled={busy||!nameOk||!look}
          onClick={()=>go(2)}>Продолжить</button>:
          <button type="button" className="hero-primary" disabled={busy||!nameOk||!look||!origin}
           onClick={()=>{if(look&&origin&&nameOk)confirm(look.id,{name:name.trim(),origin:origin.id,motive:defaultMotive});}}>{viewer?"Очнуться у очага":"Начать историю"}</button>}
      </div>
    </footer>
  </main>;
}
