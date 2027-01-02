import {useLayoutEffect,useRef,useState} from "react";
import "./storyReading220.css";

/** One in-scene reading field. It owns no game actions or modal state.
 * Scroll progress is a passive visual indicator, even on mobile engines
 * that hide native scrollbars. Only intentional opening of the existing
 * optional local lore note consumes its old cosmetic one-roll budget. */
export function JourneyReading153({title,text,sign,result=false,expanded=false,compact702=false,onReadFlavor}:{
 title:string;text:string;sign?:string;result?:boolean;expanded?:boolean;compact702?:boolean;
 onReadFlavor?:()=>{label:string;text:string}|undefined;
}){
 const frame=useRef<HTMLDivElement>(null), viewport=useRef<HTMLDivElement>(null);
 const prose=useRef<HTMLDivElement>(null), thumb=useRef<HTMLSpanElement>(null);
 const [unfold,setUnfold]=useState(false);
 const [flavor,setFlavor]=useState<{label:string;text:string}|undefined>();
 const [attempted,setAttempted]=useState(false), once=useRef(false);
 function measure(){
   const outer=frame.current,scroll=viewport.current,indicator=thumb.current;
   if(!outer||!scroll||!indicator)return;
   const height=scroll.clientHeight,total=scroll.scrollHeight,range=Math.max(0,total-height);
   outer.dataset.scrollable=String(range>1);
   if(range<=1||height<=0)return;
   const length=Math.min(height,Math.max(14,height*height/total));
   const offset=(height-length)*Math.min(1,Math.max(0,scroll.scrollTop/range));
   indicator.style.height=length+"px";
   indicator.style.transform="translateY("+offset+"px)";
 }
 useLayoutEffect(()=>{
   if(viewport.current)viewport.current.scrollTop=0;
   setUnfold(false);once.current=false;setAttempted(false);setFlavor(undefined);
   measure();
   const observer=typeof ResizeObserver==="undefined"?undefined:new ResizeObserver(measure);
   if(viewport.current)observer?.observe(viewport.current);
   if(prose.current)observer?.observe(prose.current);
   window.addEventListener("resize",measure);
   return()=>{observer?.disconnect();window.removeEventListener("resize",measure);};
 },[title,text,sign]);
 return <div ref={frame} className="story220-reader" data-story-scroll220={result?"result":"scene"} data-story-expanded251={expanded||undefined} data-scrollable="false" data-compact702={compact702&&!expanded&&text.length>105||undefined} data-unfold702={unfold||undefined}>
   <div ref={viewport} className="story220-scroll" role="region" aria-label={result?"Текст итога":"Текст события: "+title} tabIndex={expanded?undefined:0} onScroll={measure}>
    <div className="story220-prose" ref={prose}>
     <p className="story702-prose-source">{text}</p>
     {sign&&<p className="story220-observation">{sign}</p>}
     {onReadFlavor&&<details className="story220-extra" onToggle={event=>{
       if(!event.currentTarget.open||once.current)return;
       once.current=true;setAttempted(true);setFlavor(onReadFlavor());
      }}>
       <summary>Осмотреть детали</summary>
       {flavor?<aside data-road-lore144><strong>{flavor.label}</strong><p>{flavor.text}</p></aside>:
         attempted?<small>Больше примет не заметно.</small>:null}
     </details>}
    </div>
   </div>
   {compact702&&!expanded&&text.length>105&&<button className="story702-read" type="button" aria-expanded={unfold} onClick={()=>{setUnfold(v=>!v);if(viewport.current)viewport.current.scrollTop=0;}}>{unfold?"Свернуть текст":"Читать полностью"}</button>}
   <span aria-hidden="true" className="story220-scroll-track"><span ref={thumb}/></span>
 </div>;
}
