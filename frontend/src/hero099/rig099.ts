/** Pure 099 rig contract. Coordinates are always pixels on the 384×592 master. */
export const anchors099=["ground","leftFoot","rightFoot","mainGrip","offGrip","head","neck","fx"] as const;
export const poses099=["idle","windup","strike","guard","dodge","consume","hurt","heal","defeated"] as const;
export const layers099=["body","clothes","armor","headwear","weapon","shield","forehand","fx"] as const;
export const master099=[384,592] as const;
export type Pose099=typeof poses099[number];
export type Role099=typeof layers099[number];
export type Anchor099=typeof anchors099[number];
export type Point099=readonly [number,number];
export type Gender099="MALE"|"FEMALE";
export type Layer099={role:Role099;file:string;size:Point099;code?:string;attach?:Anchor099;pivot?:Point099;scale?:number;rotation?:number};
export type PoseArt099={anchors:Readonly<Record<Anchor099,Point099>>;layers:readonly Layer099[]};
export type Rig099={version:1;preset:string;gender:Gender099;canvas:Point099;facing:"right";poses:Partial<Record<Pose099,PoseArt099>>};
export const preset099={
 preset_m_hunter_0:"MALE",preset_m_wanderer_0:"MALE",preset_m_guardsman_0:"MALE",preset_m_fisherman_0:"MALE",
 preset_f_herbalist_0:"FEMALE",preset_f_craftsman_0:"FEMALE",preset_f_fisher_0:"FEMALE",preset_f_scout_0:"FEMALE",
} as const;
export const codes099={
 BODY:["hide_coat"],FEET:["bast_lapti"],MAIN_HAND:["knotted_cudgel","spiked_club","hunter_spear","marsh_crusher","iron_cleaver"],OFF_HAND:["bark_buckler"],
 HEADWEAR:["fur_cap","linen_kerchief","birch_band"],FX:["damage","heal","block","dodge","poison"],
} as const;
export type Slot099=keyof typeof codes099;
export type Loadout099=Partial<Record<Slot099,string>>;
export type Look099={preset?:string;gender?:Gender099;loadout?:Loadout099};
export type ImageMap099=Readonly<Record<string,string>>;
export type RigAsset099={rig:Rig099;urls:ImageMap099};
const name=/^[a-z0-9][a-z0-9_-]{0,62}\.png$/;
const roles=layers099 as readonly string[];
const slots:Partial<Record<Role099,readonly Slot099[]>>={armor:["BODY","FEET"],headwear:["HEADWEAR"],weapon:["MAIN_HAND"],shield:["OFF_HAND"],fx:["FX"]};
function member(values:readonly string[],x:unknown):x is string{return typeof x==="string"&&values.includes(x);}
function row(v:unknown,at:string):Record<string,unknown>{
 if(!v||typeof v!=="object"||Array.isArray(v))throw new Error(at+": ожидался объект");
 return v as Record<string,unknown>;
}
function point(v:unknown,at:string,max:Point099):Point099{
 if(!Array.isArray(v)||v.length!==2||!v.every((n,i)=>Number.isInteger(n)&&n>=0&&n<=max[i]))throw new Error(at+": неверная точка");
 return [v[0],v[1]];
}
const eq=(a:Point099,b:Point099)=>a[0]===b[0]&&a[1]===b[1];
function range(v:unknown,min:number,max:number,at:string):number{
 if(typeof v!=="number"||!Number.isFinite(v)||v<min||v>max)throw new Error(at+": значение вне диапазона");
 return v;
}
const slotFor=(role:Role099,code?:string)=>slots[role]?.find(slot=>member(codes099[slot],code));
function layer(raw:unknown,at:string):Layer099{
 const v=row(raw,at);
 if(!member(roles,v.role)||typeof v.file!=="string"||!name.test(v.file))throw new Error(at+": нужен известный слой и локальный файл .png");
 const role=v.role as Role099, size=point(v.size,at+".size",master099);
 if(!size[0]||!size[1])throw new Error(at+": пустой размер");
 const result:Layer099={role,file:v.file,size};
 if(slots[role]){
  if(typeof v.code!=="string"||!slotFor(role,v.code))throw new Error(at+": неизвестный ID "+String(v.code));
  result.code=v.code;
 }else if(v.code!==undefined)throw new Error(at+": у слоя нет предметного ID");
 if(v.attach!==undefined){
  if(!member(anchors099,v.attach)||role==="body"||role==="clothes")throw new Error(at+": неправильное крепление");
  result.attach=v.attach as Anchor099;result.pivot=point(v.pivot,at+".pivot",[size[0]-1,size[1]-1]);
  result.scale=v.scale===undefined?1:range(v.scale,.35,1.8,at+".scale");
  result.rotation=v.rotation===undefined?0:range(v.rotation,-180,180,at+".rotation");
 }else if(!eq(size,master099)||v.pivot!==undefined||v.scale!==undefined||v.rotation!==undefined)throw new Error(at+": полноразмерный слой не смещается; для вырезки нужна точка крепления");
 const expected:Partial<Record<Role099,Anchor099>>={headwear:"head",weapon:"mainGrip",shield:"offGrip",fx:"fx"};
 if(expected[role]&&expected[role]!==result.attach)throw new Error(at+": требуется крепление "+expected[role]);
 if(role==="forehand"&&result.attach&&result.attach!=="mainGrip")throw new Error(at+": кисть крепится к mainGrip");
 if(role==="armor"&&result.attach&&v.code==="hide_coat"&&result.attach!=="neck")throw new Error(at+": броня крепится к neck");
 if(role==="armor"&&v.code==="bast_lapti"&&result.attach)throw new Error(at+": лапти размечаются на полном полотне для обеих стоп");
 return result;
}
export function parseRig099(input:unknown):Rig099{
 const r=row(input,"Манифест");
 if(r.version!==1||r.facing!=="right"||!eq(point(r.canvas,"canvas",master099),master099))throw new Error("Нужны версия 1, направление right и полотно 384×592");
 if(typeof r.preset!=="string"||!Object.hasOwn(preset099,r.preset)||preset099[r.preset as keyof typeof preset099]!==r.gender)
  throw new Error("Пресет не существует или пол не совпадает");
 const src=row(r.poses,"poses"),poses:Rig099["poses"]={};
 const files=new Map<string,Point099>();
 for(const [key,entry] of Object.entries(src)){
  if(!member(poses099,key))throw new Error("Неизвестная поза "+key);
  const p=row(entry,key),a=row(p.anchors,key+".anchors");
  const anchors=Object.fromEntries(anchors099.map(id=>[id,point(a[id],key+"."+id,[383,591])])) as Record<Anchor099,Point099>;
  if(key==="idle"&&!eq(anchors.ground,[192,576]))throw new Error("idle.ground должен быть [192,576]");
  if(key!=="defeated"){
   const feet=[anchors.leftFoot,anchors.rightFoot];
   const [x,y]=anchors.ground;
   if(key==="idle"&&Math.abs(feet[0][1]-feet[1][1])>32)throw new Error("idle: стопы не на одной площадке");
   if(x<Math.min(feet[0][0],feet[1][0])-18||x>Math.max(feet[0][0],feet[1][0])+18||
      Math.abs(Math.max(feet[0][1],feet[1][1])-y)>18)throw new Error(key+": опора не соответствует стопам");
  }
  if(!Array.isArray(p.layers)||p.layers.length<2||p.layers.length>22)throw new Error(key+": требуется 2–22 слоя");
  const parsed=p.layers.map((item,i)=>layer(item,key+" #"+(i+1)));
  const ids=new Set<string>();
  for(const item of parsed){
   const id=item.role+"-"+(item.code??"");
   if(ids.has(id))throw new Error(key+": повтор "+id);
   ids.add(id);
   const other=files.get(item.file);
   if(other&&!eq(other,item.size))throw new Error(key+": противоречивый размер "+item.file);
   files.set(item.file,item.size);
  }
  if(!ids.has("body-")||!ids.has("clothes-")||parsed.find(v=>v.role==="body")?.file===parsed.find(v=>v.role==="clothes")?.file)
    throw new Error(key+": тело и одежда должны быть двумя отдельными слоями");
  poses[key as Pose099]={anchors,layers:parsed};
 }
 if(!poses.idle||files.size>80)throw new Error("Нужен idle; не более 80 изображений в пакете");
 return {version:1,preset:r.preset,gender:r.gender as Gender099,canvas:master099,facing:"right",poses};
}
/** Real gear only. A conflicting slot is shown empty instead of guessing. */
export function equipped099(items:readonly {equipped_slot:string|null;template_code:string;quantity:number;durability:number;max_durability:number}[],headwear?:string):Loadout099{
 const out:Loadout099={};
 for(const slot of ["BODY","FEET","MAIN_HAND","OFF_HAND"] as const){
  const found=items.filter(i=>i.equipped_slot===slot&&i.quantity>0);
  if(found.length===1&&(found[0].max_durability===0||found[0].durability>0)&&member(codes099[slot],found[0].template_code))out[slot]=found[0].template_code;
 }
 if(member(codes099.HEADWEAR,headwear))out.HEADWEAR=headwear;
 return out;
}
export function resolveRig099(asset:RigAsset099,look:Look099,requested:Pose099){
 const {rig,urls}=asset;
 if(!look.gender||look.gender!==rig.gender||look.preset!==rig.preset)return;
 const pose=rig.poses[requested]??rig.poses.idle;
 if(!pose)return;
 const picked=pose.layers.filter(item=>{
  const slot=slotFor(item.role,item.code);
  return slot?look.loadout?.[slot]===item.code:item.role!=="forehand"||!!pose.layers.find(w=>w.role==="weapon"&&w.code===look.loadout?.MAIN_HAND);
 }).sort((a,b)=>layers099.indexOf(a.role)-layers099.indexOf(b.role));
 // If approved art does not cover the actual kit, retain the established
 // neutral/portrait rather than drawing a dressed look without that item.
 for(const slot of Object.keys(look.loadout??{}) as Slot099[]){
  const code=look.loadout?.[slot];
  if(slot!=="FX"&&code&&!picked.some(p=>slotFor(p.role,p.code)===slot&&p.code===code))return;
 }
 if(picked.some(p=>!urls[p.file]))return;
 return {anchors:pose.anchors,pose:rig.poses[requested]?requested:"idle" as const,layers:picked.map(item=>({...item,url:urls[item.file],origin:item.attach?pose.anchors[item.attach]:[0,0] as Point099}))};
}
export function layerTransform099(layer:Layer099&{origin:Point099}):string|undefined{
 if(!layer.attach||!layer.pivot)return;
 return `translate(${layer.origin.join(" ")}) rotate(${layer.rotation??0}) scale(${layer.scale??1}) translate(${-layer.pivot[0]} ${-layer.pivot[1]})`;
}
