import {useEffect,useRef,useState,type ReactNode} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {encounterObject225} from "./exploration225";
import "./exploration225.css";

export const privateExplore225=import.meta.env.VITE_SHRON225_PRIVATE_ART==="1";
/** Local affordance only. Commands / availability are supplied by Journey094.
 * Keep same normal decision controls if art is absent, even on small displays. */
export function ExplorationObject225({eventId,busy,onOpen}:{eventId:string;busy:boolean;onOpen:()=>void}){
 const item=encounterObject225(eventId);
 const [failed,setFailed]=useState(false),[loaded,setLoaded]=useState(false);
 if(!privateExplore225||!item||failed)return null;
 return <button type="button" className="exploration225-object" data-explore225={item.art}
    aria-label={item.name+": действия"} title={item.name} hidden={!loaded}
    style={{width:item.scale+"%"}} disabled={busy} onClick={onOpen}>
    <img alt="" decoding="async" src={contentAsset147("/assets/shron225-private/explore/"+item.art+".webp")}
      onLoad={()=>setLoaded(true)} onError={()=>setFailed(true)}/>
    <span className="exploration225-touch" aria-hidden="true">⌁</span>
 </button>;
}
/** The exactly same native buttons, nothing is selected or sent by the art itself.
 * The layout uses the available scene area while the originating picture remains
 * visible; any choice invokes the original path and returns to a new scene. */
export function ExplorationChoices225({children,close}:{children:ReactNode;close:()=>void}){
 const sheet=useRef<HTMLDivElement>(null);
 useEffect(()=>{sheet.current?.focus({preventScroll:true});},[]);
 return <div className="exploration225-choices" ref={sheet} role="group" tabIndex={-1}
         aria-label="Действия с объектом" onKeyDown={e=>{if(e.key==="Escape"){e.preventDefault();close();}}}>
     <div className="exploration225-choice-heading"><span>Что сделать?</span><button type="button" onClick={close} aria-label="Закрыть действия">×</button></div>
     <div className="trail-choices travel094-actions">{children}</div>
 </div>;
}
