import {rigGender179d,type Part179d,type Rig179d,type RigModel179d} from "./hero179dModel.ts";
import {duration179d,type Hero179dPose} from "./hero179dMotion.ts";
export const accessorySpecs179d={
 ridge_wind_cloak:{name:"Ветровая накидка",slot:"CLOAK",prefix:"acc_cloak_",category:"ARMOR"},
 whetstone_strap:{name:"Точильный ремень с костью",slot:"BELT",prefix:"acc_belt_",category:"ARMOR"},
 rawhide_satchel:{name:"Укреплённая перемётная сума",slot:"BACK",prefix:"acc_bag_",category:"ARMOR"},
 smith_hammer:{name:"Молот мастера",slot:"BELT",prefix:"acc_hammer_",category:"TOOL"},
 bark_sign:{name:"Берестяной знак",slot:"NECK",prefix:"acc_bark_",category:"ARMOR"},
 "160_bark_ward":{name:"Берестяной знак очага",slot:"NECK",prefix:"acc_barkward_",category:"ARMOR"},
 "160_frost_ward":{name:"Оберег последней оттепели",slot:"NECK",prefix:"acc_frostward_",category:"ARMOR"},
 amber_ward_talisman:{name:"Янтарный оберег межи",slot:"NECK",prefix:"acc_amber_",category:"ARMOR"},
 forest_snare:{name:"Лесной силок",slot:"TRAP",prefix:"acc_snare_",category:"TOOL"},
} as const;
export type AccessoryCode179d=keyof typeof accessorySpecs179d;
export const accessoryCodes179d=Object.keys(accessorySpecs179d) as AccessoryCode179d[];
export type AccessoryProjection179d={code?:string;name?:string;slot?:string;condition?:number|null};
export type Secondary179d="cloth"|"strap"|"bag";
export type AccessoryPart179d=Part179d&{secondary?:Secondary179d};
export type Accessory179d={version:1;model:RigModel179d;preset:string;item:AccessoryCode179d;baseAtlasSha256:string;sourceSize:[832,1248];atlas:{src:string;width:number;height:number;sha256:string};parts:AccessoryPart179d[];suppress:[]};
const object=(x:unknown):x is Record<string,unknown>=>!!x&&typeof x==="object"&&!Array.isArray(x);
const number=(x:unknown,lo:number,hi:number):x is number=>typeof x==="number"&&Number.isFinite(x)&&x>=lo&&x<=hi;
const integer=(x:unknown,lo:number,hi:number):x is number=>number(x,lo,hi)&&Number.isInteger(x);
const point=(x:unknown):x is [number,number]=>Array.isArray(x)&&x.length===2&&number(x[0],-300,1132)&&number(x[1],-300,1548);
/** Sole source is the server's current visualAccessories projection; no
 * bag/inventory inference. Ambiguous rows for a physical slot
 * suppress the visual rather than inventing a variant. */
export function equippedAccessories179d(rows?:ReadonlyArray<AccessoryProjection179d>|null):AccessoryCode179d[]{
 if(!rows)return [];
 return accessoryCodes179d.filter(code=>{
  const spec=accessorySpecs179d[code],same=rows.filter(a=>a.slot===spec.slot);
  return same.length===1&&same[0].code===code&&same[0].name===spec.name&&typeof same[0].condition==="number"&&Number.isFinite(same[0].condition)&&same[0].condition>0;
 });
}
const allowedParent=/^(torso|pelvis|neck|shoulder_(near|far)|belt|hem_(near|far)|skirt_(near|front|far))$/;
/** Exact source atlas/revision, immutable anatomy, no replacement of face,
 * weapon/armor/footwear or other accessory pixels. Each part binds to a
 * base bone; optional local motion only for independent hanging pieces. */
