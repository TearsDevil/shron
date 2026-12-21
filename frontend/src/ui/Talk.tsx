import React,{useState,useEffect,useRef} from "react";
import {createPortal} from "react-dom";
import {request} from "../api/client";
import {useGameStore,useLetters,receive,type Letter} from "../store/useGameStore";

function read(key:string){
  try{return localStorage.getItem(key)||""}catch{return ""}
}
function save(key:string,value:string){
  try{localStorage.setItem(key,value)}catch{/* private mode */}
}
export function Talk(){
  const lines=useLetters(s=>s.lines);
  const [open,toggle]=useState(false);
  const snapshot=useGameStore(s=>s.snapshot);
  const wsConnected=useGameStore(s=>s.wsConnected);
  const token=useGameStore(s=>s.token);
  const residents=useGameStore(s=>open?(s.liveResidents??s.snapshot!.residents):undefined)??snapshot!.residents;
  const me=snapshot!.me.id;
  const hut=snapshot!.hut.id;
  const key="talk."+hut+"."+me;
  const [seen,mark]=useState(()=>Number(read(key)));
  const [ignored,mute]=useState(()=>read(key+".hide").split(",").filter(Boolean));
  const [draft,write]=useState("");
  const [busy,wait]=useState(false);
  const [status,say]=useState("");
  const retry=useRef<{id:string;text:string}>();
  const log=useRef<HTMLDivElement>(null);
  const box=useRef<HTMLDivElement>(null);
  const visible=lines.filter(m=>!ignored.includes(m.sender));
  const unread=visible.filter(m=>m.seq>seen&&m.sender!==me).length;
  useEffect(()=>{
    if(!open)return;
    const v=visualViewport;
    function resize(){
      if(v&&box.current)Object.assign(box.current.style,{height:v.height+"px",top:v.offsetTop+"px"});
    }
    resize();
    v?.addEventListener("resize",resize);
    v?.addEventListener("scroll",resize);
    return ()=>{v?.removeEventListener("resize",resize);v?.removeEventListener("scroll",resize)};
  },[open]);
  useEffect(()=>{
    if(!open||!lines.length)return;
    const n=lines[lines.length-1].seq;
    mark(n);save(key,String(n));
    if(log.current)log.current.scrollTop=log.current.scrollHeight;
  },[lines,open]);
  async function send(report?:string){
    if(!token||busy||(!report&&!draft.trim()))return;
    wait(true);say("Отправка…");
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),10000);
    try{
      if(!report&&retry.current?.text!==draft)retry.current={id:crypto.randomUUID(),text:draft};
      const line=await request<Letter>("/hut/"+hut+"/talk",token,report?{kind:"report",id:report}:retry.current,controller.signal);
      if(!report){receive([line]);write("");retry.current=undefined}
      say(report?"Жалоба принята":"Доставлено в избу");
    }catch(e){say(e instanceof Error?e.message:"Повторите отправку")}
    finally{clearTimeout(timer);wait(false)}
  }
  function hide(ids:string[]){mute(ids);save(key+".hide",ids.join(","))}
  return <><button className="talk-key" aria-label={"Чат общины, непрочитано "+unread} onClick={()=>toggle(true)}>Чат{unread?" "+unread:""}</button>
    {open&&createPortal(<div className="hut-talk" role="dialog" aria-label="Чат общины" ref={box}>
      <section><div className="talk-row"><strong>Разговор у огня</strong><button onClick={()=>toggle(false)}>Свернуть</button></div>
      <small role="status">{wsConnected?status||"На связи":"Восстанавливаем связь…"}</small>
      <details className="hut-roster"><summary>Жители · {residents.filter(r=>r.is_online&&!r.away).length} на связи</summary>
        {residents.map(r=><div key={r.id}>{r.name} · {!wsConnected?"связь потеряна":!r.is_online?"офлайн":r.away?"отошёл":r.on_road?"в походе":!r.in_home?"вне избы":r.walk?"идёт":r.activity||(r.room_location==="izba"?"в избе":"в клети")}</div>)}
      </details>
      <div className="talk-log" ref={log} role="log">
        {!visible.length&&<p>Здесь слышат только свои. Договоритесь, кто принесёт дрова.</p>}
        {visible.map(m=><article key={m.id}><strong>{m.sender===me?"Вы":m.name}</strong> · {new Date(m.at).toLocaleTimeString("ru",{hour:"2-digit",minute:"2-digit"})}
          <p>{m.text}</p>{m.sender!==me&&<details><summary>Действия</summary>
            <button onClick={()=>hide([...ignored,m.sender])}>Скрыть автора</button>
            <button disabled={busy} onClick={()=>void send(m.id)}>Пожаловаться</button></details>}</article>)}
      </div>
      {!!ignored.length&&<button onClick={()=>hide([])}>Вернуть скрытых · {ignored.length}</button>}
      <form className="talk-row" onSubmit={e=>{e.preventDefault();void send()}}>
        <input aria-label="Сообщение" maxLength={280} placeholder="Сказать своим…" value={draft} disabled={busy} onChange={e=>write(e.target.value)}/>
        <button disabled={!wsConnected||!draft.trim()||busy}>Послать</button>
      </form></section></div>,document.body)}
  </>;
}
