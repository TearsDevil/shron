import {useEffect,useRef,useState} from "react";
import {request,ApiResponseError} from "../api/client";
import {useGameStore} from "../store/useGameStore";

type Status={available:boolean;eligible:boolean;reason?:string;resetCount?:number;repeatEnabled?:boolean};
type Preparation={token:string;expiresAt:string;characterName:string;confirmationText:string;generation?:number};
// The confirmation may outlive the settings panel. Prevent parallel submits
// even if the user dismisses and reopens it before the HTTP response.
let confirming=false;

// Only the server determines owner authorization. No identifier or local role flag
// is bundled in the client. The dangerous operation never runs on a GET or mount.
export function OwnerReset211A(){
 const token=useGameStore(s=>s.token);
 const [status,setStatus]=useState<Status>();
 const [stage,setStage]=useState<0|1|2>(0);
 const [draft,setDraft]=useState<Preparation>();
 const [phrase,setPhrase]=useState("");
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState("");
 const active=useRef(false),pending=useRef(false),panel=useRef<HTMLDivElement>(null);
 // Small mobile viewports should reveal the deliberate confirmation immediately,
 // rather than leave its text below four audio sliders.
 useEffect(()=>{if(stage!==0)panel.current?.scrollIntoView({block:"start",behavior:"auto"});},[stage,error]);
 useEffect(()=>{
  active.current=true;
  const c=new AbortController();
  setStatus(undefined);setStage(0);setDraft(undefined);setPhrase("");setError("");
  if(token)void request<Status>("/owner-reset/status",token,undefined,c.signal).then(result=>{
   if(!c.signal.aborted)setStatus(result);
  }).catch(()=>{/* Ordinary users and disabled features see nothing. */});
  return()=>{active.current=false;c.abort();};
 },[token]);
 if(!token||!status?.available)return null;
 const cancel=()=>{setStage(0);setDraft(undefined);setPhrase("");setError("");};
 async function prepare(){
  if(!token||pending.current||confirming)return;
  pending.current=true;setBusy(true);setError("");
  try{
   const result=await request<Preparation>("/owner-reset/prepare",token,{});
   if(active.current&&useGameStore.getState().token===token){setDraft(result);setStage(2);}
  }catch(e){if(active.current)setError(e instanceof Error?e.message:"Не удалось подготовить новый старт.");}
  finally{pending.current=false;if(active.current)setBusy(false);}
 }
 async function confirm(){
  if(!token||!draft||phrase!==draft.confirmationText||pending.current||confirming||useGameStore.getState().token!==token)return;
  confirming=true;pending.current=true;setBusy(true);setError("");
  try{
   const result=await request<{reset:boolean;backupId:string;generation?:number}>("/owner-reset/confirm",token,{token:draft.token,confirmationText:phrase});
   if(!result.reset)throw new Error("Сервер не подтвердил новый старт.");
   // Re-authenticate via Telegram and discard all old store, sockets, requests,
   // modal state and cached screen data by reloading the document only after commit.
   useGameStore.getState().disposeGame();
   location.reload();
  }catch(e){
   if(e instanceof ApiResponseError&&e.status===409&&active.current&&useGameStore.getState().token===token){
    confirming=false;pending.current=false;setBusy(false);
    setDraft(undefined);setPhrase("");setStage(1);setError(e.message);return;
   }
   // A response can be lost after the commit. Do not retry automatically or use
   // a possibly stale snapshot; a fresh auth/snapshot resolves the ambiguity.
   useGameStore.getState().disposeGame();
   location.reload();
  }
  // On success or ambiguity retain the lock until the document is replaced.
 }
 return <div ref={panel} data-owner-reset211a style={{borderTop:"1px solid #94734b",paddingTop:10,marginTop:10,display:"grid",gap:8}}>
  <strong>Управление персонажем</strong>
  {typeof status.resetCount==="number"&&status.resetCount>0&&<small>Сохранено точек нового старта: {status.resetCount}</small>}
  {error&&<p role="alert">{error}</p>}
  {stage===0?<><button disabled={!status.eligible||confirming} onClick={()=>setStage(1)}>Начать заново</button>{!status.eligible&&status.reason&&<small>{status.reason}</small>}</>:
  stage===1?<><strong>Первое подтверждение</strong><p>Начать прохождение с самого начала? {status.repeatEnabled?"Это тестовый сброс. Каждый новый старт создаёт отдельную закрытую резервную копию личного прогресса и вещей текущего героя; предыдущие копии сохраняются. Активное прохождение начнётся заново.":"Это однократный тестовый сброс. Личный прогресс и вещи текущего героя будут сохранены в закрытой резервной копии и удалены из активного прохождения."} Общая изба и другие игроки останутся.</p><button disabled={busy} onClick={()=>void prepare()}>Продолжить к подтверждению</button><button disabled={busy} onClick={cancel}>Отмена</button></>:
  draft&&<><strong>Окончательное подтверждение</strong><p>Герой: {draft.characterName}. {typeof draft.generation==="number"&&<>Новый старт № {draft.generation}. </>}Перед сбросом будет создана отдельная резервная копия. Введите «{draft.confirmationText}».</p>
  <input aria-label="Фраза подтверждения" type="text" autoComplete="off" value={phrase} disabled={busy} style={{width:"100%",minHeight:36,color:"#ffe2b0",background:"#21150e",border:"1px solid #9a7144"}} onChange={e=>setPhrase(e.target.value)}/>
  <button disabled={busy||phrase!==draft.confirmationText} onClick={()=>void confirm()}>Подтвердить новый старт</button><button disabled={busy} onClick={cancel}>Отмена</button></>}
 </div>;
}
