import React,{useState,useEffect,useLayoutEffect,useRef,useCallback} from "react";
import {Art220} from "./Art220";
import {createPortal} from "react-dom";
import {request} from "../api/client";
import {useGameStore,useLetters,receive,type Letter} from "../store/useGameStore";
import {isForeground136,useForeground136} from "../lifecycle/foreground136";
import {countUnread,decodeRead,decodeReadPair,readWrites,markViewed,mergeRead,sameRead,visibleReply,type ReadState} from "../community220/readCursor";

function read(key:string){
  try{return localStorage.getItem(key)||""}catch{return ""}
}
function save(key:string,value:string){
  try{localStorage.setItem(key,value)}catch{/* private mode */}
}
export function Talk(){
  const me=useGameStore(s=>s.snapshot?.me.id);
  const hut=useGameStore(s=>s.snapshot?.hut.id);
  return me&&hut?<HutTalk key={hut+"."+me} hut={hut} me={me}/>:null;
}
function HutTalk({hut,me}:{hut:string;me:string}){
  const lines=useLetters(s=>s.lines);
  const [open,toggle]=useState(false);
  const snapshot=useGameStore(s=>s.snapshot);
  const wsConnected=useGameStore(s=>s.wsConnected);
  const token=useGameStore(s=>s.token);
  const residents=useGameStore(s=>open?(s.liveResidents??s.snapshot?.residents):undefined)??snapshot?.residents??[];
  const key="talk."+hut+"."+me;
  const sparseKey=key+".read220";
  const [seen,mark]=useState<ReadState>(()=>decodeReadPair(read(key),read(sparseKey)));
  const seenRef=useRef(seen);
  const [ignored,mute]=useState(()=>read(key+".hide").split(",").filter(Boolean));
  const [draft,write]=useState("");
  const [replyTo,chooseReply]=useState<string>();
  const [focusedLetter,highlight]=useState<string>();
  const swipe=useRef<{id:string;pointer:number;x:number;y:number}>();
  const input=useRef<HTMLInputElement>(null);
  const [busy,wait]=useState(false);
  const [status,say]=useState("");
  const retry=useRef<{id:string;text:string;replyTo?:string}>();
  const log=useRef<HTMLDivElement>(null);
  const box=useRef<HTMLDivElement>(null);
  const opened=useRef(false);
  const following=useRef(true);
  const foreground=useForeground136();
  const visible=lines.filter(m=>!ignored.includes(m.sender));
  const target=visibleReply(lines,replyTo,ignored);
  const unavailable=!!replyTo&&!target;
  const unreadLines=countUnread(lines,seen,me,ignored);
  const unread=unreadLines.length;
  const unreadRef=useRef(unreadLines);
  unreadRef.current=unreadLines;
  const persist=useCallback((next:ReadState)=>{
    // A different tab may have advanced this same character's read cursor.
    const legacy=read(key),sparse=read(sparseKey);
    const merged=mergeRead(mergeRead(seenRef.current,decodeReadPair(legacy,sparse)),next);
    if(!sameRead(seenRef.current,merged)){
      seenRef.current=merged;
      mark(merged);
    }
    // Keep the old scalar cursor until all preceding messages are known
    // read; a rollback may safely show extra unread but never skip them.
    const writes=readWrites(merged,legacy,sparse);
    if(writes.legacy!==undefined)save(key,writes.legacy);
    if(writes.sparse!==undefined)save(sparseKey,writes.sparse);
  },[key,sparseKey]);
  useEffect(()=>{
    const legacy=read(key);
    if(legacy.startsWith("{"))persist(seenRef.current);
    function sync(event:StorageEvent){
      if((event.key===key||event.key===sparseKey)&&event.newValue)persist(decodeRead(event.newValue));
      if(event.key===key+".hide")mute((event.newValue||"").split(",").filter(Boolean));
    }
    window.addEventListener("storage",sync);
    return ()=>window.removeEventListener("storage",sync);
  },[key,sparseKey,persist]);
  const updateTail=useCallback(()=>{
    const el=log.current;
    if(!el)return;
    following.current=el.scrollHeight-el.scrollTop-el.clientHeight<=6;
  },[]);
  function jumpToUnread(){
    const el=log.current;
    if(!el)return;
    const first=unreadRef.current[0];
    const target=first?el.querySelector<HTMLElement>('[data-letter-seq="'+first.seq+'"]'):null;
    // Avoid scrolling the document or positioning the newest message above
    // unread older messages. If all have been read, go to the latest.
    if(target)el.scrollTop+=target.getBoundingClientRect().top-el.getBoundingClientRect().top-2;
    else el.scrollTop=el.scrollHeight;
    updateTail();
  }
  useLayoutEffect(()=>{
    if(!open){opened.current=false;following.current=true;return;}
    if(!foreground)return;
    if(!opened.current){opened.current=true;jumpToUnread();}
    else if(following.current&&unreadRef.current.length){
      // Follow new arrivals only if the player was on the latest page.
      // Retain the oldest unread message rather than jumping past it.
      jumpToUnread();
    }
    updateTail();
    // Read-state changes alone must never trigger scroll or read resets.
  },[open,lines,ignored,foreground]);
  useEffect(()=>{
    if(!open)return;
    const v=window.visualViewport;
    function resize(){
      if(v&&box.current)Object.assign(box.current.style,{height:v.height+"px",top:v.offsetTop+"px"});
    }
    resize();
    v?.addEventListener("resize",resize);
    v?.addEventListener("scroll",resize);
    return ()=>{v?.removeEventListener("resize",resize);v?.removeEventListener("scroll",resize)};
  },[open]);
  useEffect(()=>{
    const el=log.current;
    if(!open||!foreground||!el)return;
    let pending=0;
    const tallStarts=new Set<number>();
    function observe(){
      if(!log.current||!isForeground136()||!document.hasFocus())return;
      const bounds=el!.getBoundingClientRect();
      const top=bounds.top+el!.clientTop;
      const bottom=Math.min(bounds.bottom,top+el!.clientHeight);
      if(bottom<=top)return;
      const viewed=new Set<number>();
      for(const row of el!.querySelectorAll<HTMLElement>("[data-letter-seq]")){
        const seq=Number(row.dataset.letterSeq);
        const text=row.querySelector("p")?.getBoundingClientRect();
        if(!text)continue;
        // A full message body must actually have appeared in the scrollport.
        // For an exceptionally tall wrapped text, see its start and then end.
        if(text.top>=top-2&&text.bottom<=bottom+2)viewed.add(seq);
        else if(text.height>bottom-top){
          if(text.top>=top-2&&text.top<bottom)tallStarts.add(seq);
          if(tallStarts.has(seq)&&text.bottom>top&&text.bottom<=bottom+2)viewed.add(seq);
        }
      }
      if(viewed.size)persist(markViewed(seenRef.current,lines,viewed,me));
    }
    function schedule(){
      updateTail();
      window.clearTimeout(pending);
      // Debounce scroll/layout; opening and instantly closing is not a read.
      pending=window.setTimeout(observe,180);
    }
    const resize=new ResizeObserver(schedule);
    resize.observe(el);
    el.addEventListener("scroll",schedule,{passive:true});
    window.addEventListener("focus",schedule);
    schedule();
    return ()=>{
      window.clearTimeout(pending);resize.disconnect();
      el.removeEventListener("scroll",schedule);window.removeEventListener("focus",schedule);
    };
  },[open,lines,ignored,foreground,me,persist,updateTail]);
  function reply(id:string){
    if(busy||!visibleReply(lines,id,ignored))return;
    chooseReply(id);
    input.current?.focus({preventScroll:true});
  }
  function pointerStart(e:React.PointerEvent,m:Letter){
    if(e.pointerType==="mouse"||(e.target as HTMLElement).closest("button,details"))return;
    swipe.current={id:m.id,pointer:e.pointerId,x:e.clientX,y:e.clientY};
  }
  function pointerEnd(e:React.PointerEvent,m:Letter){
    const start=swipe.current;swipe.current=undefined;
    if(!start||start.id!==m.id||start.pointer!==e.pointerId)return;
    const dx=e.clientX-start.x,dy=e.clientY-start.y;
    if(Math.abs(dx)>=48&&Math.abs(dx)>Math.abs(dy)*1.6)reply(m.id);
  }
  function jumpToLetter(id:string){
    const el=log.current;
    if(!el||!visibleReply(lines,id,ignored))return;
    const row=Array.from(el.querySelectorAll<HTMLElement>("[data-letter-id]")).find(node=>node.dataset.letterId===id);
    if(!row)return;
    el.scrollTop+=row.getBoundingClientRect().top-el.getBoundingClientRect().top-6;
    highlight(id);updateTail();
  }
  async function send(report?:string){
    if(!token||busy||(!report&&(!draft.trim()||unavailable)))return;
    wait(true);say("Отправка…");
    const controller=new AbortController();
    const timer=setTimeout(()=>controller.abort(),10000);
    try{
      if(!report&&(retry.current?.text!==draft||retry.current?.replyTo!==replyTo))retry.current={id:crypto.randomUUID(),text:draft,...(replyTo?{replyTo}:{})};
      const line=await request<Letter>("/hut/"+hut+"/talk",token,report?{kind:"report",id:report}:retry.current,controller.signal);
      if(!report){
        const current=useGameStore.getState().snapshot;
        if(current?.hut.id===hut&&current.me.id===me)receive([line]);
        write("");chooseReply(undefined);retry.current=undefined;
      }
      say(report?"Жалоба принята":"Доставлено в избу");
    }catch(e){say(e instanceof Error?e.message:"Повторите отправку")}
    finally{clearTimeout(timer);wait(false)}
  }
  function hide(ids:string[]){mute(ids);save(key+".hide",ids.join(","))}
  return <><button className="talk-key" aria-label={"Чат общины, непрочитано "+unread} data-unread220={unread} onClick={()=>toggle(true)}><Art220 name="chat" size={19}/>Чат{unread>0&&<span className="talk-unread220" aria-hidden="true">{unread}</span>}</button>
    {open&&createPortal(<div className="hut-talk" role="dialog" aria-label="Чат общины" ref={box}>
      <section><div className="talk-row"><strong>Разговор у огня</strong><button onClick={()=>toggle(false)}>Свернуть</button></div>
      <small role="status">{wsConnected?status||"На связи":"Восстанавливаем связь…"}</small>
      <details className="hut-roster"><summary>Жители · {residents.filter(r=>r.is_online&&!r.away).length} на связи</summary>
        {residents.map(r=><div key={r.id}>{r.name} · {!wsConnected?"связь потеряна":!r.is_online?"офлайн":r.away?"отошёл":r.on_road?"в походе":!r.in_home?"вне избы":r.walk?"идёт":r.activity||(r.room_location==="izba"?"в избе":"в клети")}</div>)}
      </details>
      <div className="talk-log" ref={log} role="log">
        {!visible.length&&<p>Здесь слышат только свои. Договоритесь, кто принесёт дрова.</p>}
        {visible.map(m=>{
          const quoted=visibleReply(lines,m.replyTo,ignored);
          return <article key={m.id} data-letter-seq={m.seq} data-letter-id={m.id} data-highlight={focusedLetter===m.id||undefined} onPointerDown={e=>pointerStart(e,m)} onPointerUp={e=>pointerEnd(e,m)} onPointerCancel={()=>{swipe.current=undefined}}><strong>{m.sender===me?"Вы":m.name}</strong> · {new Date(m.at).toLocaleTimeString("ru",{hour:"2-digit",minute:"2-digit"})}
          {m.replyTo&&(quoted?<button type="button" className="talk-quote234s" onClick={()=>jumpToLetter(quoted.id)} aria-label={"Перейти к сообщению "+quoted.name}><strong>{quoted.sender===me?"Вы":quoted.name}</strong><span>{quoted.text}</span></button>:<small className="talk-quote234s talk-quote-unavailable234s">Исходная запись недоступна</small>)}
          <p>{m.text}</p><div className="talk-letter-actions234s"><button type="button" className="talk-reply234s" disabled={busy} onClick={()=>reply(m.id)}>Ответить</button>{m.sender!==me&&<details><summary>Действия</summary>
            <button onClick={()=>hide([...ignored,m.sender])}>Скрыть автора</button>
            <button disabled={busy} onClick={()=>void send(m.id)}>Пожаловаться</button></details>}</div></article>})}
      </div>
      {unread>0&&<button type="button" className="talk-jump220" onClick={jumpToUnread}>К непрочитанным · {unread}</button>}
      {!!ignored.length&&<button onClick={()=>hide([])}>Вернуть скрытых · {ignored.length}</button>}
      {replyTo&&<div className="talk-composer-reply234s" aria-live="polite"><div>
        <strong>{target?"Ответ · "+(target.sender===me?"Вы":target.name):"Исходная запись недоступна"}</strong>
        {target&&<span>{target.text}</span>}
      </div><button type="button" disabled={busy} aria-label="Отменить ответ" onClick={()=>chooseReply(undefined)}>×</button></div>}
      <form className="talk-row" onSubmit={e=>{e.preventDefault();void send()}}>
        <input ref={input} aria-label="Сообщение" maxLength={280} placeholder="Сказать своим…" value={draft} disabled={busy} onChange={e=>write(e.target.value)}/>
        <button disabled={!wsConnected||!draft.trim()||busy||unavailable}><Art220 name="write" size={20}/>Послать</button>
      </form></section></div>,document.body)}
  </>;
}
