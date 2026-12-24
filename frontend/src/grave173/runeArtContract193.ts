import type {Grave173} from "./api";
export function selectRuneArt193(state:Pick<Grave173,"step"|"away"|"clues">,available:Readonly<Record<string,string>>){
 if(!state.away)return undefined;
 const rift=state.clues.some(c=>c.id==="rift"),proof=state.clues.some(c=>c.id==="counterseal");
 if(state.step==="decision"&&rift&&proof){
  // Counterseal master must not reveal the completed comparison prematurely.
  // Full illustration is appropriate only once the player has the proof.
  if(available["./art193/counterseal.webp"])return available["./art193/counterseal.webp"];
 }
 if(["rift","compare","decision"].includes(state.step))return available["./art193/rift.webp"];
}
