import {contentAsset147} from "../art/contentAssets147.ts";
import type { Texture } from "pixi.js";

import { releaseImage136 } from "./releaseImage136.ts";

type PixiSources = Pick<typeof import("pixi.js"), "ImageSource" | "Texture">;

// Assets' singleton also retains decoded atlas images, even after the renderer
// is destroyed. Keep visual data owned by this renderer; normal HTTP caching
// can still supply the original compressed bytes on subsequent visits.
export function sceneTextures136({ImageSource,Texture}:PixiSources) {
  const requests = new Map<string,Promise<Texture|null>>();
  const owned = new Map<Texture,HTMLImageElement>();
  const cancel = new AbortController();
  const load = (url:string,sha256?:string):Promise<Texture|null> => {
    if(cancel.signal.aborted)return Promise.resolve(null);
    url=contentAsset147(url);
    const key=url+(sha256?"#"+sha256:"");
    const cached=requests.get(key);
    if(cached)return cached;
    const pending = new Promise<Texture|null>(resolve=>{
      const image = new Image();
      image.decoding = 'async';
      let objectUrl:string|undefined,done=false;
      const finish = (texture: Texture|null) => {
        if(done)return;
        done=true;image.onload = null;image.onerror = null;
        if(objectUrl)URL.revokeObjectURL(objectUrl);
        cancel.signal.removeEventListener("abort",abort);
        resolve(texture);
      };
      const abort = () => {finish(null);releaseImage136(image);};
      cancel.signal.addEventListener("abort",abort,{once:true});
      image.onload = () => {
        if(cancel.signal.aborted)return;
        try {
          const texture=new Texture({source:new ImageSource({resource:image})});
          owned.set(texture,image);
          finish(texture);
        } catch {finish(null);}
      };
      image.onerror = () => finish(null);
      if(!sha256)image.src=url;
      else void (async()=>{
        // Native Leshy pages use the same verified bytes in solo and duo.
        // Object URLs are scoped to this one decode; the decoded image remains
        // owned by its texture and is destroyed with the existing scene.
        const r=await fetch(url,{signal:cancel.signal});
        if(!r.ok||!r.headers.get("content-type")?.startsWith("image/webp"))throw Error("Atlas unavailable");
        const bytes=await r.arrayBuffer();
        const digest=await crypto.subtle.digest("SHA-256",bytes);
        const hex=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,"0")).join("");
        if(hex!==sha256.toLowerCase())throw Error("Atlas checksum");
        if(done||cancel.signal.aborted)return;
        objectUrl=URL.createObjectURL(new Blob([bytes],{type:"image/webp"}));
        image.src=objectUrl;
      })().catch(()=>finish(null));
    });
    requests.set(key,pending);
    return pending;
  };
  return {load, stopLoading:()=>cancel.abort(), close(){
    cancel.abort();
    // Canvas render pipelines may retain the browser image object briefly
    // even after TextureSource.destroy(). Explicitly replace the decoded pixel
    // source owned by this scene with a transparent pixel; the content-addressed HTTP cache is untouched.
    for(const [texture,image] of owned){
      try{texture.destroy(true);}finally{releaseImage136(image);}
    }
    owned.clear();requests.clear();
  }};
}
