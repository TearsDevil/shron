import type {ReactNode} from "react";
import {Frame681,Action681,Plate681,Tip681} from "./gameKit681/GameKit681";
import {BorislavPortrait219} from "./BorislavPortrait219";
import {prologueEmotion219} from "./borislav219Model";
import "./npcDialogue681.css";
import "./story702.css";
import {JourneyReading153} from "./JourneyReading153";
import {TravelIcon} from "./TrailIcon095";
import "./sceneDialogue702.css";

type Talk681={speaker:string;narration?:string;text:string;choices:readonly {id:string;label:string}[]};
/** Native dialogue and event presentation. Only the known Borislav speaker
 * receives his canonical portrait; event titles and unknown speakers inhabit
 * the existing room without an invented character or scene image. */
export function NpcDialogue681({talk,dialogueId,firstEvening,firstSteps,busy,choose,children,sceneEvent=false}:{talk:Talk681;dialogueId?:string;firstEvening?:boolean;firstSteps:boolean;busy:boolean;sceneEvent?:boolean;choose:(id:string)=>void;children?:ReactNode}){
 const wake=dialogueId==="prologue_wake";
 const knownPortrait=!sceneEvent&&talk.speaker==="Борислав";
 return <section className={"story-panel first217-conversation npc681-conversation"+(firstSteps?" first142-dialogue":"")+(!knownPortrait?" scene702-dialogue":"")} data-npc681="true" data-goal-dialogue141 data-night-event={sceneEvent||undefined} data-scene-dialogue702={knownPortrait?undefined:sceneEvent?"night":"unknown-speaker"} aria-label={`${sceneEvent?"Событие":"Разговор"}: ${talk.speaker}`} aria-busy={busy||undefined}>
   {knownPortrait&&<div className="npc681-portrait-stage">
    <BorislavPortrait219 className="npc681-portrait" emotion={prologueEmotion219(dialogueId)} alt={talk.speaker}/>
    <Plate681 className="npc681-name">{talk.speaker}</Plate681>
   </div>}
   <Frame681 tone="leather" as="div" className="npc702-copy">
   {!knownPortrait&&<h2 className="scene702-title"><Plate681>{talk.speaker}</Plate681></h2>}
   {talk.narration&&(wake||firstEvening)&&<p className="npc681-narration">{talk.narration}</p>}
   <div className="npc681-utterance" data-npc681-text><JourneyReading153 compact702 title={talk.speaker} text={talk.text}/></div>
   {talk.narration&&!wake&&!firstEvening&&<Tip681 className="npc681-listen" label="Прислушаться"><p>{talk.narration}</p></Tip681>}
   {children}
   <div className="npc681-choices" role="group" aria-label={sceneEvent?"Действия":"Ответы"} data-choice-count={talk.choices.length}>
    {talk.choices.map(c=><Action681 key={c.id} data-prologue-choice={c.id} disabled={busy} onClick={()=>choose(c.id)} icon={sceneEvent?<TravelIcon name="hand"/>:<img src="/assets/shron220-private/ui/chat.webp" alt=""/>}>{c.label}</Action681>)}
   </div>
  </Frame681>
 </section>;
}
