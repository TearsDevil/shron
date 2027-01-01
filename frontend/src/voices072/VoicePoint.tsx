import {useEffect,useId,useLayoutEffect,useRef,useState} from "react";
import {createPortal} from "react-dom";
import {request} from "../api/client";
import {useGameStore} from "../store/useGameStore";
import {savedPortrait097} from "../ui/EquipmentHero097";
import {contentAsset147} from "../art/contentAssets147";
import gatekeeperPortrait from "../combat061/art/gatekeeper-idle.webp";
import {suspendDialogueParent179} from "./dialogueLayer179";
import "./voices.css";
import {Frame681,Plate681,Action681} from "../ui/gameKit681/GameKit681";
import "./dialogue691.css";
import {publishVoiceNotes230,type ChronicleProjection097} from "../ui/chronicle097Data";
import {borislavArt219,BorislavPortrait219} from "../ui/BorislavPortrait219";
import {voiceEmotion219} from "../ui/borislav219Model";

type Status="locked"|"available"|"completed";
type Choice={id:string;label:string};
type Line={speaker:string;emotion?:string;text:string};
type Scene={id:string;speaker:string;title:string;text:string;status:Status;choices:Choice[];response?:string|null;selected?:string|null;lines?:Line[]};
type Notice={id:string;title:string;lines:Line[]};
type Voices={revision:number;notices?:Notice[];notes230?:ChronicleProjection097["voicesRead217"];applied?:boolean;scenes:Scene[];quest?:{status:Status|"declined"|"in_progress";title:string;summary:string;clues?:string[]}};
const endpoint="/v072/voices";
const voiceArt="/assets/073/voices/";
const portrait="/assets/0.3.0/portraits/portrait_elder_borislav.png";
const enableLocal=import.meta.env.VITE_SHRON_VOICES072==="1";
const allowed=new Set(["localhost","127.0.0.1","[::1]"]);
export type VoiceId="meet_borislav"|"first_workbench"|"first_expedition"|"gatekeeper_warning"|"gatekeeper_return"|"ridge_witness_note";

export function VoicePoint({token,ids,version=0,notices=false,inline=false}:{
  token:string;ids:readonly VoiceId[];version?:number;notices?:boolean;inline?:boolean;
}){
  // Built Render images do not receive Vite runtime variables. On HTTPS
  // the authenticated server owns availability; disabled servers return 404.
  const enabled=allowed.has(location.hostname)?enableLocal:
    import.meta.env.PROD&&location.protocol==="https:";
  if(!enabled||!token)return null;
  return <LocalVoicePoint key={token} token={token} ids={ids} version={version} notices={notices} inline={inline}/>;
}

