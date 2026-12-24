import type {Rig179d,Point179d} from "./hero179dModel";
export type GripVariant189="fist"|"club"|"cleaver"|"long";
export type GripCell189={variant:GripVariant189;layer:"back"|"front";origin:Point179d;rect:[number,number,number,number]};
export type GripFit189={version:1;model:"male";preset:"preset_m_wanderer_0";baseSha256:string;sourceSize:[832,1248];atlas:{src:"wanderer.webp";width:384;height:256;sha256:string;bytes:number};wristPivot:Point179d;unchangedSocket:Point179d;cells:GripCell189[]};
const object=(n:unknown):n is Record<string,unknown>=>!!n&&typeof n==="object"&&!Array.isArray(n);
const int=(n:unknown,min:number,max:number):n is number=>typeof n==="number"&&Number.isInteger(n)&&n>=min&&n<=max;
const equal=(x:unknown,y:unknown)=>Array.isArray(x)&&Array.isArray(y)&&x.length===y.length&&x.every((v,i)=>v===y[i]);
const variants:ReadonlySet<string>=new Set(["fist","club","cleaver","long"]);
export function gripVariant189(code?:string):GripVariant189|undefined{
 if(code===undefined)return "fist";
 if(code==="knotted_cudgel")return "club";
 if(code==="iron_cleaver")return "cleaver";
 if(code==="ember_brand"||code==="hunter_spear")return "long";
}
export function normalizeGrip189(raw:unknown,base:Rig179d):GripFit189|null{
 if(base.model!=="male"||base.preset!=="preset_m_wanderer_0"||!object(raw)||raw.version!==1||raw.model!==base.model||raw.preset!==base.preset||raw.baseSha256!==base.atlas.sha256||!equal(raw.sourceSize,base.sourceSize)||!equal(raw.wristPivot,base.parts.find(p=>p.id==="hand_near")?.pivot)||!equal(raw.unchangedSocket,base.gripSockets?.main.point)||!object(raw.atlas)||raw.atlas.src!=="wanderer.webp"||raw.atlas.width!==384||raw.atlas.height!==256||typeof raw.atlas.sha256!=="string"||!/^[a-f0-9]{64}$/.test(raw.atlas.sha256)||!int(raw.atlas.bytes,1,100*1024)||!Array.isArray(raw.cells)||raw.cells.length!==7)return null;
 const keys=new Set<string>(),cells:GripCell189[]=[];
 for(const c of raw.cells){
  if(!object(c)||typeof c.variant!=="string"||!variants.has(c.variant)||!(c.layer==="back"||c.layer==="front")||c.variant==="fist"&&c.layer!=="back"||keys.has(c.variant+":"+c.layer)||!Array.isArray(c.origin)||c.origin.length!==2||!int(c.origin[0],160,300)||!int(c.origin[1],580,740)||!Array.isArray(c.rect)||c.rect.length!==4||!c.rect.every(v=>int(v,0,384)))return null;
  const [x,y,w,h]=c.rect;if(w<1||w>90||h<1||h>122||x+w>384||y+h>256||c.origin[0]+w>350||c.origin[1]+h>780)return null;
  if(cells.some(v=>{const [a,b,c,d]=v.rect;return x<a+c&&a<x+w&&y<b+d&&b<y+h;}))return null;
  keys.add(c.variant+":"+c.layer);cells.push(c as unknown as GripCell189);
 }
 return {...raw,cells} as unknown as GripFit189;
}
