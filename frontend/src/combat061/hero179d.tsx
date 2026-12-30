import {held274,isHeld274,visualHeld274,type HeldCode274} from "./held274";
import {releaseImage136} from "./releaseImage136";
import {roadBones232,pace232,routeWalk232,type RoadWalk232} from "./roadGait232";
import {routes} from "../game/Stride";
import {supportOar209,oarFallAngle209} from "./relic209Grip";
import {useEffect,useRef,useState,useMemo,type ReactNode} from "react";
import {contentAsset147} from "../art/contentAssets147";
import {isForeground136,subscribeForeground136,useForeground136} from "../lifecycle/foreground136";
import {awaitCombatForeground138,combatFrameBudget138,shedCombat138,useLightCombat138} from "./combatBudget138";
import {held118,buckler118} from "./equipment118";
import {staff183,staffFallAngle183} from "./staff183";
import {propVariants189,isProp189,visualProp189,baseProp189,type PropVariant189} from "./prop189";
import {rigModel179d,normalizeRig179d,groundedBones179d,worldPoint179d,measureContact179d,rigSoles179d,rigGender179d,rigItem179d,type Rig179d,type RigModel179d} from "./hero179dModel";
import {sample179d,sampleWardrobe179e,sampleWorld182,duration179d,heldPose179d,type Hero179dCue,type Hero179dPose} from "./hero179dMotion";
import {contactFrame179d,contactTime179d,solveContact179d,propHeads179d,propAngle179d,contactVector179d,tip179d,contactSocket179d,type ContactProp179d,type ContactPose179d,type Hero179dTarget} from "./hero179dContact";
import {equippedCoatCode179d,coatFilename179d,normalizeCoat179d,coatTransform179d,type Coat179d,type CoatArmor179d,type CoatCode179d} from "./hero179dCoat";
import {equippedShoes179d,normalizeShoe179d,type Shoe179d,type ShoeCode179d} from "./hero179dShoes";
import {equippedAccessories179d,normalizeAccessory179d,accessorySecondary179d,accessoryLayerZ179d,type Accessory179d,type AccessoryPart179d,type AccessoryCode179d,type AccessoryProjection179d} from "./hero179dAccessories";
import {gripVariant189,normalizeGrip189,type GripFit189,type GripVariant189} from "./hero179dGrip";
import "./hero179d.css";
export type {Hero179dTarget};
export {rigModel179d};
export type {Hero179dCue,Hero179dPose};
export type Hero179dKit={weapon?:{code?:string;condition?:number|null;visualVariant189?:string;heldAppearance274?:string}|null;shield?:{code?:string;condition?:number|null;visualVariant189?:string}|null;armor?:ReadonlyArray<CoatArmor179d>|null;visualAccessories?:ReadonlyArray<AccessoryProjection179d>|null;wardrobeProps?:{main?:{code?:string;condition?:number|null}|null;off?:{code?:string;condition?:number|null}|null}};
type ImagePage={image:CanvasImageSource;width:number;height:number;dispose:()=>void};
type RigPage={rig:Rig179d;page:ImagePage;contactMeasured?:boolean};
function ensureContacts(pack:RigPage){if(!pack.contactMeasured){pack.contactMeasured=true;try{measureContact179d(pack.rig,pack.page.image);}catch{/* Existing sole fallback. */}}}
const root="/assets/hero179d/";
function measure230(name:string,start:number){
 // Instrument only the latest sample; Safari timing support is optional and
 // diagnostics must never prevent a validated body from being displayed.
 try{performance.clearMeasures(name);performance.measure(name,{start,end:performance.now()});}catch{/* timing unavailable */}
}
async function decode(blob:Blob):Promise<ImagePage>{
 try{const b=await createImageBitmap(blob);return {image:b,width:b.width,height:b.height,dispose:()=>b.close()};}
 catch{const image=new Image(),url=URL.createObjectURL(blob);
  try{image.src=url;await image.decode();return {image,width:image.naturalWidth,height:image.naturalHeight,dispose:()=>releaseImage136(image)};}
  finally{URL.revokeObjectURL(url);}
 }
}
const pages=new Map<RigModel179d,{users:number;controller:AbortController;promise:Promise<RigPage>;loaded?:RigPage}>();
function lease(model:RigModel179d){
 let entry=pages.get(model);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal;
  const mine={users:0,controller,promise:undefined as unknown as Promise<RigPage>,loaded:undefined as RigPage|undefined};
  mine.promise=(async()=>{
   if(!await awaitCombatForeground138(signal))throw Error("hidden");
   const timer=window.setTimeout(()=>controller.abort(),10000);
   try{
    const started=performance.now();
    // normalizeRig179d verifies atlas.src === model+".webp". The identity
    // already selects that exact file; only the checksum and dimensions
    // need the manifest. Parallelize the independent HTTP legs.
    const [rig,bytes]=await Promise.all([
     fetch(contentAsset147(root+model+".json"),{signal}).then(async r=>{
      if(!r.ok||!r.headers.get("content-type")?.includes("json"))throw Error("manifest");
      const rig=normalizeRig179d(await r.json(),model);if(!rig)throw Error("manifest bounds");return rig;
     }),
     fetch(contentAsset147(root+model+".webp"),{signal}).then(async res=>{
      if(!res.ok||!res.headers.get("content-type")?.startsWith("image/webp"))throw Error("atlas");
      const bytes=await res.arrayBuffer();if(bytes.byteLength>4*1024*1024)throw Error("compressed budget");return bytes;
     }),
    ]);
    measure230("shron-hero230:network",started);
    const digest=await crypto.subtle.digest("SHA-256",bytes);
    if(Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join("")!==rig.atlas.sha256.toLowerCase()||!await awaitCombatForeground138(signal))throw Error("checksum");
    const decodeStarted=performance.now();
    const page=await decode(new Blob([bytes],{type:"image/webp"}));
    if(signal.aborted||page.width!==rig.atlas.width||page.height!==rig.atlas.height){page.dispose();throw Error("atlas size");}
    measure230("shron-hero230:decode",decodeStarted);
    return mine.loaded={rig,page};
   }finally{window.clearTimeout(timer);if(!mine.loaded)controller.abort();}
  })();
  pages.set(model,mine);entry=mine;
 }
 const owned=entry;owned.users++;let released=false;
 return {promise:owned.promise,release:()=>{if(released)return;released=true;owned.users--;if(owned.users===0){owned.controller.abort();owned.loaded?.page.dispose();if(pages.get(model)===owned)pages.delete(model);}}};
}
const wardrobeTools180={
 bone_fishing_rod:{x:.27,y:.73,angle:Math.PI/4,length:740,kind:"tool",rest:0},
 hearth_torch:{x:.38,y:.71,angle:Math.PI/4,length:430,kind:"tool",rest:0},
 iron_pick_axe:{x:.32,y:.76,angle:Math.PI/4,length:550,kind:"tool",rest:Math.PI*.8},
} as const;
type ToolCode180=keyof typeof wardrobeTools180;
type RigWeapon=keyof typeof held118|"ember_brand";
type PropCode=RigWeapon|"bark_buckler"|ToolCode180|PropVariant189|HeldCode274;
type PropArt={url:string;x:number;y:number;angle:number;length:number;kind:"weapon"|"shield"|"tool";rest?:number;tip?:[number,number];contactLength?:number};
const lengths:Record<keyof typeof held118,number>={knotted_cudgel:510,spiked_club:510,iron_cleaver:500,marsh_crusher:460,hunter_spear:940,polearm_pike:520};
function propArt(code:PropCode):PropArt {
 if(isHeld274(code)){const spec=held274[code],base=propArt("knotted_cudgel");return {...base,url:spec.url,x:spec.grip[0]/spec.width,y:spec.grip[1]/spec.height,tip:[spec.tip[0]/spec.width,spec.tip[1]/spec.height],contactLength:spec.contactLength};}

 if(isProp189(code)){const spec=propVariants189[code],base=propArt(spec.base);
  if("grip" in spec)return {...base,url:spec.url,x:spec.grip[0]/spec.width,y:spec.grip[1]/spec.height,
   tip:[spec.tip[0]/spec.width,spec.tip[1]/spec.height],contactLength:spec.contactLength};
  return {...base,url:spec.url};
 }
 if(code==="ember_brand")return {url:staff183.url,x:staff183.grip[0],y:staff183.grip[1],angle:staff183.angle,length:staff183.length,kind:"weapon"};
 if(code==="bark_buckler")return {...buckler118,angle:0,length:300,kind:"shield"};
 if(Object.hasOwn(wardrobeTools180,code))return {...wardrobeTools180[code as ToolCode180],url:"/assets/041/"+code+".webp"};
 const p=held118[code as keyof typeof held118];return {...p,length:lengths[code as keyof typeof held118],kind:"weapon"};
}
function activeCode(piece:Hero179dKit["weapon"],shield=false):PropCode|undefined{
 if(!piece||!(typeof piece.condition==="number"&&piece.condition>0)||!piece.code)return;
 const variant=visualProp189(piece,shield);if(variant)return variant;
 if(!shield){const held=visualHeld274(piece);if(held)return held;}
 if(shield)return piece.code==="bark_buckler"?piece.code:undefined;
 return piece.code==="ember_brand"||Object.hasOwn(held118,piece.code)?piece.code as RigWeapon:undefined;
}
const wardrobeCode180=(kit:Hero179dKit|undefined,off:boolean,wardrobe?:boolean):ToolCode180|undefined=>{
 if(!wardrobe)return;
 const piece=off?kit?.wardrobeProps?.off:kit?.wardrobeProps?.main;
 if(!piece||typeof piece.condition!=="number"||piece.condition<=0)return;
 const code=piece.code;
 return off?(code==="hearth_torch"?code:undefined):code==="bone_fishing_rod"||code==="iron_pick_axe"?code:undefined;
};
type Equipped={code:PropCode;resolvedCode?:PropCode;art:PropArt;page:ImagePage};
const propPages=new Map<PropCode,{users:number;controller:AbortController;promise:Promise<Equipped>;loaded?:Equipped;fallback?:{release:()=>void}}>();
function propLease(code:PropCode){
 let entry=propPages.get(code);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal,art=propArt(code);
  const mine={users:0,controller,promise:undefined as unknown as Promise<Equipped>,loaded:undefined as Equipped|undefined,fallback:undefined as {release:()=>void}|undefined};
  mine.promise=(async()=>{
   if(!await awaitCombatForeground138(signal))throw Error("hidden");
   const attempt=new AbortController(),cancel=()=>attempt.abort();
   signal.addEventListener("abort",cancel,{once:true});
   const timer=window.setTimeout(cancel,6000);
   try{
    const res=await fetch(contentAsset147(art.url),{signal:attempt.signal});if(!res.ok||!res.headers.get("content-type")?.startsWith("image/webp"))throw Error("prop unavailable");
    const blob=await res.blob();if(blob.size>512*1024||!await awaitCombatForeground138(attempt.signal))throw Error("prop budget");
    if(isProp189(code)||isHeld274(code)||code==="ember_brand"){
     const hash=await crypto.subtle.digest("SHA-256",await blob.arrayBuffer());
     if(Array.from(new Uint8Array(hash),v=>v.toString(16).padStart(2,"0")).join("")!==(isHeld274(code)?held274[code].sha256:isProp189(code)?propVariants189[code].sha256:staff183.sha256))throw Error("prop checksum");
    }
    const page=await decode(blob);
    if(attempt.signal.aborted||page.width>512||page.height>512||isProp189(code)&&(page.width!==propVariants189[code].width||page.height!==propVariants189[code].height)||isHeld274(code)&&(page.width!==held274[code].width||page.height!==held274[code].height)||code==="ember_brand"&&(page.width!==staff183.width||page.height!==staff183.height)){page.dispose();throw Error("prop bounds");}
    return mine.loaded={code,art,page};
   }catch(error){
    // A verified rare variant must never replace a missing/corrupt prop with
    // an unrelated texture. Share the canonical base lease, and report which
    // artwork actually rendered. The failed owner never disposes shared pixels.
    if((!isProp189(code)&&!isHeld274(code))||signal.aborted||!await awaitCombatForeground138(signal))throw error;
    if(signal.aborted)throw error;
    const fallback=propLease(isHeld274(code)?"knotted_cudgel":propVariants189[code].base);
    mine.fallback=fallback;
    try{
     const base=await fallback.promise;if(signal.aborted)throw error;
     return {...base,code,resolvedCode:base.code};
    }catch(e){fallback.release();throw e;}
   }finally{window.clearTimeout(timer);signal.removeEventListener("abort",cancel);}
  })();
  propPages.set(code,mine);entry=mine;
 }
 const owned=entry;owned.users++;let disposed=false;
 return {promise:owned.promise,release:()=>{if(disposed)return;disposed=true;if(--owned.users===0){owned.controller.abort();owned.loaded?.page.dispose();owned.fallback?.release();if(propPages.get(code)===owned)propPages.delete(code);}}};
}
// A single optional fitted page for the exact accepted Wanderer. It never
// supplies another preset or changes the existing contact/socket geometry.
export type GripPage189={fit:GripFit189;page:ImagePage};
const gripPages189=new Map<string,{users:number;controller:AbortController;promise:Promise<GripPage189>;loaded?:GripPage189}>();
function gripLease189(base:Rig179d){
 const key=base.atlas.sha256;let entry=gripPages189.get(key);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal;
  const mine={users:0,controller,promise:undefined as unknown as Promise<GripPage189>,loaded:undefined as GripPage189|undefined};
  mine.promise=(async()=>{
   if(!await awaitCombatForeground138(signal))throw Error("hidden");const timer=window.setTimeout(()=>controller.abort(),6000);
   try{
    const r=await fetch(contentAsset147("/assets/hero189-grip/wanderer.json"),{signal});if(!r.ok||!r.headers.get("content-type")?.includes("json"))throw Error("grip manifest");
    const fit=normalizeGrip189(await r.json(),base);if(!fit)throw Error("grip exact binding");
    const res=await fetch(contentAsset147("/assets/hero189-grip/"+fit.atlas.src),{signal});if(!res.ok||!res.headers.get("content-type")?.startsWith("image/webp"))throw Error("grip page");
    const bytes=await res.arrayBuffer();if(bytes.byteLength!==fit.atlas.bytes||bytes.byteLength>100*1024)throw Error("grip budget");
    const digest=await crypto.subtle.digest("SHA-256",bytes);if(Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,"0")).join("")!==fit.atlas.sha256||!await awaitCombatForeground138(signal))throw Error("grip checksum");
    const page=await decode(new Blob([bytes],{type:"image/webp"}));if(signal.aborted||page.width!==fit.atlas.width||page.height!==fit.atlas.height){page.dispose();throw Error("grip size");}
    return mine.loaded={fit,page};
   }finally{window.clearTimeout(timer);}
  })();gripPages189.set(key,mine);entry=mine;
 }
 const owned=entry;owned.users++;let done=false;return {promise:owned.promise,release:()=>{if(done)return;done=true;if(--owned.users===0){owned.controller.abort();owned.loaded?.page.dispose();if(gripPages189.get(key)===owned)gripPages189.delete(key);}}};
}
type CoatPage179d={coat:Coat179d;page:ImagePage;cells:Rig179d["parts"]};
const coatRoot="/assets/hero179r1-coat/";
const coatPages=new Map<string,{users:number;controller:AbortController;promise:Promise<CoatPage179d>;loaded?:CoatPage179d}>();
function coatLease(base:Rig179d,item:CoatCode179d){
 const key=base.model+":"+base.atlas.sha256+":"+item;let entry=coatPages.get(key);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal;
  const mine={users:0,controller,promise:undefined as unknown as Promise<CoatPage179d>,loaded:undefined as CoatPage179d|undefined};
  mine.promise=(async()=>{
   if(!await awaitCombatForeground138(signal))throw Error("hidden");
   const timer=window.setTimeout(()=>controller.abort(),8000);
   try{
    const response=await fetch(contentAsset147(coatRoot+coatFilename179d(base.model,item)+".json"),{signal});if(!response.ok||!response.headers.get("content-type")?.includes("json"))throw Error("coat manifest unavailable");
    const coat=normalizeCoat179d(await response.json(),base,item);if(!coat)throw Error("coat binding invalid");
    const image=await fetch(contentAsset147(coatRoot+coat.atlas.src),{signal});if(!image.ok||!image.headers.get("content-type")?.startsWith("image/webp"))throw Error("coat atlas unavailable");
    const bytes=await image.arrayBuffer();if(bytes.byteLength>2*1024*1024)throw Error("coat size");
    const sha=await crypto.subtle.digest("SHA-256",bytes);
    if(Array.from(new Uint8Array(sha),v=>v.toString(16).padStart(2,"0")).join("")!==coat.atlas.sha256.toLowerCase()||!await awaitCombatForeground138(signal))throw Error("coat checksum");
    const page=await decode(new Blob([bytes],{type:"image/webp"}));
    if(signal.aborted||page.width!==coat.atlas.width||page.height!==coat.atlas.height){page.dispose();throw Error("coat atlas bounds");}
    return mine.loaded={coat,page,cells:[...base.parts.filter(p=>!coat.suppress.includes(p.id)),...coat.parts].sort((a,b)=>a.z-b.z)};
   }finally{window.clearTimeout(timer);}
  })();
  coatPages.set(key,mine);entry=mine;
 }
 const owned=entry;owned.users++;let released=false;
 return {promise:owned.promise,release:()=>{if(released)return;released=true;if(--owned.users===0){owned.controller.abort();owned.loaded?.page.dispose();if(coatPages.get(key)===owned)coatPages.delete(key);}}};
}
type ShoePage179d={shoe:Shoe179d;page:ImagePage;cells:Rig179d["parts"];combined:WeakMap<CoatPage179d,Rig179d["parts"]>};
const shoeRoot="/assets/hero179r1-shoes/";
const shoePages=new Map<string,{users:number;controller:AbortController;promise:Promise<ShoePage179d>;loaded?:ShoePage179d}>();
function shoeLease(base:Rig179d,code:ShoeCode179d){
 const key=base.model+":"+base.atlas.sha256+":"+code;let entry=shoePages.get(key);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal;
  const mine={users:0,controller,promise:undefined as unknown as Promise<ShoePage179d>,loaded:undefined as ShoePage179d|undefined};
  mine.promise=(async()=>{
   if(!await awaitCombatForeground138(signal))throw Error("hidden");
   const timer=window.setTimeout(()=>controller.abort(),8000);
   try{
    const response=await fetch(contentAsset147(shoeRoot+base.model+"-"+code+".json"),{signal});if(!response.ok||!response.headers.get("content-type")?.includes("json"))throw Error("footwear manifest unavailable");
    const shoe=normalizeShoe179d(await response.json(),base,code);if(!shoe)throw Error("footwear binding invalid");
    const image=await fetch(contentAsset147(shoeRoot+shoe.atlas.src),{signal});if(!image.ok||!image.headers.get("content-type")?.startsWith("image/webp"))throw Error("footwear atlas unavailable");
    const bytes=await image.arrayBuffer();if(bytes.byteLength>512*1024)throw Error("footwear size");
    const sha=await crypto.subtle.digest("SHA-256",bytes);
    if(Array.from(new Uint8Array(sha),v=>v.toString(16).padStart(2,"0")).join("")!==shoe.atlas.sha256.toLowerCase()||!await awaitCombatForeground138(signal))throw Error("footwear checksum");
    const page=await decode(new Blob([bytes],{type:"image/webp"}));
    if(signal.aborted||page.width!==shoe.atlas.width||page.height!==shoe.atlas.height){page.dispose();throw Error("footwear atlas bounds");}
    return mine.loaded={shoe,page,cells:[...base.parts.filter(p=>!shoe.suppress.includes(p.id)),...shoe.parts].sort((a,b)=>a.z-b.z),combined:new WeakMap()};
   }finally{window.clearTimeout(timer);}
  })();
  shoePages.set(key,mine);entry=mine;
 }
 const owned=entry;owned.users++;let released=false;
 return {promise:owned.promise,release:()=>{if(released)return;released=true;if(--owned.users===0){owned.controller.abort();owned.loaded?.page.dispose();if(shoePages.get(key)===owned)shoePages.delete(key);}}};
}
function fittedCells179d(base:Rig179d,coat?:CoatPage179d,shoe?:ShoePage179d){
 if(!coat||!shoe)return shoe?.cells??coat?.cells??base.parts;
 let both=shoe.combined.get(coat);
 if(!both){both=[...coat.cells.filter(p=>!shoe.shoe.suppress.includes(p.id)),...shoe.shoe.parts].sort((a,b)=>a.z-b.z);shoe.combined.set(coat,both);}
 return both;
}
type AccessoryPage179d={accessory:Accessory179d;page:ImagePage};
type Accessories179d={pages:AccessoryPage179d[];byPart:Map<string,AccessoryPage179d>;merged:WeakMap<Rig179d["parts"],Rig179d["parts"]>;raised:WeakMap<Rig179d["parts"],Rig179d["parts"]>};
const accessoryRoot="/assets/hero179r1-accessories/";
const accessoryPages=new Map<string,{users:number;controller:AbortController;promise:Promise<AccessoryPage179d>;loaded?:AccessoryPage179d}>();
function accessoryLease(base:Rig179d,code:AccessoryCode179d){
 const key=base.model+":"+base.atlas.sha256+":"+code;let entry=accessoryPages.get(key);
 if(!entry){
  const controller=new AbortController(),signal=controller.signal;
  const mine={users:0,controller,promise:undefined as unknown as Promise<AccessoryPage179d>,loaded:undefined as AccessoryPage179d|undefined};
  mine.promise=(async()=>{
   if(!await awaitCombatForeground138(signal))throw Error("hidden");
   const timer=window.setTimeout(()=>controller.abort(),8000);
   try{
    const response=await fetch(contentAsset147(accessoryRoot+base.model+"-"+code+".json"),{signal});if(!response.ok||!response.headers.get("content-type")?.includes("json"))throw Error("accessory manifest unavailable");
    const accessory=normalizeAccessory179d(await response.json(),base,code);if(!accessory)throw Error("accessory binding invalid");
    const image=await fetch(contentAsset147(accessoryRoot+accessory.atlas.src),{signal});if(!image.ok||!image.headers.get("content-type")?.startsWith("image/webp"))throw Error("accessory atlas unavailable");
    const bytes=await image.arrayBuffer();if(bytes.byteLength>768*1024)throw Error("accessory size");
    const sha=await crypto.subtle.digest("SHA-256",bytes);
    if(Array.from(new Uint8Array(sha),v=>v.toString(16).padStart(2,"0")).join("")!==accessory.atlas.sha256.toLowerCase()||!await awaitCombatForeground138(signal))throw Error("accessory checksum");
    const page=await decode(new Blob([bytes],{type:"image/webp"}));
    if(signal.aborted||page.width!==accessory.atlas.width||page.height!==accessory.atlas.height){page.dispose();throw Error("accessory atlas bounds");}
    return mine.loaded={accessory,page};
   }finally{window.clearTimeout(timer);}
  })();
  accessoryPages.set(key,mine);entry=mine;
 }
 const owned=entry;owned.users++;let released=false;
 return {promise:owned.promise,release:()=>{if(released)return;released=true;if(--owned.users===0){owned.controller.abort();owned.loaded?.page.dispose();if(accessoryPages.get(key)===owned)accessoryPages.delete(key);}}};
}
function useAccessory179d(model:RigModel179d|undefined,code:AccessoryCode179d,enabled:boolean){
 const [page,setPage]=useState<AccessoryPage179d>();
 useEffect(()=>{
  setPage(undefined);if(!model||!enabled)return;
  const base=lease(model);let closed=false,holder:ReturnType<typeof accessoryLease>|undefined;
  base.promise.then(pack=>{
   if(closed)return;holder=accessoryLease(pack.rig,code);return holder.promise;
  }).then(current=>{if(!closed&&current)setPage(current);}).catch(()=>{/* Actual gear panel remains authoritative. */});
  return()=>{closed=true;holder?.release();base.release();};
 },[model,code,enabled]);
 return enabled&&page&&page.accessory.model===model&&page.accessory.item===code?page:undefined;
}
function accessoryCells179d(cells:Rig179d["parts"],model:RigModel179d,raised:boolean,accessories?:Accessories179d){
 if(!accessories?.pages.length)return cells;
 const cache=raised?accessories.raised:accessories.merged;let merged=cache.get(cells);
 if(!merged){merged=[...cells,...accessories.pages.flatMap(p=>p.accessory.parts)].sort((a,b)=>accessoryLayerZ179d(a,model,raised)-accessoryLayerZ179d(b,model,raised));cache.set(cells,merged);}
 return merged;
}
/** Challenge preloader shares exactly the mounted rig/prop lease. Release
 * when scene changes; no global decoded asset cache survives an encounter. */
