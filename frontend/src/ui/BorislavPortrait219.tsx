import {useState} from "react";
import {contentAsset147} from "../art/contentAssets147";
import type {BorislavEmotion219} from "./borislav219Model";
import "./borislav219.css";

export const borislavArt219=import.meta.env.VITE_SHRON219_PRIVATE_ART==="1";
const fallback="/assets/0.3.0/portraits/portrait_elder_borislav.png";
export function BorislavPortrait219({emotion="welcome",className,alt="",legacy=fallback,voice}:{emotion?:BorislavEmotion219;className?:string;alt?:string;legacy?:string;voice?:boolean}){
 const [failed,markFailed]=useState<BorislavEmotion219>();
 const useNew=borislavArt219&&failed!==emotion;
 const path=useNew?`/assets/shron219-private/borislav/${emotion}.webp`:legacy;
 return <img key={path} className={className} src={contentAsset147(path)} width="512" height="512" alt={alt} decoding="async"
  data-voice-portrait={voice?"npc":undefined} data-borislav-portrait={useNew?emotion:undefined} onError={useNew?()=>markFailed(emotion):undefined}/>;
}
