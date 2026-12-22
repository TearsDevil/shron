import {useRef,useState} from "react";
import {ArtTrailIcon as TravelIcon} from "./TrailIcon095";

export function JourneyReading153({title,text,sign,result=false,onReadFlavor}:{
 title:string;text:string;sign?:string;result?:boolean;
 onReadFlavor?:()=>{label:string;text:string}|undefined;
}){
 const sheet=useRef<HTMLDialogElement>(null), opener=useRef<HTMLButtonElement>(null);
 const [flavor,setFlavor]=useState<{label:string;text:string}|undefined>();
 const attempted=useRef(false);
 const close=()=>{sheet.current?.close();opener.current?.focus();};
 const label=result?"Прочитать итог полностью":"Прочитать описание события";
 return <>
  <button type="button" ref={opener} className="travel094-bag travel153-read" aria-label={label} onClick={()=>{
   const dialog=sheet.current;
   if(!dialog||dialog.open)return;
   if(!attempted.current&&onReadFlavor){attempted.current=true;setFlavor(onReadFlavor());}
   const scroll=dialog.querySelector(".event095-full");
   dialog.showModal();
   if(scroll)scroll.scrollTop=0;
  }}>
   <TravelIcon name="note"/><span aria-hidden="true">{result?"Итог":"Читать"}</span>
  </button>
  <dialog ref={sheet} className="travel094-kit travel153-reader" aria-label={result?"Полный итог события":"Описание: "+title} onCancel={e=>{e.preventDefault();close();}}>
   <div className="travel094-kit-head"><h3>{title}</h3><button type="button" className="travel094-bag" autoFocus aria-label={result?"Закрыть итог":"Закрыть описание"} onClick={close}><TravelIcon name="close"/></button></div>
   <div className="travel094-kit-scroll event095-full" tabIndex={0} role="region" aria-label={result?"Текст итога":"Полный текст события"}>
    <p>{text}</p>{sign&&<p className="omen">{sign}</p>}
    {flavor&&<aside data-road-lore144><strong>{flavor.label}</strong><p>{flavor.text}</p></aside>}
   </div>
  </dialog>
 </>;
}
export function longJourneyText153(text:string){return text.length>88||text.includes("\n");}
