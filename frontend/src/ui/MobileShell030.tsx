import React,{useEffect,useRef,useState} from "react";
import { request,gameApi } from "../api/client";
import { useGameStore } from "../store/useGameStore";
import { art,feet,LivingWorldStage,type Point } from "../game/LivingWorldStage";
import "../styles/hearth.css";

type Story = {
  arrived?:string; intro?:string; origins?:{id:string;name:string;strengths:string[]}[]; revision:number; stage:number; title:string; flags:string[]; done:boolean;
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
          await hero.current.animate(path.map(feet),{duration:length*3.5}).finished;
        }
      }
      set(next);
      if(next.done){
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
  return <main className="tma-shell hearth">
    {state && <LivingWorldStage {...state} hero={hero} walking={walking} move={command} night={state.done?phase==="NIGHT":state.stage===8}
      interact={()=>void command(state.action)} />}
    <header>
      <div><small>ПОСЛЕДНИЙ ОЧАГ · {state?.done?player.name:(state?.stage || 1)+"/8"}</small><h2>{state?.title}</h2></div>
      {state && <button onClick={()=>read(!journal)}>{journal?"Назад":"Летопись"}</button>}
      
    </header>
    {error && <div className="story-error">{error} <button onClick={()=>location.reload()}>Обновить</button></div>}
    {!state ? <p>Зажигаем лучину…</p> : journal ?
      <section className="story-panel"><h2>{state.name}</h2>Доверие Борислава · {state.trust}
        {Object.keys(state.items).map(k=><p key={k}>{k} × {state.items[k]}</p>)}
        {state.journal.map((e,i)=><p key={i}>{e.title || e.label}</p>)}
        <button onClick={()=>read(false)}>Вернуться</button></section>
    : choice ? <section className="story-panel create">
        <p>{state.intro}</p><img className="portrait" src={art+"portraits/"+choice.portrait+".png"} alt=""/>
        <h2>{choice.label}</h2>
        <div className="looks">{state.presets!.map((p,i)=><button key={p.id} aria-label={p.label} aria-pressed={index===i} onClick={()=>select(i)}>
          <img src={art+"avatars/"+p.avatar+".png"} alt=""/></button>)}</div>
        <select aria-label="Прошлое" value={origin} onChange={e=>background(e.target.value)}>{state.origins?.map(o=><option key={o.id} value={o.id}>{o.name}</option>)}</select>
        <small>{state.origins?.find(o=>o.id===origin)?.strengths[0]}</small>
        <select aria-label="Цель" value={motive} onChange={e=>motivate(e.target.value)}>{["Вернуть близких","Раскрыть тайну Мора","Защитить общину"].map(m=><option key={m}>{m}</option>)}</select>
        <input maxLength={32} aria-label="Имя" placeholder="Имя" value={name} onChange={e=>rename(e.target.value)}/>
        <button className="primary" disabled={busy || !name.trim()} onClick={()=>command(choice.id)}>Начать историю</button>
      </section>
    : state.done ? <footer className="home"><button onClick={()=>store().setActiveModal("BAG")}>Сумка</button>
      <button onClick={()=>store().setActiveModal("MAP")}>Община</button>
      {player.onboarding_step>0 && player.onboarding_step<5 && <button onClick={()=>{if(player.onboarding_step===2)void store().unlockHatch();else store().setActiveModal(player.onboarding_step===1?"MAP":player.onboarding_step===3?"WORKBENCH":"CHEST")}}>Продолжить</button>}
      <button onClick={()=>store().setActiveModal("CHRONICLE")}>Береста</button></footer>
    : talk ? <section key={state.revision} className="story-panel">
        <img className="speaker" src={art+"avatars/avatar_elder_borislav.png"} alt=""/>
        <h2>{talk.speaker}</h2><p>{talk.narration}</p><p>{talk.text}</p>
        {talk.choices.map(c=><button key={c.id} disabled={busy} onClick={()=>command(c.id)}>{c.label}</button>)}
      </section>
    : <footer><button className="primary" disabled={busy} onClick={()=>command(state.action)}>{state.label}</button></footer>}
  </main>
}
