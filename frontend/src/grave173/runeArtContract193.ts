import type {Grave173} from "./api";
export function selectRuneArt193(state:Pick<Grave173,"step"|"away"|"clues">,available:Readonly<Record<string,string>>){
 if(!state.away)return undefined;
 const rift=state.clues.some(c=>c.id==="rift");
 const proof=state.clues.some(c=>c.id==="counterseal");
 // R3 detailed two-notch view is a payoff of the authoritative proof,
 // never a hint before a successful proof/readmargin choice.
 if(state.step==="decision"&&rift&&proof&&available["./art193/two-notches.webp"])return available["./art193/two-notches.webp"];
 // R2 supplies a closer view of the slab before comparison, NOT a
 // depiction of the definitive two notches or a new evidence item.
 if(state.step==="compare"&&rift&&available["./art193/counterseal.webp"])return available["./art193/counterseal.webp"];
 if(["rift","compare","decision"].includes(state.step))return available["./art193/rift.webp"];
}