export function normalizeAccessory179d(raw:unknown,base:Rig179d,item:AccessoryCode179d):Accessory179d|null{
 if(!object(raw)||raw.version!==1||raw.model!==base.model||raw.preset!==base.preset||raw.item!==item||raw.baseAtlasSha256!==base.atlas.sha256||
  !Array.isArray(raw.sourceSize)||raw.sourceSize.length!==2||raw.sourceSize[0]!==832||raw.sourceSize[1]!==1248||
  !object(raw.atlas)||raw.atlas.src!==base.model+"-"+item+".webp"||!integer(raw.atlas.width,1,1536)||!integer(raw.atlas.height,1,1536)||
  typeof raw.atlas.sha256!=="string"||!/^[a-f0-9]{64}$/i.test(raw.atlas.sha256)||!Array.isArray(raw.parts)||raw.parts.length<2||raw.parts.length>20||
  !Array.isArray(raw.suppress)||raw.suppress.length!==0)return null;
 const ids=new Set(base.parts.map(p=>p.id)),seen=new Set<string>(),parts:AccessoryPart179d[]=[];
 const prefix=accessorySpecs179d[item].prefix;
 const ward188=["bark_sign","160_bark_ward","160_frost_ward"].includes(item);
 if(ward188&&raw.parts.length!==3)return null;
 for(const p of raw.parts){
  if(!object(p)||typeof p.id!=="string"||!p.id.startsWith(prefix)||!/^[a-z0-9_]{1,60}$/.test(p.id)||ids.has(p.id)||seen.has(p.id)||
   typeof p.parent!=="string"||(ward188&&p.parent!=="torso")||!ids.has(p.parent)||!allowedParent.test(p.parent)||(p.parent==="neck"&&item!=="amber_ward_talisman")||!point(p.pivot)||!point(p.origin)||!number(p.scale,.2,2)||
   !integer(p.z,-100,100)||!Array.isArray(p.rect)||p.rect.length!==4||!p.rect.every(r=>integer(r,0,1536))||
   !(p.secondary===undefined||p.secondary==="cloth"||p.secondary==="strap"||p.secondary==="bag"))return null;
  const [x,y,w,h]=p.rect;if(w<1||h<1||x+w>raw.atlas.width||y+h>raw.atlas.height)return null;
  if(parts.some(c=>{const [cx,cy,cw,ch]=c.rect;return x<cx+cw&&cx<x+w&&y<cy+ch&&cy<y+h;}))return null;
  const parent=base.parts.find(b=>b.id===p.parent)!;
  if(Math.hypot(p.pivot[0]-parent.pivot[0],p.pivot[1]-parent.pivot[1])>550)return null;
  parts.push({...p,contactHull:undefined} as AccessoryPart179d);seen.add(p.id);
 }
 return {...raw,parts:parts.sort((a,b)=>a.z-b.z)} as unknown as Accessory179d;
}
/** Bounded deterministic secondary movement. No extra RAF, intervals,
 * persistent physics state or timing applied to combat damage. Base clip
 * time is the only input. Reduced mode is a static genuine picture. */
export function accessorySecondary179d(secondary:Secondary179d|undefined,pose:Hero179dPose,model:RigModel179d,ms:number,reduced:boolean){
 if(!secondary||reduced)return 0;
 const bound=secondary==="cloth"?2.8:secondary==="strap"?1.8:2.0;
 if(pose==="breath"||pose==="alert")return bound*.26*Math.sin(Math.max(0,ms)/720+(secondary==="bag"?.5:0))*Math.PI/180;
 const t=Math.max(0,Math.min(1,ms/duration179d(pose,model)));
 const moving=["stepForward","stepBack","attack","heavy","side","dodge","hurt","severeWound","stagger","freeRoots","aidPartner","death","defeat"].includes(pose);
 const v=moving?Math.sin(Math.PI*t)*Math.sin(2*Math.PI*t-.25):.35*Math.sin(Math.PI*t);
 return bound*v*Math.PI/180;
}
/** Female front accessories occupy z60–66, so a raised near forearm
 * must be brought in front as a contiguous group. The mantle stays on
 * the upper shoulder; hair/face parts are never themselves reordered. */
const nearDistal=new Set(["arm_near_fore","coat_arm_near_fore","coat_bracer_near","wrist_near_under","coat_cuff_near_under","hand_near","hand_near_front","hand_near_grip","hand_near_grip_front"]);
export function accessoryLayerZ179d(part:Part179d,model:RigModel179d,raiseNear:boolean){
 return rigGender179d(model)==="female"&&raiseNear&&(nearDistal.has(part.id)||["herbalist","craftsman","leatherworker"].includes(model)&&part.id==="sleeve_near_cuff")?part.z+(["fisher","herbalist","craftsman","leatherworker"].includes(model)?17:15):part.z;
}
