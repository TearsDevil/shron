import type {Part179d,Rig179d,RigModel179d} from "./hero179dModel.ts";
import type {CoatArmor179d} from "./hero179dCoat.ts";
export const shoeNames179d={bast_lapti:"Крепкие онучи и лапти",marsh_boots:"Болотные сапоги", "160_raven_boots":"Сапоги обходчика колоколов","160_firm_lapti":"Двойные ходовые лапти"} as const;
export type ShoeCode179d=keyof typeof shoeNames179d;
export type Shoe179d={version:1;model:RigModel179d;preset:string;item:ShoeCode179d;baseAtlasSha256:string;sourceSize:[832,1248];atlas:{src:string;width:number;height:number;sha256:string};parts:Part179d[];suppress:string[]};
const object=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const number=(x:unknown,lo:number,hi:number):x is number=>typeof x==="number"&&Number.isFinite(x)&&x>=lo&&x<=hi;
const integer=(x:unknown,lo:number,hi:number):x is number=>number(x,lo,hi)&&Number.isInteger(x);
const point=(x:unknown):x is [number,number]=>Array.isArray(x)&&x.length===2&&number(x[0],-300,1132)&&number(x[1],-300,1548);
const footPart=/^(foot_(near|far)|ankle_wrap_(near|far)|ankle_(near|far)_under|leg_(near|far)_shin)$/;
const parentPart=/^(foot_(near|far)|ankle_wrap_(near|far)|leg_(near|far)_shin)$/;
const slot=(slot?:string)=>slot==="BOOTS"||slot==="FEET";
/** Both native slots exist in legacy data. If the authoritative projection
 * contains two competing positive-condition footwear rows, no visual is
 * invented. 160 variants share template_code but require a distinct authorized visual ID. */
export function equippedShoes179d(armor?:ReadonlyArray<CoatArmor179d>|null):ShoeCode179d|undefined{
 const rows=armor?.filter(a=>slot(a.slot))??[];
 if(rows.length!==1)return;
 const item=rows[0];
 if(typeof item.condition!=="number"||!Number.isFinite(item.condition)||item.condition<=0||!item.code||!Object.hasOwn(shoeNames179d,item.code))return;
 const code=item.code as ShoeCode179d;return item.name===shoeNames179d[code]?code:undefined;
}
/** Only fitted lower leg/foot derivatives may suppress base pixels.
 * Anatomical bones are immutable. Exact base texture SHA prevents silent
 * binding to another rig revision or saved identity. */
export function normalizeShoe179d(raw:unknown,base:Rig179d,item:ShoeCode179d):Shoe179d|null{
 if(!object(raw)||raw.version!==1||raw.model!==base.model||raw.preset!==base.preset||raw.item!==item||raw.baseAtlasSha256!==base.atlas.sha256||
  !Array.isArray(raw.sourceSize)||raw.sourceSize.length!==2||raw.sourceSize[0]!==832||raw.sourceSize[1]!==1248||!object(raw.atlas)||
  raw.atlas.src!==base.model+"-"+item+".webp"||!integer(raw.atlas.width,1,1024)||!integer(raw.atlas.height,1,1024)||
  typeof raw.atlas.sha256!=="string"||!/^[a-f0-9]{64}$/i.test(raw.atlas.sha256)||!Array.isArray(raw.parts)||raw.parts.length<2||raw.parts.length>18||
  !Array.isArray(raw.suppress)||raw.suppress.length>8)return null;
 if(!raw.suppress.includes("foot_near")||!raw.suppress.includes("foot_far"))return null;
 const ids=new Set(base.parts.map(p=>p.id)),seen=new Set<string>(),parts:Part179d[]=[];
 for(const p of raw.parts){
  if(!object(p)||typeof p.id!=="string"||!/^shoe_[a-z0-9_]{1,40}$/.test(p.id)||ids.has(p.id)||seen.has(p.id)||
   typeof p.parent!=="string"||!ids.has(p.parent)||!parentPart.test(p.parent)||!point(p.pivot)||!point(p.origin)||!number(p.scale,.2,2)||
   !integer(p.z,-100,100)||!Array.isArray(p.rect)||p.rect.length!==4||!p.rect.every(r=>integer(r,0,1024)))return null;
  const [x,y,w,h]=p.rect;if(w<1||h<1||x+w>raw.atlas.width||y+h>raw.atlas.height)return null;
  if(parts.some(c=>{const [cx,cy,cw,ch]=c.rect;return x<cx+cw&&cx<x+w&&y<cy+ch&&cy<y+h;}))return null;
  const parent=base.parts.find(b=>b.id===p.parent)!;
  // Lower limbs only; no new texture can move the shoe to another joint.
  if(Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1])>250||Math.abs(p.origin[0]-parent.pivot[0])>320||p.origin[1]<760)return null;
  parts.push({...p,contactHull:undefined} as Part179d);seen.add(p.id);
 }
 const suppressed=new Set<string>();
 for(const id of raw.suppress){
  if(typeof id!=="string"||!ids.has(id)||!footPart.test(id)||suppressed.has(id))return null;
  suppressed.add(id);
 }
 for(const side of ["near","far"]){
  if(!parts.some(p=>p.parent==="foot_"+side))return null;
  if(suppressed.has("leg_"+side+"_shin")&&!parts.some(p=>p.parent==="leg_"+side+"_shin"))return null;
  // New male ankle overlap remains a lower-limb texture, not a new bone;
  // suppression requires an attached substitute on the corresponding shin.
  if(suppressed.has("ankle_"+side+"_under")&&!parts.some(p=>p.parent==="leg_"+side+"_shin"))return null;
 }
 return {...raw,parts:parts.sort((a,b)=>a.z-b.z),suppress:[...suppressed]} as unknown as Shoe179d;
}