export function warmHero179d(model?:string,preset?:string,kit?:Hero179dKit){
 const exact=rigModel179d(model,preset);if(!exact)return;
 const holder=lease(exact),w=activeCode(kit?.weapon),s=activeCode(kit?.shield,true),items=[w&&propLease(w),s&&propLease(s)].filter(Boolean);
 let coat:ReturnType<typeof coatLease>|undefined,footwear:ReturnType<typeof shoeLease>|undefined,closed=false;
 const accessories:ReturnType<typeof accessoryLease>[]=[];
 const coatCode=equippedCoatCode179d(kit?.armor),fitted=coatCode&&rigItem179d(exact,coatCode)?holder.promise.then(pack=>{
  if(closed)return;coat=coatLease(pack.rig,coatCode);return coat.promise;
 }):undefined;
 const shoeCode=equippedShoes179d(kit?.armor),feet=shoeCode&&rigItem179d(exact,shoeCode)?holder.promise.then(pack=>{
  if(closed)return;footwear=shoeLease(pack.rig,shoeCode);return footwear.promise;
 }):undefined;
 const accessoriesReady=equippedAccessories179d(kit?.visualAccessories).filter(code=>rigItem179d(exact,code)).map(code=>holder.promise.then(pack=>{
  if(closed)return;const acquired=accessoryLease(pack.rig,code);accessories.push(acquired);return acquired.promise;
 }));
 return {release:()=>{closed=true;coat?.release();footwear?.release();for(const item of accessories)item.release();holder.release();for(const item of items)if(item)item.release();},ready:Promise.allSettled([holder.promise.then(ensureContacts),...items.flatMap(item=>item?[item.promise]:[]),...(fitted?[fitted]:[]),...(feet?[feet]:[]),...accessoriesReady])};
}
type Props={model?:string;preset?:string;name:string;kit?:Hero179dKit;left:number;ground:number;height:number;cue?:Hero179dCue;light?:boolean;facing?:1|-1;target?:Hero179dTarget;fallback?:ReactNode;className?:string;wardrobe?:boolean;wardrobeWidth?:number;world?:{moving:boolean}};
const terminal=(p?:Hero179dPose)=>p==="victory"||p==="defeat"||p==="death";
const terminalCue=(c?:Hero179dCue)=>c&&[c.followUp?.pose,c.reaction?.pose,c.pose].find(terminal);
const cueKey=(c?:Hero179dCue)=>c?String(c.revision)+":"+c.pose:"";
const dir=(facing?:1|-1)=>facing===-1?-1:1;
const isStrike179r1=(pose?:Hero179dPose)=>pose==="attack"||pose==="heavy"||pose==="side";
/** Only an accepted server hit owns a contact window. Reactions may change
 * the displayed pose, but cannot erase this one unpainted foreground hit. */
