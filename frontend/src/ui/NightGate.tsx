import {useEffect, useState} from "react";
import {useGameStore} from "../store/useGameStore";

export function NightGate({error,retry}:{error:string|null;retry:()=>Promise<void>}) {
  const restoring = useGameStore(s=>s.restoring);
  const [offline, setOffline] = useState(!navigator.onLine);
  useEffect(()=>{
    const sync=()=>setOffline(!navigator.onLine);
    window.addEventListener("offline",sync);
    window.addEventListener("online",sync);
    return ()=>{
      window.removeEventListener("offline",sync);
      window.removeEventListener("online",sync);
    };
  },[]);
  return <main className="night-gate">
    <div className="gate-forest" aria-hidden="true"><i/><b/><span/></div>
    <div className="mist" aria-hidden="true"/>
    <div className="brand"><img width="80" height="96" src="/assets/055/crest.png" alt=""/><small>ПОСЛЕДНИЙ ОЧАГ</small><h1>СХРОН</h1></div>
    <div className="threshold">
      {!error && !offline && <div role="progressbar" aria-label="Загрузка игры"><span><i/></span></div>}
      <div role="status">{offline?"Нет сети":error || (restoring?"Восстанавливаем персонажа…":"Входим через Telegram…")}</div>
      {error && <button className="carved" onClick={()=>void retry()}>Попробовать снова</button>}
    </div>
  </main>;
}

export function LinkStatus(){
  const online=useGameStore(s=>s.wsConnected);
  const lost=useGameStore(s=>s.reconnecting);
  return online ? null : <aside className="link-status" role="status">
    {lost?"Связь потеряна · подключаемся заново…":"Подключаемся к общине…"}
  </aside>;
}
