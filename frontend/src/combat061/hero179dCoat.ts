import type {Part179d,Rig179d,RigModel179d,Transform179d} from "./hero179dModel.ts";
import {rotate179d} from "./hero179dModel.ts";
export type Coat179d={version:1;model:RigModel179d;preset:string;item:"hide_coat";baseAtlasSha256:string;sourceSize:[832,1248];atlas:{src:string;width:number;height:number;sha256:string};parts:Part179d[];suppress:string[]};
const object=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const number=(x:unknown,lo:number,hi:number):x is number=>typeof x==="number"&&Number.isFinite(x)&&x>=lo&&x<=hi;
const integer=(x:unknown,lo:number,hi:number):x is number=>number(x,lo,hi)&&Number.isInteger(x);
const point=(x:unknown):x is [number,number]=>Array.isArray(x)&&x.length===2&&number(x[0],-300,1132)&&number(x[1],-300,1548);
const garmentPart=/^(torso|shoulder_[a-z_]+|upper_[a-z_]+|arm_(near|far)_(upper|fore)|elbow_[a-z_]+|sleeve_[a-z_]+|waist_[a-z_]+|belt|hem_[a-z_]+|skirt_[a-z_]+)$/;
/** Coat assets are a private fitted derivative for exactly one saved
 * appearance. Never let an overlay replace heads, feet, hands or bones. */
export function normalizeCoat179d(raw:unknown,base:Rig179d):Coat179d|null{
 if(!object(raw)||raw.version!==1||raw.model!==base.model||raw.preset!==base.preset||raw.item!=="hide_coat"||raw.baseAtlasSha256!==base.atlas.sha256||
  !Array.isArray(raw.sourceSize)||raw.sourceSize.length!==2||raw.sourceSize[0]!==832||raw.sourceSize[1]!==1248||!object(raw.atlas)||
  raw.atlas.src!==base.model+"-coat.webp"||!integer(raw.atlas.width,1,2048)||!integer(raw.atlas.height,1,2048)||
  typeof raw.atlas.sha256!=="string"||!/^[a-f0-9]{64}$/i.test(raw.atlas.sha256)||
  !Array.isArray(raw.parts)||raw.parts.length<4||raw.parts.length>30||!Array.isArray(raw.suppress)||raw.suppress.length>24)return null;
 // Require a complete body garment, not a belt-only/unknown source.
 if(!raw.suppress.includes("torso")||!raw.parts.some(p=>object(p)&&p.id==="coat_torso"))return null;
 const ids=new Set(base.parts.map(p=>p.id)),seen=new Set<string>(),parts:Part179d[]=[];
 for(const p of raw.parts){
  if(!object(p)||typeof p.id!=="string"||!/^coat_[a-z0-9_]{1,40}$/.test(p.id)||ids.has(p.id)||seen.has(p.id)||
   typeof p.parent!=="string"||!ids.has(p.parent)||!point(p.pivot)||!point(p.origin)||!number(p.scale,.2,2)||!integer(p.z,-100,100)||
   !Array.isArray(p.rect)||p.rect.length!==4||!p.rect.every(r=>integer(r,0,2048)))return null;
  const [x,y,w,h]=p.rect;if(w<1||h<1||x+w>raw.atlas.width||y+h>raw.atlas.height)return null;
  if(parts.some(c=>{const [cx,cy,cw,ch]=c.rect;return x<cx+cw&&cx<x+w&&y<cy+ch&&cy<y+h;}))return null;
  const parent=base.parts.find(b=>b.id===p.parent)!;
  if(Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1])>480)return null;
  parts.push({...p,contactHull:undefined} as Part179d);seen.add(p.id);
 }
 const suppressed=new Set<string>();
 for(const id of raw.suppress){
  if(typeof id!=="string"||!ids.has(id)||!garmentPart.test(id)||suppressed.has(id))return null;
  suppressed.add(id);
 }
 // Use base hierarchy even if a visible arm garment is suppressed.
 return {...raw,parts:parts.sort((a,b)=>a.z-b.z),suppress:[...suppressed]} as unknown as Coat179d;
}
export type CoatArmor179d={code?:string;name?:string;condition?:number|null;slot?:string};
export const equippedCoat179d=(armor?:ReadonlyArray<CoatArmor179d>|null)=>armor?.some(a=>a.code==="hide_coat"&&a.name==="Куртка ходока"&&a.slot==="BODY"&&typeof a.condition==="number"&&a.condition>0)===true;
export function coatTransform179d(part:Part179d,base:Rig179d,bones:Map<string,Transform179d>):Transform179d{
 const parent=base.parts.find(p=>p.id===part.parent)!,b=bones.get(parent.id)!;
 const [x,y]=rotate179d(part.pivot[0]-parent.pivot[0],part.pivot[1]-parent.pivot[1],b.a);
 return {x:b.x+x,y:b.y+y,a:b.a};
}
