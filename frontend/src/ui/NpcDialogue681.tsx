import type {ReactNode} from "react";
import {Frame681,Action681,Plate681,Tip681} from "./gameKit681/GameKit681";
import {BorislavPortrait219} from "./BorislavPortrait219";
import {prologueEmotion219} from "./borislav219Model";
import "./npcDialogue681.css";
import "./story702.css";
import {JourneyReading153} from "./JourneyReading153";

type Talk681={speaker:string;narration?:string;text:string;choices:readonly {id:string;label:string}[]};
/** Native Borislav utterance only. No guessed emotion, outcome, cost or choice. */
export function NpcDialogue681({talk,dialogueId,firstEvening,firstSteps,busy,choose,children}:{talk:Talk681;dialogueId?:string;firstEvening?:boolean;firstSteps:boolean;busy:boolean;choose:(id:string)=>void;children?:ReactNode}){
 const wake=dialogueId==="prologue_wake";
 return <section className={"story-panel first217-conversation npc681-conversation"+(firstSteps?" first142-dialogue":"")} data-npc681="true" data-goal-dialogue141 aria-label={`Разговор: ${talk.speaker}`} aria-busy={busy||undefined}>
   <div className="npc681-portrait-stage">
    <BorislavPortrait219 className="npc681-portrait" emotion={prologueEmotion219(dialogueId)} alt={talk.speaker}/>
    <Plate681 className="npc681-name">{talk.speaker}</Plate681>
   </div>
   <Frame681 tone="leather" as="div" className="npc702-copy">
   {talk.narration&&(wake||firstEvening)&&<p className="npc681-narration">{talk.narration}</p>}
   <div className="npc681-utterance" data-npc681-text><JourneyReading153 compact702 title={talk.speaker} text={talk.text}/></div>
   {talk.narration&&!wake&&!firstEvening&&<Tip681 className="npc681-listen" label="Прислушаться"><p>{talk.narration}</p></Tip681>}
   {children}
   <div className="npc681-choices" role="group" aria-label="Ответы" data-choice-count={talk.choices.length}>
    {talk.choices.map(c=><Action681 key={c.id} data-prologue-choice={c.id} disabled={busy} onClick={()=>choose(c.id)} icon={<img src="/assets/shron220-private/ui/chat.webp" alt=""/>}>{c.label}</Action681>)}
   </div>
  </Frame681>
 </section>;
}
