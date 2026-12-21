import {contentAsset147} from "../art/contentAssets147.ts";
import {atlasPages138,atlasViews138} from "./atlasFrames138";
import type {Sprite,Texture as PixiTexture} from "pixi.js";
import {acceptHeroine120,heroineAtlas120} from "./heroine120";
import type {Battle} from "./api";
import type {HeroIdentity} from "./heroArt063";
import spear from "./art/gear062/hunter_spear.webp?url";
import crusher from "./art/gear062/marsh_crusher.webp?url";
import buckler from "./art/gear062/bark_buckler.webp?url";

export type Family118="blunt"|"slash"|"pierce"|"fist";
type Prop={url:string;family:Family118;x:number;y:number;angle:number;scale:number};
export const held118={
 knotted_cudgel:{url:"/assets/043/knotted_cudgel.webp",family:"blunt",x:.45,y:.83,angle:Math.PI/2,scale:.83},
 spiked_club:{url:"/assets/043/spiked_club.webp",family:"blunt",x:.51,y:.84,angle:Math.PI/2,scale:.86},
 iron_cleaver:{url:"/assets/043/iron_cleaver.webp",family:"slash",x:.44,y:.82,angle:Math.PI/2,scale:.78},
 marsh_crusher:{url:crusher,family:"blunt",x:.25,y:.75,angle:Math.PI/4,scale:.56},
 hunter_spear:{url:spear,family:"pierce",x:.37,y:.63,angle:Math.PI/4,scale:.67},
 polearm_pike:{url:"/assets/041/polearm_pike.webp",family:"pierce",x:.35,y:.66,angle:Math.PI/4,scale:.77},
} as const satisfies Record<string,Prop>;
type Weapon118=keyof typeof held118;
export const buckler118={url:buckler,x:.49,y:.51,scale:.44};
export type Gear118={model:"male"|"female";preset?:string;family:Family118;weapon:Weapon118|null;shield:"bark_buckler"|null};

// Male compatibility is unchanged. A heroine always needs an exact approved preset.
export const body118={male:"/assets/live118/hero.json",female:null} as const;
export type DisplayKit118=Pick<NonNullable<Battle["loadout"]>,"weapon"|"shield"|"armor">;
export function outfit118(identity:HeroIdentity,battle?:{loadout?:DisplayKit118;player:Pick<Battle["player"],"condition">}):Gear118|null{
 if(!wardrobePath118(identity)||!battle?.loadout||identity.model==="neutral")return null;
 const model=identity.model,preset=model==="female"?identity.preset:undefined;
 const loadout=battle.loadout;
 const armor=loadout.armor;
 if(!Array.isArray(armor))return null;
 const condition=battle.player.condition?.weapon??loadout.weapon?.condition;
 if(loadout.weapon&&typeof condition!=="number")return null; // unknown old save, retain old renderer
 // No approved fitted atlas for armour or footwear yet. Their true
 // inventory art remains in the gear panel; the body retains its fallback.
 if(armor.some(piece=>piece.code!=="bark_buckler"||
    piece.condition!==0&&identity.shield!=="bark_buckler"))return null;
 const shield=identity.shield==="bark_buckler"&&loadout.shield?.condition!==0?"bark_buckler":null;
 if(identity.shield&&!shield&&loadout.shield?.condition!==0)return null;
 const weapon=identity.weapon;
 if(!weapon)return {model,...(preset?{preset}:{}),family:"fist",weapon:null,shield};
 if(!(typeof condition==="number"&&condition>0)||loadout.weapon?.code!==weapon||!Object.hasOwn(held118,weapon))return null;
 const code=weapon as Weapon118;
 return {model,...(preset?{preset}:{}),family:held118[code].family,weapon:code,shield};
}

type AtlasCell=[number,number,number,number,number,number,number];
type Sockets=[number,number,number,number,number,number];
type Row=[number,...AtlasCell,AtlasCell|null,Sockets,boolean];
type Frame={t:number;body:Plate;hand:Plate|null;j:Sockets;drop:boolean};
type Plate={texture:PixiTexture;x:number;y:number};
export type Wardrobe118=Record<string,{duration:number;frames:Frame[]}>;
type Pixi=Pick<typeof import("pixi.js"),"Texture"|"Rectangle">;
const scenePacks=new WeakMap<(url:string)=>Promise<PixiTexture|null>,Map<string,Promise<Wardrobe118|null>>>();
export const wardrobePath118=(look:Pick<HeroIdentity,"model"|"preset">)=>
 look.model==="male"?body118.male:heroineAtlas120(look.model,look.preset);
