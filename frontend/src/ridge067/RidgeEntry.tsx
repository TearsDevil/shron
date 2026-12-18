import {useCallback,useEffect,useRef,useState} from "react";
import {request} from "../api/client";
import "./ridge.css";

type Choice={id:string;label:string;note?:string;enabled?:boolean};
type Battle={opening:boolean;enemy:{id:string;name:string;hp:number;maxHp:number;phase?:{number:number;label:string};intent:{label:string;tip:string}};player:{hp:number;maxHp:number;stamina:number;maxStamina:number};actions:Choice[];lastEvent?:string};
type Ridge={revision:number;away:boolean;step:string;title:string;text:string;clues:string[];note?:string;consequence?:string;reward?:string;weather:{heat:number;maxHeat:number;windLabel:string;hint:string;route?:string};choices:Choice[];battle?:Battle;applied:boolean};

export default function RidgeEntry({token,onClose,forced}:{token:string;onClose:()=>void;forced:boolean}){
  const [s,set]=useState<Ridge>();
  const [error,setError]=useState("");
  const [busy,setBusy]=useState(false);
  const lock=useRef(false);
  const revision=useRef(-1);
  const load=useCallback(async(signal?:AbortSignal)=>{
    try{
      const latest=await request<Ridge>("/v067/ridge",token,undefined,signal);
      if(!lock.current&&latest.revision>=revision.current){revision.current=latest.revision;set(latest);setError("");}
    }catch(e){if(!signal?.aborted&&!lock.current)setError(e instanceof Error?e.message:"Не удалось сверить путь.");}
  },[token]);
  useEffect(()=>{
    const work=new AbortController();
    const resync=()=>{if(!document.hidden&&!lock.current)void load(work.signal);};
    resync();
    window.addEventListener("online",resync);
    document.addEventListener("visibilitychange",resync);
    return()=>{work.abort();window.removeEventListener("online",resync);document.removeEventListener("visibilitychange",resync);};
  },[load]);
  async function send(action:string){
    if(lock.current||!s)return;
    lock.current=true;setBusy(true);setError("");
    try{
      const updated=await request<Ridge>("/v067/ridge/command",token,{action,revision:s.revision});
      if(updated.revision>=revision.current){revision.current=updated.revision;set(updated);}
    }catch(e){setError(e instanceof Error?e.message:"Команда не подтверждена.");}
    finally{lock.current=false;setBusy(false);}
  }
  const b=s?.battle;
  const list=b?.actions??s?.choices??[];
  return <main className="ridge-journey" data-combat={!!b}>
    <header><div><small>СХРОН · ГЛАВА II</small><h1>Сухой Кряж</h1></div>
      {(s?!s.away:!forced)&&<button type="button" onClick={onClose} disabled={busy}>Закрыть</button>}
    </header>
    <div className="ridge-body">
      {!s&&!error&&<p role="status">Ищем сухую тропу…</p>}
      {error&&<p role="alert">{error} <button type="button" onClick={()=>void load()} disabled={busy}>Сверить</button></p>}
      {s&&<>
        {s.away&&<div className="ridge-weather" aria-label="Условия на кряжу">
          <span>☀ Тепло <b>{s.weather.heat}/{s.weather.maxHeat}</b></span><span>≋ {s.weather.windLabel}</span>
        </div>}
        <section className="ridge-frame"><div className="ridge-landscape" aria-hidden="true">
          <i className="ridge-mountain far"/><i className="ridge-mountain near"/><i className="ridge-marker"/>
          {b&&<i className={"ridge-foe ridge-"+b.enemy.id}/>}
        </div>
          <div className="ridge-caption">
            <h2>{b?.enemy.name??s.title}</h2>
            {b?<>
              {b.enemy.phase&&<small>Фаза {b.enemy.phase.number} · {b.enemy.phase.label}</small>}
              <p>Противник <b>{b.enemy.hp}</b>/{b.enemy.maxHp} · Герой <b>{b.player.hp}</b>/{b.player.maxHp} · Силы {b.player.stamina}/{b.player.maxStamina}</p>
              <p><b>{b.enemy.intent.label}</b> · {b.enemy.intent.tip}{b.opening&&" · Брешь открыта."}</p>
            </>:<p>{s.text}</p>}
          </div>
        </section>
        {s.away&&!b&&<p className="ridge-hint">{s.weather.hint}</p>}
        <p className="ridge-feedback" aria-live="polite">{b?.lastEvent??s.note}</p>
        <div className="ridge-actions" aria-busy={busy}>{list.map(choice=><button type="button" key={choice.id}
          data-ridge-action={choice.id} disabled={busy||choice.enabled===false} onClick={()=>void send(choice.id)}>
          {choice.label}{choice.note&&<small>{choice.note}</small>}
        </button>)}</div>
        {s.clues.length>0&&<details className="ridge-clues"><summary>Свидетельства · {s.clues.length}</summary><ul>{s.clues.map(clue=><li key={clue}>{clue}</li>)}</ul></details>}
        {s.consequence&&<p>{s.consequence}</p>}{s.reward&&<p className="ridge-reward">Трофей: {s.reward}</p>}
      </>}
    </div>
  </main>
}
