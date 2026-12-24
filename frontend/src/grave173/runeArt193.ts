import type {Grave173} from "./api";
import {selectRuneArt193} from "./runeArtContract193";
// Only a packaged, approved derivative can produce a URL. No speculative HTTP
// requests for unprovided Gemini assets; no loading before the scene is entered.
const files=import.meta.glob<string>("./art193/*.webp",{eager:true,query:"?url&no-inline",import:"default"});
export function runeArt193(state:Pick<Grave173,"step"|"away"|"clues">){return selectRuneArt193(state,files);}
