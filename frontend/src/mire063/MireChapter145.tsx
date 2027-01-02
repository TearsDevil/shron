import type {MireChapter145,MireTurn145} from "./api";
import "./mireChapter145.css";
import "../ui/story702.css";
import {Frame681,Action681} from "../ui/gameKit681/GameKit681";
import {borislavArt219,BorislavPortrait219} from "../ui/BorislavPortrait219";

function Turns145({turns}:{turns:MireTurn145[]}){
 return <ul className="mire145-turns">{turns.map((turn,i)=>
  <li key={i}><strong>{turn.speaker}</strong><p>{turn.text}</p></li>)}</ul>;
}

export function ChapterGoal145({chapter}:{chapter:MireChapter145}){
 const step=chapter.current;
 return step?<p className="mire145-goal" data-mire145-current={step.id}><strong>{step.title}</strong> · {step.summary}</p>:null;
}

export function ChapterDialogue145({chapter,busy,send}:{chapter:MireChapter145;busy:boolean;send:(id:string)=>void}){
 const dialogue=chapter.dialogue;
 if(!dialogue)return null;
 return <Frame681 as="section" tone="leather" className="mire145-dialogue" aria-label="Разговор">
  <h3>{borislavArt219&&dialogue.speaker.startsWith("Борислав")&&<BorislavPortrait219 className="mire145-borislav219" emotion={dialogue.id==="report"?"grief":dialogue.id==="alarm"?"concern":"warning"}/>} {dialogue.speaker}</h3>
  {dialogue.turns.length>1&&<details className="story702-previous-talk"><summary>Предыдущие реплики ({dialogue.turns.length-1})</summary><Turns145 turns={dialogue.turns.slice(0,-1)}/></details>}
  <Turns145 turns={dialogue.turns.slice(-1)}/>
  <div aria-live="polite">{dialogue.answer&&<p className="mire-knowledge">{dialogue.answer}</p>}</div>
  {dialogue.choices.length>0&&<div className="mire063-actions" aria-label="Варианты ответа">
   {dialogue.choices.map(choice=><Action681 className="mire-step" data-choice={choice.id} disabled={busy} key={choice.id} onClick={()=>send(choice.id)} icon={<img src="/assets/shron220-private/ui/chat.webp" alt=""/>}>{choice.label}</Action681>)}
  </div>}
 </Frame681>;
}

export function ChapterNotes145({chapter,completed}:{chapter:MireChapter145;completed:boolean}){
 const found=chapter.clues.filter(clue=>!!clue.text).length;
 return <section className="mire145-notes" aria-label="Дело старой гати">
  <details>
   <summary>Задания гати · {chapter.tasks.filter(task=>task.status==="complete").length}/{chapter.tasks.length}</summary>
   <ol className="mire145-tasks">{chapter.tasks.map(task=><li key={task.id} data-progress={task.status} aria-current={task.status==="current"?"step":undefined}>
    <strong>{task.status==="later"?"Неразведанный этап":task.title}</strong>
    {task.status!=="later"&&<p>{task.summary}</p>}
   </li>)}</ol>
  </details>
  <details>
   <summary>Улики о смотрителе · {found}/{chapter.clues.length}</summary>
   <ul className="mire145-clues">{chapter.clues.map(clue=><li key={clue.id}><strong>{clue.title}</strong>{clue.text&&<p>{clue.text}</p>}</li>)}</ul>
  </details>
  {completed&&!!chapter.archive?.length&&<details data-mire145-archive>
   <summary>Разговоры у старой гати</summary>
   {chapter.archive.map(entry=><details key={entry.id}><summary>{entry.speaker}</summary><Turns145 turns={entry.turns}/></details>)}
  </details>}
 </section>;
}

export function ChapterPreparation145({notes}:{notes:string[]}){
 if(!notes.length)return null;
 return <details className="mire145-preparation">
  <summary>Что пригодится у шлюза</summary>
  <ul>{notes.map((line,i)=><li key={i}>{line}</li>)}</ul>
 </details>;
}
