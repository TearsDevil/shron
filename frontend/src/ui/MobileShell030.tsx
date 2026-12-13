import { Goods, Gauge } from "./Artwork";
import React,{useEffect,useRef,useState} from "react";
import { request,gameApi } from "../api/client";
import { useGameStore } from "../store/useGameStore";
import { art,feet,LivingWorldStage,type Point } from "../game/LivingWorldStage";
import "../styles/hearth.css";

type Story = {
  edge?:Edge; receipt?:string; arrived?:string; intro?:string; origins?:{id:string;name:string;strengths:string[]}[]; revision:number; stage:number; title:string; flags:string[]; done:boolean;
  position:Point; room:string; route?:Point[]; preset?:string; name:string;
  action?:string; target?:string; label?:string; trust:number;
  presets?:{id:string; label:string; portrait:string; avatar:string}[];
  dialogue?:{speaker:string; narration?:string; text:string; choices:{id:string;label:string}[]};
  journal:{label?:string;title?:string}[]; items:Record<string,number>;
};

export function MobileShell030() {
  const token = useGameStore(s=>s.token)!;
  const player = useGameStore(s=>s.snapshot!.me);
  const [state,set] = useState<Story>();
  const [error,fail] = useState("");
  const [name,rename] = useState(player.name.slice(0,32));
  const [origin,background]=useState("hunter");
  const [motive,motivate]=useState("Вернуть близких");
  const residents=useGameStore(s=>s.snapshot!.residents);
  const phase=useGameStore(s=>s.snapshot!.hut.phase);
  const store=useGameStore.getState;
  const [index,select] = useState(0);
  const [journal,read] = useState(false);
  const [busy,wait] = useState(false);
  const [walking,walk] = useState(false);
  const hero = useRef<HTMLDivElement>(null);
  useEffect(()=>{
    let live=true;
    request<Story>("/v030/snapshot",token).then(s=>{if(live)set(s)}).catch(e=>{if(live)fail(e.message)});
    return ()=>{live=false};
  },[token]);
  async function command(action?:string,goal?:Point){
    if(!state || !action || busy) return;
    wait(true); fail("");
    try {
      const next=await request<Story>("/v030/command",token,{revision:state.revision,action,name,goal,origin,motive});
      const path=next.route;
      if(hero.current && path && path.length>1 && !matchMedia("(prefers-reduced-motion: reduce)").matches){
        const length=path.reduce((n,[x,y],i)=>i?n+Math.hypot(x-path[i-1][0],y-path[i-1][1]):0,0);
        if(length>1){
          walk(true);
          let travelled=0;
          const frames=path.map(([x,y],i)=>{
            if(i)travelled+=Math.hypot(x-path[i-1][0],y-path[i-1][1]);
            return {...feet([x,y]),offset:travelled/length};
          });
          const motion=hero.current.animate(frames,{duration:length*3.5,fill:"forwards"});
          await motion.finished.catch(()=>undefined);
          requestAnimationFrame(()=>motion.cancel());
        }
      }
      set(next);
      if(action==="home" && next.receipt)store().showToast(next.receipt);
      if(next.done && !next.edge){
        const snapshot=await gameApi.getSnapshot(token);
        useGameStore.setState({snapshot});
        const modal=({door:"MAP",bench:"WORKBENCH",chest:"CHEST",stove:"STOVE"} as const)[next.arrived as "door"];
        if(modal)store().setActiveModal(modal);
      }
    } catch(e){fail((e as Error).message)}
    finally {wait(false);walk(false)}
  }
  const choice=state?.presets?.[index];
  const talk=state?.dialogue;
  return <main className={"tma-shell hearth"+(state?.edge?" woodland":choice?" arrival":"")}>
    {state && !choice && !state.edge && <LivingWorldStage others={residents.filter(r=>r.id!==player.id && r.is_online && r.in_home && r.room_location===state.room)} {...state} hero={hero} walking={walking} move={command} night={state.done?phase==="NIGHT":state.stage===8}
      interact={()=>void command(state.action)} />}
    <header>
      <div><small>ПОСЛЕДНИЙ ОЧАГ · {state?.done?player.name:(state?.stage || 1)+"/8"}</small><h2>{state?.title}</h2>{state?.done && <small><Gauge type="heart" value={player.hp} max={player.max_hp}/> <Gauge type="energy" value={player.stamina} max={player.max_stamina}/> {phase==="DAY"?"День":"Ночь"}</small>}</div>
      {state && !state.edge && <button onClick={()=>read(!journal)}>{journal?"Назад":"Летопись"}</button>}
      
    </header>

    {error && <div className="story-error">{error} <button onClick={()=>state?fail(""):location.reload()}>Понятно</button></div>}
    {player.status==="EXPEDITION" && player.onboarding_step===1 && <div className="story-error"><button onClick={()=>store().setActiveModal("MAP")}>Завершить начатую разведку</button></div>}
    {state?.edge ? <Forest edge={state.edge} send={command} busy={busy}/> : !state ? <p>Зажигаем лучину…</p> : journal ?
      <section className="story-panel"><h2>{state.name}</h2>Доверие Борислава · {state.trust}<p>{state.receipt}</p>
        {Object.keys(state.items).map(k=><p key={k}><Goods code={k} name={k}/> × {state.items[k]}</p>)}
        {state.journal.map((e,i)=><p key={i}>{e.title || e.label}</p>)}
        <button onClick={()=>read(false)}>Вернуться</button></section>
    : choice ? <section className="story-panel create">
        <details><summary>До пробуждения</summary><p>{state.intro}</p></details><img className="portrait" src={art+"portraits/"+choice.portrait+".png"} alt=""/>
        <h2>{choice.label}</h2>
        <div className="looks">{state.presets!.map((p,i)=><button key={p.id} aria-label={p.label} aria-pressed={index===i} onClick={()=>select(i)}>
          <img src={art+"avatars/"+p.avatar+".png"} alt=""/></button>)}</div>
        <select aria-label="Прошлое" value={origin} onChange={e=>background(e.target.value)}>{state.origins?.map(o=><option key={o.id} value={o.id}>{o.name}</option>)}</select>
        <small>{state.origins?.find(o=>o.id===origin)?.strengths[0]}</small>
        <select aria-label="Цель" value={motive} onChange={e=>motivate(e.target.value)}>{["Вернуть близких","Раскрыть тайну Мора","Защитить общину"].map(m=><option key={m}>{m}</option>)}</select>
        <input maxLength={32} aria-label="Имя" placeholder="Имя" value={name} onChange={e=>rename(e.target.value)}/>
        <button className="primary" disabled={busy || !name.trim()} onClick={()=>command(choice.id)}>Начать историю</button>
      </section>
    : state.done ? <footer className="home">{state.room==="izba" && <button className="map" onClick={()=>command("depart")}>Лес</button>}<button className="bag" onClick={()=>store().setActiveModal("BAG")}>Сумка</button>
      <button className="hut" onClick={()=>store().setActiveModal("MAP")}>Община</button>
      {player.onboarding_step>0 && player.onboarding_step<5 && <button className="hatch" onClick={()=>{if(player.onboarding_step===2)void store().unlockHatch();else store().setActiveModal(player.onboarding_step===1?"MAP":player.onboarding_step===3?"WORKBENCH":"CHEST")}}>Продолжить</button>}
      <button className="book" onClick={()=>store().setActiveModal("CHRONICLE")}>Береста</button></footer>
    : talk ? <section key={state.revision} className="story-panel">
        <img className="speaker" src={art+"avatars/avatar_elder_borislav.png"} alt=""/>
        <h2>{talk.speaker}</h2><p>{talk.narration}</p><p>{talk.text}</p>
        {talk.choices.map(c=><button key={c.id} disabled={busy} onClick={()=>command(c.id)}>{c.label}</button>)}
      </section>
    : <footer><button className="primary" disabled={busy} onClick={()=>command(state.action)}>{state.label}</button></footer>}
  </main>
}

