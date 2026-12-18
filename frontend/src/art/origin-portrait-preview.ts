import approved from "./origin-portraits/approved.json";
import {approvedOriginPortrait} from "./origin-portrait-contract";
const files=import.meta.glob("./origin-portraits/*.webp",{eager:true,import:"default",query:"?url&no-inline"}) as Record<string,string>;

export function originPortraitPreview(origin:string|undefined,sex:string){
    return approvedOriginPortrait(origin,sex,approved,files);
}