function LocalVoicePoint({token,ids,version,notices,inline}:{
  token:string;ids:readonly VoiceId[];version:number;notices:boolean;inline:boolean;
}){
  const [snapshot,setSnapshot]=useState<Voices>();
  const [opened,open]=useState<string>();
  const [sending,setSending]=useState(false);
  const [error,setError]=useState("");
  const action=useRef<AbortController>();
  const retry=useRef<{revision:number;sceneId:string;choiceId:string;operationId:string}>();
  const opener=useRef<HTMLButtonElement|null>(null);
  const update=(next:Voices)=>setSnapshot(prev=>prev && prev.revision>next.revision ? prev : next);
  useEffect(()=>{
    const controller=new AbortController();
    const timeout=window.setTimeout(()=>controller.abort(),5000);
    void request<Voices>(endpoint,token,undefined,controller.signal)
      .then(update).catch(()=>{}).finally(()=>window.clearTimeout(timeout));
    return ()=>{controller.abort();window.clearTimeout(timeout);};
  },[token,version,inline?undefined:opened]);
  useEffect(()=>()=>action.current?.abort(),[token]);
  const noteIds=["meet_borislav","first_workbench","first_expedition"];
  const relevantNote=ids.some(s=>noteIds.includes(s));
  const quest=snapshot?.quest;
  const clueCount=quest?.clues?.length??0;
  const noteProgress=!!quest&&relevantNote&&quest.status==="in_progress";
  const entries=(snapshot?.scenes.filter(s=>ids.includes(s.id as VoiceId)&&s.status!=="locked"&&(!noteIds.includes(s.id)||s.status!=="completed"||s.id===opened))??[]);
  if(notices)for(const note of snapshot?.notices??[]){
    const latest=note.lines[0];
    if(latest)entries.push({id:note.id,title:note.title,speaker:latest.speaker,text:latest.text,lines:note.lines,status:"completed",choices:[]});
  }
  const scene=inline?entries[0]:entries.find(s=>s.id===opened);
  async function choose(choiceId:string){
    if(action.current || !snapshot || !scene || scene.status!=="available")return;
    if(inline)open(scene.id);
    const prev=retry.current;
    const body = prev?.sceneId===scene.id && prev.choiceId===choiceId ? prev :
      {revision:snapshot.revision,sceneId:scene.id,choiceId,operationId:crypto.randomUUID()};
    retry.current=body;
    const controller=new AbortController();
    action.current=controller;
    setSending(true);setError("");
    const timeout=window.setTimeout(()=>controller.abort(),8000);
    try{
      const result=await request<Voices>(endpoint,token,body,controller.signal);
      update(result);retry.current=undefined;
      const current=useGameStore.getState();
      if(current.token===token&&current.snapshot?.me.id&&result.notes230){
        publishVoiceNotes230(current.snapshot.me.id,result.notes230);
        window.dispatchEvent(new Event("shron:voices230-changed"));
      }
      if(result.applied===false && result.scenes.find(s=>s.id===scene.id)?.status!=="completed")
        setError("Состояние изменилось. Можно выбрать ответ заново.");
    }catch{
      setError("Ответ пока не подтверждён. Можно сверить диалог или повторить тот же ответ.");
    }finally{
      clearTimeout(timeout);
      if(action.current===controller)action.current=undefined;
      setSending(false);
    }
  }
  async function refresh(){
    if(action.current)return;
    const signal=AbortSignal.timeout(6000);
    setError("");
    try{update(await request<Voices>(endpoint,token,undefined,signal));retry.current=undefined;}
    catch{setError("Не удалось сверить диалог. Попробуй снова.");}
  }
  const progress=noteProgress?<p className="voices230-progress" data-watch-note230 role="status">
    <b>Записка дозора · {clueCount}/2</b><br/>
    {quest?.clues?.includes("first_workbench")?"✓":"○"} Верстак · {quest?.clues?.includes("first_expedition")?"✓":"○"} Порог<br/>
    <small>Добровольная записка. Ночной пост выбирают в общине отдельно.</small>
  </p>:null;
  if(!entries.length)return progress;
  if(inline&&scene)return <details className="first217-voice" aria-label="Записка дозора" aria-busy={sending}>
    <summary>{quest?.status==="in_progress"?`Записка дозора · ${clueCount}/2`:quest?.status==="completed"?"Записка дозора · в летописи":quest?.status==="declined"?"Записка дозора · отклонена":"Записка дозора (необязательно)"}</summary>
    {scene.status==="available"?<>
      <p>{scene.text}</p>
      <div className="first217-responses">{scene.choices.map(c=><button type="button" key={c.id} data-voice-choice={c.id} disabled={sending} onClick={()=>void choose(c.id)}>{c.label}</button>)}</div>
    </>:scene.response?<p role="status">{scene.response}</p>:null}
    {progress}
    {error&&<><p role="status">{error}</p><button type="button" disabled={sending} onClick={()=>void refresh()}>Сверить диалог</button></>}
  </details>;
  return <div className="voices072-points">
    {progress}
    {entries.map(s=><button type="button" key={s.id} className="voices072-trigger" data-voice-scene={s.id} aria-haspopup="dialog"
      onClick={e=>{opener.current=e.currentTarget;setError("");open(s.id);}}>
      <img alt="" src={voiceArt+(s.status==="completed"?"quest-complete.webp":"quest-new.webp")} width="25" height="25"/> {s.title}
    </button>)}
    {scene && scene.status!=="locked" && <PortraitDialog key={scene.id} scene={scene} quest={notices?undefined:snapshot?.quest}
      sending={sending} error={error} choose={choose} refresh={refresh} onDismiss={()=>open(undefined)} opener={opener} suspendParent/>}
  </div>;
}

