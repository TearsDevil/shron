import {releaseImage136} from "./releaseImage136";
import {contentAsset147} from "../art/contentAssets147";
import {awaitCombatForeground138} from "./combatBudget138";
import {leshyArt179,leshyDir179,normalizeLeshy179,type LeshyManifest179} from "./leshy179";

export type LeshyPage179={source:CanvasImageSource;width:number;height:number;close:()=>void};
type Entry={users:number;controller:AbortController;manifest:Promise<LeshyManifest179>;pages:Map<number,LeshyPage179>;pending:Map<number,Promise<LeshyPage179>>;ready?:Promise<LeshyManifest179>};
// Only encounter-scoped leases populate the cache. Multiple consumers of the
// same candidate share checked pixels; a last release aborts work and closes
// every decoded image. The reduced entry never preloads the full pack.
const entries=new Map<boolean,Entry>();
async function readPage(entry:Entry,m:LeshyManifest179,index:number):Promise<LeshyPage179>{
 const signal=entry.controller.signal,def=m.pages[index];
 if(!def||!await awaitCombatForeground138(signal))throw Error("Atlas unavailable");
 const r=await fetch(contentAsset147(leshyDir179+def.src),{signal});
 if(!r.ok||!r.headers.get("content-type")?.startsWith("image/webp"))throw Error("Atlas unavailable");
 const bytes=await r.arrayBuffer();
 const digest=await crypto.subtle.digest("SHA-256",bytes);
 const hex=Array.from(new Uint8Array(digest),x=>x.toString(16).padStart(2,"0")).join("");
 if(hex!==def.sha256.toLowerCase()||!await awaitCombatForeground138(signal))throw Error("Atlas checksum");
 const blob=new Blob([bytes],{type:"image/webp"});let image:LeshyPage179;
 try{
  const bitmap=await createImageBitmap(blob);image={source:bitmap,width:bitmap.width,height:bitmap.height,close:()=>bitmap.close()};
 }catch{
  const element=new Image(),url=URL.createObjectURL(blob);
  try{element.src=url;await element.decode();image={source:element,width:element.naturalWidth,height:element.naturalHeight,close:()=>releaseImage136(element)};}
  finally{URL.revokeObjectURL(url);}
 }
 if(signal.aborted||image.width!==def.width||image.height!==def.height){image.close();throw Error("Atlas bounds");}
 return image;
}
function loadPage(entry:Entry,index:number){
 const found=entry.pages.get(index);if(found)return Promise.resolve(found);
 const queued=entry.pending.get(index);if(queued)return queued;
 const task=entry.manifest.then(async m=>{
  const image=await readPage(entry,m,index);
  if(entry.controller.signal.aborted){image.close();throw Error("Atlas released");}
  entry.pages.set(index,image);return image;
 }).finally(()=>entry.pending.delete(index));
 entry.pending.set(index,task);return task;
}
export function leaseLeshyPages179(reduced:boolean){
 let entry=entries.get(reduced);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal;
  const manifest=(async()=>{
   if(!leshyArt179||!await awaitCombatForeground138(signal))throw Error("Manifest unavailable");
   const r=await fetch(contentAsset147(leshyDir179+"foe.json"),{signal});
   if(!r.ok||!r.headers.get("content-type")?.includes("json"))throw Error("Manifest unavailable");
   const accepted=normalizeLeshy179(await r.json());if(!accepted)throw Error("Manifest rejected");return accepted;
  })();
  const mine:Entry={users:0,controller,manifest,pages:new Map(),pending:new Map()};
  // Decode one page at a time to cap iPhone's temporary decode memory.
  // The common entry/contact page is first. Warm only while at the challenge,
  // not during unrelated journeys or app launch.
  const timeout=window.setTimeout(()=>controller.abort(),12000);
  mine.ready=manifest.then(async m=>{
   if(reduced)await loadPage(mine,m.clips.telegraph.frames[0][1]);
   else for(let i=0;i<m.pages.length;i++)await loadPage(mine,i);
   return m;
  }).catch(error=>{
   // A failed preparation must not poison future retries while an existing
   // static preview holds its own reference to the old checked page.
   if(entries.get(reduced)===mine)entries.delete(reduced);throw error;
  }).finally(()=>window.clearTimeout(timeout));
  entries.set(reduced,mine);entry=mine;
 }
 const owned=entry;owned.users++;let released=false;
 return {
  ready:owned.ready!,
  manifest:owned.manifest,
  peek:(index:number)=>owned.pages.get(index),
  load:(index:number)=>loadPage(owned,index),
  retainOnly:(index:number)=>{if(reduced)for(const [i,image] of owned.pages)if(i!==index){image.close();owned.pages.delete(i);}},
  release:()=>{
   if(released)return;released=true;
   if(--owned.users===0){
    owned.controller.abort();for(const image of owned.pages.values())image.close();owned.pages.clear();
    if(entries.get(reduced)===owned)entries.delete(reduced);
   }
  }
 };
}