function strikeWindow179r1(cue?:Hero179dCue){
 if(!cue?.hit)return;
 const delay=Math.max(0,cue.delayMs??0);
 const stroke=[{pose:cue.pose,delayMs:0},cue.reaction,cue.followUp].find(p=>isStrike179r1(p?.pose));
 if(!stroke)return;
 return {pose:stroke.pose,key:String(cue.revision)+":"+stroke.pose,at:delay+stroke.delayMs+contactTime179d(stroke.pose)};
}
/** Source coordinate painting; props follow the true transformed hand socket,
 * never hover at a fixed distance from the actor rectangle. */
function propScale191(p:Equipped){
 const {art,page}=p;
 return art.tip&&art.contactLength?art.contactLength/Math.hypot((art.tip[0]-art.x)*page.width,(art.tip[1]-art.y)*page.height)
  :art.length/(art.angle===Math.PI/4&&art.kind!=="shield"?Math.hypot(page.width,page.height):Math.max(page.width,page.height));
}
function weaponGeometry(p?:Equipped):ContactProp179d|undefined{
 if(!p||p.art.kind!=="weapon")return;
 const {art,page}=p,base=baseProp189(p.code) as RigWeapon;return {width:page.width,height:page.height,grip:[art.x,art.y],head:art.tip??[...propHeads179d[base]],size:propScale191(p),pierce:base!=="ember_brand"&&held118[base as keyof typeof held118].family==="pierce"};
}
export function paintHero179d(ctx:CanvasRenderingContext2D,rig:Rig179d,page:CanvasImageSource,pose:Hero179dPose,ms:number,light:boolean,weapon?:Equipped,shield?:Equipped,solution?:ContactPose179d,fitted?:CoatPage179d,shoes?:ShoePage179d,accessories?:Accessories179d,wardrobe=false,world=false,grip?:GripPage189,elderWalk?:RoadWalk232){
 const peace=wardrobe||world;
 const cycle=world&&elderWalk?elderWalk.distance/(2*(elderWalk.step??pace232(rig.model)))*850:ms;
 const sample=world?sampleWorld182(rig.model,cycle,light,pose):wardrobe?sampleWardrobe179e(rig.model,ms,light):sample179d(pose,rig.model,ms,light),geom=weaponGeometry(weapon);
 const resting=world&&pose==="stepForward"&&!light&&elderWalk?roadBones232(rig,sample.angles,elderWalk,sampleWardrobe179e(rig.model,elderWalk.idleMs??ms,light).angles):peace?groundedBones179d(rig,sample.angles,sample.support,sample.step,sample.nextSupport,sample.supportMix):undefined;
 const frame=resting?{bones:resting,...tip179d(rig,resting,geom),advance:0,error:-1}:contactFrame179d(rig,pose,ms,light,geom,solution);
 const isOar=weapon?.code==="209_last_bank_oar"&&!shield&&!!geom;
 const oarVector=isOar?contactVector179d(geom!):undefined;
 const oarRest=peace&&oarVector?-Math.PI*.62-Math.atan2(oarVector[1],oarVector[0])+frame.bones.get("hand_near")!.a*.17:undefined;
 const support=isOar&&pose!=="death"&&pose!=="defeat"?supportOar209(rig,frame.bones,geom!,oarRest):undefined;
 const bones=support?.bones??frame.bones;
 // Foot/contact depth follows the painted anatomy. No single floating
 // full-body drop shadow, and no new GPU effects or filters on iPhone.
 ctx.save();ctx.fillStyle="rgba(18,20,14,.42)";
 if(sample.support==="fall"||sample.nextSupport==="fall"&&sample.supportMix>.5){ctx.beginPath();ctx.ellipse(rig.ground[0],rig.ground[1]-3,265,12,0,0,Math.PI*2);ctx.fill();}
 else for(const id of ["foot_far","foot_near"] as const){
  const sole=rigSoles179d(rig)[id],center=worldPoint179d(rig,bones,id,sole);
  const height=Math.max(0,sole[1]-center[1]);ctx.globalAlpha=Math.max(.2,1-height/140);
  ctx.beginPath();ctx.ellipse(center[0],sole[1]+2,id==="foot_far"?72:42,7,0,0,Math.PI*2);ctx.fill();
 }
 ctx.restore();
 function prop(p:Equipped,which:"main"|"off"){
  const socket=contactSocket179d(rig,which,true),hand=bones.get(socket.part)!;
  const pos=worldPoint179d(rig,bones,socket.part,socket.point),art=p.art;
  // Long thin props retain native aspect ratio. Diagonal sprites measure
  // their painted length along the diagonal rather than their square box.
  const size=propScale191(p);
  const w=p.page.width*size,h=p.page.height*size;
  ctx.save();ctx.translate(pos[0],pos[1]);
  // Source art blade points up (vertical) or to NE (diagonal). Grip
  // orientation is the transformed wrist; no independent drifting weapon.
  // In the cabin, lower short weapons beside the thigh. Long shafts
  // remain upright at a slight outward lean, held at the same true grip.
  const v=art.kind==="weapon"&&geom&&peace?contactVector179d(geom):undefined;
  const restAngle=v&&geom?(p.code==="209_last_bank_oar"?-Math.PI*.62:(geom.pierce||baseProp189(p.code)==="ember_brand")?-Math.PI*.38:Math.PI*.37)-Math.atan2(v[1],v[0])+hand.a*.17:undefined;
  const rotation=art.kind==="tool"&&peace?(art.rest??0)+hand.a*.17:restAngle??(art.kind==="weapon"&&geom?propAngle179d(geom,hand.a):hand.a);
  ctx.rotate(pose==="death"||pose==="defeat"?(p.code==="ember_brand"?staffFallAngle183(rotation,pos[1],rig.ground[1]):p.code==="209_last_bank_oar"&&geom?oarFallAngle209(rotation,pos[1],rig.ground[1],geom):rotation):rotation);
  ctx.drawImage(p.page.image,-art.x*w,-art.y*h,w,h);ctx.restore();
 }
 const has=(id:string)=>rig.parts.some(p=>p.id===id);
 const mainGrip=!!weapon&&has("hand_near_grip")&&has("hand_near_grip_front");
 const offGrip=(!!shield||!!support)&&has("hand_far_grip")&&has("hand_far_grip_front");
 // Do not introduce a fist while the actor is drinking or manipulating roots.
 const variant=grip&&!peace&&["breath","alert","attack","heavy","side","windup","guard","shieldGuard","stagger","hurt","defeat","death","victory"].includes(pose)?gripVariant189(weapon?baseProp189(weapon.code):undefined):undefined;
 function paintGrip189(kind:GripVariant189,layer:"back"|"front"){
  const c=grip?.fit.cells.find(v=>v.variant===kind&&v.layer===layer);if(!c)return false;
  const b=bones.get("hand_near")!,p=grip!.fit.wristPivot,[x,y,w,h]=c.rect;
  ctx.save();ctx.translate(b.x,b.y);ctx.rotate(b.a);ctx.drawImage(grip!.page.image,x,y,w,h,c.origin[0]-p[0],c.origin[1]-p[1],w,h);ctx.restore();return true;
 }
 let shieldDrawn=false,weaponDrawn=false;
 function drawPart(p:Rig179d["parts"][number],overlay?:CanvasImageSource,secondary=0){
  const b=overlay?coatTransform179d(p,rig,bones):bones.get(p.id)!,[x,y,w,h]=p.rect;
  ctx.save();ctx.translate(b.x,b.y);ctx.rotate(b.a+secondary);ctx.drawImage(overlay??page,x,y,w,h,p.origin[0]-p.pivot[0],p.origin[1]-p.pivot[1],w/p.scale,h/p.scale);ctx.restore();
 }
 // The female mantle is anatomically above the shoulder but belongs
 // behind the foreground forearm/hand when the arm is raised across it.
 // Keep contiguous forearm, bracer, grip and prop together; do not
 // duplicate the limb or move the shoulder/hair/face layers.
 const foreRaised=rigGender179d(rig.model)==="female"&&Boolean(accessories)&&!peace&&(
  ["attack","heavy","side","shieldGuard","guard","windup","freeRoots","aidPartner","victory","consume"].includes(pose)||
  bones.get("hand_near")!.y<bones.get("torso")!.y+36);
 const cells=accessoryCells179d(fittedCells179d(rig,fitted,shoes),rig.model,foreRaised,accessories);
 for(const p of cells){
  if(p.id.startsWith("coat_")){drawPart(p,fitted!.page.image);continue;}
  if(p.id.startsWith("shoe_")){drawPart(p,shoes!.page.image);continue;}
  const accessory=accessories?.byPart.get(p.id);
  // Snare tie is the fallback attachment only on the bare tunic. A real
  // fitted coat or BELT already supplies the waist support; do not double it.
  if(p.id==="acc_snare_sash"&&(fitted||accessories?.pages.some(a=>a.accessory.item==="smith_hammer"||a.accessory.item==="whetstone_strap")))continue;
  if(accessory){drawPart(p,accessory.page.image,accessorySecondary179d((p as AccessoryPart179d).secondary,pose,rig.model,world&&pose==="stepForward"?(ms%(rigGender179d(rig.model)==="male"?970:850))*duration179d(pose,rig.model)/(rigGender179d(rig.model)==="male"?970:850):ms,light));continue;}
  const id=p.id;
  if(support&&id==="hand_far_grip_front")continue;
  if(mainGrip&&(id==="hand_near"||id==="hand_near_front")||offGrip&&(id==="hand_far"||id==="hand_far_front"))continue;
  if(!mainGrip&&(id==="hand_near_grip"||id==="hand_near_grip_front")||!offGrip&&(id==="hand_far_grip"||id==="hand_far_grip_front"))continue;
  if(weapon&&!weaponDrawn&&(id==="hand_near_grip_front"&&mainGrip||id==="hand_near_front"&&!mainGrip)){prop(weapon,"main");weaponDrawn=true;}
  if(shield?.art.kind==="tool"&&!shieldDrawn&&(offGrip?id==="hand_far_grip_front":id==="hand_far")){prop(shield,"off");shieldDrawn=true;}
  if(variant==="fist"&&id==="hand_near_front")continue;
  const layer=mainGrip?(id==="hand_near_grip"?"back":id==="hand_near_grip_front"?"front":undefined):id==="hand_near"?"back":undefined;
  if(!(variant&&layer&&paintGrip189(variant,layer)))drawPart(p);
  if(shield&&!shieldDrawn&&(offGrip?id==="hand_far_grip_front":id==="hand_far")){prop(shield,"off");shieldDrawn=true;}
  if(weapon&&!weaponDrawn&&!mainGrip&&id==="hand_near"&&!has("hand_near_front")){prop(weapon,"main");weaponDrawn=true;}
 }
 if(shield&&!shieldDrawn)prop(shield,"off");if(weapon&&!weaponDrawn)prop(weapon,"main");
 if(support){const fingers=rig.parts.find(p=>p.id==="hand_far_grip_front");if(fingers)drawPart(fingers);}
 return frame;
}
/** Combat leaves the native state/UI mounted while hidden. Release the rig's
 * decoded leases instead of only stopping RAF; suppress replay of a stale hit
 * on remount (terminal result still paints its final pose). */
