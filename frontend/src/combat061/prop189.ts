import {isHeld274} from "./held274";
/** Exact read-only variant art; gameplay code remains the canonical template. */
export const propVariants189 = {
  "209_last_bank_oar": {
  "base": "ember_brand",
  "name": "Весло последнего берега",
  "rarity": "RARE",
  "slot": "MAIN_HAND",
  "category": "WEAPON",
  "url": "/assets/fate201-private/relic209/oar.webp",
  "sha256": "acc03ca6a61a3d5236a6a76610b48969732798079aaf113dff596e715c415765",
  "width": 51,
  "height": 512,
  "grip": [
    25.5,
    421.101
  ],
  "tip": [
    25.763,
    7.685
  ],
  "contactLength": 566.2,
  "iconSha256": "c70532357efed2594133b2c5bbfe8b5a79aa3e4c7b63160cff2199270206ef2d",
  "supportGrip": [
    25.5,
    374.725
  ]
},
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
  },
  "160_leech_spear": {
    "base": "hunter_spear",
    "name": "Копьё болотного промысловика",
    "rarity": "RARE",
    "slot": "MAIN_HAND",
    "category": "WEAPON",
    "url": "/assets/191-items/160_leech_spear_PROP.webp",
    "sha256": "be9c5a732bd12bb23c0560c1543ba1fcd3b11dcd7699956dd87dcda49a3a5a7e",
    "width": 510,
    "height": 512,
    "grip": [
      179.509,
      331.273
    ],
    "tip": [
      501.094,
      10.0
    ],
    "contactLength": 519.355316715,
    "iconSha256": "a09df97f5ebce2b6d63412cf3a483e6f28ee2b4bee2c4ab0b68aa6de7f13dae8"
  },
  "160_marsh_crusher": {
    "base": "marsh_crusher",
    "name": "Костолом тлеющей гати",
    "rarity": "EPIC",
    "slot": "MAIN_HAND",
    "category": "WEAPON",
    "url": "/assets/191-items/160_marsh_crusher_PROP.webp",
    "sha256": "ac0376df787386840a94101b728bf0f3e869e30f2e8d7bbb6ae8292a0aaadc5c",
    "width": 483,
    "height": 512,
    "grip": [
      117.475,
      390.419
    ],
    "tip": [
      461.893,
      73.065
    ],
    "contactLength": 259.910176792,
    "iconSha256": "34f6160eff5f1aee228a55b72c68b6767cf3eb8d471d8814d8134a5e53c4d351"
  },
  "160_boundary_pike": {
    "base": "polearm_pike",
    "name": "Рогатина каменной межи",
    "rarity": "EPIC",
    "slot": "MAIN_HAND",
    "category": "WEAPON",
    "url": "/assets/191-items/160_boundary_pike_PROP.webp",
    "sha256": "58d18c2c828e01472a2fb907bba6473382fee6f85ce54f6d8ee82219a9e06b94",
    "width": 512,
    "height": 511,
    "grip": [
      164.735,
      346.41
    ],
    "tip": [
      503.096,
      9.444
    ],
    "contactLength": 254.8,
    "iconSha256": "dd5e04034bd7754360ec0bf2eafcd424dde1548e962c94e536e479c33b91445d"
  },
  "160_watch_cleaver": {
    "base": "iron_cleaver",
    "name": "Последний караул",
    "rarity": "LEGENDARY",
    "slot": "MAIN_HAND",
    "category": "WEAPON",
    "url": "/assets/191-items/160_watch_cleaver_PROP.webp",
    "sha256": "dfe811adc122c46bd87a78635c06ea78faf5dbd4b2702088cf5ffaf78e3e237a",
    "width": 111,
    "height": 512,
    "grip": [
      55.36,
      403.55
    ],
    "tip": [
      75.847,
      9.054
    ],
    "contactLength": 372.778231661,
    "iconSha256": "73bf7a1aee8387d6fef6ab7586410f359f6f372f38a6bb2d579e2651249d2bce"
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
export function baseProp189(code:string){return isHeld274(code)?"knotted_cudgel":isProp189(code)?propVariants189[code].base:code;}