type Edge={visited:string[];notice:string;enemy:number;energy:number;hp:number;key:boolean;
 bag:Record<string,{name:string;qty:number}>;event?:{description:string;choices:{id:string;label:string;stamina_cost:number}[]}}
function Forest({edge:e,send,busy}:{edge:Edge;send:(a:string)=>void;busy:boolean}){
 const places=["starosta_cart","fallen_birch","abandoned_well","boundary_stone","return_trail"];
 const labels=["Телега старосты","Упавшая берёза","Колодец","Межевой камень","Обратная тропа"];
 const btn=(id:string,label:string)=><button key={id} disabled={busy} onClick={()=>send(id)}>{label}</button>;
 return <section className="story-panel forest">
 <b>Заросшая опушка · ♥ {e.hp} · Силы {e.energy}</b>
 <p>{e.notice}</p>
 {e.enemy>0?<><h2>Шишига · ♥ {e.enemy}</h2>{btn("strike","Ударить · 2")}</>:e.event?<><p>{e.event.description}</p>{e.event.choices.map(c=>btn(c.id,c.label+" · "+c.stamina_cost))}</>:
 <div className="trails">
 <svg viewBox="0 0 300 230" aria-hidden="true">
 <path d="M153 211 Q73 156 225 110 T78 33 M75 110 Q162 40 224 33 M74 110 L150 211" stroke="#573719" strokeWidth="4" strokeDasharray="6 4" fill="none"/>
 {Array.from({length:42},(_,i)=><path key={i} d="M0 0l-7 16h4l-7 10h20l-7-10h4z" fill="#493b23" opacity=".6" transform={"translate("+i*83%300+" "+i*41%205+")"}/>)}
 </svg>
 {places.map((p,i)=><button key={p} disabled={busy||e.visited.includes(p)} onClick={()=>send(p)}>{labels[i]} {e.visited.includes(p)?"✓":"· 3"}</button>)}
 </div>}
 {e.event && btn("retreat","Отступить")}
 <small>{e.key?"Ключ старосты · ":""}{Object.entries(e.bag).map(([key,b])=><span key={key}><Goods code={key} name={b.name}/> ×{b.qty} </span>)}</small>
 {btn("home","Вернуться домой")}
 </section>
}
