import {useState,type ReactNode} from "react";
import {contentAsset147} from "./contentAssets147";
import "./art157a.css";

export function Art157a({name,fallback,className=""}:{name:string;fallback?:ReactNode;className?:string}){
 return <ArtFrame key={name} name={name} fallback={fallback} className={className}/>;
}
function ArtFrame({name,fallback,className}:{name:string;fallback?:ReactNode;className:string}){
 const [state,set]=useState<"waiting"|"loaded"|"failed">("waiting");
 return <span className={`art157a ${className}`} aria-hidden="true" data-art157a={name} data-art-ready={state}>
   {state!=="loaded"&&fallback}
   {state!=="failed"&&<img src={contentAsset147("/assets/art157a/"+name+".webp")} alt="" decoding="async"
    onLoad={()=>set("loaded")} onError={()=>set("failed")}/>}
 </span>;
}
