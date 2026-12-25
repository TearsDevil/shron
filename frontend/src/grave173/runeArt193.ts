import type {Grave173} from "./api";
import {selectRuneArt193} from "./runeArtContract193";
// Only a packaged, approved derivative can produce a URL. No speculative HTTP
// requests for unprovided Gemini assets; no loading before the scene is entered.
const files=import.meta.glob<string>("./art193/*.webp",{eager:true,query:"?url&no-inline",import:"default"});
export function runeArt193(state:Pick<Grave173,"step"|"away"|"clues">){const src=selectRuneArt193(state,files);
 if(!src)return undefined;
 return {src,title:src===files["./art193/two-notches.webp"]?"Две зарубки":src===files["./art193/counterseal.webp"]?"Старая каменная плита":"Разлом под корнями"};}