export function loadWardrobe118(pixi:Pixi,load:(url:string)=>Promise<PixiTexture|null>,look:Pick<Gear118,"model"|"preset">){
 const path=wardrobePath118(look);
 if(!path)return Promise.resolve(null);
 let cached=scenePacks.get(load);
 if(!cached){cached=new Map();scenePacks.set(load,cached);}
 const localPacks=cached;
 if(!localPacks.has(path))localPacks.set(path,(async()=>{
  const r=await fetch(contentAsset147(path),{signal:AbortSignal.timeout(8000)});
  if(!r.ok||!r.headers.get("content-type")?.includes("json"))return null;
  const file=await r.json() as {version:number;preset?:string;model?:string;pages:{src:string}[];clips:Record<string,{duration:number;frames:Row[]}>};
  if((look.model==="female"&&(!look.preset||!acceptHeroine120(file,look.preset)))||file.version!==1||!Array.isArray(file.pages)||file.pages.length===0||file.pages.length>5||
   file.pages.some(p=>!/^hero-[0-4]\.webp$/.test(p.src)))return null;
  const pages=await atlasPages138(file.pages.map(p=>path.slice(0,path.lastIndexOf("/")+1)+p.src),load);
  if(!pages)return null;
  const view=atlasViews138(pixi);
  const toPlate=(cell:AtlasCell):Plate=>{
   const [p,x,y,w,h,dx,dy]=cell,t=pages[p];
   if(!t||!cell.every(Number.isFinite)||x<0||y<0||w<=0||h<=0||x+w>t.width||y+h>t.height)throw Error("Invalid D6 frame");
   return {get texture(){return view(t,x,y,w,h)},x:dx,y:dy};
  };
  const pack:Wardrobe118={};
  for(const [key,{duration,frames}] of Object.entries(file.clips)){
   if(!frames.length||!Number.isFinite(duration)||duration<=0)return null;
   pack[key]={duration,frames:frames.map(([t,p,x,y,w,h,dx,dy,hand,j,drop])=>{
    if(!Number.isFinite(t)||j.length!==6||!j.every(Number.isFinite))throw Error("Invalid D6 sockets");
    return {t,body:toPlate([p,x,y,w,h,dx,dy]),hand:hand?toPlate(hand):null,j,drop};
   })};
  }
  return pack["blunt-idle"]?pack:null;
 })().catch(()=>null).then(pack=>{
  // A transient failure should not disable the atlas for the entire session.
  if(!pack)localPacks.delete(path);
  return pack;
 }));
 return localPacks.get(path)!;
}
export function frame118(pack:Wardrobe118,family:Family118,pose:string,ms:number,reduced:boolean){
 let name=family+"-"+pose;
 let clip=pack[name]??pack["blunt-"+pose]??pack["blunt-idle"];
 let t=Math.max(0,ms)*2.65/1000;
 if(pose!=="fall"&&pose!=="idle"&&t>clip.duration){pose="idle";name=family+"-idle";clip=pack[name]??pack["blunt-idle"];}
 if(pose==="idle")t=reduced?0:t%clip.duration;
 if(reduced&&pose==="fall")t=clip.duration;
 if(reduced&&pose!=="fall")t=0;
 let selected=clip.frames[0];
 for(const f of clip.frames){if(f.t>t+.00001)break;selected=f;}
 return selected;
}
type Layers118={body:Sprite;weapon:Sprite;shield:Sprite;hand:Sprite};
export type PropTextures118={key:string;weapon:PixiTexture|null;shield:PixiTexture|null};
export const key118=(v:Gear118)=>(v.model==="female"?v.model+":"+v.preset:v.model)+":"+v.family+":"+(v.weapon??"-")+":"+(v.shield??"-");
export async function loadProps118(look:Gear118,load:(url:string)=>Promise<PixiTexture|null>):Promise<PropTextures118|null>{
 const [weapon,shield]=await Promise.all([look.weapon?load(held118[look.weapon].url):null,look.shield?load(buckler118.url):null]);
 return (look.weapon&&!weapon)||(look.shield&&!shield)?null:{key:key118(look),weapon,shield};
}
export function paint118(s:Layers118,pack:Wardrobe118,look:Gear118,props:PropTextures118,pose:string,ms:number,x:number,y:number,k:number,reduced:boolean){
 const f=frame118(pack,look.family,pose,ms,reduced);
 const cell=(sprite:Sprite,p:Plate)=>{
  sprite.texture=p.texture;sprite.position.set(x+p.x*k,y+p.y*k);sprite.scale.set(k/.8);sprite.visible=true;
 };
 cell(s.body,f.body);
 const [gx,gy,theta,ox,oy,alpha]=f.j;
 s.weapon.visible=!!(props.weapon&&look.weapon&&!f.drop&&!(look.model==="female"&&["consume","heal"].includes(pose)));
 s.shield.visible=!!(props.shield&&look.shield&&!f.drop);
 s.hand.visible=!!(s.weapon.visible&&f.hand);
 if(props.weapon&&look.weapon&&s.weapon.visible){
  const data=held118[look.weapon];s.weapon.texture=props.weapon;s.weapon.anchor.set(data.x,data.y);
  s.weapon.position.set(x+gx*k,y+gy*k);s.weapon.rotation=theta+data.angle+(look.family==="pierce"?0:-1.56);s.weapon.scale.set(data.scale*k);
 }
 if(props.shield&&s.shield.visible){
  s.shield.texture=props.shield;s.shield.anchor.set(buckler118.x,buckler118.y);
  s.shield.position.set(x+(ox+6)*k,y+oy*k);s.shield.rotation=alpha;s.shield.scale.set(buckler118.scale*k);
 }
 if(f.hand&&s.hand.visible)cell(s.hand,f.hand);
}

export function ridgeLook126(hero:Battle["hero"],kit:DisplayKit118|undefined|null){
 if(hero?.model!=="female"||!kit)return null;
 const identity:HeroIdentity={...hero,weapon:(kit.weapon?.condition??0)>0?kit.weapon?.code??null:null,
   shield:(kit.shield?.condition??0)>0?kit.shield?.code??null:null};
 return outfit118(identity,{loadout:kit,player:{condition:{weapon:kit.weapon?.condition??null,armor:null}}});
}
