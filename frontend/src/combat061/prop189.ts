/** Exact read-only variant art; gameplay code remains the canonical template. */
export const propVariants189 = {
  "160_grip_club": {
    "base": "knotted_cudgel",
    "name": "Дубина с плотным хватом",
    "rarity": "UNCOMMON",
    "slot": "MAIN_HAND",
    "category": "WEAPON",
    "url": "/assets/189-items/160_grip_club-prop.webp",
    "sha256": "1c73ff77891f643db9a60398b704c4b40bc9308f03ddc47b4b03c9e29d0d4afc",
    "width": 96,
    "height": 400
  },
  "160_hunter_buckler": {
    "base": "bark_buckler",
    "name": "Щиток костяного зацепа",
    "rarity": "RARE",
    "slot": "OFF_HAND",
    "category": "ARMOR",
    "url": "/assets/189-items/160_hunter_buckler-prop.webp",
    "sha256": "c433901ad9d21f9486a7af02506d82a6a548615b6344a5ed6bc1c3a89040687d",
    "width": 320,
    "height": 320
  }
} as const;
export type PropVariant189=keyof typeof propVariants189;
export const isProp189=(v:unknown):v is PropVariant189=>typeof v==="string"&&Object.hasOwn(propVariants189,v);
export function visualProp189(piece:{code?:string;condition?:number|null;visualVariant189?:string}|null|undefined,shield=false){
 const v=piece?.visualVariant189;
 if(!isProp189(v)||!piece||typeof piece.condition!=="number"||piece.condition<=0)return;
 const spec=propVariants189[v];
 if(piece.code===spec.base&&spec.slot===(shield?"OFF_HAND":"MAIN_HAND"))return v;
}
export function baseProp189(code:string){return isProp189(code)?propVariants189[code].base:code;}
