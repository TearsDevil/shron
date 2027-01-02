import {DecisionMemory196} from "./DecisionMemory196";
import {CampaignBook171,HearthSigil171} from "./Campaign171";
import type {Campaign171} from "./objective141";
import {SparksHud} from "../sparks153/SparksHud";
import {useEffect,useRef,useState,type ReactNode,type SyntheticEvent} from "react";
import {JourneyReading153} from "./JourneyReading153";
import {StoryMeters094,type StoryVitals094} from "./StoryVitals094";
import {ArtTrailIcon as TravelIcon} from "./TrailIcon095";
import "./storyScene095.css";
import {Frame681,Plate681} from "./gameKit681/GameKit681";
import "./story702.css";

export type StorySceneKey="map"|"read"|"clues"|"weather"|"campaign"|"memory196";
const iconFor={map:"map",read:"note",clues:"eye",weather:"road",campaign:"note",memory196:"note",close:"close"} as const;
export type StoryPocket095={id:StorySceneKey;label:string;content:ReactNode};
export function StoryScene095({region,title,description,note,vitals,weather,actions,exit,pockets,scene,pressure,outcome,remains,campaign,memory196,conversation}:{
 region:string;title:string;description?:string;note?:string;vitals?:StoryVitals094;
 campaign?:Campaign171;memory196?:{token:string;story:string};weather?:ReactNode;actions:ReactNode;exit?:ReactNode;pockets:StoryPocket095[];scene?:ReactNode;pressure?:ReactNode;outcome?:ReactNode;remains?:ReactNode;conversation?:ReactNode;
}){
 const [active,setActive]=useState<StorySceneKey>();
 const dialog=useRef<HTMLDialogElement>(null),trigger=useRef<HTMLButtonElement|null>(null);
 const memoryPocket:StoryPocket095[] = memory196?[{id:"memory196",label:"Память решений",content:<DecisionMemory196 token={memory196.token} story={memory196.story} back={close}/>}]:[];
 const tools:StoryPocket095[]=campaign?[{id:"campaign",label:"Последний очаг",content:<div className="campaign171-story-pocket"><CampaignBook171 campaign={campaign}/></div>},...pockets,...memoryPocket]:[...pockets,...memoryPocket];
 const selected=tools.find(pocket=>pocket.id===active);
 useEffect(()=>{
  if(!selected)return;
  const node=dialog.current;
  if(node&&!node.open)node.showModal();
  return ()=>{if(node?.open)node.close();};
 },[!!selected]);
 function close(){
  dialog.current?.close();setActive(undefined);trigger.current?.focus();
 }
 function open(event:SyntheticEvent<HTMLButtonElement>,id:StorySceneKey){
  trigger.current=event.currentTarget;setActive(id);
 }
 return <div className="story095-stage" data-story095-stage data-remains155={!!remains||undefined}>
  <div className="story095-hud" data-story095-hud>
   <div className="story095-top"><h1 data-campaign171-native={!!campaign||undefined}><Plate681>{region}</Plate681></h1>
    <div className="story095-tools" aria-label="Сведения о пути">{tools.map(pocket=><button type="button" className="story095-medal"
      key={pocket.id} aria-label={pocket.label} title={pocket.label} aria-haspopup="dialog" aria-expanded={active===pocket.id} data-story095-tool={pocket.id} onClick={event=>open(event,pocket.id)}>{pocket.id==="campaign"?<HearthSigil171 className="campaign171-native-sigil"/>:pocket.id==="memory196"?<img src="/assets/041/book.webp" alt="" width={24} height={24}/>:<TravelIcon name={iconFor[pocket.id]}/>}</button>)}</div>
   </div>
   <StoryMeters094 vitals={vitals}/>{weather}
   <SparksHud/>
  </div>
  <div className="story095-view" data-story095-view>{scene}{remains}{pressure}</div>
  <Frame681 tone="leather" as="section" className="story095-dock" data-story095-dock>
   {!conversation&&outcome}
   <div className="story095-caption">
    <div className="story095-caption-top"><h2><Plate681>{title}</Plate681></h2></div>
    {(description||note)&&(conversation?<details className="story702-previous-talk"><summary>Событие и приметы</summary><JourneyReading153 expanded title={title} text={description||note||""}/></details>:<JourneyReading153 key={title+":"+description} title={title} compact702 text={description||note||""} sign={description?note:undefined}/>)}
    {conversation&&description&&note&&<p className="story702-required-sign">{note}</p>}
   </div>
   {conversation}
   <div className="story095-rail">{actions}{exit}</div>
   {conversation&&outcome}
  </Frame681>
  {selected&&<dialog ref={dialog} className="story095-sheet" aria-label={selected.label} onCancel={event=>{event.preventDefault();close();}}>
   <div className="story095-sheet-top"><h2>{selected.label}</h2><button type="button" className="story095-medal" aria-label="Закрыть сведения" autoFocus onClick={close}><TravelIcon name="close"/></button></div>
   <div className="story095-sheet-content" tabIndex={0} role="region" aria-label="Текст и сведения">{selected.content}</div>
  </dialog>}
 </div>;
}