export function PortraitDialog({scene,quest,sending,error,choose,refresh,onDismiss,opener,portraitSrc,context,secondary,suspendParent=false}:{
 scene:Scene;quest?:Voices["quest"];sending:boolean;error:string;
 portraitSrc?:string;suspendParent?:boolean;context?:React.ReactNode;secondary?:{label:string;action:()=>void};
 choose:(choice:string)=>void;refresh:()=>void;onDismiss:()=>void;opener:React.RefObject<HTMLButtonElement|null>;
}){
 const ref=useRef<HTMLDialogElement>(null);
 const title=useId(), description=useId();
 // A new authoritative scene must never inherit the previous scene’s line.
 const [cursor,setCursor]=useState({id:scene.id,index:0});
 const lineIndex=cursor.id===scene.id?cursor.index:0;
 const line=scene.lines?.[lineIndex];
 const speaker=(scene.status==="completed"?scene.speaker:line?.speaker??scene.speaker);
 const hero=useGameStore(s=>s.snapshot?.me);
 const playerSpeaking=speaker==="Герой"||speaker==="Героиня";
 const portraitURL=playerSpeaking?savedPortrait097(hero?.appearance?.preset,hero?.gender):
   speaker==="Борислав"?portrait:speaker==="Гатейник"?gatekeeperPortrait:speaker===scene.speaker?portraitSrc:undefined;
 const shownName=playerSpeaking?(hero?.name||(hero?.gender==="FEMALE"?"Героиня":"Герой")):speaker;
 const [failedPortrait,failPortrait]=useState<string>();
 const showPortrait=!!portraitURL&&failedPortrait!==portraitURL;
 const questLabel=quest?.status==="completed"?"Завершено":quest?.status==="in_progress"?"В работе":quest?.status==="declined"?"Отклонено":"Поручение";
 const more=scene.status==="available" && lineIndex+1<(scene.lines?.length??0);
 useLayoutEffect(()=>{
  const dialog=ref.current;
  if(!dialog)return;
  const restore=suspendParent?suspendDialogueParent179(opener.current):()=>{};
  if(!dialog.open)dialog.showModal();
  return ()=>{
   if(dialog.open)dialog.close();
   restore();
   const source=opener.current;
   if(source?.isConnected)source.focus({preventScroll:true});
  };
 },[opener,suspendParent]);
 useLayoutEffect(()=>{const scroll=ref.current?.querySelector<HTMLElement>(".voices072-scroll");if(scroll)scroll.scrollTop=0},[scene.id,lineIndex,scene.status]);
 return createPortal(<dialog ref={ref} className="voices072-dialog" data-dialogue691="true" data-current-scene={scene.id} data-resident-dialog={portraitSrc?true:undefined} aria-labelledby={title} aria-describedby={description}
   onCancel={e=>{e.preventDefault();e.stopPropagation();onDismiss();}} onClick={e=>e.stopPropagation()} onKeyDown={e=>e.stopPropagation()} aria-busy={sending}>
  <div className="voices072-sheet">
   <div className="voices072-hero" data-speaker={speaker} data-player-speaking={playerSpeaking||undefined} data-no-portrait={!showPortrait||undefined}>
    {speaker==="Борислав"&&borislavArt219?<BorislavPortrait219 emotion={voiceEmotion219(scene,line)} voice/>:showPortrait&&<img key={portraitURL} src={contentAsset147(portraitURL!)} alt="" width="240" height="240" decoding="async"
      data-voice-portrait={playerSpeaking?"player":speaker==="Гатейник"?"gatekeeper":"npc"} onError={()=>failPortrait(portraitURL)}/>}
    <Plate681 className="voices072-nameplate">{shownName}</Plate681>
    {scene.status!=="completed"&&<button type="button" className="voices072-close" aria-label="Закрыть" onClick={onDismiss} autoFocus>✕</button>}
   </div>
   <Frame681 as="div" tone="leather" className="voices072-scroll" tabIndex={0}>
    <h2 id={title}>{scene.title}</h2>
    <p id={description} aria-live="polite" data-emotion={scene.status==="completed"?scene.lines?.find(l=>l.speaker===scene.speaker)?.emotion:line?.emotion}>{scene.status==="completed"?scene.text:line?.text??scene.text}</p>
    {scene.response && typeof scene.response==="string" && <p className="voices072-answer" data-speaker={scene.speaker} role="status">{scene.response}</p>}
    {quest?.status==="completed"&&scene.status==="completed"&&["first_workbench","first_expedition"].includes(scene.id)&&<p className="voices230-progress" role="status">Обе приметы записаны · 2/2. Записка теперь в летописи.</p>}
    {quest?.status!=="locked" && quest?.summary && <details><summary><img alt="" width="28" height="28" src={voiceArt+(quest.status==="completed"?"quest-complete.webp":"quest-new.webp")}/><span>{quest.title}<small>{questLabel}{quest.status==="in_progress"||quest.status==="completed"?" · "+(quest.clues?.length??0)+"/2":""}</small></span></summary><p>{quest.summary}</p></details>}
    {context}
    {error && <p className="voices072-error" role="status">{error}</p>}
   </Frame681>
   <div className="voices072-actions">
    {more && <Action681 className="voices072-next" icon={<img alt="" width="25" height="24" src={voiceArt+"continue.webp"}/>} onClick={()=>setCursor({id:scene.id,index:lineIndex+1})}>Дальше</Action681>}
    {scene.status==="available" && !more && scene.choices.map(c=><Action681 key={c.id}
       data-voice-choice={c.id} onClick={()=>choose(c.id)} disabled={sending}>{c.label}</Action681>)}
    {secondary && <Action681 onClick={secondary.action} disabled={sending}>{secondary.label}</Action681>}
    {error && <Action681 onClick={refresh} disabled={sending}>Сверить диалог</Action681>}
    {scene.status==="completed" && <Action681 onClick={onDismiss} autoFocus>Вернуться в игру</Action681>}
   </div>
  </div>
 </dialog>,document.body);
}
