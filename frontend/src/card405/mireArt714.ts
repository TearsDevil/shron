import type {CardPreview497} from "./CardFace497";
import {cardArtwork708} from "./art.ts";

export type MireCardArt714={url:string;kind:"action"|"source"};
type Source714={weapon?:string;weaponUsable:boolean;shield?:string;shieldUsable:boolean;armor?:string;armorUsable:boolean;boots?:string;bootsUsable:boolean};
export const mireP4714=(version?:string)=>typeof version==="string"&&["714-mire-bog-wraith-local-p4-v1:","714-mire-bog-wraith-local-p4-accessory-v1:","714-mire-bog-wraith-live-p4-accessory-v1:"].some(prefix=>version.startsWith(prefix));
export const mireNative714=(version?:string)=>mireP4714(version)||typeof version==="string"&&version.startsWith("714-mire-bog-wraith-local-p3-");

// All files are already maintained/accepted exact inventory icons, not
// action illustrations, not a new raster, and not aliases for other gear.
const sourceArt=Object.freeze({
 knotted_cudgel:"assets/041/knotted_cudgel.webp",
 hunter_spear:"assets/art041-approved/hunter_spear.webp",
 iron_cleaver:"assets/art041-approved/iron_cleaver.webp",
 ember_brand:"assets/art710-r1-approved/ember_brand.webp",
 polearm_pike:"assets/041/polearm_pike.webp",
 bark_buckler:"assets/041/bark_buckler.webp",
 hide_coat:"assets/art041-approved/hide_coat.webp",
 bast_lapti:"assets/041/bast_lapti.webp",
 field_wrap:"assets/art041-approved/field_wrap.webp",
} as const);
const physicalWeapon=new Set(["c454_001","c454_002","c454_003","c454_021","c454_022","c454_026","c454_031","stab","c454_038","oak"]);
const shieldMoves=new Set(["ward","c454_053","guard","counter","rip"]);
const artFor=(code?:string)=>code&&Object.hasOwn(sourceArt,code)?{url:sourceArt[code as keyof typeof sourceArt],kind:"source" as const}:undefined;
const action=(url?:string):MireCardArt714|undefined=>url?{url,kind:"action"}:undefined;

/** Exact P4 provenance. Ordinary opponents and old pinned decks keep the
 * previous artwork contract. A ready incantation is represented by its
 * authoritative physical source icon + spell category symbol, never a
 * mismatching action painting. */
export function mireCardArt714(card:CardPreview497,s:Source714):MireCardArt714|undefined{
 const t=card.sourceTemplate,r=card.sourceRole,code=card.code;
 const usableWeapon=t===s.weapon&&s.weaponUsable,usableShield=t===s.shield&&s.shieldUsable;
 const old=()=>action(cardArtwork708(code,{weapon:s.weapon,weaponUsable:s.weaponUsable,shieldUsable:s.shieldUsable,sourceRole:r,sourceTemplate:t,armorUsable:t===s.armor&&s.armorUsable}));
 if(r==="magic"){
  if((card.magicCode==="ash_edge"||card.magicCode==="knot_guard")&&usableWeapon)return artFor(t);
  return undefined;
 }
 if(r==="weapon"&&usableWeapon&&physicalWeapon.has(code)){
  if(t==="knotted_cudgel"&&["c454_001","c454_002","c454_003"].includes(code)
     ||t==="iron_cleaver"&&["c454_021","c454_022","c454_026"].includes(code)
     ||t==="hunter_spear"&&["c454_031","stab","c454_038"].includes(code))return old()??artFor(t);
  // A pike and an ember staff must not be drawn as a generic short spear
  // or wooden cudgel, even when their engine shares a physical move.
  return artFor(t);
 }
 if(r==="shield"&&usableShield&&shieldMoves.has(code))return code==="ward"||code==="c454_053"?old()??artFor(t):artFor(t);
 if(r==="armor"&&code==="parry"&&t===s.armor&&s.armorUsable)return old()??artFor(t);
 if(r==="boots"&&code==="c454_081"&&t===s.boots&&s.bootsUsable)return old()??artFor(t);
 if(r==="body"&&["jab","duck"].includes(code))return old();
 if(r==="skill"&&["duck","c454_101","c454_103"].includes(code))return old();
 if(r==="supply"&&t==="field_wrap"&&code==="band")return old()??artFor(t);
 return undefined;
}
