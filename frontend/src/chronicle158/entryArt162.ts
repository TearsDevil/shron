// Chronicle 158 deliberately omits private source IDs and most subjects.
// Only render an event illustration when the signed public DTO establishes
// the subject. Do not recover private lore from entry id, text or actor state.
export type PublicChronicleKind162={kind:string;subject?:string;landmark?:boolean};

export function miniature162(entry:PublicChronicleKind162):string|undefined{
 if(entry.kind==="boss"||entry.kind==="victory"){
  if(entry.subject==="Гатейник")return "11_gatekeeper_fall";
  if(entry.subject==="Глухой Звонарь")return "12_bellringer_silence";
 }
 if(entry.kind==="rescue")return "13_survivor_rescue";
 return undefined;
}

const significantKinds=new Set(["boss","victory","rescue","death","return","rare"]);
export function significant162(entry:PublicChronicleKind162):boolean{
 return entry.landmark===true||significantKinds.has(entry.kind);
}
// Do not map ordinary death to the last spark, resurrection from Navi to
// returning from an expedition, generic rare loot to an ancient chest, or
// cooperative outcomes to feasts, night watches, oath breaks, lost expeditions.