export function HeroRig179d(props:Props){
 const foreground=useForeground136();
 if(!foreground&&!props.world&&!props.wardrobe)return null;
 return <HeroRig179dMounted {...props}/>;
}
function HeroRig179dMounted(props:Props){
 const model=rigModel179d(props.model,props.preset),light=useLightCombat138()||Boolean(props.light);
 const [readyModel,setReadyModel]=useState<RigModel179d>(),[renderedKit,setRenderedKit]=useState("separate");
 const ready=Boolean(model&&readyModel===model);
 const [renderedCoat,setRenderedCoat]=useState<CoatCode179d>(),coat=useRef<CoatPage179d>(),requestedCoat=equippedCoatCode179d(props.kit?.armor),wearCoat=rigItem179d(model,requestedCoat)?requestedCoat:undefined;
 const [renderedShoe,setRenderedShoe]=useState<ShoeCode179d>(),shoe=useRef<ShoePage179d>(),requestedShoe=equippedShoes179d(props.kit?.armor),wearShoe=rigItem179d(model,requestedShoe)?requestedShoe:undefined;
 const wanted=equippedAccessories179d(props.kit?.visualAccessories).filter(code=>rigItem179d(model,code));
 const cloak=useAccessory179d(model,"ridge_wind_cloak",wanted.includes("ridge_wind_cloak"));
 const belt=useAccessory179d(model,"whetstone_strap",wanted.includes("whetstone_strap"));
 const bag=useAccessory179d(model,"rawhide_satchel",wanted.includes("rawhide_satchel"));
 const hammer=useAccessory179d(model,"smith_hammer",wanted.includes("smith_hammer"));
 const amber=useAccessory179d(model,"amber_ward_talisman",wanted.includes("amber_ward_talisman"));
 const bark=useAccessory179d(model,"bark_sign",wanted.includes("bark_sign"));
 const barkward=useAccessory179d(model,"160_bark_ward",wanted.includes("160_bark_ward"));
 const frostward=useAccessory179d(model,"160_frost_ward",wanted.includes("160_frost_ward"));
 const snare=useAccessory179d(model,"forest_snare",wanted.includes("forest_snare"));
 const accessories=useMemo<Accessories179d|undefined>(()=>{
  const pages=[cloak,belt,bag,hammer,amber,bark,barkward,frostward,snare].filter((p):p is AccessoryPage179d=>!!p);if(!pages.length)return;
  return {pages,byPart:new Map(pages.flatMap(p=>p.accessory.parts.map(part=>[part.id,p] as const))),merged:new WeakMap(),raised:new WeakMap()};
 },[cloak,belt,bag,hammer,amber,bark,barkward,frostward,snare]);
 const [renderedAccessories,setRenderedAccessories]=useState("");
 const grip189=useRef<GripPage189>(),latest=useRef({...props,light,accessories}),canvas=useRef<HTMLCanvasElement>(null),refresh=useRef(()=>{}),loaded=useRef<RigPage>(),gears=useRef<{weapon?:Equipped;shield?:Equipped}>({});
 latest.current={...props,light,accessories};
 const weapon=activeCode(props.kit?.weapon)??wardrobeCode180(props.kit,false,props.wardrobe||!!props.world),shield=activeCode(props.kit?.shield,true)??wardrobeCode180(props.kit,true,props.wardrobe||!!props.world);
 useEffect(()=>{
  setRenderedKit("separate");gears.current={};refresh.current();if(!model)return;
  const ls=[weapon&&propLease(weapon),shield&&propLease(shield)] as const;let closed=false;
  Promise.all(ls.map(l=>l?l.promise.catch(()=>undefined):undefined)).then(([w,s])=>{
   if(closed)return;gears.current={weapon:w,shield:s};setRenderedKit([w?.resolvedCode??w?.code,s?.resolvedCode??s?.code].filter(Boolean).join(",")||"separate");refresh.current();
  });
  return()=>{closed=true;gears.current={};for(const l of ls)if(l)l.release();};
 },[model,weapon,shield]);
 const useGrip189=!light&&!props.wardrobe&&!props.world&&model==="male"&&(!props.kit?.weapon||props.kit.weapon.condition===0||Boolean(gripVariant189(baseProp189(activeCode(props.kit.weapon)??""))&&activeCode(props.kit.weapon)));
 useEffect(()=>{
  grip189.current=undefined;if(!useGrip189||!model)return;
  const base=lease(model);let closed=false,holder:ReturnType<typeof gripLease189>|undefined;
  base.promise.then(pack=>{if(closed)return;holder=gripLease189(pack.rig);return holder.promise;}).then(fit=>{if(!closed&&fit){grip189.current=fit;refresh.current();}}).catch(()=>{/* Original whole grip remains available. */});
  return()=>{closed=true;grip189.current=undefined;holder?.release();base.release();};
 },[model,useGrip189]);
 useEffect(()=>{
  setRenderedCoat(undefined);coat.current=undefined;refresh.current();
  if(!model||!wearCoat)return;
  const base=lease(model);let closed=false,holder:ReturnType<typeof coatLease>|undefined;
  base.promise.then(pack=>{
   if(closed)return;holder=coatLease(pack.rig,wearCoat);return holder.promise;
  }).then(fitted=>{
   if(closed||!fitted)return;coat.current=fitted;refresh.current();
  }).catch(()=>{/* Existing exact base body stays readable if garment unavailable. */});
  return()=>{closed=true;coat.current=undefined;holder?.release();base.release();};
 },[model,wearCoat]);
 useEffect(()=>{
  setRenderedShoe(undefined);shoe.current=undefined;refresh.current();
  if(!model||!wearShoe)return;
  const base=lease(model);let closed=false,holder:ReturnType<typeof shoeLease>|undefined;
  base.promise.then(pack=>{
   if(closed)return;holder=shoeLease(pack.rig,wearShoe);return holder.promise;
  }).then(fitted=>{
   if(closed||!fitted)return;shoe.current=fitted;refresh.current();
  }).catch(()=>{/* Keep exact bare/base appearance and separate actual kit. */});
  return()=>{closed=true;shoe.current=undefined;holder?.release();base.release();};
 },[model,wearShoe]);
 useEffect(()=>{
  setReadyModel(undefined);const node=canvas.current,ctx=node?.getContext("2d",{alpha:true});if(!model||!node||!ctx)return;
  const c=node,context=ctx,asset=lease(model);
  let closed=false,id=0,start=0,last=0,walkStart=0,worldWalking=false,roadStop=0,roadStopElapsed=0,painted=false,blocked=cueKey(latest.current.cue),anim:Hero179dCue|undefined;
  const budget=combatFrameBudget138();let currentPose:Hero179dPose="breath",solveKey="",solution:ContactPose179d|undefined,markKey="",pendingStrike:ReturnType<typeof strikeWindow179r1>,coatPainted:CoatCode179d|undefined,shoePainted:ShoeCode179d|undefined,accessoriesPainted="";
  const stop=()=>{if(id)cancelAnimationFrame(id);id=0;budget.pause();};
  function draw(now:number){
   id=0;if(closed||!loaded.current||!isForeground136())return;
   const p=latest.current,pack=loaded.current;
   if(!p.height||p.height<1)return;
   const fresh=cueKey(p.cue);
   if(fresh!==blocked){
    const previous=strikeWindow179r1(anim);
    // A native enemy-impact callback replaces the same revision with an
    // injury pose. Preserve only its unpainted acknowledged hero contact.
    if(anim&&p.cue&&anim.revision===p.cue.revision&&previous&&markKey!==previous.key&&!p.light)pendingStrike=previous;
    else if(anim?.revision!==p.cue?.revision)pendingStrike=undefined;
    blocked=fresh;anim=p.cue;start=typeof anim?.at==="number"&&Number.isFinite(anim.at)&&Math.abs(now-anim.at)<1500?anim.at:now;
   }
   if(!anim&&terminalCue(p.cue)){anim={pose:terminalCue(p.cue)!,revision:p.cue!.revision};start=now-duration179d(anim.pose,model!);}
   let elapsed=now-start,pose:Hero179dPose=anim?.pose??"breath";
   if(anim){
    const delay=Math.max(0,anim.delayMs??0);
    if(elapsed<delay){pose="alert";elapsed=0;}
    else{
     elapsed-=delay;
     if(anim.followUp&&elapsed>=anim.followUp.delayMs){pose=anim.followUp.pose;elapsed-=anim.followUp.delayMs;}
     else if(anim.reaction&&elapsed>=anim.reaction.delayMs){pose=anim.reaction.pose;elapsed-=anim.reaction.delayMs;}
     if(!heldPose179d(pose)&&elapsed>=duration179d(pose,model!)){pose="breath";elapsed=now;}
    }
   }
   // Reduced/postcard and frame-budget shedding paint the acknowledged
   // outcome immediately. They cannot wait for a future animation tick;
   // a lethal/victory reaction must not freeze the hero in a wind-up.
   if(p.light&&anim){pose=anim.followUp?.pose??anim.reaction?.pose??anim.pose;elapsed=duration179d(pose,model!);pendingStrike=undefined;}
   if(p.world){
    const walk=pose==="breath"&&p.world.moving&&!p.light;
    if(walk&&!worldWalking){walkStart=now;roadStop=0;}
    if(!walk&&worldWalking){roadStop=now;roadStopElapsed=Math.max(0,now-walkStart);}
    worldWalking=walk;
    // A road vignette moves in place. It may stop the instant a server
    // result arrives; settle the lifted sole instead of snapping the rig.
    const roadSettling=!walk&&pose==="breath"&&!p.light&&!c.closest(".hearth-scene")&&roadStop>0&&now-roadStop<160;
    if(walk||roadSettling){pose="stepForward";elapsed=walk?now-walkStart:roadStopElapsed;}
   }
   const strike=p.world?undefined:strikeWindow179r1(anim);
   // If this RAF jumped from windup straight into a reaction, paint one
   // exact contact as the next frame, then resume the native reaction.
   // Hidden/reconnected cues are blocked above; no old revision is replayed.
   const forced=!p.light?(pendingStrike??(strike&&now-start>=strike.at&&markKey!==strike.key?strike:undefined)):undefined;
   if(forced){pose=forced.pose;elapsed=contactTime179d(pose);}
   currentPose=pose;c.dataset.heroPose=p.world?(currentPose==="breath"?"world-idle":currentPose==="stepForward"?"world-walk":"world-"+currentPose):p.wardrobe?"wardrobe":currentPose;
   const dpr=p.light?1:Math.min(p.wardrobe||p.world?1.25:1.5,window.devicePixelRatio||1);
   const extra=Math.max(p.height*.2,p.target?.maxAdvance??0,p.target?.bare?.maxAdvance??0);
   const width=Math.ceil((p.wardrobeWidth??(p.height*2.3+extra*2))*dpr),height=Math.ceil(p.height*1.35*dpr);
   if(c.width!==width||c.height!==height){c.width=width;c.height=height;}
   context.setTransform(1,0,0,1,0,0);context.clearRect(0,0,width,height);
   const k=p.height*dpr/(pack.rig.ground[1]-Math.min(...pack.rig.parts.map(part=>part.origin[1]))),baseline=height/1.12;
   context.translate(width/2,baseline);context.scale(k*dir(p.facing),k);context.translate(-pack.rig.ground[0],-pack.rig.ground[1]);
   const eq={weapon:gears.current.weapon?.code===(activeCode(p.kit?.weapon)??wardrobeCode180(p.kit,false,p.wardrobe||!!p.world))?gears.current.weapon:undefined,shield:gears.current.shield?.code===(activeCode(p.kit?.shield,true)??wardrobeCode180(p.kit,true,p.wardrobe||!!p.world))?gears.current.shield:undefined},geometry=weaponGeometry(eq.weapon),requestedWeapon=p.kit?.weapon;
   const trulyBare=!requestedWeapon||requestedWeapon.condition===0;
   const hitPose=pose==="attack"||pose==="heavy"||pose==="side";
   const target=!geometry&&trulyBare?(p.target?.bare??p.target):p.target;
   const valid=!p.world&&Boolean(anim?.hit||forced)&&hitPose&&!!target&&(!!geometry||trulyBare);
   const cssScale=k/dpr;
   const toLocal=(x:number,y:number):[number,number]=>[pack.rig.ground[0]+(x-p.left)*dir(p.facing)/cssScale,pack.rig.ground[1]+(y-p.ground)/cssScale];
   const key=valid?JSON.stringify([pack.rig.atlas.sha256,pose,eq.weapon?.code,target,p.left,p.ground,p.height,p.facing]):"";
   if(key!==solveKey){solveKey=key;solution=valid?solveContact179d(pack.rig,pose,geometry,toLocal(target!.x,target!.y),(target!.maxAdvance??p.height*.4)/cssScale):undefined;}
   const mark=contactTime179d(pose),contactKey=valid?(forced?.key??String(anim?.revision)+":"+pose):"";
   // When a 24fps draw crosses the native contact instant, render one exact
   // contact frame. Do not replay a delayed background/reconnect strike.
   const onMark=valid&&!p.light&&elapsed>=mark&&markKey!==contactKey;
   if(onMark){markKey=contactKey;elapsed=mark;}
   if(forced){markKey=forced.key;pendingStrike=undefined;}
   if(valid)c.dataset.heroContactMark=String(onMark||p.light);
   const exactCoat=equippedCoatCode179d(p.kit?.armor),currentCoat=coat.current,fitted=exactCoat&&currentCoat?.coat.model===model&&currentCoat?.coat.item===exactCoat?currentCoat:undefined;
   const exactShoe=equippedShoes179d(p.kit?.armor),feet=exactShoe&&shoe.current&&shoe.current.shoe.model===model&&shoe.current.shoe.item===exactShoe?shoe.current:undefined;
   const currentAccessories=p.accessories;
   let elderWalk:RoadWalk232|undefined;
   if(p.world&&pose==="stepForward"&&!p.light){
    const traveller=c.closest<HTMLElement>(".traveller"),route=traveller&&routes.get(traveller);
    const room=traveller?.closest<HTMLElement>(".hearth-scene");
    if(route&&room){
     const progress=Math.max(0,Math.min(1,Number(route.travel.currentTime)/route.duration));
     elderWalk=routeWalk232(route.segments,route.projectedLength,progress,cssScale,model!);
    }else if(!room){
     const step=pace232(pack.rig.model);
     const stopWeight=worldWalking?1:Math.max(0,1-(now-roadStop)/160);
     elderWalk={distance:elapsed*step/(pack.rig.model==="herbalist"?505:418),weight:Math.min(1,elapsed/160)*stopWeight,horizontal:.75};
    }else elderWalk={distance:0,weight:0,horizontal:0};
    elderWalk.idleMs=now;
   }
   const frame=paintHero179d(context,pack.rig,pack.page.image,pose,elapsed,p.light,pose==="consume"?undefined:eq.weapon,eq.shield,solution,fitted,feet,currentAccessories,p.wardrobe,!!p.world,(!requestedWeapon||requestedWeapon.condition===0||eq.weapon)&&!p.light?grip189.current:undefined,elderWalk);
   const drawnAccessories=currentAccessories?.pages.map(a=>a.accessory.item).join(",")??"";
   if(accessoriesPainted!==drawnAccessories){accessoriesPainted=drawnAccessories;setRenderedAccessories(drawnAccessories);}
   if(coatPainted!==fitted?.coat.item){coatPainted=fitted?.coat.item;setRenderedCoat(coatPainted);}
   if(shoePainted!==feet?.shoe.item){shoePainted=feet?.shoe.item;setRenderedShoe(shoePainted);}
   const shownGrip=(!requestedWeapon||requestedWeapon.condition===0||eq.weapon)&&!p.light&&grip189.current&&["breath","alert","attack","heavy","side","windup","guard","shieldGuard","stagger","hurt","defeat","death","victory"].includes(pose)?gripVariant189(eq.weapon?baseProp189(eq.weapon.code):undefined):undefined;
   if(shownGrip)c.dataset.heroGrip189=shownGrip;else delete c.dataset.heroGrip189;
   if(valid&&target){
    const tx=p.left+(frame.tip[0]-pack.rig.ground[0])*cssScale*dir(p.facing),ty=p.ground+(frame.tip[1]-pack.rig.ground[1])*cssScale;
    c.dataset.heroContactX=tx.toFixed(2);c.dataset.heroContactY=ty.toFixed(2);c.dataset.heroTargetX=target.x.toFixed(2);c.dataset.heroTargetY=target.y.toFixed(2);
    c.dataset.heroContactError=Math.hypot(tx-target.x,ty-target.y).toFixed(2);c.dataset.heroAdvance=(frame.advance*cssScale).toFixed(2);
    c.dataset.heroContactMark=String(onMark||p.light);
   }else for(const attr of ["heroContactX","heroContactY","heroTargetX","heroTargetY","heroContactError","heroAdvance","heroContactMark"])delete c.dataset[attr];
   if(!painted){painted=true;setReadyModel(model);}
  }
  function tick(now:number){
   id=0;if(closed||!isForeground136()||latest.current.light)return;
   // The native route transform is compositor-driven. At the old idle
   // 12Hz cadence the planted foot could visibly drift between draws even
   // with the right IK target. Use the existing battle frame budget only
   // for the brief moving/settling world segments; idle and preview stay 12Hz.
   const p=latest.current;
   const movingWorld=Boolean(p.world&&(p.world.moving||roadStop>0&&now-roadStop<160));
   const fps=p.world?(movingWorld?24:12):p.wardrobe?12:24;
   if(now-last>=1000/fps){if(budget.frame(now)){shedCombat138();return;}last=now;draw(now);}
   if(!closed&&!latest.current.light)id=requestAnimationFrame(tick);
  }
  function update(){
   if(closed||!isForeground136()){stop();return;}
   if(latest.current.light){stop();draw(performance.now());}
   else if(!id&&loaded.current){draw(performance.now());id=requestAnimationFrame(tick);}
  }
  const visibility=()=>{if(!isForeground136()){stop();blocked=cueKey(latest.current.cue);anim=undefined;pendingStrike=undefined;worldWalking=false;roadStop=0;}else update();};
  const off=subscribeForeground136(visibility);refresh.current=update;
  asset.promise.then(pack=>{if(closed)return;if(!latest.current.wardrobe&&!latest.current.world)ensureContacts(pack);loaded.current=pack;start=performance.now();update();}).catch(()=>{if(!closed)setReadyModel(undefined);});
  return()=>{closed=true;stop();off();asset.release();loaded.current=undefined;refresh.current=()=>{};c.width=1;c.height=1;};
 },[model]);
 useEffect(()=>{refresh.current();},[props.height,props.facing,light,props.cue?.revision,props.cue?.pose,props.target?.x,props.target?.y,props.target?.maxAdvance,accessories,props.wardrobe,props.wardrobeWidth,props.world?.moving]);
 if(!model)return <>{props.fallback}</>;
 return <>
  {!ready&&props.fallback}
  <div className={"hero179d "+(props.className??"")} style={{left:props.left,top:props.ground,visibility:ready?"visible":"hidden"}} data-hero-preset={props.preset} data-hero-render={ready?"skeletal179d":"loading"} data-hero-equipment={renderedKit} data-hero-appearance274={renderedKit.split(",").find(isHeld274)?.split("_").at(-1)} data-hero-coat={renderedCoat===wearCoat?renderedCoat:undefined} data-hero-shoes={renderedShoe===wearShoe?renderedShoe:undefined} data-hero-accessories={renderedAccessories.split(",").filter(x=>wanted.includes(x as AccessoryCode179d)).join(",")||undefined} data-hero-quality={light?"light":"full"} data-hero-world={props.world?props.world.moving?"moving":"idle":undefined} data-hero-height={props.height.toFixed(2)} data-hero-ground={props.ground.toFixed(2)} aria-label={props.wardrobe?props.name+" в полный рост":props.name+": "+(renderedKit==="separate"?"основной облик; экипировка отдельно":"облик с подтверждёнными предметами")}>

   <canvas ref={canvas} className="hero179d-canvas" aria-hidden="true" style={{width:props.wardrobeWidth??(props.height*2.3+Math.max(props.height*.2,props.target?.maxAdvance??0,props.target?.bare?.maxAdvance??0)*2),height:props.height*1.35,left:props.wardrobeWidth!==undefined?-props.wardrobeWidth/2:-props.height*1.15-Math.max(props.height*.2,props.target?.maxAdvance??0,props.target?.bare?.maxAdvance??0),top:-props.height*1.35/1.12}}/>
  </div>
 </>;
}
