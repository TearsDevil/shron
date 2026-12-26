import {useEffect,useRef,useState} from "react";
import {createPortal} from "react-dom";
import {GameButton,GameHeading,GameMedallion,GameMeter,GameNotice} from "./GameUi096";
import {TravelIcon} from "./TrailIcon095";
import {applyReplay211A,beginReplay211A,replayArt211A,replayItems211A,replayTopics211A,viewReplay211A} from "./tutorialReplay211aModel";
import "./tutorialReplay211a.css";
import {BorislavPortrait219} from "./BorislavPortrait219";
import {replayEmotion219} from "./borislav219Model";

/** A native top-layer dialog keeps the live screen mounted but inert.
 * No GameStore, requests, auth, localStorage, or native command IDs.
 */
export function TutorialReplay211A({onClose}:{onClose:()=>void}){
 const [state,setState]=useState(beginReplay211A),[topics,setTopics]=useState(false);
 const dialog=useRef<HTMLDialogElement>(null),content=useRef<HTMLDivElement>(null),origin=useRef<HTMLElement|null>(null);
 const view=viewReplay211A(state);
 useEffect(()=>{
  const node=dialog.current;if(!node)return;
  origin.current=document.activeElement instanceof HTMLElement?document.activeElement:null;
  node.showModal();
  return ()=>{if(node.open)node.close();if(origin.current?.isConnected)origin.current.focus({preventScroll:true});};
 },[]);
 // New step starts at top; no timers, frame loops, or position changes to underlying game.
 useEffect(()=>{content.current?.scrollTo({top:0});},[state.step]);
 const close=()=>onClose();
 return createPortal(<dialog ref={dialog} className="tutorial211a-dialog" data-replay211a="true" aria-label="Повторить обучение" onCancel={e=>{e.preventDefault();e.stopPropagation();close();}}>
  <div className="tutorial211a-header">
   <GameHeading title="Повторить обучение" eyebrow="УЧЕБНЫЙ ПОВТОР" art={<img src={replayArt211A.wood} alt="" decoding="async"/>}>
    <GameMedallion aria-label="Закрыть обучение" icon={<TravelIcon name="close"/>} onClick={close} autoFocus/>
   </GameHeading>
   <p className="tutorial211a-lock">Только учебная копия. Реальный герой, вещи, сюжет, награды и летопись не меняются.</p>
  </div>
  <div ref={content} className="tutorial211a-content">
   <div className="tutorial211a-progress"><span>Урок {view.lesson} из 8</span><meter min={0} max={8} value={view.lesson} aria-label="Номер учебного урока"/></div>
   <figure className="tutorial211a-scene" data-scene={view.art}>
    <img className="tutorial211a-backdrop" src={replayArt211A[view.art]} alt="" decoding="async"/>
    {view.speaker&&<BorislavPortrait219 className="tutorial211a-portrait" emotion={replayEmotion219(state.step,state.introReply)} legacy={replayArt211A.elder} alt="Борислав"/>}
    {view.foe&&<img className="tutorial211a-foe" src={replayArt211A.foe} alt="Шишига" decoding="async"/>}
    <figcaption>{view.place}</figcaption>
   </figure>
   <h3>{view.title}</h3><p className="tutorial211a-story">{view.description}</p>
   {state.notice&&<GameNotice className="tutorial211a-notice">{state.notice}</GameNotice>}
   {view.foe&&state.step==="fight"&&<GameMeter label="Учебная Шишига" value={state.foe} max={45} kind="health"/>}
   <div className="tutorial211a-vitals" aria-label="Учебные показатели">
    <GameMeter label="Учебное здоровье" value={state.hp} max={100} kind="health"/>
    <GameMeter label="Учебные силы" value={state.energy} max={100} kind="energy"/>
   </div>
   {state.step==="trail"&&state.keyFound&&<GameNotice className="tutorial211a-notice">В учебной дорожной сумке: ключ старосты. Он ещё не возвращён в избу.</GameNotice>}
   {Object.values(state.items).some(Boolean)&&<div className="tutorial211a-bag" aria-label="Учебная сумка">
    <b>Учебная сумка</b><div>{Object.entries(state.items).map(([id,count])=>{
     const item=replayItems211A[id as keyof typeof replayItems211A];return <span key={id}><img src={replayArt211A[item.art]} alt="" decoding="async"/>{item.label} ×{count}{id==="club"&&state.equipped&&<em> · в руке</em>}</span>;
    })}</div>
   </div>}
   <div className="tutorial211a-choices">{view.choices.map(option=><GameButton key={option.id} data-replay-action={option.id}
     onClick={()=>setState(current=>applyReplay211A(current,option.id))} disabled={option.disabled}
     icon={option.art?<img src={replayArt211A[option.art]} alt="" decoding="async"/>:undefined}>{option.label}</GameButton>)}</div>
   {state.step==="done"&&<GameButton tone="primary" onClick={close}>Вернуться в игру</GameButton>}
  </div>
  <footer className="tutorial211a-controls">
   <GameButton aria-expanded={topics} onClick={()=>setTopics(x=>!x)}>Выбрать тему</GameButton>
   <GameButton onClick={()=>{setState(beginReplay211A());setTopics(false);}}>Заново</GameButton>
   {topics&&<div className="tutorial211a-topics" role="group" aria-label="Темы обучения">{replayTopics211A.map(t=><GameButton key={t.id} onClick={()=>{setState(beginReplay211A(t.id));setTopics(false);}}>{t.label}</GameButton>)}</div>}
  </footer>
 </dialog>,document.body);
}
