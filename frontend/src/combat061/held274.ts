/** Render-only asset handles. Never item codes, power, rarity, or equipment slots. */
export const held274={
  "knotted_cudgel_274_base": {
    "sha256": "f0af7348a18dbbf974f26de1b99e7ec12d957c678026c752322513eeb36ed878",
    "width": 89,
    "height": 296,
    "grip": [
      46.0,
      246
    ],
    "tip": [
      43.5,
      16
    ],
    "contactLength": 392.9307436381124,
    "url": "/assets/cudgel274-private/base.webp"
  },
  "knotted_cudgel_274_bound": {
    "sha256": "bf81e1b82fb957e81d3bd14a7c6d7a3cf44ee14f4442ae174ec84fdcf7c0518e",
    "width": 89,
    "height": 296,
    "grip": [
      46.0,
      246
    ],
    "tip": [
      43.5,
      16
    ],
    "contactLength": 392.9307436381124,
    "url": "/assets/cudgel274-private/bound.webp"
  },
  "knotted_cudgel_274_donor": {
    "sha256": "8a8aa5cdd7c273b7dab4306e9ddae45954dc3451176edca8b85f6f14099572bb",
    "width": 89,
    "height": 296,
    "grip": [
      46.0,
      246
    ],
    "tip": [
      43.5,
      16
    ],
    "contactLength": 392.9307436381124,
    "url": "/assets/cudgel274-private/donor.webp"
  }
} as const;
export type HeldCode274=keyof typeof held274;
export const isHeld274=(key:unknown):key is HeldCode274=>typeof key==="string"&&Object.hasOwn(held274,key);
export function visualHeld274(piece:{code?:string;condition?:number|null;heldAppearance274?:string}|null|undefined):HeldCode274|undefined{
 if(import.meta.env.VITE_SHRON274_PRIVATE_ART!=="1"||piece?.code!=="knotted_cudgel"||typeof piece.condition!=="number"||piece.condition<=0)return;
 const key="knotted_cudgel_274_"+piece.heldAppearance274;return isHeld274(key)?key:undefined;
}
