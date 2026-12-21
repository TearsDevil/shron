import {contentAsset147} from "../art/contentAssets147.ts";
import type { Texture } from "pixi.js";

type PixiSources = Pick<typeof import("pixi.js"), "ImageSource" | "Texture">;

// Assets' singleton also retains decoded atlas images, even after the renderer
// is destroyed. Keep visual data owned by this renderer; normal HTTP caching
// can still supply the original compressed bytes on subsequent visits.
export function sceneTextures136({ImageSource,Texture}:PixiSources) {
  const requests = new Map<string,Promise<Texture|null>>();
  const owned = new Set<Texture>();
  const cancel = new AbortController();
  const load = (url:string):Promise<Texture|null> => {
    if(cancel.signal.aborted)return Promise.resolve(null);
    url=contentAsset147(url);
    const cached=requests.get(url);
    if(cached)return cached;
    const pending = new Promise<Texture|null>(resolve=>{
      const image = new Image();
      image.decoding = 'async';
      const finish = (texture: Texture|null) => {
        image.onload = null;image.onerror = null;
        cancel.signal.removeEventListener("abort",abort);
        resolve(texture);
      };
      const abort = () => {finish(null);image.removeAttribute("src");};
      cancel.signal.addEventListener("abort",abort,{once:true});
      image.onload = () => {
        if(cancel.signal.aborted)return;
        try {
          const texture=new Texture({source:new ImageSource({resource:image})});
          owned.add(texture);
          finish(texture);
        } catch {finish(null);}
      };
      image.onerror = () => finish(null);
      image.src=url;
    });
    requests.set(url,pending);
    return pending;
  };
  return {load, stopLoading:()=>cancel.abort(), close(){
    cancel.abort();
    for(const texture of owned)texture.destroy(true);
    owned.clear();requests.clear();
  }};
}
