import {useState} from "react";
import {contentAsset147} from "../art/contentAssets147";

/** Optional decorative private art, never essential for labels or controls. */
export function DecoArt267({src,fallback,cls}:{src?:string;fallback?:string;cls?:string}){
 const [broken,setBroken]=useState<string[]>([]);
 const candidate=[src,fallback].find((v):v is string=>!!v&&!broken.includes(v));
 return candidate?<img className={cls} alt="" aria-hidden="true" src={contentAsset147(candidate)}
  decoding="async" onError={()=>setBroken(old=>old.includes(candidate)?old:[...old,candidate])}/>:null;
}
