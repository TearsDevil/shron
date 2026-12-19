import "./inventory080.css";

const privateArt=import.meta.env.VITE_INVENTORY080_PRIVATE_ART==="1";
export const inventoryTheme=privateArt?"private":"public";
export const inventoryArt=(stem:string)=>privateArt?"/assets/inventory080-private/"+stem+".webp":undefined;

export function ArtMark({asset,label}:{asset:string;label?:string}){
 const src=inventoryArt(asset);
 return src?<img className="inv080-mark" src={src} alt={label??""} width="20" height="20" decoding="async"/>:null;
}
export function ArtArrow({reverse=false}:{reverse?:boolean}){
 return <span aria-hidden="true" className="inv080-arrow" data-reverse={reverse}>
  <ArtMark asset="inventory_transfer_arrow"/> {inventoryTheme==="public"?"→":null}
 </span>;
}
export const isStoryTrophy=(code:string)=>code==="mire_gatekeeper_sign"||code==="ridge_cracked_clapper";
